# Connectivity sheet notes (nRF9151 host + BT840 BLE bridge)

Sheet: `connectivity.kicad_sch`. Host MCU is the Nordic **nRF9151 SiP (U20)**.
The Fanstel **BT840 (U3)** is now only a UART BLE bridge to the laptop. Net
names are the ones in `docs/net-contract.md`. **Section 2 below is the single
source of truth for nRF9151 pin assignments.**

## 1. Sources and how far they were verified

The Nordic PDFs could not be downloaded. docs.nordicsemi.com and
nordicsemi.com serve a Cloudflare challenge to scripted clients, and the
Mouser and DigiKey mirrors were blocked or held only a 5-page stub. All
Nordic facts below therefore come from **Nordic's own HTML renditions**,
read through a fetch tool that returns extracted text. These are the same
documents, but they were not read with `pdftotext -layout/-raw`. Any
**figure** (pinout drawing, reference schematic, package drawing) was not
readable at all. Treat the Nordic rows as "primary source, HTML, re-check
against the PDF before fab".

| Doc | Used for |
|---|---|
| nRF9151 Product Specification v1.0 (4512_092, 2024-07-29), HTML `docs.nordicsemi.com/bundle/ps_nrf9151` | Pin assignments table (all 113 pins), Operating conditions, GPIO electrical spec, Peripheral instances, Mechanical specification table, Ordering information |
| nRF9151 Hardware Design Guidelines (HDG), HTML bundle `nwp_056` | Schematic design BOM (C1-C8, FB1, R1, R2), VDD, VDD_GPIO, ENABLE, ENABLE sequence, DEC0, nRESET, UICC, ANT, GNSS, COEX, MAGPIO, GPIOs, Maximum output power, TX current tables, Footprint |
| nRF9151 DK User Guide, HTML `ug_nrf9151_dk` | GNSS (LNA U2 enabled by COEX0), SIM and eSIM (nano-SIM J5 + unpopulated MFF2), Antenna interfaces |
| Nordic nrfx MDK `bsp/stable/mdk/nrf91/nrf9120/nrf9120_peripherals.h` + `_bitfields.h` (GitHub, raw) | `SPIM0..3_MAX_DATARATE 8`, `SPIM_FREQUENCY_FREQUENCY_M8` = 8 Mbps is the top setting. The nRF9151 uses the nRF9120 die in nrfx. |
| Infineon BGA525N6 Data Sheet Rev 1.2, 2025-07-14 (`BGA525N6.pdf` from infineon.com; `-raw` and `-layout` agree) | **U24.** Pinout (Table 9, Fig. 1), mode truth table (Table 10), abs max incl. RF input +25 dBm and "no external DC voltage" on AI (Table 1), CTRL thresholds (Table 2), Standard-mode data (Table 7), BOM and matching inductor (Tables 11, 12), PG-TSNP-6-10 outline and land pattern (Fig. 3, Fig. 4). Orderable `BGA525N6E6327XTSA1` and "Active and preferred" are from infineon.com/part/BGA525N6 (page 1 of the DS shows the ordering code "BGA525N6 E6327"). |
| Infineon BGA524N6 Data Sheet Rev 3.5, 2021-08-31 (third-party mirror static.chipdip.ru) | **Superseded.** BGA524N6 is end of life (infineon.com/part/BGA524N6, 2026-12-22) and was replaced by the BGA525N6. Kept for the TSNP-6-2 outline and land pattern (Figures 5 and 7), which the BGA525N6 shares. |
| Infineon OPTIGA Connect IoT OC2550 preliminary data sheet Rev 2.0, 2026-10-12 (`eSIM_MFF2_ref_Infineon_OC2550.pdf`) | **U23 footprint and pad map.** Fig. 2/3 (pp. 15-16) PG-VQFN-8-4 (MFF2) outline and land pattern, Fig. 7 / Table 4 (p. 18) pin table and the exposed-pad note. Preliminary. |
| Murata Reference Specifications JELF243A_0100K-01 (LQW15AN_80, p.6) and JENF243A-0003AJ-01 (BLM18...SN1, p.1/p.3/p.7-8; copy from a chipdip.ru mirror) | L101 `LQW15AN11NG80D`; FB10 `BLM18SD220SN1D` (9th field of the part number = packaging, D = tape and reel) |
| Hirose [U.FL] Series Catalog, created 2024-09-18 / modified 2024-10-31, ordering table (PDF p.12) | J10/J11/J13 `U.FL-R-SMT-1(60)` = CL0331-0472-2-60, 4000 pcs/reel. There is no `(10)` code in this catalog. |
| TI TPD1E0B04 SLVSDG9C (Jun 2025), Packaging Information and Electrical characteristics | D100/D101 `TPD1E0B04DPYR` (X1SON DPY, 10000/reel, Active), CL 0.15 pF typ / 0.18 pF max at 1 MHz, VRWM 3.6 V, VBRF 6.7 V typ (s5.4, s5.6). Too low for the LTE TX swing: D100 (GNSS) only, not D101 |
| TI TPS22917 SLVSDW8B (Dec 2021) | DBV pinout. **`-raw` scrambles Figure 6-1** (it reads "1 VOUT 2 QOD..."); `-layout` and Table 6-1 agree on 1 VIN 2 GND 3 ON 4 CT 5 QOD 6 VOUT |
| TI TPS7A02 SBVS277C (Sep 2022) | DBV pinout (Table 5-1), CIN/COUT, VEN thresholds, orderable TPS7A0228PDBVR (Active) |
| TI TPD3F303 SLVSAM5A (Apr 2016) | Pin functions, Figure 6 orientation (socket on OUT, controller on IN), orderable TPD3F303DPVR |
| GCT SIM8060 drawing (rev A6, 2025-01-21) | Ordering grid -> SIM8060-6-0-14-00-A = 6 contacts, no switch, 1.43 mm, T&R; contact map C1/C2/C3/C5/C6/C7 |
| Fanstel BT840/F/E/X/XE Ver 1.15 (Sep 2019) | BT840 pins (existing symbol). The model summary lists the plain BT840's 32.768 kHz crystal as **External**, so no LF crystal is fitted on-module. |
| Fanstel "BLE 5.3, Thread, Zigbee Modules, BT840/F/E/N/NE" Ver 1.28, Mar. 2026 (`BT840.pdf`; U3 Datasheet URL `https://www.fanstel.com/s/BT840F_BT840N-Product-Specifications-fhfk.pdf`, md5 identical to the saved PDF) | Current model names, p.1 APprotect box, p.3-4 module list (BT840 = nRF52840 QIAA, BT840-p = QIAA F or newer with approtect, both "Production"). Pinout is still from Ver 1.15 above. The old URL `fanstel.squarespace.com/s/BT840F_datasheets.pdf` now serves the 2019 file. |

