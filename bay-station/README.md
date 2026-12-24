# Bay Station

Repository index: [`../PROJECT_MAP.md`](../PROJECT_MAP.md). Controller pin and firmware inventory: [`../firmware/firmware-pinout-and-scope.md`](../firmware/firmware-pinout-and-scope.md). The authoritative nRF9151 pin table is below in `connectivity_notes.md`, section 2.

The fixed reference station. Open `bay-station.kicad_pro` in KiCad.

## Scope

- **UWB anchors**: four DW3210 transceivers, all on this PCB sharing one
  38.4 MHz TCXO, in two distinct roles -- one **center** anchor (A0) that
  does two-way ranging with the wristband, and three **outer** anchors that
  measure TDoA against it. Range plus direction gives a 3D fix. The four
  **antennas** are remote, on ~1-2 m SMA coax runs to a rigid frame. Read
  `../docs/positioning.md` before touching anything in the anchor, clock,
  coax, or connector path.
- **Host MCU + links**: Nordic **nRF9151** SiP (U20, resolved 2026-11-17)
  -- drives the four DW3210s, reads the sensors, and has an LTE-M modem and
  GNSS built in. It has no Bluetooth, so the Fanstel **BT840** (U3,
  nRF52840) stays as a **UART BLE bridge** to a nearby laptop, which remains
  the primary link; LTE-M is optional (the station must work with no SIM).
  See `../docs/decisions.md`, "nRF9151 host redesign".
- **Georeferencing**: nRF9151 GNSS for position, IIS2MDC + IIS2DLPC for heading
  and tilt (`orientation.kicad_sch`).
