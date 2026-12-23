# Regulation / Antenna / Programming-Debug -- design notes

> **UPDATE 2026-12-22 (radio_mcu / programming_debug / regulation edits).**
> - **Accelerometer access.** DWM3001C pin 14 `I2C0_SDA` (nRF52833 P0.24) and
>   pin 15 `I2C0_SCL` (P1.04) are now wired out as nets `I2C0_SDA` / `I2C0_SCL`
>   with external **R14 / R15 = 4.7 k 0603 pull-ups to +3V3**. Source: Qorvo
>   DWM3001C Data Sheet Rev B (May 2022), Table 2: those pads are "I2C data/clock
>   signal of nRF52833 processor and LIS12DH accelerometer", i.e. the bus the
>   on-module LIS2DH12 sits on (address 0x19 and INT1 -> P0.16 per Qorvo's
>   Zephyr board dts `decawave_dwm3001cdk.dts`; board-support file, not a Qorvo
>   schematic). Whether the module carries its own pull-ups is **UNVERIFIED**
>   (Rev B is silent; Qorvo's module schematic and the Rev F datasheet were
>   behind a login wall; Nordic DevZone case 340138 needed `bias-pull-up` on the
>   DWM3001CDK), hence the external pair; they may be DNP after a scope check.
>   P0.16 (INT1) is not on any module pad, so wake-on-motion is only usable
>   inside the nRF52833 firmware, or by polling over I2C.
> - **Battery sense.** `R11`/`R12` changed **1 M -> 4.7 M** (RC0603FR-074M7L):
>   4.2 V / 9.4 M = **0.45 uA** instead of 2.1 uA (the module's SLEEP current is
>   850 nA, Rev B Table 5). The in-sheet claim that P0.02 is "the only ADC
>   input" was wrong: the nRF52833 AIN pads on the module are pins 46 (P0.02),
>   10 (P0.04), 9 (P0.05), 33 (P0.28), 43 (P0.30) and 42 (P0.31) (Nordic
>   nRF52833 PS pin table + DWM3001C Rev B Table 2), so pin 46 stays. Source
>   resistance is now 2.35 M, above the SAADC's 800 k limit at TACQ = 40 us
>   (Nordic nRF52833 PS, SAADC), so firmware must sample rarely and rely on
>   C16 (100 nF) as the reservoir; use the internal 0.6 V reference (gain 1/4),
>   not VDD, since VDD sags near end of discharge. Validate against a DMM.
> - **J3 is now a Tag-Connect TC2030-IDC-NL pad set, no part fitted**
>   (`Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical`), cable
>   TC2030-CTX-NL. Pins 1 VTref(+3V3), 2 SWDIO, 3 nRESET, 4 SWCLK, 5 GND,
>   6 SWO (TC2030-CTX datasheet). Same nets as the old 2x5 header; the 2x5
>   table further down is historical.
> - **C12** is 2.2 uF (as decided below), MPN now **CL10A225KO8NNNC**
>   (Samsung, 2.2 uF X5R 16 V 0603, Mass Production per product.samsungsem.com,
>   2026-12-22). The old MPN was a 1 uF part. **C7** (radio_mcu) is 4.7 uF per
>   the sheet note; MPN **CL10A475KP8NNNC** (4.7 uF X5R 10 V 0603, Mass
>   Production; the CL10A475KO8NNN formerly on C2/C3 is NRND and was replaced 2026-12-23 by Murata GRM188R61C475KE11, see power_bms_notes).
> - The cell is now a protected pouch cell; the DW01A/FS8205A stage was removed
>   (see `power_bms_notes.md`). References to DW01A cutoffs below are historical;
>   undervoltage cutoff is now the pack PCM's (Pkcell LP552035: PCM S-8261AAJMD).

