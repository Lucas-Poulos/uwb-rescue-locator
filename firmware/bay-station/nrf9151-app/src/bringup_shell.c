/*
 * 'bringup' shell: one command per board block, used step-by-step by
 * docs/verification-plan.md (stage 6, per-block functional tests).
 *
 * Every expected value is cited or marked UNVERIFIED. A test that prints
 * "UNVERIFIED" is reporting what it read, not judging it.
 */
#include <stdlib.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/init.h>
#include <zephyr/kernel.h>
#include <zephyr/shell/shell.h>

#include "bridge_link.h"
#include "lte_gnss.h"
#include "uwb_array.h"

/* ------------------------------------------------------------------ I2C */

static const struct device *const i2c = DEVICE_DT_GET(DT_NODELABEL(i2c2));

#define IIS2MDC_ADDR  DT_REG_ADDR(DT_NODELABEL(iis2mdc))
#define IIS2DLPC_ADDR DT_REG_ADDR(DT_NODELABEL(iis2dlpc))
#define BQ25798_ADDR  DT_REG_ADDR(DT_NODELABEL(bq25798))
#define BQ27742_ADDR  DT_REG_ADDR(DT_NODELABEL(bq27742)) /* pack gauge via J500 */

/* IIS2DLPC WHO_AM_I @0x0F = 0x44: ST DocID031788 Rev 4, s8.3 "fixed at 44h"
 * and the register map. VERIFIED from the PDF. */
#define IIS2DLPC_REG_WHO_AM_I 0x0F
#define IIS2DLPC_WHO_AM_I     0x44
/* IIS2MDC WHO_AM_I @0x4F: register exists (ST DocID030986 Rev 1, s8.4, listed
 * in the contents), but the copy we could obtain stops in the SPI section,
 * before the register pages. 0x40 is the LIS2MDL value (DocID030621 Rev 5,
 * register map) and is UNVERIFIED for the IIS2MDC -- do not "fix" a board
 * that reads something else until the full PDF is checked. */
#define IIS2MDC_REG_WHO_AM_I  0x4F
#define IIS2MDC_WHO_AM_I_UNVERIFIED 0x40
/* BQ25798 registers. Offsets and bit positions below are from TI SLUSDV2C
 * (May 2020, rev June 2026) Table 7-12 and the s7.5.1.x register tables,
 * read from the PDF text. 7-bit address 0x6B: s7.3.14.5. Registers are
 * 8-bit; the 16-bit ones (REG01 VREG, REG03 ICHG, REG06 IINDPM) span two
 * offsets, and the register figures list the high byte first -- the byte
 * order is therefore ASSUMED big-endian here, TODO(fw-chg): confirm on the
 * bench against a known VREG (POR 4.2 V = 420 steps of 10 mV = 0x01A4). */
#define BQ25798_REG01_VREG        0x01 /* s7.5.1.2, VREG_10:0, 10 mV/LSB, POR 4.2 V (1S) */
#define BQ25798_REG03_ICHG        0x03 /* s7.5.1.3, ICHG_8:0, 10 mA/LSB, POR 1 A */
#define BQ25798_REG06_IINDPM      0x06 /* s7.5.1.5, IINDPM_8:0, 10 mA/LSB, POR 3 A (0x12C) */
#define BQ25798_REG09_TERM_CTRL   0x09 /* s7.5.1.7: bit6 REG_RST, bit5 STOP_WD_CHG, 4:0 ITERM (40 mA/LSB) */
#define BQ25798_REG0F_CHG_CTRL0   0x0F /* s7.5.1.12: bit5 EN_CHG (POR 1) */
#define BQ25798_REG10_CHG_CTRL1   0x10 /* s7.5.1.13: bit3 WD_RST, 2:0 WATCHDOG (POR 5h = 40 s) */
#define BQ25798_REG14_CHG_CTRL5   0x14 /* s7.5.1.17: bit1 EN_EXTILIM */
#define BQ25798_REG1B_CHG_STAT0   0x1B /* s7.5.1.23: bit5 WD_STAT, 3 PG_STAT, 2 AC2, 1 AC1, 0 VBUS present */
#define BQ25798_REG48_PART_INFO   0x48 /* s7.5.1.57: bits 5:3 PN (011b = BQ25798), 2:0 DEV_REV (001b) */
/* TODO(fw-chg): AUTO_INDET_EN (cleared by requirement 4) and the TS/ADC
 * registers are not used yet; look up their offsets in SLUSDV2C before use. */

