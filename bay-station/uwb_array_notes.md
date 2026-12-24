# uwb_array.kicad_sch -- notes

Four Qorvo DW3210 (QFN40, non-PDoA) on one board, one shared clock, four
remote antennas on coax. **U4 = A0 is the CENTER anchor** (two-way ranging
with the tag, gives range). **U5-U7 = A1-A3 are the OUTER anchors** (TDoA
against A0 on the same tag frame, gives direction). Index `n` means anchor
`An` everywhere: `UWB_CSn_N`, `UWB_IRQn`, `UWB_CLKn`, `J2n`, `+3V3_An`.

Sources, all read from the PDF this pass unless stated:

- **DS v1.1** = Decawave/Qorvo *DW3000 Datasheet* Version 1.1 (2020), local
  copy. Pin table read with `pdftotext -raw` (Table 2); numeric tables with
  `-layout`; Figure 32 read by rendering page 43.
- **v1.3** of the same datasheet is what `docs/positioning.md` cites. It
  could not be re-downloaded this session (qorvo.com returned HTTP 429), so
  the one v1.3-only fact used here -- XTO "Requires 1pF to the ground, only
  if external clock is used" -- is carried over from positioning.md, not
  re-verified. v1.1's XTO row just says "Reference crystal output."
- The **DW3000 User Manual** was not obtained (Qorvo download rate-limited;
  no manufacturer mirror found). It is the source for SYNC/OSTR.

Sheet is now A2 so the four anchor blocks sit side by side and are drawn
identically.

## Pin-by-pin

