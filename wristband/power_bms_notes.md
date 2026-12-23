# `power_bms.kicad_sch` -- design notes

> **UPDATE 2026-12-22 -- protection stage removed, Q1 corrected.**
> - **DW01A (U1), FS8205A (Q2), R2, R3, C1, FLG03, FLG04 were deleted** along
>   with nets `DW01A_VCC`, `PROT_OD`, `PROT_OC`, `PROT_CS`, `FS_D12`; `CELL_N`
>   is merged into `GND` (BT1 pin 2 is now `GND`). Cell protection (overcharge,
>   overdischarge, overcurrent, short circuit) now lives in the battery pack:
>   BT1 **must** be a protected 1S LiPo pouch cell. Candidate: Pkcell LP552035,
>   350 mAh, PCM = Seiko S-8261AAJMD + MOSFET 8814, UL1007 24 AWG leads with a
>   JST PH-2P plug, red = +, black = - (Pkcell spec dated 2015-09-06, p2 and
>   drawing p7, as hosted on Adafruit's product 2750 files). JST-PH wire order is
>   **not standardised**: DMM-check the first sample against pad 1 (square, +).
>   Charge: R4 = 6.8 k gives 147 mA = 0.42 C on this cell (spec: standard 0.5 C
>   = 175 mA, max 1 C).
> - **Q1 was wired backwards and is now fixed.** It was source = `CELL_P`,
>   drain = `VBAT`. AOS AO3401A (Rev 3.1, Dec 2023, p1): pinout G=1 S=2 D=3,
>   body-diode **anode on the drain, cathode on the source**. With S on the
>   battery a reversed cell puts the drain (about 0 V via the load) above the
>   source (negative), so the body diode conducts and nothing is protected.
>   Now: **drain (pin 3) = `CELL_P` (BT1 pin 1), source (pin 2) = `VBAT`**,
>   gate (pin 1) = `Q1_GATE`, R1 100 k to `GND`. Correct polarity: the body
>   diode (D -> S) lifts VBAT to cell minus about 0.7 V, then Vgs = -VBAT turns
>   the channel on (Rds(on) < 85 mOhm at Vgs = -2.5 V). Reversed cell: D at
>   -4.2 V, S and gate near 0 V, Vgs = 0, channel off, diode reverse-biased
>   (|Vds| 4.2 V inside -30 V; |Vgs| inside +/-12 V). Charge current flows
>   VBAT -> channel -> cell once VBAT exceeds the gate threshold (about 1.3 V
>   max), which the MCP73831 pre-charge reaches. Item 4 below ("startup bootstrap
>   via the body diode with Source = CELL_P") described the diode with the wrong
>   polarity and is superseded: nothing needs bootstrapping any more because
>   GND is the cell negative directly.
> - D1 (TVS) stays across `VBAT`-`GND`, now on the source side of Q1.
> - Sections below that describe U1/Q2/R2/R3/C1, `CELL_N`, `DW01A_VCC`,
>   `FS_D12`, `PROT_*` and the FLG03/FLG04 flags are **historical**.
>   Remaining PWR_FLAGs: FLG01 (`VBUS`) and FLG02 (`GND`).
> - **2026-12-23 design review:** D3 (VBUS TVS) is now Vishay SMF5V0A-E3-08
>   instead of the ESD5B5.0ST1G (W12), with an open VBUS-surge caveat; C2/C3 MPN
>   is now Murata GRM188R61C475KE11 (lifecycle); W13 (reverse cell while USB is
>   present) is an assembly requirement. Details in the component table and
>   "Design decisions / open concerns" below.
> - D2 (charge LED, green) is Lite-On LTST-C191KGKT; its KGKT-specific datasheet
>   was not retrievable (family dimensions read from the sibling KSKT datasheet).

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


Hierarchical sub-sheet covering the wristband's battery input, reverse-polarity
protection, single-cell over-charge/discharge/current protection, and Li-Po
charging. Wired into `wristband.kicad_sch` as a sheet symbol (Sheetname
"Power BMS", uuid `e17e6f9a-2b41-4d3a-9f0a-1c1f5c9a7b21`) and registered in
`wristband.kicad_pro`'s `sheets` list. No wires are drawn anywhere on this
sheet -- every net is carried by a `global_label` placed exactly on top of
the pin it belongs to (same convention as the sibling wristband-alarm
project's `power.kicad_sch`).

## Component-by-component

| Ref | Part | lib_id | Datasheet | Notes |
|---|---|---|---|---|
| BT1 | Generic single-cell LiPo, 2-pin JST-PH | `Device:Battery_Cell` (footprint `Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal`) | n/a (generic connector) | Matches `wristband/libs/components.csv` row 6 -- the part already identified for this project. |
| Q1 | Alpha & Omega Semiconductor AO3401A, P-channel MOSFET, SOT-23 | `Transistor_FET:AO3401A` | http://www.aosmd.com/pdfs/datasheet/AO3401A.pdf | Reverse-battery-polarity protection ("ideal diode"). Pinout (1=Gate, 2=Source, 3=Drain) verified against AOS's real datasheet and cross-checked via web search (LCSC/Digikey/alltransistors listings all agree). See "P-MOSFET reverse-polarity protection" below for why this part and the wiring rationale. |
| R1 | 100k&Omega;, 0603 | `Device:R` | n/a (generic passive) | Q1 gate pull-down to `GND` (system ground, downstream of the FS8205A pass FETs) -- standard value for this "ideal diode" gate bias; not current-critical, just needs to be >> the FET's own gate leakage and << load impedance. |
| D1 | onsemi ESD5B5.0ST1G, bidirectional TVS, SOD-523 | `Device:D_TVS` (footprint `Diode_SMD:D_SOD-523`) | https://www.onsemi.com/pdf/datasheet/esd5b5.0st1-d.pdf | Across `VBAT`-`GND` (protected battery rail, post-Q1). 5.0V standoff / 5.8-7.8V breakdown / ~9.2V typ. clamping -- comfortably above the 4.2V max charge voltage (MCP73831-**2** variant) with margin, while still clamping well below the FS8205A's 20V VDS rating. D1 used to share this part with the VBUS TVS D3; D3 is now a different part (see its row below). Chosen for the battery rail because it's a real, well-documented, commonly-stocked part in the right standoff-voltage class for a 1S Li-ion/LiPo cell (see task item 3: "5-6V class commonly used for LiPo protection"). |
| U1 | Fortune Semiconductor DW01A, SOT-23-6 | `wristband:DW01A` (already in `libs/wristband.kicad_sym`, untouched) | http://www.ic-fortune.com/upload/Download/DW01A-DS-12_EN.pdf | Single-cell protection IC. Wiring below replicates Fortune's own "Typical Application Circuit" (datasheet Rev 1.1, page 5) pin-for-pin. |
| R2 | 100&Omega;, 0603 | `Device:R` | (part of U1's own datasheet app circuit) | This is the datasheet's own "R1" -- VCC feed resistor between `VBAT` and DW01A's VCC pin (renamed `R2` here to avoid clashing with the reverse-polarity gate resistor `R1`). |
| C1 | 0.1uF, 0603 | `Device:C` | (part of U1's own datasheet app circuit) | This is the datasheet's own "C1" -- VCC-to-GND decoupling for U1, but note "GND" here is `CELL_N` (raw cell negative, *before* the FS8205A pass FETs), matching exactly where the datasheet draws it (same node as U1's own GND/TD pins), not the downstream system `GND` net. |
| R3 | 1k, 0603 | `Device:R` | (part of U1's own datasheet app circuit) | This is the datasheet's own "R2" -- between DW01A's CS (current-sense) pin and system `GND` (post-FET pack negative), sensing the voltage drop across the two series pass FETs for overcurrent detection. |
| Q2 | Fortune Semiconductor FS8205, common-drain dual N-MOSFET, SOT-23-6 | `wristband:FS8205A` (already in `libs/wristband.kicad_sym`, untouched) | https://www.shoptronica.com/ficheros/FS8205-DS.pdf | Series pass-FET pair in the battery's low-side return path, gated by U1's OD/OC outputs. See "DW01A + FS8205A wiring" below for the exact per-pin derivation (this part's D12 pins are a common, internal-only drain node -- verified against Fortune's real pin-assignment diagram, Rev 1.9 p.3, which shows S1/D12/S2 on one row and G1/D12/G2 mirrored on the other, i.e. two separate FETs sharing one internal drain, not a simple series pair). |
| U2 | Microchip MCP73831T-2ACI/OT, SOT-23-5 | `wristband:MCP73831-2-OT` (already in `libs/wristband.kicad_sym`, untouched) | http://ww1.microchip.com/downloads/en/DeviceDoc/20001984g.pdf | Li-Po linear charger, "-2" variant = 4.20V regulation. Wiring matches the datasheet's own page-1 "500mA Li-Ion Battery Charger" typical application circuit (minus the optional STAT LED, which this sheet doesn't populate -- see below). |
| R4 | 6.8k, 0603 | `Device:R` | (PROG resistor -- math below) | Sets charge current to ~147mA. |
| C2 | Murata GRM188R61C475KE11, 4.7uF 16V X5R 0603 | `Device:C` | https://pim.murata.com/asset/pim4/ceramicCapacitorSMD/GRM188R61C475KE11-01A-EN_PDF_CERAMICCAPACITORSMD | MCP73831 input cap, VDD-to-GND, exactly the value shown in the datasheet's own typical application circuit (not a guess). MPN changed 2026-12-23 from the NRND Samsung CL10A475KO8NNNC; see "C2/C3 capacitor choice" below. |
| C3 | Murata GRM188R61C475KE11, 4.7uF 16V X5R 0603 | `Device:C` | (same Murata datasheet as C2) | MCP73831 output/battery-side cap, VBAT-to-GND, same datasheet-specified value and same part as C2. |
| D3 | Vishay SMF5V0A-E3-08, unidirectional TVS, SMF (DO-219AB) | `Device:D_Zener` (footprint `Diode_SMD:D_SOD-123F`) | https://www.vishay.com/en/product/85881/ | VBUS-to-GND surge clamp at J1 (K on `VBUS`, A on `GND`). Replaced the ESD5B5.0ST1G on 2026-12-23 (review W12); see "VBUS TVS (D3)" below, including why it does not guarantee U2's VDD stays under 7.0V. |
| J1 | Power-only USB-C receptacle (e.g. GCT USB4125-series) | `Connector:USB_C_Receptacle_PowerOnly_6P` (footprint `Connector_USB:USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal`) | https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification | Charge input for U2. Matches `components.csv` row 7 (already sourced for this board). Added here (not explicitly one of the 7 listed circuit items) because MCP73831's own "complete typical application circuit" needs a real VDD source -- see "Design decisions / open concerns" below. |
| R5, R6 | 5.1k, 0603 | `Device:R` | (standard USB-C CC pull-down value) | CC1/CC2 pull-downs to `GND` so USB-C source ports advertise default 5V/up to 3A (or legacy-BC1.2 5V) -- standard "UFP sink, no PD" wiring, same value used in the sibling wristband-alarm project's own USB-C circuit. |
| C4 | 10uF, 0603 | `Device:C` | n/a (generic bulk cap) | Bulk decoupling on the `VBAT` output rail this sheet hands off to future sheets. |
| C5 | 100nF, 0603 | `Device:C` | n/a (generic bypass cap) | High-frequency bypass alongside C4, same rail. |
| FLG01-FLG04 | `PWR_FLAG` | `power:PWR_FLAG` | n/a | ERC bookkeeping only -- see "PWR_FLAG usage" below. Not populated (`in_bom no`, `on_board no`). |

All resistors/capacitors are generic 0603 (`Resistor_SMD:R_0603_1608Metric` /
`Capacitor_SMD:C_0603_1608Metric`), matching `components.csv`'s existing
guidance for passives on this board.

## Net map

| Global label | What it is |
|---|---|
| `CELL_P` | Raw battery+ terminal, before the reverse-polarity FET (BT1 pin 1 -- Q1 source only). |
| `VBAT` | Protected battery rail (Q1 drain). Feeds DW01A's VCC (via R2), the TVS, MCP73831's VBAT pin, and the bulk/bypass caps. This is the rail a future `radio_mcu` sheet should pick up for NINA-B111/DWM3000 power. |
| `DW01A_VCC` | Node between R2 and U1's VCC pin (datasheet's own series-R node) -- also where C1's top plate lands. |
| `CELL_N` | Raw battery- terminal (BT1 pin 2), shared with U1's GND/TD pins and Q2's S1 pin -- i.e. everything on the *near* side of the FS8205A pass-FET pair, per the DW01A datasheet's own diagram. |
| `GND` | System ground -- the *far* side of the FS8205A pass-FET pair (Q2 S2 pin), and the reference used by everything downstream: MCP73831 VSS, all decoupling-cap returns, the TVS return, USB-C GND/SHIELD, R3 (CS-sense resistor's far end), R1 (Q1's gate pull-down reference). |
| `FS_D12` | Q2's two internal common-drain pins (2 and 5) tied together -- no external connection (see Q2 notes). |
| `PROT_OD` / `PROT_OC` | U1's OD/OC gate-control outputs to Q2's G1/G2. |
| `PROT_CS` | U1's CS pin to R3. |
| `Q1_GATE` | Q1's gate to its own pull-down resistor R1. |
| `CHG_PROG` | U2's PROG pin to R4. |
| `VBUS` | USB-C 5V input, feeds U2's VDD and C2. |
| `CC1` / `CC2` | USB-C configuration-channel pull-downs. |

## DW01A + FS8205A wiring (verified against Fortune Semiconductor's real datasheet)

Fetched and read Fortune Semiconductor's actual `DW01A-DS-11_EN` datasheet
(REV 1.1, Jun 2010; the project's cited `DW01A-DS-12_EN` is a later revision
of the same document -- pin config/app circuit are unchanged between
revisions per the visible pin table). Section 8, "Typical Application
Circuit" (page 5), shows exactly:

- Cell+ -> **R1 (100&Omega;)** -> node that is both DW01A's **VCC** pin *and*
  the external **BATT+** terminal.
- **C1 (0.1uF)** across that VCC node and DW01A's **GND**/**TD** pins (tied
  together), which land on the *same node as the cell's own negative
  terminal* -- i.e. before the pass FETs.
- DW01A **OD** -> gate of **M1** (the FET nearest the cell); DW01A **OC** ->
  gate of **M2** (the FET nearest BATT-).
- M1's drain ties to the cell- node; M1 source -> M2 drain (the series
  connection); M2 source -> external **BATT-** terminal.
- DW01A **CS** -> **R2 (1k)** -> that same BATT- node (current-sense across
  the two series FETs' combined R_DS(on)).

This project's FS8205A (Fortune's real SOT-23-6 dual N-MOSFET, datasheet Rev
1.9, pin diagram on page 3) is a **common-drain** part: pins are
S1/D12/S2/G2/D12/G1, where D12 (pins 2 and 5) is the two FETs' shared,
purely-internal drain node -- not a "drain-to-source" series midpoint you
wire externally. Mapping the generic M1/M2 in the DW01A app circuit onto the
real FS8205A part: **S1 -> cell- (CELL_N)**, **G1 <- OD**, **G2 <- OC**,
**S2 -> BATT- (GND)**, and **D12 (both pins) tied to each other only** --
electrically equivalent to the two series discrete FETs the DW01A datasheet
draws, since current flows S1 -> (internal D12) -> S2 exactly like two
series FETs would, just realized as a common-drain pair instead of two
separate 3-terminal parts.

## MCP73831 PROG resistor math

From Microchip's real MCP73831/2 datasheet (DS20001984G), the DC
Characteristics table gives measured `I_REG` (fast-charge current) at three
`R_PROG` values:

| R_PROG | I_REG (typ.) | R_PROG &times; I_REG |
|---|---|---|
| 10 k&Omega; | 100 mA | 1000 |
| 2.0 k&Omega; | 505 mA (not production tested, "Note 1") | 1010 |
| 67 k&Omega; | 14.5 mA | 971.5 |

These are all consistent with the datasheet's well-known formula
**I_REG (mA) = 1000 / R_PROG (k&Omega;)** (valid range: R_PROG = 2k&Omega; to
67k&Omega;, per the same table's "Charge Impedance Range" row).

For a small wristband LiPo cell, targeting ~100-200mA charge current per the
task brief: solving for R_PROG at 150mA gives R_PROG = 1000/150 = 6.67k&Omega;.
The nearest standard E24 value, **6.8k&Omega;**, gives:

**I_REG = 1000 / 6.8 = 147.1 mA**

-- a sensible ~0.5-0.7C charge rate for a ~200-300mAh wristband cell.

CIN (4.7uF) and COUT (4.7uF) match the datasheet's own page-1 "500mA Li-Ion
Battery Charger" typical application circuit exactly (both shown as 4.7uF
ceramic in that figure) -- not guessed values.

### No power path: charging versus system load (2026-12-23)

The MCP73831 has no power path. The load (U5 LDO, then the DWM3001C and
U6) sits on the same `VBAT` node the charger regulates, and the charger
judges termination on the current it supplies, so a load adds to what it sees
(DS20001984H s4.7). Option AC (Product Identification System) gives IPREG 10 %,
ITERM 7.5 % (5.6-9.4 %) and VPTH 66.5 % of IREG / VREG. At IREG = 147 mA that is
ITERM about 8-14 mA and pre-charge about 11-18 mA (7.5-12.5 %) below
2.79 V. Any load above ITERM while on USB means the cycle never terminates:
D2 stays lit and the cell is held at 4.2 V, and the part has no safety timer.
On a flat cell the charger delivers only ~15 mA in total, less than the 18 mA
the DWM3001C draws in CH5 idle (DWM3001C DS Rev B Table 5), so a firmware that
starts UWB on boot can keep the pack in pre-charge. Firmware must hold the
load low while charging and must not start UWB from a flat cell
(`firmware/firmware-pinout-and-scope.md`). A power-path charger would remove
the constraint; the project has not chosen one.

### C2/C3 capacitor choice (2026-12-23)

C2 and C3 are Murata **GRM188R61C475KE11** (4.7uF, 16V, X5R, 0603, +/-10%).
Source: Murata datasheet "as of Jun.15,2026"; "In Production" per Murata's
product API. They replace the Samsung CL10A475KO8NNNC because that part is
NRND (lifecycle audit; also noted in `regulation_notes.md`). Murata's
GRM188R61C475KAAJ, the first candidate, does not exist in Murata's
catalogue.

- **Voltage rating was never the problem.** The review asked for C2 to get a
  >=16V rating. The Samsung part was already 16V (voltage code "O" = 16V);
  the finding came from `components.csv` not listing a rating. The
  replacement is also 16V, which leaves margin over the 5V `VBUS` rail and over the
  D3 clamp voltage (9.2V max at rated current).
- **DC-bias derating.** Murata's DC-bias data gives about 2.6uF at 5V, roughly
  -48% from nominal. The MCP73831 "4.7uF minimum" therefore has to be read as
  a nominal value, not an effective one. This is a note, not a blocker. The
  2.6uF figure is for 5V (C2 on `VBUS`); C3 sees at most 4.2V, so it should
  derate somewhat less (not looked up). Check charger behavior on the first
  board rather than adding capacitance speculatively.

## TVS and P-MOSFET part selection

- **TVS (D1): onsemi ESD5B5.0ST1G**, SOD-523, 5.0V standoff / 5.8-7.8V
  breakdown / ~9.2V typical clamping @5A, 200mW. Chosen because it's a real,
  specific, widely-stocked part in exactly the "5-6V class" the task calls
  for a single-cell Li-ion/LiPo rail (max charge voltage 4.2V on the "-2"
  MCP73831 variant used here, so 5.0V standoff gives ~0.8V of headroom above
  normal operation while still clamping meaningfully below the FS8205A's 20V
  V_DS rating). It used to double as the VBUS TVS; since 2026-12-23 that role
  (D3) has its own part, below.
- **VBUS TVS (D3): Vishay SMF5V0A-E3-08**, unidirectional, SMF (DO-219AB).
  Vishay DS 85881 Rev 2.4 (04-Jul-2023): VRWM 5V, VBR 6.40-7.1V at 10mA, IR 5uA
  max at 5V, VC 9.2V max at IPP 21.7A, 200W 10/1000us. Review W12 replaced the
  ESD5B5.0ST1G here: that part is ESD-only, and a USB-C `VBUS` pin can see
  hot-plug surge energy. Symbol is `Device:D_Zener` (pin 1 K on `VBUS`, pin 2 A
  on `GND`) because the part is unidirectional. Footprint is KiCad's stock
  `Diode_SMD:D_SOD-123F`; Vishay's recommended land is 1.3 x 1.4mm pads at
  2.9mm pitch against the stock 1.1 x 1.1mm at 2.8mm. That is workable for a
  prototype; make a custom footprint if Vishay's land is wanted. Littelfuse
  SMF5.0A was the first idea but could not be verified (Littelfuse's site
  returned 403, and its IR of ~400uA comes only from unverified search
  excerpts), so it was not used. **Caveat -- VDD overvoltage margin:** VC
  9.2V at rated current, and even VBR max 7.1V, are above the MCP73831 VDD
  absolute maximum of 7.0V (DS20001984H p2). The TVS limits the surge but does
  not guarantee VDD stays below 7.0V at rated surge. A hard guarantee needs a
  series ferrite or resistor ahead of U2, or an input OVP switch. That is an
  open item and is **not drawn**.
- **P-MOSFET (Q1): AOS AO3401A**, SOT-23, -4.0A I_D / -30V V_DS. Explicitly
  in the AO34xx/DMG2305U "family" the task names. Confirmed already present
  in KiCad's own `Transistor_FET.kicad_sym` default library, and confirmed
  its pinout (1=Gate, 2=Source, 3=Drain) against AOS's real datasheet before
  placing it (not just trusting the KiCad library blind).

## PWR_FLAG usage (why 4 of them)

`kicad-cli sch erc`'s `power_pin_not_driven` check requires every
`power_in`-type pin's net to have *some* `power_out`-type pin (or a
`PWR_FLAG`) on it somewhere in the whole hierarchical project. Walking every
`power_in` pin on this sheet:

- **DW01A VCC** (`DW01A_VCC` net) and **DW01A GND** (`CELL_N` net): neither
  node has a genuine `power_out` pin on it (Battery_Cell's own pins are
  `passive`, not `power_out`, in KiCad's real `Device.kicad_sym`) -> flagged
  with `FLG04` and `FLG03` respectively.
- **MCP73831 VSS** (`GND` net): same reasoning -- nothing else on `GND` is
  `power_out` -> `FLG02`.
- **MCP73831 VDD** (`VBUS` net): the USB-C connector's VBUS pins are
  `passive` type, not `power_out` -> `FLG01`.
- **MCP73831 VBAT** (`VBAT` net) *is* `power_out` in the real symbol, so
  `VBAT` already has a legitimate driver and needs no flag.

This was verified empirically, not assumed: `kicad-cli sch erc` was run
against a git-worktree checkout of the sibling wristband-alarm project's
last commit (the actual, real, populated `power.kicad_sch`, not the
currently-blanked working-tree copy of that file -- see caveat below) to
confirm real KiCad 8.0.6 behavior on this exact rule before designing around
it.

**Caveat about the wristband-alarm reference file**: `wristband-alarm/power.kicad_sch`
in its *current working-tree state* is an accidentally-blanked 8-line stub
(compare `git log` there -- the real content is 4393 lines as of the last
commit). This task read the real content via `git show HEAD:power.kicad_sch`
rather than the blanked working copy, and separately ran `kicad-cli sch erc`
against a temporary `git worktree` of that commit (never modifying the
actual wristband-alarm working tree) purely to verify KiCad ERC behavior --
worth flagging in case that blanked file is unintentional and someone
wants to `git checkout` it back.

## Design decisions / open concerns

1. **The UWB/MCU module is *not* placed on this sheet.** It is a multi-pin
   part that logically belongs on a dedicated `radio_mcu` sheet (per root `CONTRIBUTING.md`'s suggested
   breakdown), not a "power_bms" sheet. Per the task's own item 7, this
   sheet instead terminates its output as the `VBAT` global label plus two
   representative bulk/bypass caps (C4 10uF, C5 100nF) -- a stand-in for
   board-level bulk decoupling on the rail leaving this sheet. The module's
   own decoupling (C6/C7 at the DWM3001C's VDD pin 12) is added
   directly on whichever future sheet places those parts, since decoupling
   caps belong physically/schematically adjacent to the IC they serve --
   putting them here with no IC present would be misleading busywork, not
   good practice.
2. **USB-C receptacle (J1) added even though not one of the 7 numbered
   circuit items.** MCP73831's own "complete typical application circuit"
   (task item 5) needs a real VDD source; `components.csv` already sourced
   a USB-C receptacle specifically for this board's charging use case (row
   7), so using it here (rather than leaving VDD on a dangling label with
   no real driver) is the more complete, more correct design. Documented
   here per the task's request to flag and justify this kind of call.
3. **[SUPERSEDED 2026-09-15: STAT now drives charge LED D2 via R10 from
   VBUS, net `CHG_STAT` -- see `libs/components.csv`.]** Originally: **MCP73831
   STAT pin (U2 pin 1) is left with an explicit `no_connect`
   marker**, not wired to a status LED. The task's 7 items don't call for a
   status LED on this sheet, and STAT is a tri-state output that's
   perfectly valid to leave floating (many designs do) -- but per this
   task's own guidance, an intentionally-unused pin gets a `no_connect`
   flag rather than being left dangling.
4. **[SUPERSEDED 2026-12-22: the bootstrap argument below was wrong -- the AO3401A body diode has its anode on the drain, and Q1 was wired backwards. See the update at the top.]** **Q1's gate pull-down (R1) returns to `GND` (post-FET system ground),
   not `CELL_N`.** The task explicitly says "gate tied to system
   ground/return through a resistor" -- and there's a real (if subtle)
   startup bootstrap argument for why this works: before Q1's channel is
   biased on, its own body diode still conducts (Source=CELL_P higher than
   Drain=VBAT) enough leakage current to power up U1/Q2 and establish the
   `GND` node for the first time, after which Q1's gate pull-down sees a
   real low-impedance path and the channel turns fully on. This is a
   standard bootstrap sequence for this style of circuit and is not unique
   to this design.
5. **One remaining ERC warning, accepted as-is (0 errors, 1 warning after
   fixes):** `lib_symbol_issues: Symbol 'AO3401A' has been modified in
   library 'Transistor_FET'`. KiCad's real `Transistor_FET.kicad_sym`
   defines `AO3401A` via `(extends "TP0610T")`. Empirically confirmed (by
   testing several minimal reproduction files, including the sibling
   wristband-alarm project's own real `extends`-based symbol pair) that
   `kicad-cli` resolves `extends` through the *project's own*
   `sym-lib-table`, not the schematic's embedded symbol cache -- and this
   project's `sym-lib-table` intentionally only registers `wristband` and
   `uwb_rescue_locator_shared` (per the task's constraints, it's out of
   scope to add a "Transistor_FET" entry there). Using `extends` as-is would
   make `power_bms.kicad_sch` fail to load entirely for anyone without that
   nickname registered project-locally (confirmed: `kicad-cli` reports
   "Failed to load schematic file" with no further detail, and a parent
   sheet's ERC/BOM/netlist then silently treat the broken child sheet as
   *empty* rather than erroring -- a sharp edge worth knowing about).
   AO3401A is therefore embedded here as a fully self-contained symbol
   (graphics + pins inlined from the real TP0610T base, matching AO3401A's
   real verified pinout) instead. This is a legitimate, documented,
   zero-electrical-impact deviation -- the alternative (letting the whole
   sheet silently fail to load) is strictly worse.

6. **VBUS surge margin vs. U2's 7.0V abs max (review W12) -- OPEN.** See the
   D3 bullet under "TVS and P-MOSFET part selection". No series element or OVP
   switch is on the sheet; decide before fab whether the USB-C input needs one.
7. **Reverse-cell protection is defeated while USB is present (review W13) --
   not fixed in the schematic; ASSEMBLY REQUIREMENT.** Q1 only protects while
   `VBAT` is not otherwise driven. With `VBUS` present the charger holds
   `VBAT` up, so Q1's Vgs is negative regardless of cell polarity and the
   channel is on; a reversed cell is then connected across `VBAT`/`GND` with
   the charger behind it. (This is read from the schematic, not simulated.)
   Mitigation is procedural: use a **keyed battery connector** (the JST-PH
   shroud is keyed, but its wire order is not standardised -- see the
   2026-12-22 note above) and do the **pack polarity check at assembly**
   (DMM against pad 1, square = +) before the first USB connection, on every
   pack, not just the first sample. BT1 must be the protected pouch cell per
   the earlier battery decision, so the pack's own PCM is the only remaining
   protection for a reversed or shorted cell.

## Validation

`kicad-cli sch erc wristband/wristband.kicad_sch` (run from a scratch cwd,
per the environment's convention): **0 errors, 1 warning** (see item 5
above). `kicad-cli sch export bom` correctly lists all 18 real components
placed on this sheet with correct values/footprints; the 4 `PWR_FLAG`
symbols are correctly excluded from BOM/board (`in_bom no` / `on_board no`).