/* BQ27742-G1 standard commands (TI SLUSBV9D, Jan 2018, Table 8; 7-bit address
 * 0x55: s7.6.2). Each is a 2-byte command-code pair. Units are from Table 8
 * (Voltage mV, StateofCharge %, Temperature 0.1 K). The byte order inside
 * the pair is NOT stated in the text we read; the little-endian read below
 * (low byte at the lower code) is TI's gauge convention, UNVERIFIED --
 * TODO(fw-gauge): confirm on a real pack. The gauge must not be sent
 * standard commands more than twice a second (s7.6.2.2, watchdog reset). */
#define BQ27742_CMD_CONTROL       0x00 /* Table 8; DEVICE_TYPE subcommand 0x0001 -> 0x0742 (Table 9) */
#define BQ27742_CMD_TEMPERATURE   0x06
#define BQ27742_CMD_VOLTAGE       0x08
#define BQ27742_CMD_FLAGS         0x0A
#define BQ27742_CMD_SOC           0x2C
#define BQ27742_SUBCMD_DEVICE_TYPE 0x0001
#define BQ27742_DEVICE_TYPE       0x0742
#define BQ27742_CMD_SPACING_MS    500

static int i2c_rd8(uint16_t addr, uint8_t reg, uint8_t *v)
{
	return i2c_write_read(i2c, addr, &reg, 1, v, 1);
}

static int i2c_rd16be(uint16_t addr, uint8_t reg, uint16_t *v)
{
	uint8_t b[2];
	int err = i2c_write_read(i2c, addr, &reg, 1, b, 2);

	*v = (uint16_t)((b[0] << 8) | b[1]);
	return err;
}

static int i2c_rd16le(uint16_t addr, uint8_t reg, uint16_t *v)
{
	uint8_t b[2] = {0, 0};
	int err = i2c_write_read(i2c, addr, &reg, 1, b, 2);

	*v = (uint16_t)((b[1] << 8) | b[0]);
	return err;
}

static int i2c_wr8(uint16_t addr, uint8_t reg, uint8_t v)
{
	uint8_t b[2] = {reg, v};

	return i2c_write(i2c, b, sizeof(b), addr);
}

static bool i2c_acks(uint16_t addr)
{
	uint8_t b;

	return i2c_read(i2c, &b, 1, addr) == 0;
}

static int cmd_i2c_scan(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	int found = 0;

	/* 1-byte read probe: TWIM does not do zero-length transfers well.
	 * A read is harmless for the board devices; the pack gauge is assumed
	 * harmless too (TODO(fw-gauge): confirm a bare read does not disturb it). */
	for (uint16_t a = 0x08; a < 0x78; a++) {
		uint8_t b;

		if (i2c_read(i2c, &b, 1, a) == 0) {
			shell_print(sh, "  0x%02x ACK", a);
			found++;
		}
	}
	bool board_ok = i2c_acks(IIS2MDC_ADDR) && i2c_acks(IIS2DLPC_ADDR) && i2c_acks(BQ25798_ADDR);

	shell_print(sh, "%d device(s); expect IIS2MDC 0x%02x, IIS2DLPC 0x%02x, BQ25798 0x%02x on the board,",
		    found, IIS2MDC_ADDR, IIS2DLPC_ADDR, BQ25798_ADDR);
	shell_print(sh, "plus the pack gauge BQ27742 0x%02x only while a pack is attached to J500 (%s)",
		    BQ27742_ADDR, i2c_acks(BQ27742_ADDR) ? "ACKs now" : "no ACK");
	return board_ok ? 0 : -EIO;
}

