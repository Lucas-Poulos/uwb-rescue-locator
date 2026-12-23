# Wristband

Repository index: [`../PROJECT_MAP.md`](../PROJECT_MAP.md). Controller pin and firmware inventory: [`../firmware/firmware-pinout-and-scope.md`](../firmware/firmware-pinout-and-scope.md).

The worn tag. Open `wristband.kicad_pro` in KiCad.

## Scope

Deliberately minimal: **battery management plus one UWB module, and not much
else.** The tag's core job is to take part in a two-way ranging exchange with
the bay station's center anchor. Everything not needed for that is gone,
with one deliberate exception: on 2026-12-23 the user asked for a simple, cheap
health tracker (heart rate + SpO2) on the **bottom side** of the board -- vitals
are useful for the rescue use case, and it rides the module's existing I2C0
bus for about eight small parts. It is a user decision, not a precedent for
adding more (see "Health sensor" below).

- **UWB + MCU**: Qorvo **DWM3001C** (resolved 2026-09-19) -- one module
  containing the DW3110 UWB transceiver, a Nordic nRF52833 MCU, an ST
  LIS2DH12 accelerometer, the UWB and Bluetooth antennas, power management
  and the 38.4 MHz crystal. Its datasheet states it *"requires no RF design
  as the antenna and associated analog and RF components are on the module"*.
- **BLE and the accelerometer are unused.** The tag's radio link is UWB only.
  Both are silicon inside a module bought for its Cortex-M4 and its UWB radio --
  they cost nothing to leave idle: no external parts, no wiring, no firmware.
  The one added part on the module's I2C0 bus is the MAX30101 PPG sensor
  (below), not a use of the accelerometer. See "Worth revisiting" below.
- **Health sensor (user addition, 2026-12-23).** A Maxim/ADI **MAX30101**
  (`U6`, bottom side, optical face toward the skin) plus a TI **TPS7A0218**
  1.8 V LDO (`U7`) on `health_sensor.kicad_sch`. Heart rate and SpO2 use the
  red and IR LEDs only; the green LED needs VLED+ of 4.5 V minimum and is out
  of spec at the 3.3 V rail (MAX30101 Rev 2 Electrical Characteristics).
  Battery impact depends entirely on firmware sampling settings, so the plan is
  spot-sampling with the sensor in shutdown otherwise (see
  `../firmware/firmware-pinout-and-scope.md`).
- **BMS**: sized for "just enough" runtime -- size and weight take priority
  over battery life here, in contrast with the bay station.

Why the tag transmits once per fix: the bay station's center anchor completes
the ranging exchange, and the three outer anchors timestamp that *same*
transmission. One transmission, four measurements -- deliberately, because
the tag is the power-constrained side. See `../docs/positioning.md`.

## Status

Power-symbol cleanup checked 2026-12-21: all 63 named nets unchanged; ERC
remains 0 errors / 2 existing warnings. See `../docs/schematic-review.md`.

Eight hierarchical sheets, all registered in `wristband.kicad_pro`'s `sheets`
list and wired into `wristband.kicad_sch` as sheet symbols.

| Sheet | Status | Contents |
|---|---|---|
| `power_bms` | **Wired** (power symbols and signal labels), ERC clean | Full battery/charging/protection chain |
| `radio_mcu` | **Wired**, ERC clean | DWM3001C (U4) + decoupling; SWD, RESET_N, SWO, VBAT_SENSE, SOS button, LED_SYS, FW_MARKER |
| `regulation` | **Wired**, ERC clean | TPS7A0233PDBVR LDO -> 3.3V (U5) |
| `programming_debug` | **Wired**, ERC clean | ARM Cortex Debug SWD header |
| `indicators` | **Wired** (power symbols, signal labels and short wires), ERC clean | System LED D4/R13 on P0.14. Charge LED is D2/R10 on `power_bms` |
| `testpoints` | **Wired** (power symbols and signal labels), ERC clean | TP1-TP5: +3V3, VBAT, 2x GND, FW_MARKER |
| `health_sensor` | **Wired** (page 9), ERC 0 errors, netlist checked 2026-12-23; **not yet on the PCB** | MAX30101 PPG sensor (U6) on I2C0 + TPS7A0218PDBVR 1.8 V LDO (U7), C17-C21, R16 `HR_INT` pull-up |
| `mechanical` | No wiring needed | 4x M2 mounting holes |

