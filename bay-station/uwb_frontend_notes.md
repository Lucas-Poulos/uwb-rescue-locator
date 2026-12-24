# uwb_frontend.kicad_sch -- notes

One UWB front end per anchor: a **Qorvo QM14070 PA** (with bypass) and a
**Qorvo QM14068 LNA** (with bypass) between the DW3210 RF pin and the J24-J27
test switch. The one sheet file is used four times from `uwb_array.kicad_sch`
(sheet symbols "A0 Front End" .. "A3 Front End", pages 12-15), so all four
chains are identical by construction. Added 2026-12-24 at the user's request to
extend range; the user stated that this build is tested in a shielded
environment only (see "Regulatory" below). This reverses the 2026-11-23 "no
on-board LNAs" call in `../docs/decisions.md`.

Sources (all in `~/kicad-projects/uwb-rescue-locator-datasheets/`, outside the repo):

- **QM14068** Data Sheet Rev L, Mar 2026 (`QM14068.pdf`).
- **QM14070** Data Sheet Rev G, 7/11/2025 (`QM14070.pdf`).
- **APS304** Rev 1.0, 13 Feb 2024, "Increasing Range Using an External LNA,
  DW3000/QM33100" (`Qorvo_APS304_external_LNA.pdf`). This is LNA only: Qorvo has no
  published PA application note for the DW3xxx.
- TI **TPS7A02** SBVS277C (the 1.8 V LDO; same family and pinout as U25 TPS7A0228).
- DW3000 Datasheet v1.1, Table 2 (GPIO4/5/6 pins and alternate functions).

## Chain (per anchor, identical)

```
DW3210 RF1 -[C47 2.0pF]-+-[R220 0R]-- RF_DW --> QM14070 RFIN(5)  RFOUT(11) --> QM14068 OUT(6)  IN(2) -- RF_ANT --> J24 C | A --> D20 ESD --> J20 SMA
          (UWB Array)  C200 DNP                  PA / bypass                    LNA / bypass                  (UWB Array, test switch)
```

Hierarchical pins: `RF_DW` (from R22x), `RF_ANT` (to J2x C), `EXTPA`
(DW pin 8, GPIO4), `EXTTXE` (DW pin 5, GPIO5), `EXTRXE` (DW pin 2, GPIO6). On
UWB Array the labels are `An_RF_DW`, `An_RF_ANT`, `An_GPIO4/5/6`.

- **Order is PA on the DW side, LNA on the antenna side**, as in Qorvo's QM33120WDK2
  kit. The PA sees only the DW3210's own TX (bypass on RX); the LNA sees the antenna
  first for the best noise figure and passes TX through its bypass.
- **TX goes through the LNA bypass in reverse (OUT -> IN).** QM14068 DS Rev L calls
  the bypass bidirectional (s8, s11). **RX goes through the QM14070 bypass in
  reverse (RFOUT -> RFIN).** The QM14070 datasheet implies this (block diagram, an
  "Rx" bypass loss row), but does not say it in words: bench-check before relying on it.
- **No DC blocks added.** Both parts block DC internally on their RF pins (QM14070
  DS Rev G p.1; QM14068 DS Rev L s3, max DC on RF pins 2.6 V). C47's 2.0 pF stays: it is
  part of Qorvo's simulated match (`uwb_array_notes.md`).
- **No band-pass filter** (user decision 2026-12-24; APS304 s1 calls it optional and
  s2.1/s4.4 recommend one against Wi-Fi 6E at 5.925-7.125 GHz, which overlaps CH5). In a
  shielded test setup there is no Wi-Fi blocker. Adding one later means a footprint
  change in this sheet, and its group delay has to be calibrated like the rest.
- **Losses with both parts in bypass:** 0.84 + 0.86 = about 1.7 dB in each direction.
  That is the anchor's performance if both control lines stay low (unconfigured GPIOs).

## Parts (A0 refs; A1-A3 add 10 to the R/C number, +1 to U)