**Orderable nRF9151 part number** (PS *Ordering information*):
`nRF9151-LACA-R` (reel, MOQ 2000) and **`nRF9151-LACA-R7`** (MOQ 100). The
schematic uses `-R7`.

## 2. nRF9151 GPIO allocation (single source of truth)

Every net in net-contract sections 2, 4, 5, 6 and 7 is listed here.
Section 3 (`TCXO_EN`) was not in scope and is not routed.

**Peripheral instances.** nRF9151 SPIM/SPIS/TWIM/TWIS/UARTE share four IDs.
ID 8 = *0, ID 9 = *1, ID 10 = *2, ID 11 = *3 (PS *Peripheral instances*),
so only one of the five can run per ID. SPIM also requires every other
peripheral on its ID to be disabled (PS *SPIM, Shared resources*). Four
serial functions are needed, so **all four IDs are used**:

| ID | Instance | Function | Note |
|---|---|---|---|
| 8 | UARTE0 | Debug/log UART (`DBG_UART_*`) | Zephyr/NCS default console |
| 9 | UARTE1 | BLE bridge (`BRIDGE_*`, RTS/CTS) | NCS puts UART **modem trace** on UARTE1 by default. Use the RTT trace backend instead, or give up the bridge while tracing. |
| 10 | TWIM2 | `I2C_SCL/SDA` | 100/400 kHz |
| 11 | SPIM3 | UWB bus to 4x DW3210 | **8 MHz max on every nRF91 SPIM instance**, and there is no faster instance (nrfx `SPIMn_MAX_DATARATE 8`). The DW3000 accepts up to 36 MHz (docs/system-overview.md), so the nRF9151 is the limit. Chip selects are GPIO: SPIM has no CSN (PS *SPIM*). Any GPIO can carry SPIM signals (PSEL), so no pin is special for the 8 MHz rate. **SPI mode 0** (CPOL 0, CPHA 0): the DW3210 straps on the uwb sheet select it (uwb agent). `TCXO_EN` was dropped (the TCXO has no enable), so it gets no GPIO. |

**Pins that are not GPIO and are not used:** COEX0 (pin 52) is the GNSS LNA
enable. COEX1 (53) = GNSS 1PPS and COEX2 (54) = RF-activity indicator, both
to test pads. MAGPIO0-2 (21-23) are 1.8 V and modem-timed, used for antenna
tuners; no tuner is fitted, so they are open. MIPI RFFE SDATA/SCLK/VIO
(27-29) are open. SIM_DET (26) must float (PS footnote). AUX (37) is open
(HDG *AUX*). RESERVED 31-33 are soldered with no net; RESERVED 81-104 are
not connected.

**Pins near the radio.** Neither the PS nor the HDG names individual GPIOs
to avoid. They only say to avoid high-drive, high-frequency, high-capacitance
outputs and fast edges, and to route GPIOs away from RF (PS *Operating
conditions* note, HDG *GPIOs*). The pinout figure that would show physical
adjacency could not be read. Pin **numbers** 44-50 (P0.26-P0.31) follow GPS
(42), so I assumed they sit nearest the RF corner and put only static or
slow signals there. The 8 MHz SPI went to P0.13-P0.15 (pins 73-75), which
I assumed is the far side. **Re-check against the PS pinout figure.**

