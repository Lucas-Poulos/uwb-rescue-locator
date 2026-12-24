# Passive components reference, per chip

Compiled from each chip's own datasheet reference/typical-application
circuit -- not guessed. This is the definitive cross-reference for "what
does this IC need around it and why"; per-sheet component tables in each
board's `*_notes.md` are the more detailed originals this was compiled from.
All passives are standard **0603** (`R_0603_1608Metric` / `C_0603_1608Metric`
/ `L_0603_1608Metric`) unless noted otherwise. **Exception, bay station only
(2026-12-23):** decoupling caps of 100nF, 220nF, 1uF and 4.7nF outside the Power
BMS sheet are **0402** (Samsung CL05 series), because that PCB has no routing yet
and the move costs no rework; 10uF, 4.7uF and 2.2uF stay 0603 and 0805 stays 0805
for DC-bias margin, and every resistor, 0R link and the clock coupling caps stay
0603 (tuning points). Chosen MPNs are in `bay-station/libs/components.csv`; the
wristband footprints are unchanged because its PCB is partly routed
(`docs/decisions.md`, Resolved).

## Qorvo DWM3001C (wristband, U3)

No reference/application circuit exists for this part. It is a certified
module with on-board power management, its own 38.4MHz crystal, and both
antennas integrated -- the datasheet is explicit that it "requires no RF
design as the antenna and associated analog and RF components are on the
module" (Section 8). There is nothing external to add beyond supply
decoupling.

| Passive | Value | Role | Status |
|---|---|---|---|
| C6 | 100nF | VDD (pin 12) bypass | Placed (`radio_mcu.kicad_sch`). Conservative standard practice; Qorvo publishes no external application circuit, so there is no datasheet value to confirm against. |
| C7 | 4.7uF | VDD bulk | Placed (`radio_mcu.kicad_sch`, CL10A475KP8NNNC). Same basis as C6. |

**Superseded:** this section previously covered u-blox NINA-B111 (C6/C7 as
VCC/VCC_IO bypass) and an L1/C13 DNP antenna matching network on
`antenna.kicad_sch`. Both parts and that whole sheet were deleted on
2026-09-19 when the wristband consolidated onto the DWM3001C -- see
`decisions.md`. The matching network no longer exists, so neither does the
open RF-tuning task attached to it.

## Qorvo DWM3000 (wristband U4; bay-station U4-U7, x5 total)

Real "Example DWM3000 Application Circuit" (datasheet Rev B, Figure 11,
Section 6.2) shows the module needs **only power + host connection** -- no
external decoupling caps drawn on VDD1/VDD3V3/VDD3V3 at all, since the
module has its own integrated regulation/crystal.

| Passive | Value | Role | Status |
|---|---|---|---|
| Decoupling caps (per instance) | 100nF/100nF/1uF (wristband: C8-C10; bay-station: C11-C19, 3 per anchor) | VDD1/VDD3V3/VDD3V3 bypass | Placed, **beyond what Qorvo's own minimal example circuit shows**. Not wrong (extra bypass capacitance on a supply rail is standard conservative practice), but worth knowing it's a "belt and suspenders" addition, not a datasheet mandate. |
| GPIO5/GPIO6 pull-downs (per instance) | 10k (wristband: R7/R8; bay-station: R10-R17, 2 per anchor) | SPI-mode boot strapping ("Sample GPIOs 5&6 to set SPI mode", Figures 1/2) | Placed. **Technically redundant** -- the chip's own GPIOs default to internal pull-down (10-30k, varies with VDD1) out of reset, per Section 6.3, so the strap would resolve correctly even with nothing external. Kept deliberately for tighter/more deterministic timing margin than the chip's own variable internal pull, not because it's strictly required. |
| IRQ/GPIO8 pull-down (per instance) | **100k** (wristband: R9; bay-station: R25-R28) | "Optional pulldown on IRQ to prevent spurious interrupts" -- explicitly shown in Figure 11 | **Newly added this pass** -- was missing from the design entirely until this audit. |
| RSTn | -- (open-drain from host) | Reset | Figure 11 shows this driven from an open-drain host GPIO with no external pull shown -- not yet wired (placement-only stage), nothing to add here. |

No external crystal needed -- the module has its own onboard 38.4MHz
reference crystal (Section 1.1), confirmed, not something to source.

## Microchip MCP73831 (wristband charger, U2)