**Every sheet that has nets is now wired.** `mechanical` carries only
mounting holes and needs no nets. `indicators` and `testpoints` were the last
two placement-only sheets (wired 2026-11-18); they used to account for all 13
of the board's `pin_not_connected` ERC errors.

**ERC, re-run 2026-11-18 with kicad-cli 10.0.5 on `wristband.kicad_sch`
(full hierarchy, 39 BOM lines): 2 violations, 0 errors**, both
`lib_symbol_mismatch` warnings from the embedded 8.0-format symbol copies
differing from the 10.x libraries (pre-existing and by design -- see the
flattened-copy workaround in `../CLAUDE.md`). Before: 16 (13 errors).
Per-sheet ERC of a single child sheet shows spurious `isolated_pin_label` /
`power_pin_not_driven` items because the other end of each global label is on
another sheet; run ERC on the root.

**Reference-designator collision fixed 2026-11-18.** `indicators` had its own
`D2`/`R10`/`D3`/`R11`, colliding with `power_bms` (D2 + R10 are the charge LED,
D3 is the VBUS TVS) and `radio_mcu` (R11 is a battery-sense divider resistor);
the BOM export was merging them into rows like `D3 "ESD5B5.0ST1G,LED"`. The
duplicate charge-LED pair was deleted from `indicators` and the system LED
renumbered `D4`/`R13`. The PCB has not been updated from the schematic: it
holds no footprints for `D4`, `R13` or `TP1`-`TP5` yet.

**DRC, re-run 2026-11-06: 210 violations.** This line also used to say "one
violation, `invalid_outline`, because no board outline is drawn yet" --
stale since PR #5 landed the actual PCB (36 footprints, a real outline).
Current breakdown: 100 unconnected_items (the unrouted ratsnest -- expected,
nothing is routed yet), 91 silk_over_copper, 71 silk_overlap, 33
via_dangling, 10 copper_edge_clearance, 3 silk_edge_clearance, 2 clearance.
The silk_over_copper/silk_overlap counts jumped from 57/7 on 2026-11-06 when
every footprint's Value was moved from hidden-on-F.Fab to visible on
F.SilkS (see `docs/decisions.md`) -- expected and accepted: 0402/0603
passive values often don't fit silkscreen cleanly, and resolving the
overlaps is layout work, not a reason to hide the values again.

### Sheet detail

- **`power_bms.kicad_sch`** -- the complete battery chain: 2-pin JST-PH
  battery input (`BT1`); AO3401A P-MOSFET reverse-polarity "ideal diode"
  (`Q1`, `R1`); battery-rail TVS ESD5B5.0ST1G (`D1`); DW01A + FS8205A
  single-cell overcharge/overdischarge/overcurrent protection wired per
  Fortune Semiconductor's own DW01A typical application circuit (`U1`, `Q2`,
  `R2`, `R3`, `C1`); MCP73831 Li-Po charger with power-only USB-C input, PROG
  resistor sized for ~147mA charge current, and datasheet-recommended
  input/output caps (`U2`, `J1`, `R4`, `C2`, `C3`, `R5`, `R6`); bulk/bypass
  decoupling on the protected `VBAT` rail (`C4`, `C5`).

  Net identity is carried entirely by global labels placed on top of each
  pin. ERC: 0 errors, 1 harmless documented warning. Full rationale in
  `power_bms_notes.md`.