**Not enough pins, and now none spare.** 35 GPIO-type signals compete for 32 P0
pins. Following the priority order, the charger status line `CHG_STAT`
(BQ25798 STAT) is not routed to a GPIO: it drives the D5 charge LED only
(indicators sheet). It is open-drain with 6 V abs max (SLUSDV2C s6.1) and its
off-state node sits near +VSYS, above VDD_GPIO, so it must not touch a GPIO
directly. The old MCP73871 nets `nSTAT1_LBO`, `nSTAT2` (now `CHG_STAT`) and
`nPG` are gone; the BQ25798 has no PG/LBO pin, and firmware reads PG_STAT
(REG1B bit 3) over I2C. Charge state is also visible over I2C from the
BQ25798 and from the pack's BQ27742 gauge. `LED_LINK` is on the BT840, per
the contract. **No spare GPIO remains.** P0.24 (freed 2026-11-18 by the
IIS2MDC re-pick) became `CHG_EN` on 2026-12-23, and P0.27 (freed when the
MAX17048 ALRT went away) became `CHG_INT`. `decisions.md` had an open item
saying "route INT to P0.24"; as drawn, INT took P0.27 and P0.24 took CHG_EN.
The ETM trace pins (P0.21-P0.25) are used as GPIO, so trace is SWO/RTT only.

| nRF9151 pin | Port | Net (contract) | Dir | Peripheral / config | Notes |
|---|---|---|---|---|---|
| 56 | P0.00 | `BRIDGE_TXD` | out | UARTE1 TXD | -> R140 -> BT840 P0.26 (RX) |
| 57 | P0.01 | `BRIDGE_RXD` | in | UARTE1 RXD | <- R141 <- BT840 P0.27 (TX); enable pull-up (BT840 may be in reset) |
| 58 | P0.02 | `BRIDGE_RTS` | out | UARTE1 RTS | -> R143 -> BT840 P1.00 (CTS) |
| 59 | P0.03 | `BRIDGE_CTS` | in | UARTE1 CTS | <- R142 <- BT840 P0.11 (RTS); pull-up |
| 61 | P0.04 | `BRIDGE_IRQ` | in | GPIOTE | <- R144 <- BT840 P0.13; pull-down/up per protocol |
| 62 | P0.05 | `I2C_SCL` | od | TWIM2 SCL | via R153 0R; pull-up R37/R38 3.3k |
| 63 | P0.06 | `I2C_SDA` | od | TWIM2 SDA | via R154 0R |
| 64 | P0.07 | `ACC_INT1` | in | GPIOTE | IIS2DLPC INT1 (knock/move) |
| 67 | P0.08 | `UWB_IRQ0` | in | GPIOTE | A0 centre (TWR) |
| 68 | P0.09 | `UWB_IRQ1` | in | GPIOTE | A1 |
| 69 | P0.10 | `UWB_IRQ2` | in | GPIOTE | A2 |
| 70 | P0.11 | `UWB_IRQ3` | in | GPIOTE | A3 |
| 72 | P0.12 | `UWB_RST_N` | od | GPIO, S0D1 | **open-drain only** (DW3210 RSTn must not be driven high) |
| 73 | P0.13 | `UWB_SCK` | out | SPIM3 SCK | via R150 33R (edge rate near GNSS, HDG GPIOs; tune 0-100R) |
| 74 | P0.14 | `UWB_MOSI` | out | SPIM3 MOSI | via R151 33R |
| 75 | P0.15 | `UWB_MISO` | in | SPIM3 MISO | via R152 |
| 77 | P0.16 | `UWB_CS0_N` | out | GPIO | A0 centre |
| 78 | P0.17 | `UWB_CS1_N` | out | GPIO | A1 |
| 79 | P0.18 | `UWB_CS2_N` | out | GPIO | A2 |
| 80 | P0.19 | `UWB_CS3_N` | out | GPIO | A3 |
| 2 | P0.20 | `UWB_WAKEUP` | out | GPIO | shared |
| 5 | P0.21 | `UWB_SYNC` | out | GPIO (/TIMER+PPI) | shared SYNC/OSTR |
| 6 | P0.22 | `DBG_UART_TX` | out | UARTE0 TXD | log/shell |
| 8 | P0.23 | `DBG_UART_RX` | in | UARTE0 RXD | pull-up |
| 11 | P0.24 | `CHG_EN` | out | GPIO, push-pull, **default LOW** | -> Q502 gate (R507 100k pull-down). High -> Q502 on -> BQ25798 /CE low -> charging allowed (also needs EN_CHG=1 in REG0F). Low, reset, brown-out or dead +3V3 leaves /CE pulled to REGN = charging disabled. Was `MAG_DRDY`, then spare 2026-11-18 (the IIS2MDC has one INT/DRDY pin); no spare GPIO is left |
| 12 | P0.25 | `MAG_INT` | in | GPIOTE | IIS2MDC INT/DRDY. High-Z until firmware sets INT_on_PIN/DRDY_on_PIN in CFG_REG_C (62h) (DocID030986 Rev 1 Table 14): keep the nRF pull enabled on this pin. |
| 44 | P0.26 | `ACC_INT2` | in | GPIOTE | IIS2DLPC INT2 |
| 45 | P0.27 | `CHG_INT` | in | GPIOTE, **falling edge** | BQ25798 /INT (pin 21), open-drain, active-low **256 us pulse**, not a level (SLUSDV2C s7.3.11.2); external pull-up R39 2.2k to +3V3, so no internal pull; test pad TP146. Was `FG_ALRT` (MAX17048) |
| 47 | P0.28 | `RESET_BLE_N` | od | GPIO, S0D1 | via R145 0R; **open-drain only** (SW11 + BT840 header share it) |
| 48 | P0.29 | `BTN_USER` | in | GPIOTE | active low; internal pull-up unless programming_debug fits one |
| 49 | P0.30 | `LED_SYS` | out | GPIO | active high, ~1.1 mA via 1.2k (io) |
| 50 | P0.31 | `LED_LTE` | out | GPIO | active high, ~1.1 mA via 1.2k (io) |
| 4 | SWDIO | `SWDIO_MCU` | io | debug | J3 |
| 3 | SWDCLK | `SWDCLK_MCU` | in | debug | J3 |
| 9 | nRESET | `RESET_MCU_N` | io | reset | C110 100 nF at pin; 1k series is R313 (programming_debug); **no pull-up** |
| 52 | COEX0 | (local `GNSS_LNA_EN`) | out | `AT%XCOEX0` | GNSS LNA LDO enable, active high; **R156 100k pull-down** (HDG *COEX*, see GNSS Supply) |
| 53 | COEX1 | no-connect (TP44 deleted 2026-11-18) | out | modem | GNSS 1PPS |
| 54 | COEX2 | no-connect (TP45 deleted 2026-11-18) | out | modem | LTE/GNSS RF-activity indicator |
| -- | -- | `CHG_STAT` | -- | **not routed** | BQ25798 STAT -> D5 LED via R30 from +VSYS (LOW = charging, HIGH = done/HIZ/disabled, 1 Hz blink = charge-suspend fault, SLUSDV2C s7.3.11.1 Table 7-11); out of pins, and over VDD_GPIO when off. `nPG` and `nSTAT1_LBO` no longer exist |
| BT840 pin 5 | P0.02 | `LED_LINK` | out | BT840 GPIO | active high |