> **SUPERSEDED IN PART — 2026-09-23.** The wristband has migrated again, this time
> from the two-chip **NINA-B400 + DWM3000** pair to a single **Qorvo DWM3001C**
> module, which integrates the DW3110 UWB transceiver, the same Nordic nRF52833
> BLE MCU, an ST LIS2DH12 accelerometer, a 38.4 MHz reference crystal, a UWB
> antenna *and* a Bluetooth chip antenna. `U3` (NINA-B400) was deleted; `U4` is
> now the DWM3001C. Everything below that reasons about *two separate parts*
> should be read as historical. What changed concretely:
>
> - **THE LDO ITSELF WAS THEN REPLACED (same day).** `U5` is now a **TI
>   TPS7A0233PDBVR** (SOT-23-5), not an MCP1700T-3302E/TT. The MCP1700's
>   **1.6 µA typ / 4 µA max** quiescent current was the largest single standby
>   draw on the board — larger than the DWM3001C's own 850 nA sleep current.
>   The TPS7A02 draws **25 nA typ / 46 nA max at 25 °C** (60 nA max over
>   −40…85 °C), 3 nA in shutdown. Board standby goes **~4.3 µA → ~2.7 µA
>   (−37 %)**; the honest caveat is that the **2 MΩ R11/R12 battery-sense
>   divider (~1.85 µA) is now the dominant term**, so gating it is the next
>   real win — see the note already on `radio_mcu.kicad_sch`.
>   Other deltas, all from TI SBVS277C: accuracy **±1.5 %** over temperature
>   (vs ±2.5 %), 200 mA rated (vs 250 mA; see the current-budget bullet below
>   for the load on it), dropout 270 mV max @200 mA, PSRR 55 dB @1 kHz,
>   UVLO 1.3 V.
>   **Not a drop-in:** SOT-23-5 `1=IN 2=GND 3=EN 4=NC 5=OUT` replaces the
>   SOT-23-3 `1=GND 2=VOUT 3=VIN`, so the sheet was re-laid-out. **EN has an
>   internal pulldown and the part is disabled when EN floats**, so EN is tied
>   to VBAT — it cannot come from a GPIO, because the MCU this rail powers
>   cannot enable its own supply. `C12` went 1 µF → **2.2 µF**: SBVS277C §6.3
>   requires ≥0.5 µF *effective* output capacitance, and an 0603 1 µF X7R
>   derates under DC bias to uncomfortably near that floor.
>   A buck was considered and rejected: at 45 mA it would buy a few points of
>   efficiency in exchange for an inductor, higher Iq and switching noise
>   beside a UWB receiver.
> - **The LDO decision still stands, with more margin than before.** DWM3001C's
>   operating supply is **VDD 2.5–3.6 V** (Qorvo DWM3001C Data Sheet Rev B,
>   May 2022, Table 4) with a **4.0 V absolute max** (Table 9). The raw battery
>   rail still reaches 4.2 V, so the MCP1700T-3302E/TT 3.3 V LDO is still
>   required, and 3.3 V ±2% (3.23–3.37 V) sits comfortably inside 2.5–3.6 V.
>   Note the operating ceiling is **tighter** than the old pair's (3.6 V vs
>   NINA-B400's 3.9 V abs max) — still fine, but it removes the option of
>   running the module straight off the battery.
> - **Current budget on U5 (TPS7A0233, 200 mA), rewritten 2026-12-23 for the
>   health sensor.** `+3V3` feeds the DWM3001C, the VLED+ pins of U6 (MAX30101)
>   and the input of U7 (TPS7A0218, which makes `+1V8_HR` for U6 VDD).
>   - **Peak, all coincident: about 96 mA = 2.1x headroom** (was 45 mA, 4.4x,
>     before U6/U7). DWM3001C **45 mA** worst case (Qorvo DS Rev B Table 5: CH9
>     TX and CH9 RX both 45 mA; CH5 40 mA; CH9 IDLE 32 mA; SLEEP 850 nA) plus U6
>     at one LED pulse of up to **50 mA** (LED current is programmable 0-50 mA and
>     the LEDs are time-multiplexed, so only one conducts at a time; MAX30101 DS
>     19-8453 Rev 2, Detailed Description) plus U6 IDD, typ 0.6 mA / max 1.1 mA
>     (Electrical Characteristics, VDD = 1.8 V, 50 sps, PW = 215 us) taken at the
>     max: 45 + 50 + 1.1 = 96.1 mA. U7's own Iq (25 nA) is negligible, and U7
>     passes U6's VDD current straight through from `+3V3`, so VDD current counts
>     once. (For scale, the old NINA-B400 + DWM3000 pair was ~70.5 mA.)
>   - **Dropout at that peak, an estimate:** scaling the 270 mV max at 200 mA
>     linearly gives about 130 mV at 96 mA, so `+3V3` holds until VBAT falls to
>     about 3.43 V (was ~3.36 V at 45 mA). Below that the rail follows VBAT
>     down. That matters for the MAX30101, whose red/IR LED supply has a **3.1 V
>     minimum** (DS Electrical Characteristics): firmware must stop sampling
>     before `+3V3` reaches it (`decisions.md`, Open, "Wristband health sensor").
>   - **Average, an estimate that depends entirely on firmware settings.**
>     U6 draw = IDD + mean LED current. Example only: 100 sps, 411 us pulses,
>     red and IR each at about 7 mA gives 100 x 2 x 411 us x 7 mA = 0.58 mA of
>     LED plus about 0.6 mA IDD = **about 1.2 mA while sampling** (the 0.6 mA IDD
>     is the datasheet figure at 50 sps / 215 us, so it is probably low at 100 sps
>     / 411 us; the IDD-versus-rate curve was not read). Continuous sampling would
>     empty the 350 mAh cell in roughly 290 h from this load alone, so firmware
>     should spot-sample (a few seconds per minute, about 8 % duty, about 0.1 mA
>     mean) and put U6 in shutdown between runs. **Shutdown floor: about 0.7 uA
>     typ (2.5 uA max at 25 C, DS ISHDN, MODE = 0x80) plus U7's 25 nA**, i.e. fitting
>     U6/U7 adds about 0.7 uA to the standby total (the ~2.7 uA figure above predates
>     the R11/R12 change to 4.7 M).
>     Details: `health_sensor_notes.md`.
> - **Section 4 below (R7/R8 GPIO5/GPIO6 SPI-mode straps) is obsolete and the
>   resistors were removed.** Those existed because the host MCU drove the
>   DW3110's SPI across a board-level bus that needed its mode strapped at boot.
>   On DWM3001C the DW3110↔nRF52833 SPI is *internal to the module*, so no SPI
>   bus, no IRQ/RSTn/WAKEUP lines and no strapping resistors are exposed at all.
>   `DW_GP0/1/2/3/5/6` are brought out only as spare DW3110 GPIOs.
> - **The antenna sheet is now documentation-only and places nothing.** `AE1`
>   (Abracon PRO-IS-237) was removed: it existed solely to plug into the
>   NINA-B400's on-module U.FL, and DWM3001C has no U.FL and no external RF pin.
> - **SWD pin numbers changed** (they had survived the B111→B400 move unchanged,
>   so this is the first time they move): **SWD_CLK=2, SWD_DIO=3, RESET=47
>   (P0.18), SWO=28 (P1.00)**. Qorvo DS Rev B Table 2 gives the first three;
>   P1.00 = TRACEDATA[0]/SWO comes from the nRF52833 Product Specification v1.7,
>   p825. The battery-sense divider also moved to **P0.02 = AIN0** (same source,
>   p825) — the only ADC-capable pin DWM3001C brings out that this board needs.
>
> See `../docs/decisions.md` for the current state.