static int cmd_i2c_id(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	uint8_t v;
	int fails = 0;

	if (i2c_rd8(IIS2DLPC_ADDR, IIS2DLPC_REG_WHO_AM_I, &v) == 0) {
		bool ok = v == IIS2DLPC_WHO_AM_I;

		shell_print(sh, "IIS2DLPC WHO_AM_I=0x%02x %s", v, ok ? "PASS" : "FAIL (want 0x44)");
		fails += !ok;
	} else {
		shell_error(sh, "IIS2DLPC no response at 0x%02x", IIS2DLPC_ADDR);
		fails++;
	}
	if (i2c_rd8(IIS2MDC_ADDR, IIS2MDC_REG_WHO_AM_I, &v) == 0) {
		shell_print(sh, "IIS2MDC  WHO_AM_I=0x%02x (UNVERIFIED expectation 0x%02x)", v,
			    IIS2MDC_WHO_AM_I_UNVERIFIED);
	} else {
		shell_error(sh, "IIS2MDC  no response at 0x%02x", IIS2MDC_ADDR);
		fails++;
	}
	if (i2c_rd8(BQ25798_ADDR, BQ25798_REG48_PART_INFO, &v) == 0) {
		/* PN_2:0 = 011b (BQ25798), DEV_REV_2:0 = 001b: SLUSDV2C Table 7-70. */
		bool ok = ((v >> 3) & 0x7) == 0x3;

		shell_print(sh, "BQ25798  PART_INFO=0x%02x PN=%u DEV_REV=%u %s", v, (v >> 3) & 0x7, v & 0x7,
			    ok ? "PASS" : "FAIL (want PN=3)");
		fails += !ok;
	} else {
		shell_error(sh, "BQ25798  no response at 0x%02x", BQ25798_ADDR);
		fails++;
	}
	/* The pack gauge is reported by 'bringup gauge'; absence is not a board fault. */
	return fails ? -EIO : 0;
}

static int cmd_rails(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	uint16_t w;
	char resp[64];

	/* No rail-sense net exists in docs/net-contract.md, so the host can
	 * only see rails indirectly. Measure rails with a DMM at the test pads
	 * (verification-plan stage 4); these are cross-checks. */
	if (i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_VOLTAGE, &w) == 0) {
		shell_print(sh, "pack BQ27742 Voltage() = %u mV (byte order UNVERIFIED)", w);
	} else {
		shell_print(sh, "pack BQ27742: no ACK (pack not attached?)");
	}
	/* TODO(fw-chg): BQ25798 VBAT/VSYS ADC (REG3B/REG3D, offsets from SLUSDV2C
	 * Table 7-12) needs the ADC enabled in REG2E and the LSB size from
	 * s7.5.1.50/51; not read yet. */
	/* Modem's own view of VBAT (= +VBAT_LTE). TODO(fw-m1): confirm
	 * %XVBAT in the nRF91x1 AT reference for the pinned modem FW. */
	if (modem_at("AT%XVBAT", resp, sizeof(resp)) == 0) {
		shell_print(sh, "+VBAT_LTE (modem): %s", resp);
	}
	/* TODO(fw-m1): SAADC on an internal VDD channel, if the nRF9151 SAADC
	 * offers one (check PS SAADC input list) -- otherwise propose a
	 * VSYS_SENSE divider net (handoff.md). */
	return 0;
}

/* -------------------------------------------------------- charger, gauge */

/* CHG_EN (P0.24) drives Q502 -> BQ25798 /CE. HIGH = charging allowed (the
 * charger also needs EN_CHG=1 in REG0F); LOW / reset / brown-out = disabled.
 * Forced LOW at boot here, before anything else can set it: charging must
 * stay off until the charger registers have been written (requirement 1 in
 * firmware/firmware-pinout-and-scope.md "Charger bring-up and safety"). */
static const struct gpio_dt_spec chg_en =
	GPIO_DT_SPEC_GET_BY_IDX(DT_NODELABEL(chg_ctrl), gpios, 0);

static int chg_en_init(void)
{
	if (!gpio_is_ready_dt(&chg_en)) {
		return -ENODEV;
	}
	return gpio_pin_configure_dt(&chg_en, GPIO_OUTPUT_INACTIVE);
}
/* TODO(fw-chg): move to the real charger module once it exists; the shell
 * file should not own a safety-relevant default. */
