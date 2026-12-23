# Bay-station net contract (nRF9151 host redesign)

Net names every bay-station sheet wires against. Since 2026-12-23 each cross-sheet signal is a
hierarchical port on its sheet, wired between sheet boxes on the top sheet (`bay-station.kicad_sch`);
a global label on each top-sheet net keeps exactly the name below, because the netclass patterns in
`bay-station.kicad_pro` (`UWB_SCK`, `UWB_CLK?`, `SWDIO_MCU`, ...) match these names literally. It exists so the
sheets can be wired in parallel: a sheet that emits a signal and the sheet
that consumes it agree on the **name** here, and the **pin** is assigned in
exactly one place: **`bay-station/connectivity_notes.md` section 2**, the
nRF9151 GPIO allocation table (pin, port, peripheral instance and drive
mode for every net below).

Decided 2026-11-17 (see `decisions.md`):

- **Host MCU: Nordic nRF9151 SiP** (LTE-M/NB-IoT modem + GNSS + Cortex-M33
  application core). It has **no Bluetooth radio**.
- **The Fanstel BT840 (nRF52840) stays, demoted to a BLE bridge** to the
  laptop over UART, the same split as Nordic's Thingy:91 X (nRF9151 +
  nRF5340). The laptop link survives; LTE-M is added on top.
- **MAX-M10S removed** (its sheet is now `orientation.kicad_sch`). The
  nRF9151's built-in GNSS replaces it. GNSS is
  time-shared with LTE (fixes only while LTE is idle / PSM / eDRX), which is
  acceptable for a stationary station doing survey-in averaging. The
  IIS2MDC magnetometer and IIS2DLPC accelerometer stay (re-picked 2026-11-18
  from the terminated LIS3MDL / obsolete LIS2DH) -- heading is still required.

Rules:

- Names are exact and case-sensitive. `_N` suffix = active low.
- A sheet must not invent a cross-sheet net that is not listed here. If you
  need one, add it to this file in the same change and say so.
- Nets in sections 2-7 get a test pad on `testpoints.kicad_sch` **unless cut** on
  2026-11-18 (127 -> 62 pads project-wide): where a contract net has no pad it is probed at a header,
  LED/button/resistor pad -- see `docs/verification-plan.md`, "Cut pads and why".
- Direction column is from the nRF9151's point of view unless stated.

## 1. Rails

| Net | Source sheet | Notes |
|---|---|---|
| `GND` | -- | Single ground. |
| `+VSYS` | power_bms (BQ25798 SYS) | Unregulated system rail, existing. |
| `+VBUS_CHG` | power_bms (shared VBUS after the barrel and USB-C input FET pairs) | BQ25798 VBUS (replaces `+5V_IN`). The old `nPG` LED on this rail is gone: the BQ25798 has no PG pin, and firmware reads PG_STAT in REG1B over I2C. 0 V with no input. |
| `+3V3` | regulation (U8 TPS62A02) | DW3210 x4, clock tree, BT840, sensors, and nRF9151 **`VDD_GPIO`** (1.7-3.6 V, PS *Operating conditions*). Comes up >= 6 ms after `+VBAT_LTE` and goes first (U8 EN gated by U40 PG; nRF9151 HDG *ENABLE sequence*). The nRF9151's `VIO` pin (29) is a different thing -- a 1.8 V MIPI RFFE output, unused. Break point R300/J30. |
| `+VBAT_LTE` | regulation (U40 TPS63802 buck-boost, 3.59 V) | nRF9151 **`VDD`** pin 14 (3.0-5.5 V including ripple and spikes; ~500 mA peak at 3.7 V, 505 mA worst-case TX subframe; nRF9151 HDG) and, through R101 10k, ENABLE. Net name kept although the pin is `VDD`, not VBAT. Break point R302/J31. Why a regulator and not a jumper: `regulation_notes.md` section 1. |

**Sheet-local rails** (not contract nets, listed so nobody re-invents them):
`+3V3_SNS` (orientation, after the R411 break), `+3V3_TCXO` and `+3V3_CLKBUF`
(clock_dist, after R225/R226), `+3V3_A0`..`+3V3_A3` (uwb_array, after
R200-R203), `+VBAT_LTE_NRF` (connectivity, `+VBAT_LTE` after FB10), and the
regulator-side `+3V3_REG` / `+VBAT_LTE_REG` (regulation, before the break
links).

## 2. UWB array (uwb_array <-> connectivity)

| Net | Dir | Notes |
|---|---|---|
| `UWB_SCK`, `UWB_MOSI`, `UWB_MISO` | out/out/in | One shared SPI bus to all four DW3210. |
| `UWB_CS0_N` .. `UWB_CS3_N` | out | CS0 = A0 (center, TWR), CS1-3 = A1-A3 (outer, TDoA). |
| `UWB_IRQ0` .. `UWB_IRQ3` | in | One per anchor, same index mapping. |
| `UWB_RST_N` | od | Shared RSTn. Each anchor joins through its own 0R so one can be isolated during rework. Driven open-drain only -- the DW3210 RSTn must not be driven high. |
| `UWB_WAKEUP` | out | Shared. |
| `UWB_SYNC` | out | Shared SYNC/OSTR. Whether it is needed is still open (decisions.md); route it anyway, it is one pin. |