> **SUPERSEDED IN PART — 2026-09-15.** This document records the analysis pass that
> was done when the wristband's BLE MCU was the **u-blox NINA-B111** (nRF52832) and the
> antenna fed through a PCB-side U.FL connector (`J2`) and an L/C matching network
> (`L1`/`C13`). The board has since migrated to the **u-blox NINA-B400** (nRF52833,
> Bluetooth 5.1), whose on-module U.FL connector made `J2`, `L1` and `C13` unnecessary —
> all three were removed. The reasoning and datasheet citations below are kept verbatim
> as the historical record of *how* those decisions were reached; where they name
> NINA-B111, read the conclusion as applying to NINA-B400 unless noted otherwise.
> Two things deliberately carry over unchanged, both re-verified against the NINA-B40
> data sheet UBX-19049405 R09: the **3.9 V abs-max VCC** (identical on both modules, so
> the MCP1700 LDO rationale still stands) and the **SWD pin numbers** (SWDCLK=11,
> SWDIO=15, RESET_N=19, SWO=8 on both). See `../docs/decisions.md` for the current state.


This covers the three new **placement-only** hierarchical sheets added in this
pass -- `regulation.kicad_sch`, `antenna.kicad_sch`, `programming_debug.kicad_sch`
-- plus the two GPIO strapping resistors (`R7`, `R8`) added directly onto the
already-existing `radio_mcu.kicad_sch`. As with `radio_mcu.kicad_sch` and
`mechanical.kicad_sch` before them, **no wires or global labels are drawn on
any of these sheets** -- components are instantiated and laid out only.
`kicad-cli sch erc` therefore reports the expected pile of
`pin_not_connected` / `pin_not_driven` / `power_pin_not_driven` items on these
sheets, same convention already established by `radio_mcu.kicad_sch` and
`mechanical.kicad_sch` (see `README.md`'s Status section and
`power_bms_notes.md`).

## Why this pass exists: the hardware gap

Confirmed against real datasheets before touching any files:

- **NINA-B111 absolute max VCC = 3.9V** (u-blox NINA-B1 series datasheet
  UBX-15019243-R15, Table 8 "Absolute maximum ratings").
- **DWM3000 absolute max VDD3V3/VDD1 = 4.0V** (Qorvo DWM3000 Data Sheet Rev B,
  Table 9 "DWM3000 Absolute Maximum Ratings").
- A single-cell LiPo sits at **4.20V fully charged** (matches this board's
  MCP73831-**2** charger regulation voltage, already placed on
  `power_bms.kicad_sch`).

