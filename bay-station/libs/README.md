# Bay-station-only libraries

Symbols/footprints used **only** on the bay station board. If a part is also
used on the wristband it belongs in `../../shared/` instead -- though as of
2026-09-19 nothing is actually shared between the boards any more, so in
practice every bay-station part lives here or in a KiCad default library.
See `../../shared/README.md`.

See `components.csv` for the full part-by-part mapping (part -> symbol ->
footprint -> datasheet URL -> verification notes).

## What's in here

```
bay_station.kicad_sym   # 22 symbols: 16 hand-authored parts (DW3210, BT840, nRF9151, BGA525N6,
                        #   TPS7A0228PDBVR, eSIM_MFF2, TPS63802, LMK1C1104PW, TG2520CEN, IIS2MDC,
                        #   IIS2DLPC, CSD87503Q3E, 2N7002L, and 2026-12-24 QM14070, QM14068,
                        #   TPS7A0218PDBVR) + 6 non-part symbols (ORIENTATION_MARK,
                        #   Local_Power, and the power symbols +VSYS, +VBAT_LTE, +5V_IN, VBATT_PROT --
                        #   none of the four is placed on any sheet now; left in the library)
bay_station.pretty/     # 15 footprints: 3 pinless OrientationMark_* silkscreen glyphs (added by
                        #   scripts/layout/build_orientation_marks.py; see docs/silkscreen-notes.md) and
                        #   12 parts, of which 2 are still *_PLACEHOLDER (Qorvo DW3210, Linx SMA edge launch). Built from vendor files 2026-11-18:
                        #   Nordic_nRF9151_LGA-113 (Nordic DK PcbDoc), Fanstel_BT840_Module
                        #   (Fanstel BT840.lbr), TI_DLA0010A (TI rendered land-pattern page);
                        #   also Infineon_TSNP-6-2 (BGA525N6, same land as the BGA524N6), Murata_BLM03PG_0201,
                        #   eSIM_MFF2 (Infineon OC2550 datasheet Fig 3) and, 2026-12-23,
                        #   TI_DTD0008A_VSON-8_3.3x3.3mm_P0.65mm_DualCommonSource (CSD87503Q3E,
                        #   TI SLPS661 s7.2, see below); 2026-12-24 Qorvo_QM14070_LGA-12-1EP_1.4x1.4mm
                        #   and Qorvo_QM14068_LGA-9_1.0x1.2mm (Qorvo recommended land patterns, see below)
sym-lib-table           # project-local library registration (symbols) -- not touched here
fp-lib-table            # project-local library registration (footprints) -- not touched here
components.csv          # BOM -> symbol/footprint mapping + verification notes
```

Everything else this board needs -- the BQ25798 charger (KiCad's own
`Battery_Management:BQ25798` symbol and `Package_DFN_QFN:Texas_RQM0029A_VQFN-29_4x4mm_P0.4mm`
footprint), the DC barrel jack, USB-C receptacle, pack and NTC connectors, TVS diodes, LEDs, and
passives -- matched something already in KiCad's own bundled default libraries, so nothing extra for
those was added here. See `components.csv` for exactly which `library:part` to use for each, and the
"What I found" table below for the verification details.

## Fix applied to the library file wrapper (inherited from before this task)

`bay_station.kicad_sym` started out as an empty stub using `(kicad_sym ...)`
as the root element, which is **not valid** -- real KiCad 8 symbol libraries
use `(kicad_symbol_lib ...)`. This was already corrected before this task
started (the sibling wristband project's `README.md` flagged the same bug
and fixed it there too); confirmed still correct here via
`kicad-cli sym upgrade` (see Validation below).

## Verification pass (done against real datasheets, not just search snippets)

Every part below was checked against a primary-source datasheet PDF --
downloaded and read directly (pin tables/diagrams), not taken from
search-result summaries or secondary "pinout" blog pages.

| Part | What I found | What I did |
|---|---|---|
| **ESP32-S3-WROOM-1** *(historical -- superseded by the Fanstel BT840, see `../../docs/decisions.md`)* | Went in assuming a 44-pin module per the task brief. The real Espressif datasheet v1.8 (Table 3-1, Section 3 "Pin Definitions") says the module has **41 pins**, and KiCad's own bundled `RF_Module:ESP32-S3-WROOM-1` symbol already matches all 41 pin names/numbers exactly, including the two footnoted Octal-PSRAM-shared pins and both GND/EPAD pins. | Reused KiCad's default symbol + footprint unmodified after the full pin-by-pin check. Chose the plain (non-`-U`) on-board-antenna variant over `ESP32-S3-WROOM-1U` since the bay station is a fixed unit with room for the on-board PCB antenna and no need for an external one. |
| **BQ25798** (2026-12-23) | KiCad's `Battery_Management:BQ25798` symbol and `Texas_RQM0029A` footprint (QFN-29 RQM) match SLUSDV2C (May 2020, rev June 2026). | Reused as-is. The drawn circuit was diffed against the exported netlist pin by pin. **3D model not installed.** The datasheet's instruction for unused D+/D- was not found, so they are NC. |
| **CSD87503Q3E** (2026-12-23) | TI SLPS661 (Sept 2017): dual N-channel common-source, pins 1 G1, 2/4 common source, 3 G2, 5/6 D2, 7/8 D1. KiCad's stock `VSON-8_3.3x3.3mm_P0.65mm_NexFET` merges pins 5-8 into one pad, shorting the two drains. | Hand-authored the `CSD87503Q3E` symbol and the `TI_DTD0008A_VSON-8_3.3x3.3mm_P0.65mm_DualCommonSource` footprint (see below). **Footprint to be confirmed against TI's recommended land pattern before fab.** |
| **2N7002L** (2026-12-23) | onsemi 2N7002L/D Rev 11, SOT-23 style 21: 1 G, 2 S, 3 D. | Flattened (no `extends`) copy of the KiCad symbol in this library as `2N7002L`, footprint `Package_TO_SOT_SMD:SOT-23`. |