## 3. Clock (clock_dist <-> uwb_array)

| Net | Notes |
|---|---|
| `TCXO_OUT` | Raw TCXO output into the 1:4 buffer (test pad). |
| `UWB_CLK0` .. `UWB_CLK3` | Buffer outputs, one per anchor, after AC coupling. Precision-critical: equal-length. |
| ~~`TCXO_EN`~~ | **Omitted 2026-11-17**: the TCXO (Epson TG2520CEN, previously Rakon RPT1490LN) has no enable pin (`clock_dist_notes.md`). No GPIO, no test pad. |

## 4. Sensors (orientation <-> connectivity, power_bms)

| Net | Dir | Notes |
|---|---|---|
| `I2C_SCL`, `I2C_SDA` | od | One bus: IIS2MDC 0x1E, IIS2DLPC 0x19, BQ25798 0x6B, pack BQ27742 0x55 (via J500; the pack has no pull-ups). MAX17048 0x36 is gone. Replaces the old `FG_SCL`/`FG_SDA` names (done on power_bms). Pull-ups R37/R38 3.3k on connectivity (`decisions.md`, pull-ups). |
| `MAG_INT` | in | IIS2MDC INT/DRDY, one pin. Not driven until `INT_on_PIN` or `DRDY_on_PIN` is set in `CFG_REG_C` (62h). `MAG_DRDY` was removed 2026-11-18; that pin (P0.24) has since gone to `CHG_EN`. |
| `ACC_INT1`, `ACC_INT2` | in | IIS2DLPC. INT1 = knock/move detect. |
| `CHG_INT` | in | BQ25798 /INT (pin 21, power_bms -> connectivity, also test pad TP146). Active-low 256 us pulse, not a level (SLUSDV2C s7.3.11.2), so firmware needs a falling-edge interrupt. R39 2.2k pull-up to +3V3 on connectivity. Replaces `FG_ALRT`. |

## 5. BLE bridge (connectivity, nRF9151 <-> BT840)

| Net | Dir | Notes |
|---|---|---|
| `BRIDGE_TXD` | out | nRF9151 TX -> BT840 RX. |
| `BRIDGE_RXD` | in | BT840 TX -> nRF9151 RX. |
| `BRIDGE_RTS`, `BRIDGE_CTS` | out/in | Hardware flow control. |
| `BRIDGE_IRQ` | in | BT840 -> nRF9151 attention line. |
| `RESET_BLE_N` | od | nRF9151 can reset the BT840; also on the BT840 SWD header (J32) and SW11. Driven open-drain only. Lands on BT840 P0.18/RESET, which needs UICR.PSELRESET set in the bridge firmware. |

## 6. Debug / programming (programming_debug <-> connectivity)

| Net | Notes |
|---|---|
| `SWDIO_MCU`, `SWDCLK_MCU`, `RESET_MCU_N` | nRF9151 SWD (J3). `RESET_MCU_N`: **no pull-up anywhere** (HDG *nRESET*: external pull-up not allowed, 13k internal to 2.2 V); 1k series is R313 on programming_debug; 100 nF C110 at the pin on connectivity. |
| `SWDIO_BLE`, `SWDCLK_BLE` | BT840 SWD (reset is `RESET_BLE_N`). |
| `DBG_UART_TX`, `DBG_UART_RX` | nRF9151 log/shell UART to a header (TX from the nRF9151). |
| `BTN_USER` | User button, active low. |

## 7. Charger control and status (power_bms / indicators <-> connectivity)

| Net | Notes |
|---|---|
| `CHG_EN` | out | Connectivity -> power_bms. Gates Q502, which pulls the BQ25798 /CE low: high = charging allowed (also needs EN_CHG=1 in REG0F). R506 pulls /CE up to REGN, so charging is off through reset, brown-out or a dead +3V3. |
| `CHG_STAT` | -- | BQ25798 STAT (pin 1, open-drain), power_bms -> indicators only. Drives the D5 green LED via R30. Replaces `nSTAT2`. Low = charging, high = done/HIZ/disabled, 1 Hz blink = charge-suspend fault (SLUSDV2C s7.3.11.1). **Not routed to any GPIO.** `nSTAT1_LBO` and `nPG` are removed (no such pins on the BQ25798). |
| `LED_SYS` | nRF9151 status LED. |
| `LED_LINK` | BT840 BLE-link LED (BT840 GPIO). |
| `LED_LTE` | nRF9151 LTE status LED. |

Local to the connectivity sheet and **not** in this contract: the LTE and
GNSS antenna paths, the SIM interface, the nRF9151 COEX/MAGPIO lines that
drive any GNSS LNA, and nRF9151/BT840 decoupling.