SYS_INIT(chg_en_init, APPLICATION, 90);

static int cmd_chg_id(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	uint8_t v;

	if (i2c_rd8(BQ25798_ADDR, BQ25798_REG48_PART_INFO, &v) != 0) {
		shell_error(sh, "BQ25798 no response at 0x%02x", BQ25798_ADDR);
		return -EIO;
	}
	bool ok = ((v >> 3) & 0x7) == 0x3;

	shell_print(sh, "REG48 Part_Information=0x%02x PN=%u (want 3) DEV_REV=%u (SLUSDV2C says 1) %s",
		    v, (v >> 3) & 0x7, v & 0x7, ok ? "PASS" : "FAIL");
	return ok ? 0 : -EIO;
}

static int cmd_chg_status(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	uint8_t st0, c0, c1, tc, c5;
	uint16_t vreg, ichg, iindpm;
	int err = 0;

	err |= i2c_rd8(BQ25798_ADDR, BQ25798_REG1B_CHG_STAT0, &st0);
	err |= i2c_rd8(BQ25798_ADDR, BQ25798_REG0F_CHG_CTRL0, &c0);
	err |= i2c_rd8(BQ25798_ADDR, BQ25798_REG10_CHG_CTRL1, &c1);
	err |= i2c_rd8(BQ25798_ADDR, BQ25798_REG09_TERM_CTRL, &tc);
	err |= i2c_rd8(BQ25798_ADDR, BQ25798_REG14_CHG_CTRL5, &c5);
	err |= i2c_rd16be(BQ25798_ADDR, BQ25798_REG01_VREG, &vreg);
	err |= i2c_rd16be(BQ25798_ADDR, BQ25798_REG03_ICHG, &ichg);
	err |= i2c_rd16be(BQ25798_ADDR, BQ25798_REG06_IINDPM, &iindpm);
	if (err) {
		shell_error(sh, "BQ25798 I2C error");
		return -EIO;
	}
	shell_print(sh, "CHG_EN pin = %d (HIGH = charging allowed)", gpio_pin_get_dt(&chg_en));
	shell_print(sh, "REG1B=0x%02x: PG_STAT=%u VBUS=%u AC1(barrel)=%u AC2(USB)=%u WD_STAT=%u",
		    st0, (st0 >> 3) & 1, st0 & 1, (st0 >> 1) & 1, (st0 >> 2) & 1, (st0 >> 5) & 1);
	shell_print(sh, "REG0F=0x%02x: EN_CHG=%u", c0, (c0 >> 5) & 1);
	shell_print(sh, "REG09=0x%02x: STOP_WD_CHG=%u ITERM=%u mA", tc, (tc >> 5) & 1, (tc & 0x1f) * 40);
	shell_print(sh, "REG10=0x%02x: WATCHDOG code=%u (5 = 40 s POR, 0 = off)", c1, c1 & 7);
	shell_print(sh, "REG14=0x%02x: EN_EXTILIM=%u (1 = ILIM_HIZ divider clamps IINDPM)", c5, (c5 >> 1) & 1);
	/* Raw words shown with the decode: byte order is an assumption (see the
	 * register defines), so the decode is only trustworthy if POR values read right. */
	shell_print(sh, "REG01 raw=0x%04x -> VREG %u mV (POR 4200 mV unless watchdog/REG_RST)",
		    vreg, (vreg & 0x7ff) * 10);
	shell_print(sh, "REG03 raw=0x%04x -> ICHG %u mA (POR 1000)", ichg, (ichg & 0x1ff) * 10);
	shell_print(sh, "REG06 raw=0x%04x -> IINDPM %u mA (POR 3000)", iindpm, (iindpm & 0x1ff) * 10);
	return 0;
}