Both parts are currently planned to connect straight to the protected `VBAT`
global label on `power_bms.kicad_sch` with **no regulator** -- at full charge
this exceeds both parts' absolute maximum ratings. Per the task decision:
**the wristband gets a simple LDO** (not a switching buck -- that's the bay
station's job, out of scope here) between `VBAT` and a new regulated rail.
Two further real gaps were also confirmed and fixed in this pass: NINA-B111
needs a real external antenna from u-blox's own approved list (it's the
external-antenna-pin variant, unlike B112 which has an integrated antenna),
and DWM3000's own power-up timing diagram requires defined GPIO5/GPIO6 levels
to select SPI mode at boot, and NINA-B111 needs an SWD header to be
programmable at all.

---

## 1. LDO: Microchip MCP1700T-3302E/TT

**Chosen part**: `MCP1700T-3302E/TT`, SOT-23-3, fixed 3.3V output, 250mA max,
1.6uA typical quiescent current. Datasheet: Microchip DS20001826E/F "MCP1700
Low Quiescent Current LDO".

### Why 3.3V output (not 3.0V)

| Rail comparison | NINA-B111 | DWM3000 |
|---|---|---|
| Absolute max | 3.9V (Table 8) | 4.0V (Table 9) |
| Operating max | 3.6V (Table 11, "Supply/Power pins") | 3.6V (Table 4, "Nominal Operating Conditions") |
| Chosen +3V3 rail | **3.3V** | **3.3V** |
| Margin under operating max | 0.3V | 0.3V |
| Margin under absolute max | 0.6V | 0.7V |

3.3V sits comfortably inside **both** parts' own operating-condition maximums
(not just under the absolute-max ratings, which would be the bare minimum
bar) -- real margin on both counts, using a single standard LDO output option
that both parts commonly run at in existing reference designs.

### Current budget (why 250mA-class, not a smaller/simpler part)

Real per-IC current draw pulled from each part's own datasheet, not guessed:

- **NINA-B111**: Table 12 "Module VCC current consumption" (software-agnostic)
  gives Radio TX-only +0dBm typical **5.3mA**, Radio RX-only **5.4mA**. But
  Table 13 "Current consumption during typical use cases" (real
  u-connectXpress software, +4dBm output -- this module's actual max rated
  output power per Table 14) gives the realistic worst case: **peak 12mA**
  @3.3V VCC, either "Active, advertising" or "Connected as peripheral,
  connection events" scenarios. **12mA** is the number used for budgeting.
- **DWM3000**: Table 5 "DWM3000 DC Characteristics" -- total current drawn
  from all supplies (VDD1+VDD3V3 combined): CH5 TX 40mA typ, CH9 TX 45mA typ,
  CH5 RX 50mA typ, **CH9 RX 55mA typ** (worst case of the four rows). **55mA**
  is the number used for budgeting (Channel 9/7987.2MHz, receiver active).

**Combined peak draw: 12mA + 55mA = 67mA.** Against the MCP1700's 250mA max
output rating, that's **~3.7x headroom** -- comfortable margin for two ICs
that will rarely peak simultaneously in practice (BLE advertising and UWB
ranging are not typically driven at the exact same instant in a duty-cycled
tag), without over-provisioning into a needlessly large/expensive part.

### Why this part over MCP1802 or a bigger buck/LDO

- **Low Iq matters here**: this is a battery-powered wristband where the
  radios themselves duty-cycle down to low-power sleep between
  advertising/ranging events (see NINA-B1's own Sleep-mode current: 300nA-620nA,
  Table 12). An LDO burning meaningful quiescent current between those events
  would dominate the sleep-mode battery budget. MCP1700's **1.6uA typical /
  4uA max Iq** (DC Characteristics table) is negligible next to that --
  MCP1802 is a reasonable alternative (adds power-good output, SOT-23-5,
  ~contact-Iq in a similar low range) but adds a 5-pin package and a feature
  (power-good) this design doesn't use; MCP1700's simpler 3-pin SOT-23 with
  no unused pins is the better fit.
- **Dropout**: DC Characteristics table, "Dropout Voltage, VR>2.5V": typical
  178mV / max 350mV **at IL=250mA** -- our actual worst-case load (~67mA) is
  well under that test current, so real dropout at our load is lower still.
  Even at the datasheet's own worst-case 350mV number, VBAT only needs to
  stay above ~3.65V for full-accuracy regulation; below that the output
  droops gracefully (this LDO's output floor is governed by
  VIN - dropout, not a hard cutoff) rather than failing outright, which is
  an acceptable, expected behavior near end-of-discharge for a battery
  product (see "Open concerns" below).