## Custom footprint to confirm: CSD87503Q3E (2026-12-23)

`TI_DTD0008A_VSON-8_3.3x3.3mm_P0.65mm_DualCommonSource` was built from TI SLPS661 s7.2 "Recommended
PCB Pattern", read from the rendered page: pin lands 0.63 x 0.30 mm on rows 3.07 mm apart at 0.65 mm
pitch, exposed pads 9 and 10 each 2.09 x 1.18 mm (each continuous with the right-hand pin lands:
pad 9 with pins 7/8 = Drain 1, pad 10 with pins 5/6 = Drain 2), paste 1.86 x 1.06 mm on pads 9/10
(s7.3). SLPS661 Table 1 does not name pads 9/10 in words, so the drain assignment comes from the
drawing. It was not compared with a second TI artifact, so check it against TI's land pattern
before sending the board to fab (`../../docs/decisions.md`, Open).

## Qorvo QM14070 / QM14068 footprints (2026-12-24)

Built from each datasheet's "Recommended Land Pattern" and "Recommended Land Pattern Mask" drawings:
QM14070 DS Rev G p.10-11 (12 perimeter pads 0.17 mm square at +/-0.51 / +/-0.17 mm, centre pad
0.51 mm square = pin 13 GND; mask 0.27 / 0.61 mm) and QM14068 DS Rev L s15 (3 x 3 grid, 0.45 x
0.365 mm pitch, pads 0.20 x 0.17 mm, pad 1 chamfered; mask 0.30 x 0.27 mm). Pin numbering is the PCB
top view, checked against each pin table. Two things to settle with the fab: Qorvo's mask webs are
only 0.07-0.095 mm (expect them to be ganged), and neither datasheet gives a paste aperture (1:1 with
copper here). The symbols QM14070 / QM14068 follow the same pin tables (the LNA's RF pins are named
OUT/IN to keep the symbol readable); TPS7A0218PDBVR is a copy of the TPS7A0228 symbol (same DBV
pinout, SBVS277C Table 5-1). Detail: `../uwb_frontend_notes.md`.

## Confidence summary