static int cmd_chg_en(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 2 || (strcmp(argv[1], "0") != 0 && strcmp(argv[1], "1") != 0)) {
		shell_error(sh, "usage: bringup chg en <0|1>   (drives the CHG_EN pin only)");
		return -EINVAL;
	}
	int on = argv[1][0] == '1';

	if (on) {
		shell_warn(sh, "CHG_EN=1 allows charging if EN_CHG=1. Write VREG <= 4.12 V and ICHG first "
			       "(pack max 4.125 V) and keep the 40 s watchdog fed.");
	}
	return gpio_pin_set_dt(&chg_en, on);
}

/* Raw register access, 8-bit, no safety net: the operator owns the sequence in
 * firmware-pinout-and-scope.md "Charger bring-up and safety". Register
 * offsets come from SLUSDV2C Table 7-12; do not use anything not listed
 * there. */
static int cmd_chg_rd(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t v;
	uint8_t reg = (uint8_t)strtoul(argv[1], NULL, 0);
	int err = i2c_rd8(BQ25798_ADDR, reg, &v);

	if (err) {
		shell_error(sh, "read 0x%02x failed: %d", reg, err);
		return err;
	}
	shell_print(sh, "REG 0x%02x = 0x%02x", reg, v);
	return 0;
}

static int cmd_chg_wr(const struct shell *sh, size_t argc, char **argv)
{
	uint8_t reg = (uint8_t)strtoul(argv[1], NULL, 0);
	uint8_t val = (uint8_t)strtoul(argv[2], NULL, 0);
	int err = i2c_wr8(BQ25798_ADDR, reg, val);

	shell_print(sh, "REG 0x%02x <- 0x%02x : %d", reg, val, err);
	return err;
}

static int cmd_gauge(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	uint16_t volt, soc, temp, flags, dev = 0;
	int err;
	uint8_t sub[3] = {BQ27742_CMD_CONTROL, BQ27742_SUBCMD_DEVICE_TYPE & 0xff,
			  BQ27742_SUBCMD_DEVICE_TYPE >> 8};

	if (!i2c_acks(BQ27742_ADDR)) {
		shell_error(sh, "BQ27742 no ACK at 0x%02x: pack not attached, J500 pin 3/4 wiring, or "
				"no pull-up reaching the pack (the pack has none)", BQ27742_ADDR);
		return -EIO;
	}
	/* DEVICE_TYPE: Control() 0x00/0x01 with subcommand 0x0001, then read
	 * Control() back; expect 0x0742 (SLUSBV9D Table 9). Subcommand byte
	 * order on the wire (low byte first) is UNVERIFIED, TODO(fw-gauge). */
	err = i2c_write(i2c, sub, sizeof(sub), BQ27742_ADDR);
	k_msleep(BQ27742_CMD_SPACING_MS);
	if (!err) {
		err = i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_CONTROL, &dev);
	}
	shell_print(sh, "DEVICE_TYPE = 0x%04x (want 0x%04x) err %d %s", dev, BQ27742_DEVICE_TYPE, err,
		    (!err && dev == BQ27742_DEVICE_TYPE) ? "PASS" : "FAIL/UNVERIFIED");

	/* Standard commands are updated once per second and must not be sent
	 * more than twice a second (SLUSBV9D s7.6.2.2): space them out. */
	k_msleep(BQ27742_CMD_SPACING_MS);
	err = i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_VOLTAGE, &volt);
	k_msleep(BQ27742_CMD_SPACING_MS);
	err |= i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_SOC, &soc);
	k_msleep(BQ27742_CMD_SPACING_MS);
	err |= i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_TEMPERATURE, &temp);
	k_msleep(BQ27742_CMD_SPACING_MS);
	err |= i2c_rd16le(BQ27742_ADDR, BQ27742_CMD_FLAGS, &flags);
	if (err) {
		shell_error(sh, "BQ27742 read error");
		return -EIO;
	}
	shell_print(sh, "Voltage() = %u mV, StateofCharge() = %u %%, Temperature() = %u.%u K, Flags() = 0x%04x",
		    volt, soc, temp / 10, temp % 10, flags);
	shell_print(sh, "(byte order UNVERIFIED; compare Voltage with a DMM on the pack terminals)");
	return 0;
}

/* ------------------------------------------------------------------ UWB */