- **VIN range**: 2.3V-6.0V operating (6.5V absolute max) comfortably spans
  the whole VBAT range (~3.0-4.2V; the lower end is now set by the pouch pack's
  own protection board, upper end by the MCP73831 4.2V charge limit).

### Capacitors: C11 (Cin), C12 (Cout)

Both **1uF X7R ceramic, 0603** -- taken directly from the datasheet's own
"Typical Application Circuit" (page 2: `C_IN` 1uF ceramic, `C_OUT` 1uF
ceramic) and DC Characteristics table conditions (`C_OUT = 1uF (X7R)`,
`C_IN = 1uF (X7R)`), not a generic guess. The datasheet states the LDO "is
stable with only 1uF output capacitance" using ceramic, tantalum, or
aluminum electrolytic -- 1uF X7R ceramic 0603 was chosen to match every
other passive already on this board (see `components.csv`).

### Pin mapping (verified against the real datasheet's own package diagram)

3-Pin SOT-23: **pin 1 = GND, pin 2 = VOUT, pin 3 = VIN** (datasheet page 1,
"3-Pin SOT-23" package diagram). Matches this project's placed symbol exactly.

### A note on the embedded symbol (same documented pattern as AO3401A)

KiCad's own real `Regulator_Linear.kicad_sym` defines `MCP1700x-330xxTT` via
`(extends "MCP1700x-300xxTT")`. Exactly as already documented in
`power_bms_notes.md` (item 5, AO3401A/`Transistor_FET`), `kicad-cli` only
resolves `extends` through the project's own `sym-lib-table`, which
intentionally does not register a `Regulator_Linear` nickname (out of scope
per this task's constraints). So `regulation.kicad_sch`'s cached copy of
`Regulator_Linear:MCP1700x-330xxTT` is embedded fully self-contained --
graphics + all 3 pins inlined directly from the real `MCP1700x-300xxTT` base
symbol (pin-for-pin identical), with only the 330-variant's own
Value/Footprint/Description/Datasheet properties applied. This is the same
legitimate, zero-electrical-impact deviation already established in this
repo, not a new pattern -- it shows up in ERC as one more
`lib_symbol_mismatch` warning (see Validation below), same category as the
existing AO3401A/Battery_Cell/USB_C_Receptacle_PowerOnly_6P/MountingHole
warnings.

### Intended (not yet wired) net names

- LDO input (pin 3, VI): intended to pick up the existing `VBAT` global
  label already used on `power_bms.kicad_sch` (protected battery rail).
- LDO output (pin 2, VO): intended new rail, **`+3V3`** -- not yet placed as
  a label anywhere (per this task's placement-only rule). This is the rail
  `radio_mcu.kicad_sch`'s NINA-B111 `VCC`/`VCC_IO` pins and DWM3000's
  `VDD1`/`VDD3V3`/`VDD3V3` pins should pick up when wiring is added, and the
  rail `programming_debug.kicad_sch`'s `VTref` pin should also reference.

---

## 2. Antenna: ProAnt InSide-2400 + U.FL feed + L/C match placeholder

### Real part, from the real approved list

Fetched and read u-blox's own NINA-B1 series datasheet
(UBX-15019243-R15, 5-Aug-2021), **Section 7 "Antennas" / 7.2 "Approved
antennas"** directly (not guessed, not taken from a secondary summary).
That section lists, for the NINA-B1 series' external-antenna-pin variant:

| Antenna | Type | Size | Connector | Comment |
|---|---|---|---|---|
| NINA-B112 (u-blox LILY) | PIFA, SMD | 3.0x3.8x9.9mm | (on-module) | **Not applicable** -- this is B112's own integrated antenna, not usable with B111. |
| GW.26.0111 (Taoglas) | Monopole | O7.9x30.0mm | SMA(M) | Rigid external "stick" antenna. |
| Ex-It 2400 28 RP-SMA (ProAnt) | Monopole | O12x28mm | RP-SMA | Needs a metal ground plane; rigid. |
| **Ex-It 2400 28 U.FL-100 (ProAnt)** | Monopole | O12x28mm | U.FL, 100mm cable | Needs a metal ground plane; rigid. |
| Ex-It 2400 Foldable RP-SMA (ProAnt) | Monopole | O10x83mm | RP-SMA | Rigid, largest of the set. |
| **InSide-2400 (ProAnt)** | Patch | 27x12mm (triangular) | U.FL, 100mm cable | *"Part of this antenna should be attached to a plastic enclosure for best performance."* |
| FlatWhip-2400 RP-SMA (ProAnt) | Monopole | O50x30mm | RP-SMA | EOL, not for new products. |

**Chosen: InSide-2400 (ProAnt).** It's the only entry in the real approved
list whose own datasheet comment explicitly calls out mounting inside a
**plastic enclosure** -- a direct match for a wearable wristband's case,
versus every other option in the list being a rigid external monopole
"stick" (7.9-50mm diameter, several explicitly requiring a metal ground
plane) sized for boxier/metal-enclosure products. It's flexible (100mm U.FL
pigtail), small (27x12mm triangular patch), +3.0dBi gain, 50 ohm, and
approved across FCC/IC/RED/MIC/NCC/KCC/ANATEL/ACMA/ICASA -- global-ish
regulatory coverage out of the box.

### How it's represented on the schematic

The real antenna body mounts **off-board**, connected via its own 100mm U.FL
pigtail cable -- there's no PCB footprint for the antenna element itself.
So `antenna.kicad_sch` places:

- **AE1**: KiCad's own generic `Device:Antenna` symbol (confirmed present in
  the default `Device.kicad_sym` before assuming a hand-authored part was
  needed) as a schematic placeholder for the real InSide-2400, with its
  Value/Description citing the real chosen part.