| A0 ref | A1 / A2 / A3 | Part | Job |
|---|---|---|---|
| U80 | U81 / U82 / U83 | Qorvo QM14070TR7 | PA, 14.2 dB on CH5, bypass -0.84 dB |
| U84 | U85 / U86 / U87 | Qorvo QM14068TR7 | LNA, 15 dB / NF 1.85 dB, bypass -0.86 dB |
| U88 | U89 / U90 / U91 | TI TPS7A0218PDBVR | 1.8 V LDO for the LNA, `LNA_1V8` |
| R600 | R610 / R620 / R630 | 0R 0603 | `+3V3` -> `+3V3_PA` link, PA current-measure point |
| C600, C602 | C61x / C62x / C63x | 4.7 uF 0603 | PA VCC1/VCC2 bulk (QM14070 EVB BOM) |
| C601, C603 | | 1 nF 0402 C0G | PA VCC1/VCC2 RF bypass (EVB BOM) |
| R601 / R603 | | 12k / 15k 0603 1% | EXTPA -> `PA_AGC` divider |
| R602 | | DNP (12k if fitted) | EXTTXE -> `PA_AGC` alternative (see Control) |
| C608 | | 27 pF 0402 C0G | Slows the AGC edge into the 400-500 ns rise-time window (see Control) |
| C604 | | 1 uF 0402 | LDO input |
| C605, C606, C607 | | 1 uF, 100 nF X7R, 100 pF C0G | LDO output / LNA VDD (QM14068 DS Rev L application circuit: C1 100 pF C0G, C2 0.1 uF X7R) |
| R604 / R605 | | 12k / 15k 0603 1% | EXTRXE -> `LNA_VCTRL` divider |

MPNs and LCSC codes: `libs/components.csv`. 72 parts in all, 4 of them DNP (R602,
R612, R622, R632). The PWR_FLAG on `+3V3_PA` is there because the PA supply comes through
a 0R link and ERC cannot see that it is driven.

## Control

| State | EXTPA (GPIO4) | EXTRXE (GPIO6) | PA | LNA |
|---|---|---|---|---|
| TX | 1 | 0 | PA mode | bypass (reverse) |
| RX | 0 | 1 | bypass (reverse) | high gain |
| idle, or GPIOs not configured | 0 | 0 | bypass | bypass |

- **Truth tables.** QM14070: AGC 1 = PA mode, 0 = bypass; high 1.2-1.98 V, low 0-0.6 V,
  **abs max 2.3 V**. QM14068: VCTRL 1 = high gain, 0 = bypass; high >= 0.75 x VDD
  (max 1.98 V), low 0-0.4 V. Both are 1.8 V-logic parts; the DW3210 GPIOs are 3.3 V, and
  QM14068 DS footnote 1 (p.2) asks for a resistive divider in that case.
- **Divider math** (12k over 15k, ratio 0.556): 3.3 V gives **1.83 V**. Corners with
  `+3V3` at +/-5 % and 1 % resistors: 1.73-1.94 V. That is inside the AGC window
  (1.2-1.98 V, under the 2.3 V abs max) and the VCTRL window (>= 1.37 V at VDD 1.827 V,
  <= 1.98 V). Low is 0 V. Load on each GPIO when high: 3.3 V / 27k = 0.12 mA.
- **AGC rise time (C6x8, added 2026-12-24).** QM14070 DS Rev G, Recommended Operating Conditions:
  "Vctrl (AGC) rise time 400 min / 500 max ns". Missed when the sheet was drawn; the ngspice run
  below caught it. Without a cap the divider (6.67k Thevenin) gives a 15-73 ns 10-90 % edge for
  1-5 pF of pin and trace capacitance, far too fast. 27 pF C0G from `PA_AGC` to GND puts it at
  about 435 ns with 2-3 pF of pin capacitance, and 372-493 ns over R 1 %, C 5 % and 0-5 pF pin
  (30 pF would be 413-540 ns, 33 pF 455-587 ns). The datasheet gives no AGC pin capacitance, so
  scope the edge at bring-up and change C6x8 if needed. AGC crosses the 1.2 V high threshold
  180-241 ns after EXTPA rises; add the 305 ns switching time and the PA is fully on about 0.5 us
  after EXTPA. The LNA VCTRL has no rise-time requirement in QM14068 DS Rev L, so it has no cap.
- **The 15k to GND is also the reset-state pull-down.** The DW3210 GPIOs are inputs after
  reset, so `PA_AGC` and `LNA_VCTRL` sit at 0 V (both parts in bypass) until firmware
  configures them.
- **SPI-mode straps still read 0.** GPIO5 and GPIO6 already have 10k to GND (R10-R17,
  `uwb_array_notes.md` "SPI mode"). The divider adds 27k in parallel (7.3k total), still a
  pull-down, so mode 0 is still sampled at power-up. GPIO6 sources 0.45 mA when it drives high.