- **BMS**: optimized for longevity rather than size, since this board isn't
  worn (contrast with the wristband's compromise-heavy BMS).

Target performance: **10-30 cm at ~10 m, on Channel 5 (6489.6 MHz)**.

> **Every sheet is wired against `../docs/net-contract.md`; the footprints are
> placed (placement v2, 2026-12-24, no outline yet) but nothing is routed
> (`../docs/layout-notes.md`), and the board is not fab-ready.** The nRF9151, BT840 and TPS63802
> footprints now come from vendor files (2026-11-18; `libs/README.md`). Still
> blocking fab: the SMA-launch and DNP eSIM footprints are
> placeholders, the J500 pack connector's pin numbering and the custom CSD87503Q3E footprint are unverified, FB1-FB4's land pattern is unverified, and all Nordic facts
> were read from Nordic's HTML pages, not the PDFs. Full list:
> `../docs/decisions.md`, Open.
>
> **Array calibration is a deliverable, not a bring-up nicety** -- the design
> does not meet its accuracy target without it. See `../docs/decisions.md`.

## Status

Ten hierarchical sheets, all registered in `bay-station.kicad_pro`'s
`sheets` list and wired into `bay-station.kicad_sch` as sheet symbols. Each
sheet's detail, citations and bring-up tests live in its `*_notes.md`; this
table is the summary. Pins are assigned in one place:
`connectivity_notes.md` section 2.

The top sheet shows how the sheets connect: every cross-sheet signal is a port on its sheet box
(arrow = direction seen from that sheet) and the wires between boxes are the real connections.
Test Points taps nets by label rather than by wire; power rails stay power symbols. Net names are
unchanged from `../docs/net-contract.md` (2026-12-23).

| Sheet | Status | Contents | Notes |
|---|---|---|---|
| `power_bms` | **Wired** (BQ25798 drawn 2026-12-23) | Barrel jack + USB-C in -> CSD87503Q3E ACFETs -> `+VBUS_CHG` -> BQ25798 -> `+VSYS`; pack on J500 (`+VBAT`, I2C to the pack's BQ27742); NTC on J501 -> `CHG_TS`; `CHG_INT` to P0.27, `CHG_EN` from P0.24 (charging off until firmware enables) | `power_bms_notes.md` |
| `regulation` | **Wired** | U8 TPS62A02 -> `+3V3`; U40 TPS63802 buck-boost -> `+VBAT_LTE` 3.59 V (nRF9151 VDD); `+3V3` sequenced >= 6 ms after it; UVLO 2.91 V; R300/R302 PPK2 break links | `regulation_notes.md` |
| `connectivity` | **Wired** | U20 nRF9151 + HDG decoupling; LTE (J10) and GNSS (J11, BGA524N6 LNA) on u.FL; nano-SIM + DNP eSIM; U3 BT840 bridge; I2C pull-ups R37/R38 3.3k, R39 2.2k | `connectivity_notes.md` |
| `uwb_array` | **Wired** | 4x DW3210 (U4 = A0 center, U5-U7 = A1-A3 outer), Fig 32 decoupling, per-anchor 0R links, SPI-mode-0 straps, pi-match pads, SMA J20-J23 with TPD1E0B04 RF ESD diodes D20-D23 and Hirose MS-156C3 RF test switches J24-J27, per-anchor VDD2b banks C216-C227, XTO caps C28-C31, DNP A0 fallback crystal; GPIO4/5/6 to the front end | `uwb_array_notes.md` |
| `uwb_frontend` (x4) | **Wired** 2026-12-24; on the PCB, not yet placed | One sheet used four times (A0-A3 Front End, pages 12-15): QM14070 PA + QM14068 LNA with bypass, EXTPA/EXTRXE control through 12k/15k dividers, TPS7A0218 1.8 V LDO, U80-U91, R600-R635, C600-C637 | `uwb_frontend_notes.md` |
| `clock_dist` | **Wired** | Epson TG2520CEN TCXO -> LMK1C1104 -> 22R -> 2200 pF -> `UWB_CLK0..3`; no `TCXO_EN` | `clock_dist_notes.md` |
| `orientation` (was `gnss`) | **Wired** | IIS2MDC (U10, 0x1E) + IIS2DLPC (U11, 0x19) on `+3V3_SNS`; MAX-M10S removed | sheet notes; `components.csv` |
| `indicators` | **Wired** | D5 (`CHG_STAT`, BQ25798 STAT, from `+VSYS`), D7 `LED_SYS`, D400 `LED_LTE`, D401 `LED_LINK` | `../docs/decisions.md`, LED drive rails |
| `programming_debug` | **Wired** | J3 nRF9151 SWD, J32 BT840 SWD, DNP Tag-Connect J34/J35, J33 debug UART, SW2/SW11 resets, SW12 `BTN_USER` | `programming_debug_notes.md` |
| `testpoints` | **Wired** | 62 pads project-wide (cut from 127 on 2026-11-18: 42 on this sheet, the other 20 local to regulation 8, connectivity 5, power_bms 3, clock_dist 3, orientation 1): rails incl. far ends, shared SPI, per-anchor CSn/IRQ, interrupts, resets, 7 GND springs; clock pads TP5/TP6 behind DNP 0R. Labels and function groups: `../scripts/layout/testpoint_labels.json` | `../docs/verification-plan.md`, Test-point index and "Cut pads and why" |
| `mechanical` | Placement only | H1-H4 (M3, NPTH), FID1-FID3 | grounding the holes is Open |

**ERC, checked 2026-12-21:** 0 errors and 7 pre-existing library-symbol
mismatch warnings. Power-symbol cleanup preserves all 335 net names,
component-pin memberships and net classes. This is not schematic sign-off;
see `../docs/schematic-review.md` for open design checks and the DRC limitation.

### The PCB

`bay-station.kicad_pcb` carries a **6-layer controlled-impedance stackup**
(F.Cu 35um / 7628 prepreg 210.4um / In1 GND / core 400um / In2 signal + GND
island under each DW3210 / prepreg 202.8um / In3 signal + power / core 400um /
In4 GND / prepreg 210.4um / B.Cu, 1.554mm), set by `scripts/layout/apply_stackup.py`
from `stackup.py`; it keeps the DW3000 Section 7.3 ground rule. The build and Dk are
from JLCPCB's impedance page and are not verified with the fab (`docs/routing-plan.md`
section 1 and 9). (Until 2026-11-23 it was the 4-layer 1.048mm stack of Figure 35.) The rest of Section 7.3 -- 50 ohm RF1/RF2,
ground cutouts under each DW3210, group separation -- is written as a note
on the board's `Cmts.User` layer, where layout will actually see it.

The dielectric numbers (er 4.5, tan d 0.02) are KiCad's FR4 defaults, not
datasheet values. Controlled impedance means the fab's stackup wins.

The PCB was updated from the schematic on 2026-12-23 (schematic parity 0).

**Placement only (v2, 2026-12-24).** All 391 footprints are placed by
`../scripts/layout/place_v2.py` inside 115.5 x 82.2 mm, with a fanout/rework ring around every IC,
4 M3 holes at the corners and 3 fiducials; the 61 test pads are on the bottom. There is no outline
yet (drawn once the placement is accepted), and no tracks, vias or copper zones. Rules, the clock
and RF numbers, and the unverified assumptions (SMA edge launch, connector mating faces, BT840
antenna side) are in `../docs/layout-notes.md`.

Every part now has a footprint (U3, U20, U40 and FB1-FB4 were assigned
2026-11-18). Placeholders that must be replaced before fab: **J20-J23** (SMA launch, needs EM simulation), **U23** (DNP eSIM).
Real but unverified: the Molex J500 and CSD87503Q3E footprints. FB1-FB4 use stock 0201 pads pending Murata's land table.
See `../docs/decisions.md`.

### Sheet detail

Moved into the per-sheet notes files listed in the Status table, which are
kept current with each change; the earlier prose summaries here had gone
stale (they still described the BT840 as host). Two pieces of history worth
keeping in view:

- `programming_debug` was rebuilt for Nordic on 2026-09-19, deleting the
  ESP32-S3 boot straps, EN RC, BOOT button and the data USB-C -- which is why
  the board has a single, power-only USB-C (`J2`).
- `uwb_array` kept R10-R17 (GPIO5/6 SPI-mode straps) and R25-R28 (IRQ
  pull-downs, Qorvo Figure 11) through the module-to-IC move, because both
  are DW3000-core requirements; the module-era C8-C19 were deleted.

### Next up

1. **Replace the nRF9151 footprint** with Nordic's real land pattern and
   re-verify the Nordic facts against the PDFs.
2. **Import the BT840 footprint**; resolve U40, FB1-FB4 and SMA
   footprints; design the SMA launch.
3. **Re-run whole-project ERC** on the merged branch and record it above.
4. Placement v2 done 2026-12-24 (`../docs/layout-notes.md`); next: accept it, draw the outline,
   then routing, the 50 ohm launch design and the equal-length clock meanders.
5. Work through the Open items in `../docs/decisions.md` -- TCXO
   phase noise, GNSS pre-filter, cable loss, array
   calibration. (No FCC/CE work: university prototype, not certified.)

## Libraries

- `libs/` -- bay-station-only symbols/footprints
- `../shared/` -- parts used on both boards (registered via
  `fp-lib-table`/`sym-lib-table`)