/*
 * DEV_ID: RIDTAG 0xDECA in [31:16], MODEL [15:8], VER [7:4], REV [3:0]
 * (dw3000_deca_regs.h DEV_ID_* masks, dwt_uwb_driver 08.02.02).
 * Non-PDoA DW3000 = 0xDECA0302 (deca_device_api.h DWT_DW3000_DEV_ID). The
 * DW3210 is the non-PDoA QFN part (DW3000 Datasheet Table 1). Not checked
 * against the DW3000 User Manual (not obtained). REV is compared loosely
 * so a silicon revision bump reads as WARN, not FAIL.
 */
#define DW3000_DEV_ID_NONPDOA 0xDECA0302u
#define DW3000_DEV_ID_REV_MASK 0x0000000Fu

static int cmd_uwb_id(const struct shell *sh, size_t argc, char **argv)
{
	unsigned int lo = 0, hi = UWBRL_N_ANCHORS - 1;
	int fails = 0;

	if (argc > 1) {
		lo = hi = (unsigned int)strtoul(argv[1], NULL, 0);
	}
	for (unsigned int i = lo; i <= hi; i++) {
		uint32_t id = 0;
		int err = uwb_read_dev_id_raw(i, &id);
		const char *role = uwb_anchor_role(i) == UWB_ROLE_CENTER ? "center" : "outer";

		if (err) {
			shell_error(sh, "A%u (%s) SPI error %d", i, role, err);
			fails++;
		} else if (id == DW3000_DEV_ID_NONPDOA) {
			shell_print(sh, "A%u (%s) DEV_ID=0x%08x PASS", i, role, id);
		} else if ((id & ~DW3000_DEV_ID_REV_MASK) ==
			   (DW3000_DEV_ID_NONPDOA & ~DW3000_DEV_ID_REV_MASK)) {
			shell_warn(sh, "A%u (%s) DEV_ID=0x%08x WARN (rev differs)", i, role, id);
		} else {
			/* 0x00000000 / 0xFFFFFFFF: MISO stuck, CS not reaching, no
			 * power, held in reset. */
			shell_error(sh, "A%u (%s) DEV_ID=0x%08x FAIL", i, role, id);
			fails++;
		}
	}
	shell_print(sh, "note: DEV_ID works on the RC oscillator; it does NOT prove the TCXO. Use 'bringup uwb clock'.");
	return fails ? -EIO : 0;
}

static int cmd_uwb_reset(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	shell_print(sh, "UWB_RST_N pulse: %d", uwb_array_reset());
	return 0;
}

static int cmd_uwb_irq(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	for (unsigned int i = 0; i < UWBRL_N_ANCHORS; i++) {
		shell_print(sh, "UWB_IRQ%u = %d", i, uwb_irq_level(i));
	}
	return 0;
}

static int cmd_uwb_clock(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	for (unsigned int i = 0; i < UWBRL_N_ANCHORS; i++) {
		bool locked;
		int err = uwb_clock_check(i, &locked);

		shell_print(sh, "A%u PLL lock: %s (err %d)", i,
			    err ? "n/a" : (locked ? "PASS" : "FAIL"), err);
	}
	shell_print(sh, "TODO(fw-m3): needs the driver. Until then: scope TCXO_OUT and UWB_CLK0..3 test pads.");
	return 0;
}

/* --------------------------------------------------------------- bridge */

static int cmd_bridge_ping(const struct shell *sh, size_t argc, char **argv)
{
	int n = argc > 1 ? atoi(argv[1]) : 10;
	int ok = 0;
	uint8_t pat[64];

	for (size_t i = 0; i < sizeof(pat); i++) {
		pat[i] = (uint8_t)(i * 37u); /* includes 0x00 -> exercises COBS */
	}
	for (int i = 0; i < n; i++) {
		int us = bridge_ping(pat, sizeof(pat), CONFIG_UWBRL_BRIDGE_PING_TIMEOUT_MS);

		if (us >= 0) {
			ok++;
			shell_print(sh, "ping %d: %d us", i, us);
		} else {
			shell_error(sh, "ping %d: %d", i, us);
		}
	}
	uint32_t f_ok, f_crc, f_cobs, f_len;

	bridge_stats(&f_ok, &f_crc, &f_cobs, &f_len);
	shell_print(sh, "%d/%d ok; rx frames ok=%u crc=%u cobs=%u len=%u; BRIDGE_IRQ=%d",
		    ok, n, f_ok, f_crc, f_cobs, f_len, bridge_irq_level());
	return ok == n ? 0 : -EIO;
}