| Pin | Name | Connection | Why / source |
|---|---|---|---|
| 1 | IRQ | 100k to GND (R25-R28) + 0R (R208-R211) -> `UWB_IRQn` | DS v1.1 Table 2: floats in SLEEP/DEEPSLEEP, "100kΩ recommended" pull-down. Active high by default. |
| 2 | GPIO6/SPIPHA/EXTRXE | 10k to GND (R11/13/15/17); `An_GPIO6` -> Front End LNA VCTRL divider | SPI mode strap, see below; after reset, EXTRXE turns the LNA on in RX (`uwb_frontend_notes.md`) |
| 5 | GPIO5/SPIPOL/EXTTXE | 10k to GND (R10/12/14/16); `An_GPIO5` -> Front End (DNP R6x2 only) | SPI mode strap; spare EXTTXE path to the PA AGC |
| 8 | GPIO4/EXTPA | `An_GPIO4` -> Front End PA AGC divider | EXTPA turns the PA on during TX (2026-12-24) |
| 3,4,6,7 | GPIO0-3 | no-connect (test pads TP5xx deleted 2026-11-18) | Spare; configurable as RXOK/SFD/RX/TX strobes. DS Table 2 note 2: not for driving LEDs. DS s4.9.5 says only that the pull-downs are *software controllable*; it does not say they are on by default (the hardware pull-down is stated only for GPIO5/6 and GPIO7/SYNC). Firmware enables the internal pull-downs at init (firmware-pinout-and-scope.md); add DNP 100k pads only if that proves insufficient. |
| 9 | GPIO7/SYNC | DNP 0R (R216-R219) -> `UWB_SYNC` | See SYNC below. "This pin is internally pulled down." |
| 13 | RF2 | 49R9 to GND (R33-R36) | Non-PDoA: "should be grounded with 50 Ω. A 50 Ω PCB trace ... is also required" (Table 2; Fig 32 DW3110 inset R1 49R9). |
| 18 | RF1 | RF chain, below | "50 Ω single ended ... A 2pF is required on the pin." |
| 21 | XTI | `UWB_CLKn` (2200pF AC cap on clock_dist) | Table 10 external reference; "external reference overdrive pin" (Table 2). |
| 22 | XTO | 1pF to GND (C28-C31) | v1.3 pin table (see above; v1.3 is not in the datasheets folder). Moved from clock_dist to this sheet so it sits at the pin. |
| 23/26/29 | VDD2b / VDD3 / VDD1 | `+3V3_An` | 3.3V is inside all three ranges (Table 4). VDD2b (pin 23) has its own 10 uF / 100 nF / 4.7 nF bank per anchor, see Power. |
| 28 | VDD2a | FB1-FB4 from `+3V3_An` | "F-15 requires isolation with a ferrite from B-15" (Table 2); Fig 32 FB1 = BLM03PG330SN1D. Footprint `bay_station:Murata_BLM03PG_0201`, pads from Murata JENF243A-0020AC-01 s10-1 (the footprint's own description; 750 mA at 85 °C, far above the 23-29 mA of DS Table 5). |
| 27 | VTX_D | 220nF to GND (C45/53/61/69) | Decoupling only (Fig 32 C9). |
| 38 | VIO_D | 100nF to GND (C46/54/62/70) | Decoupling only (Fig 32 C21). |
| 31 | EXTON | no-connect | Output; nothing on this board needs it (test pad deleted 2026-11-18). |
| 32 | WAKEUP | shared `UWB_WAKEUP`, 100k pull-down R224 | Active high; "should be connected to ground if not used". Pull-down keeps it low while the host pin is Hi-Z. |
| 33 | RSTn | 0R (R212-R215) -> shared `UWB_RST_N` | "May be pulled low by external open drain driver ... Must not be pulled high by external source." No pull-up anywhere. |
| 34-36 | SPICLK/MOSI/MISO | shared `UWB_SCK/MOSI/MISO` | |
| 37 | SPICSn | 0R (R204-R207) -> `UWB_CSn_N` | Internal pull-up (s4.9.5): an opened link leaves the anchor deselected. |
| 10-12,14-17,19,20,24,25,30,39,40 | GND/VSS* | GND | |

Symbol change: **SPIMISO retyped `output` -> `tri_state`** in both the
embedded and library DW3210. Four push-pull outputs on one net is an ERC
error, and it is also wrong: Table 19 t6 is "SPICSn deasserted high to CDO
tristate".

## SPI mode (R10-R17)

DS v1.1 s4.9.3 / Table 20: GPIO5 = SPIPOL, GPIO6 = SPIPHA, sampled at power-up
(Fig 21 "Sample GPIOs 5&6 to set SPI mode"). 0/0 = mode 0. The pins are
"internally pulled low to configure a default SPI mode 0"; any other mode
needs a pull-up of at most 10k to VIO_D. R10-R17 are 10k **pull-downs**, so
they select **mode 0** and only make it deterministic.

**Firmware must run the anchor bus in SPI mode 0 (CPOL=0, CPHA=0).** Limit:
36 MHz in mode 0, 20 MHz in CRC mode (Table 19). The host is the limit
instead: every nRF9151 SPIM instance caps at 8 MHz (`connectivity_notes.md`
section 2, from the nrfx MDK).

## Power

"Lowest BOM" scheme of Fig 32: VDD1, VDD2 and VDD3 all from one 3.3V supply.
Per anchor: `+3V3` -> **R200-R203 0R** -> `+3V3_An`. That 0R is the
current-measure break point and the way to isolate a dead anchor. Decoupling
values are the ones already placed from Fig 32; each cap now has a
`Placement` field naming its pin, because VDD1, VDD2b and VDD3 share a net
here and the schematic cannot show that on its own. C72-C74 (Fig 32
C6/C7/C8) are the shared bank at the array entry.

**VDD2b (pin 23) gets its own Fig 32 C6/C7/C8 set per anchor** (design
review W3, 2026-12-23): 10 uF / 100 nF / 4.7 nF 0603 on `+3V3_An`, "A<n> VDD2b,
pin 23 (DS Fig 32)", beside each anchor's existing VDD decoupling column. Source:
DW3000 DS v1.1 Fig 32 C6/C7/C8, which places them at pin 23; the shared bank at
the array entry is not at any anchor's pin. MPNs are blank, like the other
anchor decoupling caps.

| Anchor | 10 uF | 100 nF | 4.7 nF |
|---|---|---|---|
| A0 (`+3V3_A0`) | C216 | C217 | C218 |
| A1 (`+3V3_A1`) | C219 | C220 | C221 |
| A2 (`+3V3_A2`) | C222 | C223 | C224 |
| A3 (`+3V3_A3`) | C225 | C226 | C227 |

Layout requirement: all three must sit at pin 23, smallest value nearest the
pin. The schematic cannot enforce that, and the PCB is hand-routed, so check
it in the placement review.

DS v1.1 s6: VDD2a/b and VDD3 must be stable within 10 ms of VDD1. On one
rail this is automatic.

## RF front end (per anchor, identical)

```
RF1 --[C47 2.0pF]--+--[R220 0R]--[A0 Front End]--[J24 MS-156C3]--+-- J20 SMA
                 C200 DNP        QM14070 PA      test switch    D20 TPD1E0B04
                   |             QM14068 LNA   (C = chip side,     |
                  GND           (2026-12-24)    A = SMA side)     GND
```

Per anchor the switch is J24 (A0), J25 (A1), J26 (A2), J27 (A3), between
the front end and the D20-D23 / SMA J20-J23 side. The front end
(`uwb_frontend.kicad_sch`, one sheet used four times) sits between R220-R223
(`An_RF_DW`) and the switch C terminal (`An_RF_ANT`), driven by GPIO4 (PA)
and GPIO6 (LNA); its chain, control, power and calibration are in
`uwb_frontend_notes.md`. It adds about 1.7 dB in each direction when both
parts are in bypass, +14.2 dB on TX in PA mode and +15 dB on RX with the LNA on.

- **Single-ended 50 Ω, no balun** (Table 2). No filter: the Fig 32 note says a
  BPF "may be required for certification in some regions that mandate
  conducted testing", which does not apply to this prototype; APS304 also
  calls the BPF ahead of the LNA optional (user decision 2026-12-24, no BPF).
- The 2.0pF is part of Qorvo's simulated line ("C2 and C3 are not only a DC
  blocking capacitor ... this capacitance value was chosen as the result of
  the simulation"). Do not change it.
- **ESD (design review W4, 2026-12-23):** Qorvo's Fig 32 shows none, but
  the SMA ports go to antennas on 1-2 m coax in an outdoor deployment, so each
  connector side now has a fitted (not DNP) **TI TPD1E0B04DPYR** from the
  J20-J23 centre pin to GND: **D20 at J20, D21 at J21, D22 at J22, D23 at
  J23** (`Device:D_TVS`, bidirectional; footprint
  `Package_SON:Texas_DPY0002A_0.6x1mm_P0.65mm`, same as D100/D101). They took
  the place of the DNP connector-side shunt pads C201/C203/C205/C207, which
  were **removed**. TI SLVSDG9C: CL 0.15 pF typ, "-3 dB bandwidth > 30 GHz",
  IEC 61000-4-2 +/-8 kV contact / +/-9 kV air, VRWM +/-3.6 V. At CH5 that
  capacitance is about |Gamma| 0.15 at 6.5 GHz and ~0.1 dB mismatch loss
  (**estimate** from the 0.15 pF figure, not measured; the capacitance at
  6.5 GHz was not read from the curves). The chip-side DNP shunt pads
  C200/C202/C204/C206 remain for tuning. Same part on all four, so the
  four paths stay identical. The RF net at each SMA was renamed by KiCad from
  `Net-(J2x-In)` to `Net-(D2x-A2)`; netclass pattern `Net-(D2?-*)` -> RF50
  was added to `bay-station.kicad_pro`. KiCad netclass patterns are
  **wildcards, not regex**, so `?` and `*` are what make that pattern work.
  The old `Net-(J2?-In)` pattern now matches nothing and was left in place
  harmlessly. PCB: not yet updated, run Update PCB from Schematic, then place each
  D2x on the J2x centre-pin side of R220 and re-check the RF50 stub length.
- **0402 on the RF path**, not the repo's 0603: the small
  size keeps the stub and pad step short, but it does not match the track.
  The adopted stackup (F.Cu to
  In1 0.2104 mm, Dk 4.4) gives a **0.35 mm** 50 Ω track (`docs/decisions.md`,
  "50 ohm line"; RF50 netclass in `bay-station.kicad_pro`), so each 0402 pad
  is about 0.15 mm wider than the line it sits in. DS v1.1 s7.3 wants
  components "embedded into the track (have the same width)", so there is a
  small step at every C47/C55/C63/C71 and R220-R223 pad. Its effect at CH5
  has not been simulated or measured. Either narrow the pad width on those
  parts with a project footprint copy at layout, or accept the step and let the
  per-anchor VNA check (`docs/verification-plan.md`, Stage 5) decide. (The 0.3 mm pads of the
  D20-D23 TVS are narrower than the track, so they are not the concern.)
  An earlier version of these notes used 0.45 mm, which was the old stackup
  and would now be about 41 Ω.
- **SMA:** TE/Linx **CONSMA020.062-G** (0.062 in board; C-CONSMA020.062-G Rev A)
  replaces the CONSMA020.042-G (0.042 in / 1.07 mm boards), which cannot fit
  the 1.5544 mm board (`docs/decisions.md`, Resolved, "Bay-station component
  calls made 2026-12-22"). Linx datasheet DS21264 (read for the .042-G; confirm
  against C-CONSMA020.062-G): 0-18 GHz; Table 3, 5-7.125 GHz band: insertion
  loss 0.23 dB max, VSWR 1.1 max -- that band contains CH5 (6489.6 MHz). **The schematic and footprint have not caught
  up:** J20-J23 still carry value CONSMA020.042-G with
  `SMA_Linx_CONSMA020.042-G_EdgeMount_PLACEHOLDER` (from DS21264 Fig 2), pending
  that edit. The placeholder's centre pad is drawn 1.52 mm wide as the figure
  shows, which is far wider than the 50 Ω line and needs a tapered launch /
  ground cut-back sized by EM simulation at 6.5 GHz. PROPOSED.
- **Conducted test:** the SMA is the conducted port, and (2026-12-23) each
  anchor also has a Hirose **MS-156C3** RF test switch, J24 (A0), J25 (A1),
  J26 (A2), J27 (A3), between R220-R223 and the D20-D23 / SMA side (C terminal =
  chip side, A terminal = SMA side, G = GND). A plain u.FL/MMCX tap is still
  not allowed on this path (rated to 6 GHz, below CH5); the MS-156C3 is allowed
  because it is rated to 11 GHz unmated and 8 GHz mated.
- **RF test switches J24-J27 (2026-12-23):** symbol
  `Connector:CoaxialSwitch_Testpoint`, footprint
  `Connector_Coaxial:CoaxialSwitch_Hirose_MS-156C3_Horizontal` (both KiCad
  stock; checked against Hirose's PCB mounting pattern: A/C pads 0.48 x 0.5 mm
  at 1.92 mm centres, includes the no-copper area under the part). MPN
  MS-156C3 (Hirose), HRS No. 358-0346-0; LCSC C424673 (~14k stock, ~$0.18,
  2026-12-23). The R22x-to-switch nets are new: `Net-(J24-PadC)` ..
  `Net-(J27-PadC)`; `bay-station.kicad_pro` got an RF50 netclass pattern
  `Net-(J2?-PadC)`. The A-side net keeps its name `Net-(D2x-A2)`. Source:
  Hirose MS-156C Series catalog dated Jun 1 2023
  (`~/kicad-projects/uwb-rescue-locator-datasheets/Hirose_MS-156C.pdf`;
  https://www.hirose.com/en/product/series/MS-156C).
  - **Unmated** (normal operation, A-C through): DC-11 GHz; insertion loss
    0.4 dB max and VSWR 1.5 max at 6-11 GHz (0.2 dB / 1.3 at 2.5-6 GHz).
    Isolation 12 dB min at 6-11 GHz.
  - **Mated** with the MS-156-HRMJ-3 plug (SMA conversion adapter): DC-8 GHz;
    IL 0.9 dB max at 6-8 GHz, VSWR 1.8 max at 3-8 GHz. The plug
    connects to C and opens A, so the analyser sees RF1 + 2.0pF + shunt pad +
    0R and the antenna side is disconnected.
  - CH5 (6489.6 MHz) is inside both ratings; CH9 (7987.2 MHz) is just inside
    the mated 8 GHz.
  - Operating temperature -40..+85 C; rated power 2 W; durability 100 mating
    cycles.
  - Hirose precautions (p5): test use only, "cannot be used as an interface";
    "refrain from using the product in environments ... such as outdoor
    equipment" (vibration, dust, high humidity, temperature extremes); no hand
    soldering (reflow only); keep away from panel web tabs; no washing.
  - Because isolation is only 12 dB min, while probing terminate the SMA in
    50 ohm (or disconnect the antenna) so the antenna side does not couple
    back into the measurement.
  - Layout: all four switches are placed identically (same position in each RF
    path) to keep the four paths identical (length matching rule). The switch
    adds ~2.3 mm of path and up to 0.4 dB per direction.
  - **OPEN:** Hirose's outdoor/humidity precaution vs an outdoor-deployed bay
    station. Decide after first article whether production boards keep the
    switch; it is in the always-on RF path.

### Length matching -- precision-critical

At the 1 m baseline, **1 cm of differential path is ~10 cm of position error
at 10 m** (positioning.md). For layout:

1. RF1 -> SMA: same geometry, same length, same via count, same component
   orientation on all four. Fixed mismatch calibrates out, but only if it is
   stable; small and identical is the goal.
2. `UWB_CLK0..3` buffer -> XTI: equal length (clock_dist_notes.md).
3. Coax + antenna assemblies: a matched, captive set.

Stackup and keep-outs: s7.3 (50 Ω lines, ground removed under the chip on
F.Cu and In1.Cu, first solid ground on In2.Cu).

## SYNC / OSTR

The user manual, which documents one-shot timebase reset, was not available.
With a genuinely shared clock the timebases do not drift; what OSTR would add
is a common *zero*, which the array calibration also absorbs (per-anchor
offsets are measured anyway). So: route `UWB_SYNC` (contract), but fit
nothing. R216-R219 are **DNP 0R**; unfitted, GPIO7/SYNC sits low on its
internal pull-down. Fit them only after reading the user manual's OSTR
section, and only on the anchors that need it.

## A0 fallback crystal (DNP)

Y1 (TXC 8Y38472012, the crystal in Fig 32 and DS Table 22) with C208/C209
(Fig 32: 3.3 pF) sits across A0's XTI/XTO. To use it: remove C24 (the AC cap
from the buffer) and C28 (the XTO 1pF), fit Y1, C208, C209. A0 then ranges on
its own crystal and can trim it (Table 10, ±20 ppm trim). TWR range still
works; **TDoA does not** (A0 no longer shares a timebase). It exists so range
bring-up is not blocked if the shared clock misbehaves. A0 only: an outer
anchor on its own crystal has nothing to offer. Cost: one 2016 footprint and
two 0402 pads as stubs on A0's XTI/XTO; keep them tight to the pins.

## Test pads and rework

TP500-TP527 (per anchor `+3V3_An`, EXTON, GPIO0-GPIO4) were **deleted
2026-11-18** when the board's test pads were cut from 127 to 62 (no
verification-plan stage reads them). EXTON and GPIO0-3 are now no-connect
flags on the DW3210 pins (GPIO4 drives the front-end PA since 2026-12-24); the per-anchor rail is probed at the R200-R203 0R
link pads or at TP101. Contract nets (CS/IRQ/SPI/RST/CLK) have their pads on
testpoints.kicad_sch.