**LED drive check (io agent asked).** VDD_GPIO = +3V3, so GPIO high is
3.3 V. Standard drive guarantees IOH >= 1 mA at VDD-0.4 V (typ 2 mA; PS
GPIO *IOH,SD*). The io sheet's ~1.1 mA through 1.2k is at the edge of the
guaranteed minimum and is fine with the typical value. If the LEDs look
dim, configure P0.30/P0.31 as high drive (H0H1: IOH >= 6 mA at
VDD >= 2.7 V). Both are static outputs, so the HDG concern about
high-drive fast edges does not apply. The BT840 (nRF52840) has the same
standard/high drive split for LED_LINK.

## 3. Power, decoupling, reset (values = HDG *Schematic design* BOM)

| Ref | Value | HDG item | Where |
|---|---|---|---|
| FB10 | BLM18SD220SN1D (22R@100 MHz, 6 A, 8 mOhm, 0603; MPN with packaging suffix D = tape and reel, 4000/180 mm reel, Murata JENF243A-0003AJ-01 p.1, p.3, p.7-8) | FB1 | `+VBAT_LTE` -> `+VBAT_LTE_NRF` (HDG *VDD*: "highly recommended", DCR < 0.1 ohm) |
| C100, C101 | 1 uF | C1, C2 (optional) | `+VBAT_LTE`, source side of FB10 |
| C102 | 47 uF 0805 | C3 | VDD pin 14 |
| C103 | 10 uF | C4 | VDD pin 14 |
| R101 | 10k | R1 | ENABLE series from `+VBAT_LTE_NRF` (= `+VBAT_LTE` via FB10) |
| C104 | 100 nF | -- | ENABLE decoupling (HDG *ENABLE*: recommended) |
| C107 | 4.7 uF | C6 | VDD_GPIO pin 65 (HDG *VDD_GPIO*: minimum) |
| C108 | 100 nF | C5 | VDD_GPIO pin 65 |
| C109 | 4.7 uF | C7 | DEC0 pin 24 (HDG *DEC0*) |
| C110 | 100 nF | C8 | nRESET pin 9 (HDG *nRESET*) |
| (R313, programming_debug) | 1k | R2 | nRESET series, header side |

Nordic's example parts are 0201/0402 Murata GRM. This board uses
0603/0805 per the repo standard. The HDG allows other packages if the DC
resistance and frequency characteristics stay close and VDD stays >= 3.0 V
under load.

**Supply facts for the power agent** (also in the handoff):

- VDD is 3.0-5.5 V, including drop, ripple and spikes (PS *Operating
  conditions*; HDG *VDD*). VDD_GPIO is 1.7-3.6 V, so **+3V3 is allowed**.
- Peak current is about **500 mA at 3.7 V** (HDG *Maximum output power*).
  Average TX-subframe current, LTE-M PC3 at 23 dBm, is up to **505 mA at
  3.0 V/85 C/VSWR 3:1** (B1) and 345 mA at 3.7 V/25 C/50 ohm. The worst
  NB-IoT figure is 455 mA (HDG *TX current, Power Class 3*). Bursts
  contain microsecond peaks above these averages, with no number given.