| Status | Parts |
|---|---|
| **Hand-authored 2026-12-23, pinout from the datasheet, footprint still to confirm** | `CSD87503Q3E` (SLPS661 Table 1) with its custom `TI_DTD0008A_..._DualCommonSource` footprint; `2N7002L` (onsemi Rev 11, a flattened copy of KiCad's symbol) |
| **Reused unmodified from KiCad's own default libraries, pinout checked against the real datasheet** | ~~`ESP32-S3-WROOM-1`~~ (superseded by BT840), `BQ25798` (symbol and RQM0029A footprint; 3D model missing) |
| **Reused unmodified from KiCad's own default libraries (generic parts, not IC-pinout-sensitive)** | `Barrel_Jack` + CUI PJ-063AH footprint, `USB_C_Receptacle_PowerOnly_6P` + GCT USB4125 footprint, `D_Zener` (used as the SMAJ15A TVS) + SMA, `Conn_01x04` + Molex Mini-Fit Jr 5566-04A (**pin numbering unverified**), `Conn_01x02` + JST-PH, `LED` + 0805, `R`/`C`/`Thermistor_NTC` |
| **Hand-authored 2026-09-19, all pins from the real datasheet via `pdftotext -raw`** | `DW3210` (40 pins, DW3000 Datasheet v1.3 Table 2 -- NOTE `-layout` mangles that table), `BT840` (65 pins, Fanstel Ver 1.15 Pin Function table) |
| **Symbols authored 2026-11-18 for the sensor re-pick** | `IIS2MDC` (12 pins, derived from KiCad's stock `Sensor_Magnetic:LIS2MDL`; pinout read against ST DocID030986 Rev 1 Table 2) and `IIS2DLPC` (12 pins, ST DocID031788 Rev 4 Table 2 and the rendered Figure 2). Both use KiCad's stock `Package_LGA:LGA-12_2x2mm_P0.5mm`; pad numbering and pitch match ST's bottom view, pad size is KiCad's generic one and ST's land pattern was not read |
| **Footprints built from vendor files, 2026-11-18** | `Fanstel_BT840_Module_14x16mm_16Cast_49LGA`, `Nordic_nRF9151_LGA-113_12.1x11.1mm_P0.5mm`, `TI_DLA0010A_VSON-HR-10_2x3mm_P0.5mm` -- see the next section |
| **Footprint from the vendor datasheet, 2026-12-23** | `Epson_TG2520CEN_2.5x2.0mm` (U30 TCXO): pads 0.8 x 1.0 mm at 2.1 x 1.4 mm pitch from Epson TG3225_2520CEN_EN Ver 2.00 s3-2-2 "Soldering pattern" (an example pattern); pin 1 is N.C. on the TCXO type. Includes a rule area forbidding tracks and vias on all copper layers under the body (Epson usage note 10). Not cross-checked against a second artifact |
| **Footprints still open** | `DW3210` uses `Qorvo_DW3210_QFN-40_5x5mm_P0.4mm_NoEP_PLACEHOLDER` (no exposed pad, DW3000 DS v1.1 Fig. 38; terminal pads are KiCad's generic QFN-40 values, not Qorvo's). FB1-FB4 use stock `Inductor_SMD:L_0201_0603Metric`; Murata's BLM03PG land table was not obtainable |

## Footprints built from vendor files (2026-11-18)

Rule: pad geometry only from a file the vendor publishes, confirmed against a
second artifact. SnapEDA / SnapMagic / Ultra Librarian / Flux were not used.
All three load in `pcbnew.FootprintLoad` and their pad names equal the symbol
pin numbers exactly (checked programmatically). Full reasoning is in
`../../docs/decisions.md`, Resolved, "Footprints from vendor sources".

| Footprint | Source | Cross-check |
|---|---|---|
| `Nordic_nRF9151_LGA-113_12.1x11.1mm_P0.5mm` | Nordic *nRF9151 DK Hardware files 1_0_0* (nordicsemi.com > nRF9151-DK > Download): `PCA10171.../Altium Designer files/400797.PcbDoc`, component `LGA50P1210X1110X130-113N` (M1), 270 degree placement undone | All 113 pad positions and sizes match flashes in the same ZIP's `400797.GTL` top-copper Gerber. GND/RSVD pad classes agree with the symbol. **Not compared with the PS land-pattern figure** (PDF unobtainable). Mask/paste not in the source. |
| `Fanstel_BT840_Module_14x16mm_16Cast_49LGA` | Fanstel `BT840.lbr` (Eagle), package `BT840`, 65 SMD pads, from fanstel.com/download-document | Reproduces the datasheet Ver 1.15 pp. 9-10 drawing dimensions (1.10 / 1.50 / 1.20 mm pitches, 3.625 / 2.25 mm F0-F3, 0.6 mm round pads, F6 square). Eagle names `P$A5` renamed to `A5`. |
| `TI_DLA0010A_VSON-HR-10_2x3mm_P0.5mm` | TI SLVSEU9D drawing 4223750/D "Example Board Layout" and "Example Stencil Design", read from the rendered PDF pages (the text layer drops the dimension leaders -- that is why the earlier version was an estimate) | Pin 8 is a 1.3 x 0.25 mm land with two 0.55 mm paste apertures; pins 1-5 0.6 x 0.25, pins 6/7/9/10 0.9 x 0.25. |

Not a footprint, but a lead: the nRF9151 DK ZIP also contains the DK's
unpopulated MFF2 eSIM footprint, which could replace `eSIM_MFF2_PLACEHOLDER`.

## Validation

- `bay_station.kicad_sym`: validated with
  `kicad-cli sym upgrade bay_station.kicad_sym -o <scratch-output>` from a
  scratch working directory (never inside a git repo, per project
  convention) -- printed `Symbol library was not updated`, confirming the
  file parsed successfully as a current-format (20231120) KiCad 8 symbol
  library.
- `RF_Module:ESP32-S3-WROOM-1` (historical, superseded by the BT840) was smoke-tested with
  `pcbnew.FootprintLoad()` directly from KiCad's own bundled footprint library as an extra sanity
  check beyond just trusting the defaults; it loaded (62 pads).

## How to add this to your KiCad project

This is already wired up via this project's own `sym-lib-table` /
`fp-lib-table` (using `${KIPRJMOD}`-relative paths, so it works after
`git clone` on macOS or Windows without editing). If you're copying just
this folder into a different project, register `bay_station.kicad_sym` and
`bay_station.pretty/` the same way the sibling wristband project's `libs/`
folder documents.

## Licensing note

Parts reused from KiCad's official symbol/footprint libraries are CC-BY-SA
4.0; attribution: KiCad Contributors,
https://gitlab.com/kicad/libraries/kicad-symbols and kicad-footprints.