## Open / not verified

- **DW3210 has no exposed pad** (DW3000 DS v1.1 Fig. 38, Table 2; resolved
  2026-11-18, `docs/decisions.md`). The footprint is now the 40-pad no-EP
  `Qorvo_DW3210_QFN-40_5x5mm_P0.4mm_NoEP_PLACEHOLDER`. At layout, follow Fig. 35:
  no copper under the body on Top and Inner Layer 1, first solid ground on Inner
  Layer 2. The terminal land length is still unverified.
- **Shared RSTn contention.** RSTn is "O-H" (driven high after reset) on
  every chip and they are tied together. If one chip is still in POR (holding
  RSTn low) while another drives it high, they fight. On one rail they should
  come up together; the 0R links let one be isolated. Check on the first
  board; if it is a problem, give each anchor its own reset GPIO.
- **XTO 1pF** (C28-C31) is a DW3000 DS v1.3 fact (see top). Only v1.1 is in
  the datasheets folder and its XTO row does not mention the cap, so it is
  not checked against any document on file; re-check against v1.3 before fab.
- **XTI amplitude** sits near the top of the 0.8 V..VDD2 window with the
  buffer at 3.3 V -- see clock_dist_notes.md.

## Bring-up tests for this sheet

1. **Rails:** `+3V3` far end at TP101; the per-anchor rail is the R200-R203
   link pads (TP500-TP521 deleted 2026-11-18). Idle current per anchor
   by lifting R200-R203 (DS Table 5: ~18 mA IDLE on CH5).