- VDD supply impedance should stay < 0.2 ohm from 10 to 50 kHz (HDG *VDD
  supply impedance*).
- **Sequencing:** VDD_GPIO must come >= 6 ms after VDD and ENABLE and go
  first at power-down. If ENABLE is low, VDD_GPIO must be low too (HDG
  *ENABLE sequence*). The regulation sheet does this: +3V3 rises 16-80 ms
  (12-99 ms with RC tolerance) after +VBAT_LTE (power handoff). So R103 0R ties +3V3 straight to
  VDD_GPIO. The DNP fallback is U21 TPS22917 with an RC-delayed ON
  (R102 100k / C105 1 uF from +VBAT_LTE_NRF; R155 QOD tie; C106 CIN). The
  estimated delay with the 750k smart pull-down is ~10-12 ms to VIL(max)
  0.35 V and ~30 ms to VIH(min) 1.0 V (TI SLVSDW8B VIH/VIL/RPD). That
  estimate is not simulated.
- **ENABLE thresholds**: high >= 0.89xVDD, low <= 0.18xVDD (HDG *ENABLE*).
  Do not drive ENABLE from a 3.3 V GPIO.
- **nRESET**: 13k internal pull-up to 2.2 V, external pull-up not allowed,
  hold low >= 5 us (HDG *nRESET*). The SWD probe can still start 100-500 ms
  after ENABLE (HDG *ENABLE*).

## 4. RF front ends

**LTE (ANT pin 35).** The pin is 50 ohm and DC grounded (HDG *ANT*). The
chain is pi pads C130 (DNP) / R130 (0R) / C131 (DNP), then J10 u.FL to the
antenna pigtail. HDG *ANT* says a matching network of at least three
components is typically needed close to the antenna, tuned per design.
**Place the pi at J10.** For conducted test, J10 itself serves, or move
R130 to R131 to steer to J13 (DNP). D101 is a DNP ESD footprint (HDG *ANT*
recommends extra ESD; footprint
`Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm`). **Do not fit TPD1E0B04DPYR
at D101** (2026-12-23 review): its VRWM is +/-3.6 V and breakdown 6.7 V typ
(TI SLVSDG9C s5.4, s5.6), but a 23 dBm (power class 3) LTE TX burst is 4.47 V
peak into 50 ohm even when matched, and about 6.7 V at VSWR 3:1. The diode
would conduct or approach snap-back on every burst (leakage, harmonics and
IMD into the receive bands). If ESD is ever wanted on this line, D101 needs a
part with working voltage above ~8 V peak and low capacitance; no part is
chosen. D100 on the receive-only GNSS port is unaffected. The 0402 RF parts give a smaller
pad discontinuity on a 50-ohm line than 0603.

**GNSS (GPS pin 42).** The pin is 50 ohm and DC grounded. Its line loss
must stay <= 0.5 dB, and HDG *GNSS* recommends ESD beyond the on-chip
protection. The design copies the nRF9151 DK, where an external LNA is
enabled from COEX0 (DK UG *GNSS*). HDG *COEX* says COEX0 can drive an
external GNSS LNA, active high, configured with `AT%XCOEX0`.

- **U24 Infineon BGA525N6** (MPN `BGA525N6E6327XTSA1`, replaces the
  end-of-life BGA524N6; "Active and preferred" on infineon.com/part/BGA525N6,
  2026-12-22). DS Rev 1.2 Table 7, Standard mode, 1575 MHz, VCC 2.8 V:
  gain 17 dB typ (16-18), NF 0.85 dB typ (1.15 max), input P1dB -6.7 dBm,
  Icc 2.3 mA at 1.8 V; VCC 1.1-3.3 V (Table 2). Cost against the old part
  (BGA524N6: 19.6 dB, 0.55 dB NF, DS Rev 3.5 Table 5): NF +0.3 dB, gain -2.6 dB.
- **Pins 4 and 6 changed function, not nets.** BGA524N6: 4 = GND, 6 = PON.
  BGA525N6: **4 = CTRL2, 6 = CTRL1** (DS Table 9, p.10; pins 1 GND, 2 VCC,
  3 AO, 5 AI are unchanged). Table 10 (p.10): CTRL1 High + CTRL2 Low =
  **Standard mode**; Low/High = High gain; High/High = Low power; Low/Low =
  OFF. Pin 6 stays on `+2V8_GNSS` and pin 4 stays on GND, so the board is in
  Standard mode with no net change. Do not "fix" pin 4 to a ground symbol
  later; it is a logic input. VIH = 0.7 x VCC = 1.96 V at 2.8 V, CTRL abs
  max VCC + 0.3 V (Tables 1, 2), so never drive CTRL from a 3.3 V GPIO. The
  symbol now has pin 4 at its own position (next to pin 1), wired to GND.
  High-gain mode (NF 0.75 dB, 3 dB better out-of-band IIP3, +1 mA) would
  need pin 4 on VCC, pin 6 on GND and L101 = 10 nH (Table 12); not chosen.