- **AGC sequencing.** QM14070 DS Rev G p.2: AGC must be 0 V before VCC is applied or
  removed. At power-up the 15k holds AGC at 0 while `+3V3` (both PA VCC and the DW3210
  VDDIO) rises, so AGC can never lead VCC. At power-down, firmware should clear PA mode
  (`dwt_setlnapamode(0)` or GPIO4 low) before it drops `EN_3V3`; if it does not, AGC still
  falls with `+3V3` and stays at 0.56 x VCC, but that is not what the datasheet asks for
  (simulated: AGC is still 1.39 V when VCC falls through 2.5 V).
- **EXTPA vs EXTTXE.** APS304 does not cover the PA. EXTPA (GPIO4) is the DW3000 strobe
  intended for an external PA. The exact lead before the first TX symbol was not found in
  DS v1.1, against the PA's turn-on of about 0.5 us (AGC edge plus the 305 ns switching time). R6x2 (DNP) lets AGC
  follow EXTTXE (GPIO5) instead: move the 12k from R6x1 to R6x2. **Never fit both**: the
  two GPIOs would fight through 24k and AGC would sit at an undefined level.
- **LNA timing.** QM14068 switches bypass -> high gain in 255 ns and back in 128 ns
  (DS Rev L s8). APS304 does not state the EXTRXE lead before the preamble; check at
  bring-up (sensitivity with and without the LNA, APS304 s3).
- **Firmware:** `dwt_setlnapamode(DWT_LNA_ENABLE | DWT_PA_ENABLE)` at init on each
  anchor (APS304 s3.3: the LNA flag sets GPIO_MODE MSGP6 = 001 for EXTRXE; that the PA flag
  sets GPIO4 to EXTPA is my reading of the driver, not checked against the API guide). A close tag can overload the receiver: forcing GPIO6 low keeps that anchor's LNA
  in bypass. `../firmware/firmware-pinout-and-scope.md`, init requirements.

## Levels

- **TX.** DW3210 at its maximum setting is about -33 dBm/MHz at the pin (DW3000 DS v1.1
  Table 11: -31 dBm/MHz for the CSP part, about 2 dB less for the QFN), about -6 dBm over
  500 MHz. +14.2 dB gives about **+8 dBm**, under the QM14070's 10 dBm modulated-output
  rating (Tx_4, CH5, VCC 3.6 V; we run 3.3 V, inside the 2.5-4.75 V range, so expect
  somewhat less). Max input 11 dBm in PA mode, so no risk to the PA. Our 3.3 V supply is
  not the 3.6 V the table was measured at: measure the actual output.
- **RX overload.** QM14068 input P1dB -9 dBm in high gain; abs max input 9 dBm (high gain)
  / 22 dBm (bypass). APS304 s2.2: keep the strongest signal at the DW pins below -25 dBm
  on CH5. With 15 dB of gain, a tag at the EIRP limit saturates the receiver inside about
  7-8 cm (estimate: free-space loss at 7 cm is 25.6 dB). With an anchor's own PA (+8 dBm),
  two anchors' antennas must not face each other closely while one transmits in PA mode
  and another receives in high gain.
- **Gain on RX:** APS304 claims a 4-6 dB sensitivity improvement over the DW3000 alone
  (NF 7-8 dB), less the 0.84 dB of the PA bypass in front of the DW pin.

## Group delay and calibration

Both parts change the path delay, and the delay differs between modes (PA mode vs
bypass, high gain vs bypass). Neither datasheet gives delay drift against temperature.
QM14070 gives **group-delay variation across the channel of 19 ps (PA mode) and 9 ps
(bypass)** at 25 C; QM14068 gives nothing. At 1 cm = 33 ps this is not negligible.

- **Calibrate antenna delay per anchor with the chain fitted** (APS304 s4.1, which also
  asks that the added delay be constant over voltage and temperature, which Qorvo does not
  guarantee). A0's TX delay (PA mode + LNA bypass) and RX delay (PA bypass + LNA high gain)
  are different numbers; calibrate them separately. The calibration table already holds all
  antenna/cable delay (`../firmware/handoff.md`), so this is new rows, not a new mechanism.
- Keep the four chains at the same temperature (same placement, same copper) so their
  drifts cancel in TDoA.

## Power