2. **Clock first:** 38.4 MHz present at A0's XTI (testpoints TP6; TP7-TP9
   deleted 2026-11-18, probe the 2200 pF cap for A1-A3)
   before expecting SPI -- "the DW3000 digital core will be held in reset
   until the crystal oscillator is stable" (s6). No clock = no DEV_ID.
3. **SPI DEV_ID per anchor:** one CS at a time, mode 0, start at 2 MHz and
   step up to the host maximum. A wrong mode shows as the same shifted value
   on all four.
4. **IRQ/RST:** with all chips idle each `UWB_IRQn` sits low (R25-R28);
   pulse `UWB_RST_N` and confirm all four re-enumerate. Repeat with each
   R212-R215 open to prove per-anchor isolation.
5. **Conducted TX power:** continuous-frame TX test mode on each anchor in
   turn into a spectrum analyser through its J24-J27 test switch (mate the
   MS-156-HRMJ-3 plug; mated IL 0.9 dB max to de-embed; the SMA side is then
   disconnected), with the PA in bypass and then in PA mode
   (`uwb_frontend_notes.md` bring-up). All four within ~1 dB; a lagging one
   points at its pi network, front end or switch/launch.
6. **Loopback:** An TX -> 30-40 dB attenuator -> Am RX by cable, for each
   pair, with the LNA on and off. Confirms every RX path and gives a first RX
   power comparison. With PA and LNA both on, add attenuation so Am's DW pin
   stays below -25 dBm (APS304 s2.2).
7. **Inter-anchor timestamp skew:** one tag at a fixed, surveyed position;
   log RX timestamps of the same frames on all four for a few thousand
   frames. The per-anchor offsets are the calibration; what must be true is
   that they are **stable** (target well under ~33 ps, i.e. the 1 cm
   outer-anchor budget) over time and board temperature.