static int cmd_bridge_reset(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	shell_print(sh, "RESET_BLE_N pulse: %d (expect a HELLO from the BT840)", bridge_reset_ble());
	return 0;
}

/* ---------------------------------------------------------------- modem */

static int cmd_modem_check(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	/* Modem FW version first: the app is only valid against the modem FW
	 * versions listed in Nordic's nRF9151 compatibility matrix. */
	static const char *const cmds[] = {
		"AT+CGMR", "AT%XSYSTEMMODE?", "AT+CFUN?", "AT%XMONITOR", "AT+CEREG?",
	};
	char resp[256];

	for (size_t i = 0; i < ARRAY_SIZE(cmds); i++) {
		int err = modem_at(cmds[i], resp, sizeof(resp));

		shell_print(sh, "%s -> %s", cmds[i], err ? "ERROR" : resp);
	}
	return 0;
}

static int cmd_gnss(const struct shell *sh, size_t argc, char **argv)
{
	int timeout = argc > 1 ? atoi(argv[1]) : 300;
	struct gnss_snapshot s;

	shell_print(sh, "GNSS-only (LTE off), cold start, up to %d s, needs sky view...", timeout);
	int err = gnss_bringup_fix(timeout, &s);

	shell_print(sh, "tracked=%u best_cn0=%u.%u dB-Hz (unit UNVERIFIED)", s.n_tracked,
		    s.best_cn0_dbhz_x10 / 10, s.best_cn0_dbhz_x10 % 10);
	if (!err) {
		shell_print(sh, "FIX %.6f, %.6f alt %.1f m acc %.1f m", s.lat_deg, s.lon_deg,
			    (double)s.alt_m, (double)s.accuracy_m);
	} else {
		shell_error(sh, "no fix: %d", err);
	}
	return err;
}

/* -------------------------------------------------------- LEDs, button */

static const struct gpio_dt_spec led_sys = GPIO_DT_SPEC_GET(DT_ALIAS(led_sys), gpios);
static const struct gpio_dt_spec led_lte = GPIO_DT_SPEC_GET(DT_ALIAS(led_lte), gpios);
static const struct gpio_dt_spec btn = GPIO_DT_SPEC_GET(DT_ALIAS(btn_user), gpios);

static int cmd_led(const struct shell *sh, size_t argc, char **argv)
{
	if (argc < 3) {
		shell_error(sh, "usage: bringup led <sys|lte> <on|off>");
		return -EINVAL;
	}
	const struct gpio_dt_spec *l = strcmp(argv[1], "lte") == 0 ? &led_lte : &led_sys;

	gpio_pin_configure_dt(l, GPIO_OUTPUT);
	return gpio_pin_set_dt(l, strcmp(argv[2], "on") == 0);
}

static int cmd_btn(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	gpio_pin_configure_dt(&btn, GPIO_INPUT);
	shell_print(sh, "BTN_USER now %d; press within 10 s...", gpio_pin_get_dt(&btn));
	for (int i = 0; i < 1000; i++) {
		if (gpio_pin_get_dt(&btn) == 1) {
			shell_print(sh, "BTN_USER pressed: PASS");
			return 0;
		}
		k_msleep(10);
	}
	shell_error(sh, "BTN_USER: no press seen");
	return -ETIMEDOUT;
}

#define SIRQ DT_NODELABEL(sensor_irqs)
#define SIRQ_SPEC(node, prop, idx) GPIO_DT_SPEC_GET_BY_IDX(node, prop, idx),
static const struct gpio_dt_spec sensor_lines[] = { DT_FOREACH_PROP_ELEM(SIRQ, gpios, SIRQ_SPEC) };
static const char *const sensor_names[] = DT_PROP(SIRQ, gpio_names);