| Load | Per anchor | x4 | When |
|---|---|---|---|
| QM14068 high gain | 10.4 mA at 1.8 V (DS s6) | 41.6 mA | whenever the anchor is receiving with the LNA on; A1-A3 listen most of the time |
| QM14068 bypass | 6 nA | -- | |
| QM14070 PA mode | 145 mA quiescent, 155 mA at Psat (DS Rev G) | 620 mA if all four are in PA mode at once | only while EXTPA is high, i.e. during a TX frame |
| QM14070 bypass | 5 uA | -- | |
| Dividers | 0.12 mA per high GPIO | | |

In the ranging scheme only A0 transmits, so the normal peak adds one PA. The LDO input
current is the LNA current (linear regulator). `regulation_notes.md` section 3 has the
updated `+3V3` and `+VSYS` budget: `+3V3` peak about 0.64 A with one PA, about 1.1 A
with all four, against the TPS62A02's 2 A.

- **PA supply:** straight from `+3V3` through R6x0 (0R 0603; Yageo RC_L 0603 jumper rated
  1.0 A). Lift it to measure or isolate one PA. QM14070 runs from 2.5-4.75 V; 3.3 V is fine.
- **LNA supply:** one TPS7A0218 per anchor rather than one shared rail, so the four chains
  stay identical and a fault on one LNA does not take down the others. TPS7A02: 1.5-6.0 V in,
  200 mA, 25 nA Iq typ (SBVS277C p.1); COUT >= 0.5 uF effective (SBVS277C). C6x5 (1 uF 0402, X5R) plus
  C6x6 at 1.8 V should clear that (DC-bias loss is smaller at 1.8 V than the 3.3 V case
  measured for C127/C128). EN is tied to IN: the LNA rail is always on with `+3V3`.

## Footprints

Built 2026-12-24 from Qorvo's recommended land patterns into `libs/bay_station.pretty`:

- `bay_station:Qorvo_QM14070_LGA-12-1EP_1.4x1.4mm`: QM14070 DS Rev G p.10-11. 12 perimeter
  pads 0.17 mm square at +/-0.51 / +/-0.17 mm, centre pad 0.51 mm square (pin 13, GND),
  mask openings 0.27 / 0.61 mm.
- `bay_station:Qorvo_QM14068_LGA-9_1.0x1.2mm`: QM14068 DS Rev L s15. 3 x 3 grid, 0.45 mm
  column pitch, 0.365 mm row pitch, pads 0.20 x 0.17 mm, mask openings 0.30 x 0.27 mm.
- **Mask webs are 0.07-0.095 mm**, likely under the fab's minimum solder-mask dam (check
  the fab's capability page). Expect the fab to gang the openings; that is acceptable for an LGA with this pitch, but tell
  the fab rather than let it decide.
- **Paste is not specified by Qorvo**; the footprints use 1:1 with copper. Agree the stencil
  thickness and apertures with the assembler.
- Both are MSL3, reflow only. They are not hand-reworkable without hot air and a stencil.
- **Netclasses** (`bay-station.kicad_pro`): `*A?_RF_DW`, `*A?_RF_ANT` and `*Front End/PA_LNA`
  are RF50 (0.35 mm, the 50 ohm line on this stackup); `*+3V3_PA` and `*LNA_1V8` are POWER_LO.
  The old `Net-(J2?-PadC)` pattern now matches nothing (J2x C is on `An_RF_ANT`) and is left in place.
- TPS7A0218PDBVR uses the stock `Package_TO_SOT_SMD:SOT-23-5`; pinout 1 IN, 2 GND, 3 EN,
  4 NC, 5 OUT (SBVS277C Table 5-1, DBV), same as U25.

## Sourcing

- **QM14068TR7**: LCSC C39437311, about 101 in stock on 2026-12-24 (16 needed for four
  boards). Thin; buy early.
- **QM14070**: not on LCSC. The schematic MPN is QM14070TR7 (3,000-pc reel); for a few boards
  order **QM14070SB** (5-pc sample bag) or **QM14070SR** (100-pc reel) (DS Rev G ordering
  table) and consign them to the assembler. The BOM Comments field says so.
- **TPS7A0218PDBVR**: LCSC C3748843, the same part as the wristband U7.

## Regulatory

DW3210 alone is already about 8 dB over the -41.3 dBm/MHz mean EIRP limit at its
maximum setting (FCC 15.517/15.519, EU 2019/785), and the PA adds 14 dB. Both rules also
prohibit fixed outdoor infrastructure (15.519(a)(2), 15.517(a)(3); EU 2019/785 Annex).
The user stated (2026-12-24) that this build is for testing in a shielded environment
only, so these limits are not a design constraint here. Any build that radiates outside a
shielded room needs the TX power set by register so that EIRP, including antenna gain,
stays under the limit, with PA mode off.