- **AI allows "no external DC voltage"** (Table 1 note 2), so the
  **C123 1 nF DC block stays** (DS Table 11 C1, shown as optional in the DS
  figure). The bias-tee option would otherwise put DC on the LNA input.
  **L101 = 11 nH** 0402, Standard-mode match (DS Table 12), MPN
  **`LQW15AN11NG80D`** (Murata, 11 nH +/-2 %, Q 32 min, SRF 6.2 GHz min,
  1400 mA; spec JELF243A_0100K-01 p.6; the "80" series chosen over "00" for
  higher Q and lower DCR). C129 1 uF VCC bypass stays as the bulk cap. **C132 68 pF 0402
  C0G** (Murata GRM1555C1H680JA01D, in production per Murata, datasheet "as of
  Jun.17,2026") sits from `+2V8_GNSS` to GND at U24 pin 2 (VCC): DS Rev 1.2
  Table 11 lists "C2 68pF 0402 bypass" and, unlike C1, does not mark it
  optional (review W5, 2026-12-23; the earlier note that left it off as
  "optional" and "not bench-verified" misread the table). Place it at the pin,
  closer than C129.
- **Supply:** U25 TPS7A0228PDBVR, 2.8 V, EN = COEX0. It is kept because
  CTRL1 is limited to VCC + 0.3 V (Table 1), the same reason PON needed it
  on the BGA524N6: COEX0 at 3.3 V cannot drive CTRL1 on a 2.8 V LNA
  directly, and VCC max is 3.3 V. CTRL1 is tied to VCC. The
  DK also powers its LNA from an LDO switched by COEX0. The power appears
  only during GNSS reception. **R156 100k, `GNSS_LNA_EN` (COEX0) to GND**
  (design review W7, 2026-12-23): HDG *COEX* says COEX0 floats while the
  modem is inactive and calls for an external ~100 kohm pull-down so that
  U25's EN does not float and the LNA LDO state stays defined. The 100k is the
  HDG's figure; the HDG page was read as HTML, so its revision is not quoted.
- **Bias-tee for an active antenna (DNP):** R122 10R feed from the 2.8 V
  LNA rail, L100 choke, C122 bypass. The DK feeds an external active
  antenna 3.0 V through J2. My choke and resistor values are estimates,
  not from a Nordic BOM.
- **LNA bypass:** fit R124 and remove R123. The tap is after C123, so no
  bias reaches the DC-grounded GPS pin. Then the GPS pin sees the antenna
  passively, or the active antenna's own LNA.
- **Pi pads** C124/R125/C125 sit at the GPS pin, plus shunt C126 at J11.
- **D100 / D101 (DNP RF ESD): TI TPD1E0B04DPYR** (SLVSDG9C): X1SON DPY
  1.00 x 0.60 mm (0402 size), Active, 10000/reel; CL 0.15 pF typ, 0.18 pF
  max at 1 MHz, 0 V (the value at 1.6 GHz was not read from the curves);
  bidirectional, VRWM 3.6 V. **Fit D100 only; D101 (LTE) must not be fitted
  with this part** -- the 23 dBm LTE TX swing (4.47 V peak matched, ~6.7 V at
  VSWR 3:1) exceeds VRWM and approaches the 6.7 V typ breakdown (s5.6); see
  section 4, LTE. On the GNSS port (receive only) the DNP bias-tee puts about
  2.8 V DC on the line (inside VRWM; an active antenna fed above 3.3 V
  is not), and D100 should sit on the J11 side of C123/L101. **Footprint:
  `Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm`** (both D100 and D101, checked in
  `connectivity.kicad_sch` 2026-12-23), the stock KiCad footprint for TI's
  DPY0002A; `libs/components.csv` records it as matching TI's land pattern
  (0.3 x 0.5 mm pads). That comparison was not repeated here.
- **Open risk (no pre-filter), reduced but not closed:** HDG *GNSS* warns
  that a coupled cellular TX signal can damage an external LNA and
  recommends a filter before the LNA. The BGA525N6 RF input abs max is
  **+25 dBm** (DS Table 1; the BGA524N6 was 0 dBm), so damage is much less
  likely, but the part is still a broadband amplifier with no cellular
  rejection (AN656 Fig. 5/6 shows gain at 1.7-1.9 GHz), so desensitisation
  and intermodulation from LTE TX remain. Keep LTE-to-GNSS antenna
  isolation high, or prefer an active GNSS antenna with an integrated SAW
  (then bypass U24). A SAW footprint was not added because no part was
  verified. Infineon lists AN091908 (BGA525N6 with LTE B13 rejection);
  not read.

**SIM.** Per HDG *UICC*: ESD/EMI filtering between the slot and the
nRF9151 is recommended, the interface is 1.8 V Class C, +1V8_SIM can take
100-220 nF, and SIM_RST/CLK/IO should have test pads. (Pads TP40-TP43 were
deleted 2026-11-18 to cut the board's pad count; the J12 socket pads and
U22 pins are the probe points. This is a deliberate departure from the HDG
recommendation.)

- U22 TPD3F303DPVR is one of the two integrated parts Nordic names. TI
  SLVSAM5A Fig. 6 puts the socket on the OUT side, so DATA1 = RST and
  DATA2 = I/O.
- C111 100 nF.
- J12 is the GCT SIM8060-6-0-14-00-A nano-SIM, with the stock KiCad
  footprint `nanoSIM_GCT_SIM8060-6-0-14-00`. Its shell (SH) goes to GND.
- The DNP eSIM/MFF2 U23 is steered by R110-R113 instead of R106-R109; the
  DK has the same unpopulated MFF2 footprint. The footprint is now
  `bay_station:eSIM_MFF2` (the placeholder file was deleted), built from
  Infineon OPTIGA Connect IoT OC2550 DS Rev 2.0 Fig. 3 (p.16): 0.4 x 0.8
  pads, 1.27 mm pitch, rows 5.7 mm centre to centre, 4.2 x 3.4 mm die pad.
  Pad map from Table 4 (p.18): pad 8 VCC = C1, 7 RST = C2, 6 CLK = C3,
  3 I/O = C7, 1 GND = C5; pads 2 (C6 VPP), 4 (C8) and 5 (C4) are "NC, do
  not connect externally". **C4, C6 and C8 carry no-connect flags (no net);
  the exposed pad `EP` (new symbol pin) is on GND**, as Fig. 7 recommends.
  The C-number to pad crosswalk is derived (the DS gives pad numbers only);
  ETSI TS 102 671 was not read; the datasheet is marked Preliminary; and no
  eSIM part is chosen (U23 MPN empty, Datasheet empty).

## 5. BT840 bridge

Pins: P0.26 RX, P0.27 TX, P0.11 RTS, P1.00 CTS, P0.13 IRQ out, P0.02
`LED_LINK`, P0.18/RESET = `RESET_BLE_N`, SWDCLK/SWDIO = `SWDCLK_BLE`/
`SWDIO_BLE`.

- Only castellated pins are used, so the bridge can be probed and reworked
  without X-ray. B4/B5/C3/D2 are still avoided (PA-control pins on
  BT840X/XE). P0.00/P0.01 are left free for an optional 32.768 kHz
  crystal; the plain BT840 has none on-module (DS model summary).
- Power is normal-voltage mode: VDDH (F4) is tied to VDD (+3V3). This is
  Nordic DevZone guidance that the nRF52840 PS shorts VDD/VDDH in normal
  mode; the nRF52840 PS page itself was too large to fetch.
- DCCH (F5) is open. VBUS, D+ and D- are open because USB is unused.
- C5/C6/C7 are kept: generic values, not from the Fanstel datasheet.
- R140-R144 are 0R series on all five bridge lines.
- **U3 is the plain `BT840`** (MPN `BT840`, Fanstel Ver 1.28 p.3-4: nRF52840
  QIAA, "Production"). Alternative: **`BT840-p`** = QIAA F or newer with
  APPROTECT support (Ver 1.28 p.1 APprotect box and p.3-4); same 14 x 16 x
  1.9 mm package and pinout, so the footprint is shared. Fanstel does not say
  what silicon current plain-BT840 stock carries (supply risk to ask about);
  with BT840-p, J32 stays but firmware must leave the access port open
  (NCS default, per Nordic documents that were NOT read here) and the
  ERASEALL recovery path belongs in the bring-up notes. The datasheet has
  no ordering table with packaging codes or MOQs.
- The BT840 footprint was authored 2026-11-18 (`Fanstel_BT840_Module_14x16mm_16Cast_49LGA`, from Fanstel's own `BT840.lbr`; section 7).

## 6. I2C pull-ups (re-checked)

R37/R38 changed from 2.2k to **3.3k**. The nRF9151 standard-drive sink is
IOL,SD >= 1 mA at 0.4 V (PS *GPIO*), so Rp(min) = (3.3-0.4)/1 mA = 2.9k.
The old 2.2k was sized for the nRF52840 and would need high-drive TWIM
pins. With 3.3k, the rise-time budget (NXP UM10204, tr = 0.8473*Rp*Cb,
300 ns) allows about 107 pF at 400 kHz. If the bus measures above that,
run 100 kHz. The bus now also leaves the board on the pack lead (J500 pins
3/4) to the pack's BQ27742, which adds cable capacitance and has no pull-ups of
its own, so check the rise time with a pack attached. The devices on the bus
are BQ25798 0x6B (SLUSDV2C s7.3.14.5; VIH 1.3 V / VIL 0.4 V, so 3.3 V pull-ups
are fine), pack BQ27742 0x55 via J500 (SLUSBV9D s7.6.2; SDA/SCL abs max 5.5 V),
IIS2MDC 0x1E and IIS2DLPC 0x19. The MAX17048 (0x36) is gone. R39 (CHG_INT)
stays 2.2k: the BQ25798 /INT sinks it and the nRF9151 only reads it.

## 7. Footprint status

| Footprint | Status |
|---|---|
| `bay_station:Nordic_nRF9151_LGA-113_12.1x11.1mm_P0.5mm` | **Real pads, 2026-11-18.** From Nordic's own nRF9151 DK hardware files (`400797.PcbDoc`, `LGA50P1210X1110X130-113N`); all 113 pad positions/sizes match the DK top-copper Gerber `400797.GTL`, and the pad numbering agrees with the symbol (GND on 1/20/41/60 and 105-113, RSVD 81-104). Edge pitch is 0.5 mm; the PS `e 0.55` is the inner RSVD pitch. Mask and paste were set from the HDG *Footprint, solder resist, and solder paste stencil* figures: every pad NSMD with mask = copper + 0.05 mm per side (HDG fig 3: 1.6 -> 1.7, 1.95 -> 2.05, 0.3 -> 0.4), paste on the 1.6 x 1.6 / 1.95 x 1.6 ground pads cut to about 75 %, corner/pin-1 pads about 75 %, edge pads about 83 % (separate paste-only pads), inner RSVD pads no paste. The paste percentages are from the HDG figures; the HDG page text was not readable (docs.nordicsemi.com serves a Cloudflare challenge), so the exact percentage wording is UNVERIFIED. Copper is identical to the previous revision (113 pads, diffed). 0.10 mm mask webs between edge pads were not checked against the JLC limit. Still to do when the PS PDF is obtainable: compare with its land-pattern figure. |
| `bay_station:Fanstel_BT840_Module_14x16mm_16Cast_49LGA` | **Real pads, 2026-11-18.** From Fanstel's `BT840.lbr` (package `BT840`, 65 pads), matching the datasheet Ver 1.15 pp. 9-10 drawings. Pad names equal the symbol pin numbers (1-16, Z0-F6). |
| `bay_station:Infineon_TSNP-6-2_0.7x1.1mm_P0.4mm` | Verified against BGA524N6 DS Fig. 5 and Fig. 7 (0.25 mm pads on a 0.4 mm grid; pin 1 from the mirrored bottom view). Paste is KiCad-default square; the DS shows round 100 um stencil apertures. Same land pattern for the BGA525N6 (DS Rev 1.2 Fig. 4: 0.25 mm pads, 0.4 mm pitch, round O0.25 stencil apertures) and outline Fig. 3 (0.7 x 1.1 x 0.37 mm, pin 1 same corner), so the footprint is kept. Its description still says BGA524N6 only; update it to "BGA524N6 / BGA525N6" (library file not in this sheet's scope). |
| `bay_station:eSIM_MFF2` | **Real pads, replaces `eSIM_MFF2_PLACEHOLDER` (deleted).** Infineon OC2550 DS Rev 2.0 Fig. 3: 8 pads 0.4 x 0.8, EP 4.2 x 3.4 (pad `EP`, GND), paste 3 x 3 apertures on the die pad. Mask margin 0.05 mm and courtyard/silk are assumptions, not datasheet values. DNP part, no eSIM chosen. |
| U.FL (Hirose U.FL-R-SMT-1(60)), SIM8060, TPD3F303 USON-8, SOT-23-5/6 | Stock KiCad footprints. The U.FL stock footprint has not been compared with the land pattern in the Hirose catalog (Oct 2024). D100/D101 use the stock `Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm` for the TI X1SON-2 (DPY0002A) part (the earlier 0402 stand-in is gone); see the GNSS section. |

## 8. MPNs on this sheet (schematic `MPN` property)

| Ref | MPN | Source |
|---|---|---|
| U20 | `nRF9151-LACA-R7` | nRF9151 PS v1.0 Ordering information (HTML; see section 1) |
| U3 | `BT840` (alt. `BT840-p`) | Fanstel Ver 1.28 p.1, p.3-4 |
| U24 | `BGA525N6E6327XTSA1` | infineon.com/part/BGA525N6; DS Rev 1.2 p.1 "BGA525N6 E6327" |
| U25 | `TPS7A0228PDBVR` | TI SBVS277 packaging table (Active, 3000/reel) |
| U22 | `TPD3F303DPVR` | TI SLVSAM5A packaging table (Active, 3000/reel) |
| U21 (DNP) | `TPS22917DBVR` | TI SLVSDW8B packaging table (Active, 3000/reel) |
| J12 | `SIM8060-6-0-14-00-A` | GCT drawing rev A6 ordering grid |
| J10, J11, J13 (DNP) | `U.FL-R-SMT-1(60)` | Hirose U.FL catalog Oct 2024, ordering table p.12 |
| L101 | `LQW15AN11NG80D` | Murata JELF243A_0100K-01 p.6 |
| FB10 | `BLM18SD220SN1D` | Murata JENF243A-0003AJ-01 |
| D100 (DNP) | `TPD1E0B04DPYR` | TI SLVSDG9C |
| D101 (DNP) | `TPD1E0B04DPYR` as placed, **not to be fitted**: VRWM 3.6 V / VBRF 6.7 V typ is below the 23 dBm LTE TX swing (4.47 V peak matched, ~6.7 V at VSWR 3:1). Needs a part with working voltage above ~8 V peak and low C if ESD is wanted; none chosen | TI SLVSDG9C s5.4, s5.6 |
| U23 (DNP) | empty | no eSIM part selected |

The `Datasheet` links for L101 and FB10 use Murata's product-page pattern
(`productdetail?partno=<MPN>`, as for BLM03PG330SN1D elsewhere in the repo);
murata.com was not reachable from the scripted client, so those two URLs were
not opened.