- **`radio_mcu.kicad_sch`** -- one `wristband:DWM3001C` (`U4`) plus VDD
  decoupling (`C6` 100nF, `C7` 10uF). Now wired: SWD (`SWDCLK`/`SWDIO`/
  `SWO`), `RESET_N`, `VBAT_SENSE` on P0.02/AIN0, the SOS button on
  P0.17, `LED_SYS` on P0.14 and `FW_MARKER` on P0.22. `I2C0_SDA`/`I2C0_SCL`
  (pins 14/15, R14/R15 pull-ups) also go to the MAX30101 on `health_sensor`, and
  pad 13 (P0.12) carries `HR_INT` (2026-12-23). The remaining pins await the pin
  assignments still open in `../docs/decisions.md`.

  Pin data verified against the real Qorvo DWM3001C Data Sheet Rev B (May
  2022), Table 2. One caveat carried in the symbol: **pin 18 is not
  documented in that table** (it lists 1-17 and 19-48), so it is modelled as
  a passive NC and needs confirming against the land-pattern figure.

  Decoupling values are conservative standard practice, *not*
  datasheet-specified -- the module has on-board power management and Qorvo
  publishes no external application circuit for it.

  Two real layout requirements are recorded in the sheet's own notes: the
  **10 mm antenna keep-out** (Section 7.1) and **keeping the module at least
  1 cm from the PCB edge** (Section 7.2), which reduces the horizontally
  polarized radiation component and improves multipath resilience.

- **`regulation.kicad_sch`** -- TI **TPS7A0233PDBVR** LDO (`U5`, SOT-23-5,
  3.3V fixed, 200mA, 25nA typ Iq) steps the protected `VBAT` rail (up to
  4.2V at full charge) down to `+3V3`. Replaced the MCP1700T-3302E/TT on
  2026-09-23, whose 1.6uA Iq had become the board's largest standby draw --
  see `../docs/decisions.md`. Still required: the DWM3001C's operating
  maximum is 3.6V (Table 4), well under a full battery. **EN must be tied
  high**; the part is disabled when EN floats. See `regulation_notes.md`.

- **`programming_debug.kicad_sch`** -- ARM Cortex Debug SWD connector (`J3`,
  `Connector:Conn_ARM_JTAG_SWD_10`, 2x5 1.27mm). Now targets the nRF52833
  inside U4, via `SWD_CLK` (pin 2) and `SWD_DIO` (pin 3), plus `SWO` (U4 pin 28) and `RESET_N` (pin 47).

- **`indicators.kicad_sch`** -- one system-status LED: `LED_SYS` (U4 pin 7,
  P0.14) -> `R13` 1k -> `D4` -> `GND`, active high. At 3.3 V and a typical
  ~2 V forward drop that is about 1.2 mA. **Unverified:** the nRF52833's
  per-pin drive strength -- the Product Specification was not available
  and Qorvo DS Rev B Table 5 gives drive current only for the DW3110 pins
  (0.8 mA). The charge LED is **not** here: `D2`/`R10` on `power_bms` already
  wire VBUS -> R10 -> D2 -> `CHG_STAT` (MCP73831 STAT, U2 pin 1), the
  topology of Microchip DS20001984H Figure 6-1. STAT is tri-state (Table
  5-1: low while charging, high at charge complete, Hi-Z with no
  battery/shutdown; VOL 1 V max at 4 mA, Section 1.0). At complete, STAT
  sits at VDD-0.4 V to VDD-1 V (VOH), leaving at most ~1 V across LED + R10,
  below a green LED's forward drop, so the LED goes dark. Firmware should
  pulse `D4`, not hold it on.

- **`testpoints.kicad_sch`** -- `TP1` `+3V3`, `TP2` `VBAT`, `TP3`/`TP4` `GND`,
  `TP5` `FW_MARKER` = U4 pin 8 (P0.22), a firmware timing marker so tag-side
  exchange timing is visible on a scope. Each pad sits on a global label.
  Deliberately minimal: the DWM3001C's internals are unreachable and SWD
  already comes out on `J3`. `TP2` matters because there is no power switch
  -- it is the only way to check the battery chain without disconnecting the
  cell. No 0R links: nothing on this sheet shares a net with a path where a
  probe stub could matter.