## Cascade model

`scripts/rf/uwb_frontend_cascade.py` (scikit-rf) cascades one anchor's chain, DW3210 pin to SMA, in
the TX, RX and bypass states, and reports gain and group-delay ripple across CH5. **Every block is a
placeholder for now**: datasheet gain and return loss, with the unknown reflection phases drawn at
random, so the output is an envelope. Drop vendor `.s2p` files into `scripts/rf/models/` (names and
port conventions in its README) and re-run. With placeholders (2026-12-24, 300 draws), the 95th-percentile
group-delay ripple across CH5 is about 4-7 ps in each state. It stays under about 7 ps while the PA-LNA
and R22x-PA tracks are each 5 mm or shorter, and roughly doubles by 10 mm, so keep both short. The
absolute delay at the channel centre moves by about 25 ps between the 5th and 95th percentile of the
draws (42-47 ps min to max): that is the size of the
per-anchor offset the calibration has to absorb if parts differ in reflection phase.

## Control and supply simulation (ngspice)

`scripts/rf/uwb_frontend_ngspice.py` (needs ngspice; run 2026-12-24):

- **AGC edge:** as in Control above. Before C6x8: 15/44/73 ns for 1/3/5 pF. With 27 pF: 372-493 ns.
- **Power sequence:** `+3V3` on the TPS62A02 1 ms soft start (SLUSEG9E), GPIO4 an input after reset
  (DW3000 DS v1.1 Table 2, "DIO (I)"). AGC stays under 1 uV until firmware drives GPIO4, sits at
  1.84 V in PA mode, and is still 1.39 V when VCC falls through 2.5 V if firmware leaves PA mode on
  at power-off. So firmware must clear PA mode before dropping `EN_3V3`.
- **PA load step on `+3V3`:** behavioural TPS62A02 matched to SLUSEG9E Fig 8-23 (24 mV simulated
  dip vs about 20 mV read off the plot), 0.155 A per PA stepped in 305 ns. One PA: 5 mV at U8,
  10 mV at the anchors, PA VCC no lower than 3.284 V. All four together: 16 mV, 34 mV, 3.26 V.
  The tightest +3V3 load (LMK1C1104, 3.135 V min) has plenty of margin. Track R/L between U8 and
  the anchors is an estimate until the board is routed.

## Open / verify before fab

- **QM14070 RX through the bypass in reverse** is implied, not stated. Bench-check, or
  ask Qorvo.
- **EXTPA lead vs the PA's ~0.5 us turn-on** (AGC edge + 305 ns switching) not found in DS v1.1;
  R6x2 is the EXTTXE fallback.
- **AGC edge with real pin capacitance:** scope `PA_AGC` and trim C6x8 so 10-90 % is 400-500 ns.
- **Group delay drift vs temperature** of both parts is unpublished. Ask Qorvo, and
  measure across temperature at bring-up.
- **Mask webs and paste** (Footprints above).
- **QM14070 output at 3.3 V** rather than the 3.6 V datasheet condition.
- A Qorvo forum user reported a QM14068 + QM14070 board ranging worse than no front end;
  layout and match matter. Keep the RF path 50 ohm through both parts, ground pins 3/4/5/7/9
  (LNA) and 1/4/6/7/9/10/12/13 (PA) with vias at the pads, and the decoupling at the pins.

## Bring-up tests for this sheet

1. **Supplies:** `LNA_1V8` = 1.8 V at C6x5 on each anchor; `+3V3_PA` present; lift R6x0
   and measure PA current with EXTPA forced high (expect about 145 mA) and low (about 5 uA).
2. **Control levels:** with GPIO4/GPIO6 forced high in turn, `PA_AGC` and `LNA_VCTRL` about
   1.83 V; with the DW3210 in reset, both 0 V. Scope the `PA_AGC` rising edge: 10-90 % must be
   400-500 ns (C6x8).
3. **TX:** conducted output through the J2x test switch (mated IL 0.9 dB) in bypass
   (EXTPA low) and in PA mode. Expect about +14 dB between them. All four within about 1 dB.
4. **RX:** loopback An -> attenuator -> Am with Am's LNA on and off. Expect 4-6 dB more
   sensitivity with the LNA on (APS304).
5. **Delay:** antenna-delay calibration per anchor in both modes (Group delay above), then
   repeat at a second board temperature and compare.
