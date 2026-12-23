/*
 * nRF9151 pin map for the bay station -- THE ONE PLACE pins get filled in.
 *
 * Every name below is a net from docs/net-contract.md. The pin each net
 * lands on is decided in exactly one hardware document:
 *     bay-station/connectivity_notes.md, "nRF9151 GPIO allocation"
 * Filled 2026-11-17 from that table, and cross-checked pin by pin against
 * `kicad-cli sch export netlist` of the merged schematic (every nRF9151 GPIO
 * lands on the net named here, some through 0R rework links). If the
 * schematic moves a pin, change it there first, then here. Nothing else in
 * firmware/ names a pin number.
 *
 * The nRF9151 exposes a single GPIO port (gpio0), so these are pin numbers
 * on gpio0 only -- confirm against the nRF9151 Product Specification pin
 * assignment table when filling them in.
 *
 * Included by the .dts (C preprocessor), so: #defines only, no C code.
 */
#ifndef BAY_STATION_LTE_PINS_H_
#define BAY_STATION_LTE_PINS_H_

#define UWBRL_LTE_PINS_ASSIGNED 1

#if !UWBRL_LTE_PINS_ASSIGNED
#error "nRF9151 pins not assigned: fill firmware/boards/uwbrl/bay_station_lte/bay_station_lte_pins.h from bay-station/connectivity_notes.md"
#endif

/* ---- net-contract s2: UWB array, one SPI bus (SPIM3) ------------------- */
#define PIN_UWB_SCK      13      /* P0.13 */
#define PIN_UWB_MOSI     14      /* P0.14 */
#define PIN_UWB_MISO     15      /* P0.15 */
#define PIN_UWB_CS0_N    16      /* P0.16 -- A0 center (TWR). */
#define PIN_UWB_CS1_N    17      /* P0.17 -- A1 outer. */
#define PIN_UWB_CS2_N    18      /* P0.18 -- A2 outer. */
#define PIN_UWB_CS3_N    19      /* P0.19 -- A3 outer. */
#define PIN_UWB_IRQ0     8       /* P0.08 */
#define PIN_UWB_IRQ1     9       /* P0.09 */
#define PIN_UWB_IRQ2     10      /* P0.10 */
#define PIN_UWB_IRQ3     11      /* P0.11 */
#define PIN_UWB_RST_N    12      /* P0.12 -- open-drain, shared. */
#define PIN_UWB_WAKEUP   20      /* P0.20 -- shared. */
#define PIN_UWB_SYNC     21      /* P0.21 -- shared SYNC/OSTR. */

/* ---- net-contract s3: clock ------------------------------------------- */
/* TCXO_EN omitted: the Epson TG2520CEN has no enable pin (clock_dist_notes.md). */
#define HAS_TCXO_EN      0

/* ---- net-contract s4: sensors (TWIM2) --------------------------------- */
#define PIN_I2C_SCL      5       /* P0.05 */
#define PIN_I2C_SDA      6       /* P0.06 */
#define PIN_MAG_INT      25      /* P0.25 -- IIS2MDC INT/DRDY */
#define PIN_ACC_INT1     7       /* P0.07 */
#define PIN_ACC_INT2     26      /* P0.26 */

/* ---- charger (BQ25798, redesign 2026-12-23; connectivity_notes.md s2) --- */
/* CHG_INT: BQ25798 /INT, open-drain, ACTIVE-LOW 256 us PULSE (SLUSDV2C
 * s7.3.11.2), not a level: use a falling-edge GPIO interrupt. R39 2.2k to
 * +3V3 is external, so no internal pull is needed. */
#define PIN_CHG_INT      27      /* P0.27 */
/* CHG_EN: output to Q502 gate. High -> Q502 on -> /CE low -> charging
 * allowed (also needs EN_CHG=1 in REG0F). Reset/brown-out leaves /CE pulled
 * to REGN = charging disabled, so the firmware default is LOW. This took the
 * last spare GPIO (P0.24, no spare remains). */
#define PIN_CHG_EN       24      /* P0.24 */

/*
 * 7-bit I2C addresses. Set by address-strap pins on the orientation sheet,
 * not by firmware. Values per datasheet once the strap is known:
 *   IIS2MDC:  0x1E, fixed (no address pin)
 *             -- ST DocID030986 Rev 1, Table 21 (default address 0011110b)
 *   IIS2DLPC: 0x18 (SA0 = GND) or 0x19 (SA0 = VDD)
 *             -- ST DocID031788 Rev 4, "SAD associated to the IIS2DLPC is 001100xb"
 *   BQ25798:  0x6B fixed -- TI SLUSDV2C s7.3.14.5 ("1101 011", 0x6B)
 *   BQ27742:  0x55 fixed -- TI SLUSBV9D s7.6.2 (ADDR fixed 1010101). This is
 *             the PACK's gauge, reached through J500 pins 3/4 (GlobTek spec
 *             Rev A4); it ACKs only while a pack is connected.
 */
/* Devicetree needs each address twice: as a cell (0x..) and as the node's
 * unit address (bare hex). Keep each pair in step. */
#define I2C_ADDR_IIS2MDC  0x1e /* fixed */
#define I2C_UNIT_IIS2MDC  1e
#define I2C_ADDR_IIS2DLPC 0x19 /* SA0 -> Vdd_IO via R414 (orientation sheet) */
#define I2C_UNIT_IIS2DLPC 19
#define I2C_ADDR_BQ25798  0x6b /* fixed, SLUSDV2C s7.3.14.5 */
#define I2C_UNIT_BQ25798  6b
#define I2C_ADDR_BQ27742  0x55 /* pack gauge via J500, SLUSBV9D s7.6.2 */
#define I2C_UNIT_BQ27742  55

/* ---- net-contract s5: BLE bridge (UARTE1) ----------------------------- */
#define PIN_BRIDGE_TXD   0       /* P0.00 -- nRF9151 TX -> BT840 RX. */
#define PIN_BRIDGE_RXD   1       /* P0.01 */
#define PIN_BRIDGE_RTS   2       /* P0.02 */
#define PIN_BRIDGE_CTS   3       /* P0.03 */
#define PIN_BRIDGE_IRQ   4       /* P0.04 -- BT840 -> nRF9151. */
#define PIN_RESET_BLE_N  28      /* P0.28 -- open-drain. */

/* ---- net-contract s6: debug (UARTE0 = shell/log) ---------------------- */
#define PIN_DBG_UART_TX  22      /* P0.22 */
#define PIN_DBG_UART_RX  23      /* P0.23 */
#define PIN_BTN_USER     29      /* P0.29 -- active low. */

/* ---- net-contract s7: status ------------------------------------------ */
#define PIN_LED_SYS      30      /* P0.30 */
#define PIN_LED_LTE      31      /* P0.31 */
/* CHG_STAT (BQ25798 STAT) drives the D5 charge LED only, never a GPIO: it is
 * open-drain with 6 V abs max and idles near +VSYS. Charge state comes from
 * the BQ25798 over I2C (REG1B PG_STAT etc.) plus CHG_INT. */
#define HAS_CHG_STATUS   0

/* LED polarity depends on the indicators sheet (sink vs source). */
#define LED_ACTIVE_FLAGS GPIO_ACTIVE_HIGH /* GPIO sources ~1.1 mA via 1.2k (indicators.kicad_sch) */

#endif /* BAY_STATION_LTE_PINS_H_ */