static int cmd_lines(const struct shell *sh, size_t argc, char **argv)
{
	ARG_UNUSED(argc); ARG_UNUSED(argv);
	for (size_t i = 0; i < ARRAY_SIZE(sensor_lines); i++) {
		gpio_pin_configure_dt(&sensor_lines[i], GPIO_INPUT);
		shell_print(sh, "%-9s = %d", sensor_names[i], gpio_pin_get_dt(&sensor_lines[i]));
	}
	return 0;
}

/* ---------------------------------------------------------------- table */

SHELL_STATIC_SUBCMD_SET_CREATE(sub_i2c,
	SHELL_CMD(scan, NULL, "Probe 0x08-0x77 on I2C_SCL/I2C_SDA", cmd_i2c_scan),
	SHELL_CMD(id, NULL, "WHO_AM_I / part ID for IIS2DLPC, IIS2MDC, BQ25798", cmd_i2c_id),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_chg,
	SHELL_CMD(id, NULL, "BQ25798 REG48 part information", cmd_chg_id),
	SHELL_CMD(status, NULL, "BQ25798 status, EN_CHG, VREG/ICHG/IINDPM, watchdog, CHG_EN pin", cmd_chg_status),
	SHELL_CMD_ARG(en, NULL, "<0|1> drive the CHG_EN pin (default LOW)", cmd_chg_en, 2, 0),
	SHELL_CMD_ARG(rd, NULL, "<reg> raw 8-bit BQ25798 register read", cmd_chg_rd, 2, 0),
	SHELL_CMD_ARG(wr, NULL, "<reg> <val> raw 8-bit BQ25798 register write", cmd_chg_wr, 3, 0),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_uwb,
	SHELL_CMD_ARG(id, NULL, "[anchor] raw DEV_ID read per DW3210", cmd_uwb_id, 1, 1),
	SHELL_CMD(reset, NULL, "Pulse shared UWB_RST_N", cmd_uwb_reset),
	SHELL_CMD(irq, NULL, "Read UWB_IRQ0..3 levels", cmd_uwb_irq),
	SHELL_CMD(clock, NULL, "Reference-clock / PLL lock per anchor (TODO)", cmd_uwb_clock),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bridge,
	SHELL_CMD_ARG(ping, NULL, "[n] PING/PONG over BRIDGE_* UART", cmd_bridge_ping, 1, 1),
	SHELL_CMD(reset, NULL, "Pulse RESET_BLE_N", cmd_bridge_reset),
	SHELL_SUBCMD_SET_END);

SHELL_STATIC_SUBCMD_SET_CREATE(sub_bringup,
	SHELL_CMD(rails, NULL, "Indirect rail readings (pack gauge, modem VBAT)", cmd_rails),
	SHELL_CMD(chg, &sub_chg, "BQ25798 charger", NULL),
	SHELL_CMD(gauge, NULL, "Pack BQ27742: DEVICE_TYPE, Voltage, SOC, Temperature, Flags", cmd_gauge),
	SHELL_CMD(i2c, &sub_i2c, "Sensor bus", NULL),
	SHELL_CMD(uwb, &sub_uwb, "DW3210 anchors", NULL),
	SHELL_CMD(bridge, &sub_bridge, "BT840 bridge link", NULL),
	SHELL_CMD(modem, NULL, "AT+CGMR, %XSYSTEMMODE?, +CFUN?, %XMONITOR, +CEREG?", cmd_modem_check),
	SHELL_CMD_ARG(gnss, NULL, "[timeout_s] GNSS-only fix + C/N0", cmd_gnss, 1, 1),
	SHELL_CMD_ARG(led, NULL, "<sys|lte> <on|off>", cmd_led, 3, 0),
	SHELL_CMD(btn, NULL, "Wait for BTN_USER press", cmd_btn),
	SHELL_CMD(lines, NULL, "Read MAG_INT, ACC_INT1/2, CHG_INT (CHG_INT is a 256 us pulse: idle high only)", cmd_lines),
	SHELL_SUBCMD_SET_END);

SHELL_CMD_REGISTER(bringup, &sub_bringup, "Bay-station board bring-up tests", NULL);