Real typical application circuit, DS20001984G/H, page 1 ("500mA Li-Ion
Battery Charger").

| Passive | Value | Role | Status |
|---|---|---|---|
| R4 | 6.8k | PROG -- sets ~147mA fast-charge current (`IREG[mA] = 1000/RPROG[kΩ]`) | Placed |
| C2 | 4.7uF, Murata GRM188R61C475KE11 (16 V X5R, 0603) | VDD input decoupling (datasheet's exact shown value) | Placed. MPN changed 2026-12-23 from Samsung CL10A475KO8NNNC, which is NRND (it was already 16 V). Murata DC-bias data gives ~2.6 uF at 5 V (about -48 %), so read the datasheet's "4.7 uF minimum" as nominal, not as effective capacitance. VDD abs max is 7.0 V (DS20001984H p2), above the D3 clamp: `decisions.md`, Open |
| C3 | 4.7uF, Murata GRM188R61C475KE11 | VBAT output decoupling (datasheet's exact shown value) | Placed. Same MPN change and DC-bias note as C2 |
| R5, R6 | 5.1k | USB-C CC1/CC2 pull-downs (not part of the charger IC itself, but needed to source its VDD from a real USB-C port) | Placed |

## Fortune Semiconductor DW01A + FS8205 (wristband protection) -- removed

Removed 2026-12-22 with R2, R3 and C1: the cell is now a protected pouch cell
(Pkcell LP552035, PCM S-8261AAJMD) and the on-board stage could not start on
battery alone. See `docs/decisions.md` and `wristband/power_bms_notes.md`.

## AOS AO3401A (wristband only, reverse-polarity "ideal diode" FET)

Removed from the bay station 2026-12-23 with the BQ25798 swap (the pack is keyed and protected).

Not a datasheet-specified reference circuit (this is a general-purpose
technique, not an AOS application note) -- gate-pulldown value is a design
choice, not derived from a table.

| Passive | Value | Role | Status |
|---|---|---|---|
| Gate pull-down (wristband R1) | 100k | Biases the FET off if the gate is ever undriven; value not critical, just needs to be much larger than the FET's own gate leakage | Placed |

## onsemi ESD5B5.0ST1G (TVS, wristband D1 only)

The bay-station D2/D3 were removed 2026-12-23; its inputs now use SMAJ15A (above).

Standalone protection part -- no supporting passives required by its own
datasheet; used directly across the rail it protects.

**Two other TVS parts, same rule (no supporting passives), changed 2026-12-23:**
- **Wristband D3 (VBUS) is now Vishay SMF5V0A-E3-08**, unidirectional, SMF / DO-219AB, on stock
  `Diode_SMD:D_SOD-123F` pads (Vishay's own land is 1.3 x 1.4 mm at 2.9 mm pitch, stock is 1.1 x 1.1 at
  2.8 -- fine for a prototype). VRWM 5 V, VBR 6.40-7.1 V, IR 5 uA max at 5 V, VC 9.2 V at 21.7 A (DS 85881
  Rev 2.4). Its clamp is still above the MCP73831 VDD abs max (7.0 V); see `decisions.md`, Open. Wristband
  D1 (battery rail) stays ESD5B5.0ST1G.
- **Bay-station D20-D23 (UWB SMA ports) are TI TPD1E0B04DPYR**, bidirectional, 0.15 pF typ, centre pin to
  GND at each SMA. They replace the former DNP shunt pads C201/C203/C205/C207. They are RF-path parts: a
  capacitive shunt on the 50 ohm line, estimated at about 0.1 dB mismatch loss at 6.5 GHz (estimate, not
  measured). Check return loss with them fitted (`verification-plan.md`, Stage 6).

## Fanstel BT840 / Nordic nRF52840 (bay-station connectivity, U3)

Host from 2026-09-19, demoted to the UART BLE bridge on 2026-11-17
(`decisions.md`). The BT840 is a certified module with on-board DC-DC and its
own antenna, so there is no external application circuit to work from --
C5/C6/C7 on `connectivity.kicad_sch` are conservative 3V3 supply decoupling,
not datasheet-specified values, and were kept through the redesign.
R140-R144 are 0R links on the five bridge lines (rework only).

## Nordic nRF9151 SiP (bay-station connectivity, U20)

Values are exactly the nRF9151 HDG *Schematic design* BOM (read as Nordic's
HTML rendition -- the PDF could not be fetched; `decisions.md` Open). HDG
designators in brackets. Nordic's examples are 0201/0402 Murata GRM; this
board uses 0402 for the 1uF and 100nF parts, and keeps 0603/0805 for the 10uF, 4.7uF
and 47uF (DC bias), which the HDG allows if DC resistance and frequency
behaviour stay close and VDD stays >= 3.0 V under load. Detail: `bay-station/connectivity_notes.md` section 3.

| Passive | Value | Role | Status |
|---|---|---|---|
| FB10 | BLM18SD220SN1 (22 ohm @ 100 MHz, 6 A, 8 mOhm) | `+VBAT_LTE` -> `+VBAT_LTE_NRF` bead, "highly recommended", DCR < 0.1 ohm (HDG *VDD*) [FB1] | Placed |
| C100, C101 | 1uF 0402, CL05A105KA5NQNC | VDD bank, source side of FB10 [C1, C2 -- optional] | Placed |
| C102 | 47uF 0805, Murata GRM21BR61A476ME15L | VDD pin 14 bulk [C3] | Placed |
| C103 | 10uF 0603, CL10A106KP8NNNC | VDD pin 14 [C4] | Placed |
| R101 | 10k | ENABLE series resistor from `+VBAT_LTE_NRF` (HDG *ENABLE*) [R1] | Placed. The `+3V3`-after-VDD sequencing on regulation assumes ENABLE is tied this way |
| C104 | 100nF 0402, CL05B104KO5NNNC | ENABLE decoupling (HDG *ENABLE*: recommended) | Placed |
| C107 | 4.7uF 0603, CL10A475KO8NNNC | VDD_GPIO pin 65 -- the HDG minimum [C6] | Placed |
| C108 | 100nF 0402 | VDD_GPIO pin 65 [C5] | Placed |
| C109 | 4.7uF X5R 0603 | DEC0 pin 24, ground to the nRF9151 GND plane [C7] | Placed |
| C110 | 100nF 0402 | nRESET pin 9, close to the pin (HDG *nRESET*) [C8] | Placed |
| R313 | 1k | nRESET series, on `programming_debug` [R2]. **No pull-up anywhere** -- "External pull-up is not allowed" (13k internal to 2.2 V) | Placed |
| C111 | 100nF 0402 | +1V8_SIM (HDG *UICC*: 100-220 nF may be added) | Placed |
| R103 / R104 | 0R / 0R | `+3V3` -> VDD_GPIO; R104 is the VDD_GPIO current-measure link | Placed. DNP fallback U21 TPS22917 + R102/C105/C106/R155 if the regulation-sheet delay ever proves short |

**GNSS LNA (U24 BGA525N6, U25 TPS7A0228 2.8 V), from the Infineon BGA525N6 DS
and TI SBVS277C:** L101 11 nH 0402 input match [L1] (LQW15AN11NG80D; was 8.2 nH for the EOL BGA524N6) and C123 1 nF
0402 DC block [C1] -- **C123 is mandatory**, the LNA input is 0.9 V abs max;
C129 1 uF + **C132 68 pF 0402 C0G** VCC bypass at pin 2 [DS Table 11 C2 = 68 pF 0402, not marked optional; the 1 uF is bulk on top of it; C132 added 2026-12-23]; C127/C128 1 uF 0402 (CL05A105KA5NQNC) LDO CIN/COUT
(0.5 uF effective COUT minimum; the Samsung DC-bias curve, read by eye, gives about 0.6 uF each at 3.3 V, so two in parallel on OUT is ~1.2 uF -- measure at bring-up); **R156 100k** COEX0 (`GNSS_LNA_EN`) to GND, because COEX0 floats while the
modem is inactive and would leave U25's EN undefined (HDG *COEX*; added 2026-12-23). RF pi pads C124/R125/C125 (GPS pin) and
C130/R130/C131 (LTE, at J10) are 0R/DNP 0402 until tuned -- the HDG *ANT*
expects a >= 3-component match, values per design. Bias-tee R122/L100/C122
values are estimates, not from a Nordic BOM.

**I2C pull-ups R37/R38 moved to 3.3k** for the nRF9151's 1 mA standard-drive
sink (`decisions.md`, pull-ups).

## Qorvo DW3210 (bay-station uwb_array, U4-U7, x4)

**Placed 2026-09-28**, derived from the real **Qorvo DW3000 Datasheet v1.1,
Figure 32 "DW3000 WLCSP Application Circuit"** -- Qorvo's own reference
design. Note Figure 32 is an image, so none of this extracts as text; it was
read by rendering the page. The earlier C8-C19 were sized for a DWM3000
*module* with a single VDD3V3 rail and did not map onto a bare IC; they are
gone and none of their values were reused.

The DW3210 has three supply rails -- VDD1 (29, main + I/O), VDD2a/VDD2b
(28/23) and VDD3 (26) -- **plus two decoupling-only pins**, VTX_D (27) and
VIO_D (38), which each take their own capacitor to ground and **must not be
tied to a rail**. That distinction is the whole reason the module values were
wrong.

Per anchor (x4: U4-U7). Refdes run in consecutive blocks -- **U4 = C40-C47,
U5 = C48-C55, U6 = C56-C63, U7 = C64-C71** -- so the offset within each block
identifies the function. Figure 32's own designators in brackets:

| Offset | U4 | U5 | U6 | U7 | Value | Role |
|---|---|---|---|---|---|---|
| +0 | C40 | C48 | C56 | C64 | 100nF | VDD1 (29) decoupling [C5]. It used to double as the VDD2b (23) cap; pin 23 now has its own bank, below |
| +1 | C41 | C49 | C57 | C65 | 4.7nF | VDD2a (28) decoupling, at the pad [C1] |
| +2 | C42 | C50 | C58 | C66 | 4.7nF | VDD3 (26) decoupling [C10] |
| +3 | C43 | C51 | C59 | C67 | 100nF | VDD3 (26) decoupling [C11] |
| +4 | C44 | C52 | C60 | C68 | 10uF | VDD3 (26) bulk [C12] |
| +5 | C45 | C53 | C61 | C69 | 220nF | **VTX_D (27)** -- cap to ground only [C9] |
| +6 | C46 | C54 | C62 | C70 | 100nF | **VIO_D (38)** -- cap to ground only [C21] |
| +7 | C47 | C55 | C63 | C71 | 2.0pF | RF1 (18) series DC block [C2] |
| -- | FB1 | FB2 | FB3 | FB4 | BLM03PG330SN1D | Ferrite bead feeding VDD2a (28) [FB1] |
| -- | R33 | R34 | R35 | R36 | 49R9 | RF2 (13) 50 ohm termination [R1, DW3110 inset] |

Parts (2026-12-23): 100nF and 220nF and 4.7nF are 0402 (Samsung CL05B104KO5NNNC, CL05B224KO5NNNC, CL05B472KB5NNNC; all >= 16 V), 10uF is 0603 CL10A106KP8NNNC, the 2.0pF is Murata GRM1555C1H2R0BA01D (C0G 0402) and R33-R36 are Yageo RC0402FR-0749R9L.

Shared across all four anchors, on the +3V3 UWB rail: **C72 10uF [C6], C73
100nF [C7], C74 4.7nF [C8]**. Figure 32 puts C6/C7/C8 at **VDD2b (pin 23)**, and a shared
bank at the array entry is not at any anchor's pin, so each anchor also has its own set (added
2026-12-23, `+3V3_An`; 10uF 0603 CL10A106KP8NNNC, 100nF 0402 CL05B104KO5NNNC, 4.7nF 0402 CL05B472KB5NNNC): **A0 C216/C217/C218, A1 C219/C220/C221, A2 C222/C223/C224,
A3 C225/C226/C227** = 10uF / 100nF / 4.7nF. Layout must place them at pin 23, smallest value nearest.
Whether C72-C74 are still needed once every anchor has its own bank has not been decided; they stay.

**Two things in that table are not ordinary decoupling and should not be
"tidied":**
- The **2.0pF on RF1** is not merely a DC block. Qorvo: *"C2 and C3 are not
  only a DC blocking capacitor, these capacitors are a part of the RF
  transmission line, this line was simulated in design and this capacitance
  value was chosen as the result of the simulation."* Section 7.3 adds that
  its pads must be embedded in the track at track width to avoid a
  discontinuity.
- The **ferrite bead is placed per anchor, not once on the rail.** Figure 32
  shows one because it shows one chip. Four transceivers sharing a supply is
  a different problem: a bead each keeps one anchor's TX transient out of the
  others' references, which matters on a board whose product is timestamp
  accuracy.

Also required per anchor and already placed: 10k GPIO5/GPIO6 SPI-mode straps
(R10-R17) and a 100k IRQ pull-down (R25-R28, Qorvo Figure 11).

**Not placed, deliberately:** Figure 32's X1/C100/C101 crystal network. Each
DW3210's XTI/XTO would form its own oscillator, which is exactly what the
shared-clock architecture forbids -- the four anchors take one TCXO through
`clock_dist.kicad_sch` instead (`docs/positioning.md`). Section 7.1 also
notes a **BPF on RF1/RF2 may be required for certification** in regions that
mandate conducted testing; not placed, flagged as an open item.

**Revision caveat:** these values come from datasheet **v1.1**, the copy that
could be obtained. This repo's DW3210 *pin* data was verified against
**v1.3**. The rails and decoupling scheme are unlikely to have changed, but
re-check Figure 32 against v1.3 before fab.

## Espressif ESP32-S3-WROOM-1 -- HISTORICAL (superseded by the BT840)

Decoupling per Espressif's hardware design guidelines; boot-strap resistors
per the real datasheet Section 4/Table 4-1/4-3/4-4/4-5; EN RC delay per the
separate ESP32-S3 Hardware Design Guidelines "Schematic Checklist".

| Passive | Value | Role | Status |
|---|---|---|---|
| C5 | 10uF | Bulk decoupling | Placed (`connectivity.kicad_sch`) |
| C6, C7 | 100nF | Bypass | Placed |
| R18 | 10k, pull-up | GPIO0 -> SPI Boot mode (explicit, matches default weak internal pull) | Placed (`programming_debug.kicad_sch`) |
| R19 | 10k, pull-down | GPIO3 -- datasheet requires an external pull here, "does not have any internal pull resistors" | Placed |
| R20 | 10k, pull-down | GPIO45 -- selects 3.3V VDD_SPI (matches this module's flash variant) | Placed |
| R21 | 10k, pull-down | GPIO46 -- avoids an explicitly-called-out invalid strap combination | Placed |
| R22 + C23 | 10k / 1uF | EN pin RC delay, exact values from Espressif's own recommendation | Placed |
| SW1, SW2 | -- | BOOT / RESET tactile buttons | Placed |

## TI BQ25798 + CSD87503Q3E input mux (bay-station charger, U1, Q500/Q501)

Replaced the MCP73871 and MAX17048 on 2026-12-23 (`decisions.md`; the pack carries its own BQ27742 gauge). Values follow
SLUSDV2C Fig 8-2 (dual input, no ship FET) unless noted. Capacitor minimums in SLUSDV2C s6.3 are **effective**
capacitance after bias derating: VBUS 2 uF, PMID 4 uF, SYS 6 uF, BAT 3 uF; the data sheet gives no derating curves, and
none of the bank has been checked against Samsung's DC-bias data. Detail and math: `bay-station/power_bms_notes.md`.

| Passive | Value | Role | Status |
|---|---|---|---|
| R500 | 3.0k 1 %, RC0603FR-073KL | PROG to GND: 1S at 1.5 MHz (Table 7-1). The figures show 6.04 k, which is the 2S row; not copied. 1 uH allowed only at 1.5 MHz (s8.2.2.2) | Placed |
| R501 / R502 | 255k / 105k 1 % | ILIM_HIZ divider from REGN. V = 1 V + 0.8 Ohm x I, so 1.400 V = 500 mA at REGN 4.8 V; REGN 4.6-5.2 V gives 427-646 mA (1 % parts add about +/-25 mA). Clamps IINDPM on **both** ports until EN_EXTILIM is cleared; firmware also writes IINDPM = 500 mA. Fed from REGN, not +3V3, so it works at cold start | Placed |
| R503 / R504 | 9.31k / 590k 1 % | TS bias, REGN to TS / TS to GND, NTC in parallel with R504 (Fig 7-12). Cold suspend about 0.5-1.6 C, hot suspend about 45 C. Open NTC reads 98.4 % of REGN and a shorted NTC 0 %, both of which suspend charging | Placed. Edges are +/-1 C before resistor/NTC tolerance; cold edge could land just under 0 C. Needs a chilled-pack test |
| TH500 | Semitec 103AT-2, 10k, B25/85 3435 K, leaded | Pack NTC on J501 (pack has no under-temperature protection and no NTC wire) | Placed, `on_board=no`; must be bonded to the pack |
| R505 | 100R | BATP series resistor to the pack + ("place 100 ohm", Table 5-1). Optional 47 nF BATP cap not fitted | Placed |
| R506 | 10k | /CE pull-up to REGN: charging off by default. EN_CHG POR is 1 (Table 7-25), so /CE is the only hardware default-off | Placed |
| Q502 / R507 | 2N7002LT1G / 100k | Q502 pulls /CE low when nRF9151 P0.24 (CHG_EN) is high. R507 holds the gate low in reset, brown-out or with +3V3 dead | Placed |
| C500 / C501 | 100nF | VAC1 / VAC2 bypass at the connector nodes (Fig 8-2) | Placed |
| C502 / C503 | 47nF | BTST1 / BTST2 to SW1 / SW2 (Table 5-1: 10 V or higher) | Placed |
| C504-C506 | 100nF + 2x 10uF 25 V 0805 | VBUS (Fig 8-2). 25 V because the barrel can be 12 V (s8.2.2.3) | Placed. 12 V bias derating unchecked |
| C507-C510 | 100nF + 3x 10uF 25 V 0805 | PMID (Fig 8-2; "up to 3.3 A input current"). Backup-mode 2x33 uF POSCAP not fitted | Placed. Same caveat |
| C511-C516 | 100nF + 5x 10uF, 0603 10 V | SYS (Fig 8-2; "up to 5 A charging"). The 100 nF at PMID and SYS is the pair s8.4.2 calls critical: same layer, closest to the pins | Placed. SYS reaches 4.55 V with charging disabled; derating unchecked |
| C517 / C518 | 2x 10uF | BAT (Table 5-1: "2 pieces of 10uF") | Placed |
| C519 | 4.7uF 10 V | REGN to power ground (Table 5-1) | Placed |
| C520 | 1nF 50 V 0402 | SDRV to GND when no ship FET (Table 5-1). `SFET_PRESENT` stays 0 | Placed |
| L500 | 1uH, Coilcraft XFL4020-102MEC | Same part as U8's L1. DCR 11.9 mOhm max, Isat 4.5 A, against ICHG up to 3 A plus about 0.9 A half-ripple | Placed |
| D500 / D501 | SMAJ15A-E3/61 | Input TVS per port; VRWM 15 V clears a 12 V adapter, VC 24.4 V stays under the 30 V abs max of VAC/VBUS and Q500/Q501 | Placed. Cathode band vs footprint not checked |
| R30 | 1.5k | Charge LED D5 on STAT; see Status LEDs below | Placed |
| R39 | 2.2k to +3V3 | **CHG_INT** pull-up (was FG_ALRT). INT is an active-low 256 us pulse; 1.5 mA only while low, under the 5 mA VOL limit. TI suggests 10k; left at 2.2k since it was already placed. Never pull to `+VSYS`/`+VBAT` | Placed on `connectivity.kicad_sch`; firmware needs a falling-edge interrupt |

QON and D+/D- are left unconnected (QON has an internal pull-up about 200 k; D+/D- serve BC1.2 on VAC1 only and the
barrel has no data lines). No SDRV FET, no BATP cap, no input snubber, no gate zener: reasons in `power_bms_notes.md`.

## TI TPS7A0233PDBVR (wristband LDO, U5)

Real datasheet TI SBVS277C. Replaced the Microchip MCP1700T-3302E/TT on
2026-09-23 (`decisions.md`); the MCP1700's 1.6uA Iq had become the board's
largest standby draw.

| Passive | Value | Role | Status |
|---|---|---|---|
| C11 (Cin) | 1uF X7R | Input decoupling | Placed (`regulation.kicad_sch`) |
| C12 (Cout) | 2.2uF X7R | Output decoupling -- SBVS277C S6.3. **Sized up from the MCP1700's 1uF**, so don't "restore" it | Placed |

Note this part has an **EN pin that must be tied high** (pin 3). It is
disabled when EN floats, and it cannot be GPIO-gated, because the MCU it
powers cannot enable its own supply. Pin 4 is NC. The package is SOT-23-**5**
-- the PCB carried a 3-pad SOT-23 for it until 2026-09-25.

**Superseded:** this section previously covered the MCP1700T-3302E/TT with
C11/C12 both at 1uF X7R, from that part's page-2 "Typical Application
Circuit." The older MCP1700 walkthrough still sitting in
`../wristband/regulation_notes.md` under "Capacitors: C11 (Cin), C12 (Cout)"
is stale for the same reason and should be rewritten.

## Analog Devices (Maxim) MAX30101 + TI TPS7A0218 (wristband health sensor, U6 + U7)

Added 2026-12-23 (`decisions.md`, Resolved; `../wristband/health_sensor_notes.md`).
U6 MAX30101 (VDD 1.7-2.0 V, VLED+ 3.1-5.0 V for red/IR; data sheet 19-8453 Rev 2,
Electrical Characteristics) takes VDD from U7, a 1.8 V LDO off `+3V3`
(`+1V8_HR`), and VLED+ straight from `+3V3`. The data sheet's Typical Application
Circuit shows **10 uF on VLED+ and 4.7 uF on VDD**; the 100 nF caps are added, not
datasheet-mandated. All reuse MPNs already on the board. 0603.

| Passive | Value | Role | Status |
|---|---|---|---|
| C17 (U7 Cin) | 1uF, Samsung CL10B105KA8NNNC | U7 input, `+3V3` to GND. 1 uF is the TPS7A02 family's CIN (SBVS277C, as for C11 on U5) | Placed (`health_sensor.kicad_sch`) |
| C18 | 4.7uF, Samsung CL10A475KP8NNNC | `+1V8_HR` bulk: U7 COUT (needs >= 0.5 uF effective, <= 22 uF) **and** U6 VDD's 4.7 uF from the typical circuit, one part serving both | Placed. Effective C falls under DC bias; 1.8 V on a 10 V X5R part should leave well over 0.5 uF, but that is an estimate, not checked against Samsung's DC-bias curve |
| C19 | 100nF, Samsung CL10B104KB8NNNC | U6 VDD (pin 11) decoupling, at the pin | Placed. Added beyond the datasheet |
| C20 | 10uF, Samsung CL10A106KP8NNNC | U6 VLED+ (pins 9/10) bulk, `+3V3` to GND. The data sheet asks for >= 1 uF close to the IC with well under 1 ohm of supply resistance/inductance (Power Considerations) to keep LED pulses out of the optical signal | Placed. 10 uF is the typical-circuit value. 10 uF X5R at 3.3 V on a 10 V part derates, probably to a few uF effective (estimate, DC-bias curve not checked); that is still above the 1 uF minimum |
| C21 | 100nF, Samsung CL10B104KB8NNNC | U6 VLED+ high-frequency decoupling, returned to **PGND** (pin 4) | Placed. Added beyond the datasheet |
| R16 | 47k, Yageo RC0603FR-0747KL | `HR_INT` pull-up to `+3V3`; INT (pin 13) is open-drain active-low and "connect to an external voltage with a pullup resistor" (Pin Description). 47k, not 4.7k: PWR_RDY "cannot be disabled" (Interrupt Enable 0x02-0x03), so INT is low from power-up until 0x00 is read; 70 uA instead of 0.7 mA while it is | Placed |

EN on U7 is tied to IN (no passive): the TPS7A02 is disabled if EN floats.
U6's I2C pull-ups are not repeated here; they are R14/R15 on `radio_mcu.kicad_sch`
and are shared with the on-module LIS2DH12.

## TI TPS62A02PDDCR (bay-station buck, U8)

Real datasheet SLUSEG9E Table 8-2/8-3 component recommendations + Eq. 2 for
the feedback divider. Detail: `bay-station/regulation_notes.md` section 6.

| Passive | Value | Role | Status |
|---|---|---|---|
| L1 | 1uH, Coilcraft XFL4020-102MEC | Power inductor (Table 8-3 "++" 1uH/22uF pair). Isat 4.5 A, above the 3.4 A max high-side limit | Placed, footprint `L_Coilcraft_XxL4020` (replaced the footprint-less XGL3520-102MEC, 2026-11-17) |
| C20 (Cin) | 4.7uF, 0805, Samsung CL21B475KOFNNNE (16 V X7R; the Murata GRM21BR71A475KA73L first named is obsolete) | Input decoupling (Table 8-2, sized up from 0603 for DC-bias derating) | Placed |
| C21 (Cout) | 22uF, 0805, Samsung CL21A226MOQNNNE (16 V X5R) | Output decoupling (Table 8-3's recommended pair for VOUT>=1.8V) | Placed |
| C22 | 120pF, **DNP** | Optional feedforward across R8 for PSM ripple. TI's 120 pF is for the 1.8 V example and is unverified at 3.3 V; fit only after measuring ripple | **Was wired `+3V3`-to-GND, not across R8 -- fixed 2026-11-17** |
| R8 | 453k | FB divider top -- sets VOUT=3.318V (Eq. 2 math, nearest E96 value) | Placed |
| R9 | 100k | FB divider bottom -- at the datasheet's own stated ceiling for acceptable noise sensitivity | Placed |
| R301 | 100k | PG pull-up to `+3V3_REG` (PG gates nothing) | Placed |
| R303 / C303 / R304 | 100k / **2.2uF 0603, Murata GRM188R71A225KE15D (X7R)** / 4.7k | EN delay from U40 PG, so `+3V3` (nRF9151 VDD_GPIO) rises about 16-80 ms nominal (12-99 ms with +/-25 % RC) after `+VBAT_LTE` -- HDG needs >= 6 ms (`regulation_notes.md` section 4). C303 was 1 uF until 2026-12-23: from EN's 0.16 V start it gave 7.3 ms nominal / ~5.4 ms at -25 % RC to the 0.4 V corner, and U8's EN rising threshold is only bounded 0.4-1.2 V (SLUSEG9E Table 6.5) | Placed; DNP R305 restores EN-to-`+VSYS`. Measure the delay on first boards (`verification-plan.md`, Stage 3) |

## TI TPS63802DLAR (bay-station buck-boost, U40, `+VBAT_LTE` for nRF9151 VDD)

Real datasheet SLVSEU9D. Detail: `bay-station/regulation_notes.md` section 2.

| Passive | Value | Role | Status |
|---|---|---|---|
| L300 | 0.47uH, Coilcraft XFL4020-471MEC | Sec 8.3: 0.47 uH nominal, 0.37-0.57 uH effective. Isat 4.6 A. TI Table 10-2 lists XFL4015-471ME; XFL4020 used for its KiCad footprint | Placed |
| C300 | 10uF 0805 16V, Samsung CL21A106KOQNNNE | Input -- "A 10 uF input capacitor is recommended" (Sec 10.2.2.4) | Placed |
| C301 | 22uF 0805 16V, Samsung CL21A226MOQNNNE | Output -- single 22 uF for VO <= 3.6 V (Sec 10.2.2.3) | Placed |
| C302 | 22uF, **DNP** | Second output cap, TI's recommendation above 3.6 V or for droop | DNP |
| R306 / R307 | 562k / 91k | FB, VFB 500 mV -> 3.588 V (Table 10-5 pair for 3.6 V) | Placed |
| R308 / R309 | 191k / 100k | EN as a precise UVLO: off < 2.91 V, on > 3.20 V `+VSYS` (Sec 8.5 thresholds) | Placed |
| R311 / R312 | 0R / 0R **DNP** | MODE strap: GND = power-save (default), `+VSYS` = forced PWM. "It must not be left floating" (Table 7-1) | Placed / DNP |
| R310 | 0R **DNP** | EN to `+VSYS` (always on) rework option | DNP |

The nRF9151's own VDD bank sits downstream of the R302 break, at the SiP
(section above); TPS63802 has no upper limit on output capacitance.

## Epson TG2520CEN TCXO + TI LMK1C1104 buffer (bay-station clock_dist, U30/U31)

Detail: `bay-station/clock_dist_notes.md`. The TCXO's 100 nF follows Epson
TG3225_2520CEN_EN Ver 2.00 s3-2 / s5 note 3 (0.01-0.1 uF bypass as near as
possible to VCC-GND, pin 4); the 10 uF is a judgement value. The buffer follows
TI SNAS791D Fig 11-1. The Vc divider
(R227/R228/C215) of the Rakon part was deleted 2026-12-23 (the TG2520CEN has no
Vc pin).

| Passive | Value | Role | Status |
|---|---|---|---|
| R225 / R226 | 0R 0603 | `+3V3` -> `+3V3_TCXO` / `+3V3_CLKBUF`; current-measure links. R226's pads can take a low-DCR bead (TI s11 recommends, not requires; no bead PN chosen). **Keep R225 0R**: Epson s6 note 13 warns that a series filter may stop the TCXO operating properly | Placed |
| C210 / C211 | 10uF 0603 / 100nF 0402 | TCXO supply; C211 at pin 4 (VCC) | Placed (100 nF per Epson s5 note 3; 10 uF judgement) |
| C212 / C213 / C214 | 10uF 0603 / 1uF 0402 / 100nF 0402 | Buffer VDD: board side, then at the pin (SNAS791D Fig 11-1) | Placed |
| R229 | 10k | Buffer 1G pull-up -- outputs always on | Placed |
| R230, R231-R234 | 22R | Series source terminations TCXO->CLKIN and Yn->AC cap. Starting value (ROUT ~50 ohm); tune at XTI. **R231-R234 must stay equal** | Placed |
| C24-C27 | 2200pF 0603 C0G, Murata GRM1885C1H222JA01D | AC coupling into each XTI -- "2200 pF is recommended" (DW3000 Table 10) | Placed, at each XTI |
| C28-C31 | 1pF 0402 | XTO to GND, external-clock case (DW3000 v1.3 XTO row) | **Moved to `uwb_array`** 2026-11-17, at pin 22 |

## ST IIS2MDC + IIS2DLPC (bay-station orientation, U10/U11)

From the ST datasheets (IIS2MDC DocID030986 Rev 1; IIS2DLPC DocID031788
Rev 4 -- both read from distributor mirrors, ST's site refused the download).
Both sensors run from `+3V3_SNS` behind the R411 current break. Replaced the
LIS3MDL / LIS2DH on 2026-11-18.

| Passive | Value | Role | Status |
|---|---|---|---|
| C400 | **220nF** 0402, CL05B224KO5NNNC | IIS2MDC C1 (pin 5) -- mandatory, low ESR (max 200 mOhm), right at pins 5/6 (Table 2 / sec 5). Was 100nF for the LIS3MDL | Placed |
| C35 + C401 | 100nF 0402 + **10uF** 0603 | IIS2MDC Vdd at pin 9 (sec 5: "100 nF ceramic, 10 uF aluminum"); 10 uF X5R ceramic used -- check DC-bias derating. C401 was 1uF for the LIS3MDL | Placed |
| C402 | 100nF 0402 | IIS2MDC Vdd_IO -- extra, not in the datasheet | Placed, DNP-able |
| C36 + C403 | 100nF 0402 + 10uF 0603 | IIS2DLPC Vdd at pin 9 (sec 4: "100 nF ceramic, 10 uF aluminum"); 10 uF X5R ceramic used -- check DC-bias derating | Placed |
| C404 | 100nF 0402 | IIS2DLPC Vdd_IO -- extra | Placed, DNP-able |
| R412 / R413 | -- | **Removed 2026-11-18**: the IIS2MDC address is fixed at 0x1E, no strap | Deleted |
| R414 / R415 | 0R / 0R DNP | IIS2DLPC SA0 strap: high = 0x19 (DNP GND = 0x18), DocID031788 Rev 4 sec 6 | Placed |
| R407-R410 | 0R | Per-sensor SCL/SDA isolation links | Placed |

## Status LEDs (bay-station indicators)

Series resistors computed from each Kingbright datasheet's VF at IF = 2 mA and
the real drive rail (replaces the indicative 1k); reasoning in `decisions.md`,
"Status LED drive rails". All 0603 1 %.

| Passive | Value | Drive | Current |
|---|---|---|---|
| R30 | 1.5k | `+VSYS` -> D5 -> BQ25798 STAT (open-drain sink). R29/D4 (STAT1/LBO) and R31/D6 (PG) removed 2026-12-23: the BQ25798 has one STAT pin and no PG | ~1-2 mA (not recomputed for the BQ25798) |
| R32 / R400 / R401 | 1.2k | GPIO (nRF9151 P0.30 / P0.31, BT840 P0.02) -> R -> LED -> GND, active high | ~1.1 mA (0.7-1.5 mA); standard drive IOH >= 1 mA (nRF9151 PS *GPIO*) |

## Qorvo QM14070 PA + QM14068 LNA + TI TPS7A0218 (bay-station uwb_frontend, x4)

Detail: `bay-station/uwb_frontend_notes.md`. A0 refs shown; A1-A3 add 10 to the
R/C number.

| Passive | Value | Role | Source |
|---|---|---|---|
| C600 / C602 | 4.7uF 0603 | QM14070 VCC1 / VCC2 bulk | QM14070 DS Rev G EVB BOM |
| C601 / C603 | 1nF 0402 C0G | QM14070 VCC1 / VCC2 RF bypass | same |
| R600 | 0R 0603 | `+3V3` -> `+3V3_PA`, PA current-measure link | repo practice (break points) |
| R601 / R603 | 12k / 15k 0603 1% | EXTPA -> AGC divider, 1.83 V; 15k = reset pull-down | AGC high 1.2-1.98 V, abs max 2.3 V (DS Rev G) |
| R602 | DNP (12k) | EXTTXE -> AGC alternative; never with R601 | |
| C608 | 27pF 0402 C0G | AGC edge: ~435 ns 10-90 % with the 6.67k divider Thevenin | AGC rise time 400-500 ns (DS Rev G Recommended Operating Conditions); scope at bring-up |
| C604 / C605 | 1uF 0402 | TPS7A0218 CIN / COUT (>= 0.5 uF effective) | TI SBVS277C |
| C606 / C607 | 100nF 0402 X7R / 100pF 0402 C0G | QM14068 VDD | QM14068 DS Rev L application circuit (C2 0.1 uF X7R, C1 100 pF C0G) |
| R604 / R605 | 12k / 15k 0603 1% | EXTRXE -> VCTRL divider, 1.83 V | VCTRL high >= 0.75 VDD, max 1.98 V; DS footnote 1 asks for a divider from 3.3 V |

No DC-block caps: both parts block DC internally on their RF pins.

## Summary: what changed this pass

- **Added** (previously missing): 100kΩ IRQ/GPIO8 pulldowns on all 5 DWM3000
  instances (R9 wristband; R25-R28 bay-station), per Qorvo's own Figure 11.
- **Confirmed, not changed**: DWM3000's per-instance decoupling caps go
  beyond Qorvo's own minimal example circuit (which shows none) -- kept as
  reasonable conservative practice, documented rather than removed.
- **Confirmed, not changed**: DWM3000's GPIO5/6 external strap resistors are
  redundant with the chip's own internal default pulls, kept deliberately
  for tighter timing margin.
- Everything else in this document was already resolved and placed in
  earlier passes -- this compile just brings it all into one place and
  verifies nothing was missed against each chip's real reference design.