- **J2**: `Connector:Conn_Coaxial` symbol with footprint
  `Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical` -- both confirmed
  present in KiCad's own default libraries (the `Conn_Coaxial` symbol's own
  `ki_fp_filters` property literally includes `*U.FL*`, confirming this is
  the intended standard pairing). This is the real PCB-side U.FL receptacle
  the InSide-2400's pigtail plugs into -- added because a real design needs
  a real attachment point, not just a floating antenna placeholder.
- **L1 / C13**: generic 0603 `Device:L` / `Device:C`, **Value set to "DNP --
  match network placeholder"**, matching what `components.csv` already
  documented ("Inductors (if needed for antenna matching) ... Exact
  matching-network values depend on the chosen antennas/layout, set at
  schematic time") -- a classic single-L/single-C L-match topology (series L
  from NINA-B111's `ANT` pin, shunt C to `GND`) between the module and the
  U.FL connector. Real values need on-board network-analyzer tuning once a
  prototype exists (antenna matching is layout- and stack-up-dependent, not
  something to guess numerically here), hence DNP (do-not-populate) rather
  than an invented value.

Intended (not yet wired) signal flow: NINA-B111 `ANT` pin (U3, already
placed on `radio_mcu.kicad_sch`) -> L1 (series) -> C13 (shunt to GND) -> J2
(U.FL) -> off-board InSide-2400 antenna cable assembly (AE1).

---

## 3. Programming/Debug: ARM Cortex Debug (SWD) connector, J3

**Chosen part**: KiCad's own default `Connector:Conn_ARM_JTAG_SWD_10` --
confirmed present in the default `Connector.kicad_sym` before assuming a
custom part was needed. This is the real, industry-standard 10-pin, 2x5
1.27mm-pitch "ARM Cortex Debug" connector (the same connector standard used
by Segger J-Link, ST-Link, Black Magic Probe, and most other Cortex-M debug
probes) -- exactly the kind of "2x5 1.27mm header" this task suggested,
found as a real default part rather than hand-authored. Footprint:
`Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical` (also a real
KiCad default, registered under the global `Connector_PinHeader_1.27mm`
footprint library nickname).

### NINA-B111 pin mapping (U3, already placed on `radio_mcu.kicad_sch` --
### not re-placed here, per this task's constraints)

Verified against the same u-blox NINA-B1 datasheet Table 6 pinout already
cited for U3:

| J3 (Conn_ARM_JTAG_SWD_10) pin | Signal | Intended NINA-B111 (U3) connection |
|---|---|---|
| 1 | VTref | Intended: `+3V3` regulated rail (see `regulation.kicad_sch`) -- lets a debug probe's level-shifters reference the correct I/O voltage. |
| 2 | SWDIO/TMS | U3 pin 15, `SWDIO` |
| 3, 5, 9 | GND / GNDDetect | U3 GND pins (6, 12, 14, 26, or 30) |
| 4 | SWCLK/TCK | U3 pin 11, `SWDCLK` |
| 6 | SWO/TDO | U3 pin 8, `SWO/GPIO_8` (optional -- trace output) |
| 7 | KEY (no_connect) | n/a -- mechanical keying pin only |
| 8 | NC/TDI | n/a -- NINA-B111's nRF52-series MCU is SWD-only for debug (no JTAG), matches this connector's standard "SWD-only subset" usage pattern |
| 10 | ~RESET | U3 pin 19, `RESET_N` |

None of this is wired yet (placement-only, per this task's constraints) --
documented here so the intended hookup is clear when wiring is added later.

---

## 4. DWM3000 GPIO5/GPIO6 SPI-mode strapping: R7, R8

### The real requirement (from Qorvo's own datasheet, not inferred)

Fetched and read the real Qorvo DWM3000 Data Sheet (Rev B, May 2021)
directly. **Figure 1 "Timing diagram for cold start POR"** and **Figure 2
"Timing diagram for warm start"** both explicitly label a step during the
`WAKEUP` phase, before the digital core reaches `INIT_RC`: **"Sample GPIOs
5&6 to set SPI mode"**. Per Table 2 ("DWM3000 Pin Functions"):

- **Pin 9 = GPIO6 / EXTRXE / SPIPHA** -- "On power-up it acts as the SPIPHA
  (SPI phase selection) pin for configuring the SPI mode of operation. After
  power-up, the pin will default to a General Purpose I/O pin."
- **Pin 10 = GPIO5 / EXTTXE / SPIPOL** -- same wording, for SPIPOL (SPI
  polarity).

If these float at the exact instant the DW3110 IC samples them during
power-up, the resulting SPI mode (CPOL/CPHA) the chip locks into for its
whole active session is undefined/non-deterministic -- exactly the kind of
floating-critical-strap-pin problem this task flagged.

### Why external resistors, given DWM3000 already has internal pulls

Section 6.3 ("GPIO and SPI I/O Internal Pull Up / Down") of the same
datasheet states all GPIO pins have a **software-controllable** internal
pull up/down resistor (10-30kOhm range, scales with VDD1), defaulting to
**enabled and pull-down** (except SPICSn, which defaults pull-up). In
principle this alone would already bias GPIO5/GPIO6 low at cold boot.
However, relying solely on an internal pull that the datasheet itself
describes as *software controllable* for a strap sampled by hardware **before**
any firmware has run is exactly the fragile assumption Qorvo's own related
DW1000 application guidance warns against for these shared
GPIO-pin/RF-switch-control lines (recommending external pull resistors in
the 1-10kOhm range when these pins do double duty). Adding deterministic
external pull-downs removes any dependency on internal pull-config state
(which could plausibly be left in some other configuration by prior
firmware/OTP content, or during any brief window where the internal pull
isn't yet active) for a pin sampled at the earliest, most safety-critical
moment of the chip's boot sequence.

### Values chosen

**R7 = 10k&Omega;, 0603, DWM3000 GPIO5/SPIPOL pull-down to GND.**
**R8 = 10k&Omega;, 0603, DWM3000 GPIO6/SPIPHA pull-down to GND.**

Both pull to `GND` (not VDD) so that, sampled at power-up, **SPIPOL=0 /
SPIPHA=0 -> SPI Mode 0 (CPOL=0, CPHA=0)** -- the conventional default SPI
mode used by essentially all SPI host MCUs (including the nRF52-series core
inside NINA-B111), and the same mode implied by DW3000's own SPI transfer
protocol diagrams (Figure 5, "DW3000 SPIPHA=0 Transfer Protocol"). 10k&Omega;
was chosen as a standard, low-power value sitting at the **low end** of the
same 10-30kOhm range the datasheet itself uses for its own internal pulls
(Section 6.3) -- strong enough to dominate any leakage/floating condition,
without wasting meaningful current (10k&Omega; at 3.3V is only ~0.33mA, and
that only flows if the pin is ever actively driven high against the
pull-down, which it isn't during the sampling window).

Placed on `radio_mcu.kicad_sch` (not a new sheet, per this task's
instructions) -- an *addition* to that existing file, not a change to
anything already there. Not yet wired to U4's actual GPIO5/GPIO6 pins
(pins 10 and 9) or to `GND`, per this task's placement-only constraint;
documented here so the intended connection is unambiguous.

---

## Reference designator bookkeeping

Used in this pass (continuing from the task's given "next available"
starting points, since multiple parts of the same class were needed):

| Ref | Part | Sheet |
|---|---|---|
| U5 | MCP1700T-3302E/TT | `regulation.kicad_sch` |
| C11 | 1uF (LDO Cin) | `regulation.kicad_sch` |
| C12 | 1uF (LDO Cout) | `regulation.kicad_sch` |
| L1 | DNP match-network inductor | `antenna.kicad_sch` |
| C13 | DNP match-network capacitor | `antenna.kicad_sch` |
| J2 | U.FL connector (Conn_Coaxial) | `antenna.kicad_sch` |
| AE1 | InSide-2400 antenna placeholder | `antenna.kicad_sch` |
| J3 | Conn_ARM_JTAG_SWD_10 | `programming_debug.kicad_sch` |
| R7 | 10k GPIO5/SPIPOL pull-down | `radio_mcu.kicad_sch` (addition) |
| R8 | 10k GPIO6/SPIPHA pull-down | `radio_mcu.kicad_sch` (addition) |

`Q3`, `D2`, `H5`, `BT2`, `TH1` (also given as "next available" in the task)
were **not** needed for this pass and remain available for future work. That
"next available" list is long out of date: `health_sensor.kicad_sch` took
`U6`/`U7`, `C17`-`C21` and `R16` on 2026-12-23, and the first unused numbers
are now `U8`, `C22` and `R17` (see `health_sensor_notes.md`).

## Validation

`kicad-cli sch erc wristband/wristband.kicad_sch` (run from a scratch cwd,
per this environment's convention): **128 violations, all in the same
categories already established by the existing placement-only sheets** --
`pin_not_connected` (91), `power_pin_not_driven` (20), `lib_symbol_mismatch`
(11 -- the 7 pre-existing ones from `power_bms.kicad_sch`/`mechanical.kicad_sch`
plus 4 new ones: `MCP1700x-330xxTT`, `Conn_ARM_JTAG_SWD_10`, `Conn_Coaxial`,
and `Antenna` -- all from the same deliberate embedded-symbol-with-
customized-properties pattern already documented for AO3401A, not a new kind
of issue), `pin_not_driven` (6). No errors from malformed files, no
duplicate references (checked directly against the ERC report and a
`kicad-cli sch export bom` run, which lists all 10 new parts correctly with
no duplicates), no library-lookup failures. `power_bms.kicad_sch`'s own
ERC-clean result (0 errors, 1 warning) is unchanged, since that file was not
touched.

**One real bug caught and fixed during this pass, worth flagging:** the
first draft of `antenna.kicad_sch` accidentally named its embedded
`Device:Antenna` symbol's two unit sub-symbols `Device:Antenna_0_1` /
`Device:Antenna_1_1` (wrongly including the library prefix, inconsistent
with every other embedded symbol in this repo, e.g. `NINA-B111_0_1` not
`wristband:NINA-B111_0_1`). This didn't throw a parse error -- instead,
exactly as already documented in `power_bms_notes.md` item 5 for a different
failure mode, `kicad-cli` silently treated the entire `antenna.kicad_sch`
sheet as **empty** (0 components in BOM/ERC output for that sheet, no
error), even though the parent hierarchy and sheet name still resolved
correctly. Caught by cross-checking `kicad-cli sch export bom` output against
the expected 10 new reference designators -- 4 were silently missing. Fixed
by renaming the sub-symbols to the correct bare `Antenna_0_1` / `Antenna_1_1`
form; re-running both ERC and BOM export confirmed all 4 parts (`AE1`, `L1`,
`C13`, `J2`) now appear correctly. Worth remembering: a hierarchical sheet
that silently fails to load reports **zero** violations for itself, which
can look deceptively like a clean result if you don't cross-check the BOM
too.

## Open concerns

1. **LDO end-of-discharge behavior**: as VBAT sags toward end-of-discharge
   (historical: the removed DW01A cutoff was 2.4V; now the pack PCM's cutoff, which depends on the pack: read its spec; e.g. one candidate cell, the DPT DTP502535, cuts off at 2.4V), the LDO will fall out of full-accuracy regulation once VBAT drops
   below roughly 3.3V + dropout (~3.5-3.65V worst case) before the BMS itself
   cuts off around 2.4V -- output droops gracefully rather than failing
   outright, which is normal/expected for a battery product, but worth
   knowing when characterizing real low-battery behavior on a prototype.
2. **Antenna matching network values are DNP placeholders.** Real L/C values
   depend on final board stack-up, ground-plane geometry near the U.FL
   connector, and the specific InSide-2400 unit's own impedance at the
   chosen mounting location -- these need real network-analyzer tuning on a
   built prototype, not a datasheet lookup, hence left unpopulated by design
   (matches the "if needed" framing already in `components.csv`).
3. **VTref wiring choice**: per the ARM Cortex Debug connector's own
   convention, `VTref` (pin 1) should pick up the regulated `+3V3` rail (not
   raw `VBAT`) once wiring is added, so an external debug probe references
   the same voltage domain NINA-B111 actually runs its I/O at.
4. **J2 (U.FL) mechanical placement** will need to respect antenna
   keep-out-area guidance during PCB layout (a concern for the *DWM3000's*
   on-module ceramic antenna specifically, per that datasheet's Figure 10 --
   not NINA-B111's antenna directly, but the same general principle -- no
   metal/ground copper directly under either RF antenna's near-field --
   applies and is worth carrying into the eventual PCB layout pass for
   *this* antenna too).