- **`health_sensor.kicad_sch`** -- user-requested PPG (2026-12-23). `U6`
  MAX30101EFD+T (alternate MAX30102EFD+T, pin-identical) on the BOTTOM side:
  VDD = `+1V8_HR` from `U7` TPS7A0218PDBVR (EN tied to IN = `+3V3`, `C17` 1 uF in,
  `C18` 4.7 uF out and sensor bulk), VLED+ (pins 9/10) on `+3V3` with `C20`
  10 uF + `C21` 100 nF (returned to PGND), `C19` 100 nF on VDD, SCL/SDA on
  `I2C0_SCL`/`I2C0_SDA` (the same bus as the on-module LIS2DH12, which is at
  0x19; MAX30101 is at 0x57, no conflict), and open-drain active-low INT on
  `HR_INT` -> DWM3001C pad 13 (P0.12) with `R16` 4.7k pull-up to `+3V3`. Source:
  MAX30101 data sheet 19-8453 Rev 2 (10/18); TI SBVS277C. Open items:
  **power-up sequencing** -- the data sheet recommends VDD before VLED+ and here
  VLED+ rises slightly first (U7 is fed from `+3V3`), accepted because the LED
  drivers are off at reset but to be scoped at first article; the **optical
  window** in the enclosure over U6 (the data sheet gives no window or air-gap
  guidance); **footprint pad sizes** (stock KiCad OLGA-14 land pattern, not
  checked against the package drawing). Layout notes: U6 on B.Cu centred under
  the enclosure window, `C19`/`C21` at the pins, short PGND return to `C20`/`C21`,
  nothing tall nearby, no silkscreen over the optical apertures. BOM detail in
  `libs/components.csv`.

- **`mechanical.kicad_sch`** -- 4x M2 mounting holes (`H1`-`H4`).

### Next up

1. **Run *Tools > Update PCB from Schematic*** (added 2026-12-23 for the health
   sensor): this brings in U6, U7, C17-C21 and R16 and reverts any reference
   designators the GUI renamed; then place U6 on **B.Cu**, centred under the
   planned enclosure window. The team routes by hand.
2. **Update the PCB's U4 footprint.** The footprint library now holds
   `Qorvo_DWM3001C_Module_19.13x27.1mm_48Pad` (2026-11-18, from Qorvo's own
   Altium library; pad names 1-48 match the symbol), and the schematic points
   at it, but `wristband.kicad_pcb` still embeds the old placeholder -- run
   *Update PCB from Schematic* with footprints replaced. D4, R13 and TP1-TP5 have no
   PCB footprints yet either.
3. ~~Wire the placement-only sheets~~ -- done 2026-11-18. There is no
   MCU-to-transceiver SPI to wire; that link is inside the module. Next: sync
   the PCB from the schematic.

### Worth revisiting

**Motion-gating the UWB.** The LIS2DH12 accelerometer inside the DWM3001C is
unused, but the tag is the power-constrained side of the whole system. Only
ranging when the wearer actually moves is the largest battery lever
available. Worth doing once basic ranging works.

An external IMU was proposed on 2026-09-28 and **rejected** -- the module
already carries an accelerometer, and adding a second one costs board area
and standby current on the one board that can least afford either. See
`../docs/decisions.md`. The one thing the LIS2DH12 cannot give you is
**angular rate**; if a gyro is ever genuinely required, that is a real gap
and reopens the question.

**One assumption here needs checking before anyone calls this free.** The
earlier wording said motion-gating "costs nothing in hardware". That was not
established, and is now moot for the pull-ups: `I2C0_SDA` (pin 14) and
`I2C0_SCL` (pin 15) are wired out with external R14/R15 4.7k pull-ups to
`+3V3` (`regulation_notes.md`, 2026-12-22), and since 2026-12-23 the same bus
also serves the MAX30101 at 0x57 (the LIS2DH12 is at 0x19). What is still
unverified is whether Qorvo fitted pull-ups *inside* the module as well --
if so the effective pull-up is the parallel combination, which lowers the
resistance and is worth knowing for the rise-time budget. Resolve it against the real **DWM3001C Data Sheet Rev B (May 2022)**
-- the same document the symbol in `libs/` was authored from -- before
planning firmware around it.

## Libraries

- `libs/` -- wristband-only symbols/footprints, including the hand-authored
  `DWM3001C` symbol
- `../shared/` -- still registered via `fp-lib-table`/`sym-lib-table`, but
  this board no longer uses anything from it (see `../shared/README.md`)
