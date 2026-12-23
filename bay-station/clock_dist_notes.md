# clock_dist.kicad_sch -- notes

One 38.4 MHz reference for all four DW3210s. This is the block that makes
TDoA possible: one oscillator and four matched copies. Timestamp alignment
still needs verification; see `../docs/decisions.md`, synchronization sign-off gate.

```
+3V3 -R225 0R-> +3V3_TCXO --- U30 TG2520CEN --R230 22R--> TCXO_OUT --> U31 LMK1C1104 CLKIN
+3V3 -R226 0R-> +3V3_CLKBUF --- U31 VDD
U31 Y0 -R231 22R- C24 2200pF -> UWB_CLK0 -> A0 XTI     (Y1->A1, Y2->A2, Y3->A3)
```

XTO 1pF caps C28-C31 moved to uwb_array (they belong at the XTO pin).

**Part status (done 2026-12-23):** U30 is the **Epson TG2520CEN
38.4000M-KFGNNMB** (CMOS, +/-2 ppm, no Vc pin), placed with a new 4-pin symbol
(`bay_station:TG2520CEN`) and footprint (`bay_station:Epson_TG2520CEN_2.5x2.0mm`).
It replaced the Rakon RPT1490LN, which had no catalogue ordering code and a
14.5 x 9.5 mm placeholder footprint (`docs/decisions.md`, Resolved, "TCXO: part
chosen 2026-12-22"). The Vc divider R227/R228, C215, test pad TP530 and net
`TCXO_VC` were deleted with it. The Table 10 requirement below is met only on a
typical figure, so the first-article measurement stays mandatory.

Epson's usage precautions (notes 9, 10 and 13, TG3225_2520CEN_EN Ver 2.00) bear
on this sheet: a filter in series with the supply "may cause the oscillator to
not operate properly", so keep R225 as 0R unless a bead is verified to
oscillate; and the lid is tied to GND and no signal, supply or GND copper may
run under the part on any layer, including the back. The footprint carries a
rule area forbidding tracks and vias under the body on all copper layers; keep
it clear at layout.

## Requirement (DW3000 Datasheet v1.1, Table 10, "External Reference")

| Parameter | Limit |
|---|---|
| Frequency | 38.4 MHz |
| Amplitude | 0.8 V to VDD2, Vpp |
| Coupling | Must be AC coupled; 2200 pF recommended |
| SSB phase noise | -132 dBc/Hz @ 1 kHz, -145 dBc/Hz @ 10 kHz |
| Duty cycle | 40-60 % |

## Parts

### U30 -- Epson TG2520CEN 38.4000M-KFGNNMB, 38.4 MHz

Epson datasheet TG3225_2520CEN_EN Ver 2.00 and ordering brief
`TG2520CEN_en.pdf` (download.epsondevice.com):

- **Ordering code**, per the brief's standard form: K = 2.5-3.3 V supply type
  (datasheet range 2.375-3.63 V), F = +/-2.0 ppm, G = -40..+85 C, N = no output
  enable, N = no Vc (plain TCXO), M = default internal code. The trailing "B" is
  not documented in the brief (sibling codes end M0/M3/MB; probably packaging --
  unverified). DigiKey lists the full code as active: TCXO, CMOS, +/-2 ppm,
  4-SMD 2.5 x 2.0 mm, DigiKey 114-TG2520CEN38.4000M-KFGNNMB-ND (lead time
  20-26 weeks shown). Epson's internal X1G number was not found.
- **CMOS output**, symmetry 45-55 %, rise/fall 8.0 ns max (6.5 ns option);
  ICC 6.0 mA max (26-39 MHz).
- **Phase noise**, 39 MHz column of the datasheet: **-136 dBc/Hz @ 1 kHz,
  -149 @ 10 kHz**, typical; see first-article verification below.
- Pins (s3-1, TCXO type): 1 N.C. (no-connect flag in the schematic; Epson says
  connect it to nothing), 2 GND, 3 OUT -> `TCXO_RF`, 4 VCC -> `+3V3_TCXO`.
  Pads 0.8 x 1.0 mm at 2.1 x 1.4 mm pitch (s3-2-2).

There is no bench frequency trim: the Vc divider and its test pad TP530 went
away with the Vc pin.

**Why the Rakon RPT1490LN was dropped (2026-12-22):** its phase noise was far
better (-151 / -166 dBc/Hz typ, ~15 dB more margin) but it had no catalogue
ordering code (one distributor listed it quote-only) and is 14.5 x 9.5 mm.

**Why not the TCXOs Qorvo lists (DS v1.1 Table 22: TXC 7Z38470005, Rakon
IT2200K):** TXC's own 7Z series sheet gives "Phase Noise at 1 kHz offset -130
dBc/Hz", which is **2 dB worse than Table 10 in the same Qorvo datasheet**,
and a 0.8 Vpp clipped-sine output. Raltron RTX-2520AF31-S-38.400 is the same
(-130 @ 1 kHz, -145 @ 10 kHz typ, clipped sine). The clipped-sine parts are
also incompatible with the LMK1C1104 input (VIH 0.7 x VDD / VIL 0.3 x VDD).
Abracon ASTX-H11 (HCMOS) gives -130 @ 1 kHz as well. The other small parts
found 2026-11-18 are all clipped-sine (Epson TG2016SLN -133 typ, RFM XTC4001H
-133 typ, RFM XTC4000 -130 max); list and caveats in `docs/decisions.md`,
"TCXO is quote-only".

If a small clipped-sine TCXO is preferred anyway (Qorvo-tested, cheap): pair
it with a universal-input buffer such as TI **LMK00105** (SNAS579G: CLKin
single-ended AC-coupled 0.3-2 Vpp; 1:5; 6 ps output skew) and accept that TI
says a slew rate below ~2 V/ns "will degrade the noise floor" (s8.1.1).
Not drawn.

### U31 -- TI LMK1C1104PWR (PROPOSED)

TI datasheet SNAS791D (Dec 2019, rev. Feb 2022):

- 1:4 LVCMOS, TSSOP-8 (PW). Pinout Fig 6-4 / Table 6-1: 1 CLKIN, 2 1G,
  3 Y0, 4 GND, 5 Y2, 6 VDD, 7 Y3, 8 Y1. Orderable LMK1C1104PWR (Active).
- At 3.3 V: **output-output skew 25 ps typ / 50 ps max**, part-to-part 250 ps,
  propagation 1.5-2 ns, ROUT 50 Ω, additive jitter 8 fs typ (12 k-20 MHz),
  **ODC 45-55 % with 50 % input**, VOH ≥ 2.8 V / VOL ≤ 0.2 V @ 1 mA.
- CLKIN is LVCMOS, 3.3 V tolerant at every VDD, VIH 0.7 x VDD, input slew
  ≥ 0.1 V/ns (20-80 %, s7.5). The TG2520CEN's rise/fall time is up to **8.0 ns**
  (10-90 %, standard; 6.5 ns option; its datasheet s1-4), so about 3.3 V x 0.8 / 8 ns
  = 0.33 V/ns at worst: the minimum is met with roughly 3x margin.
- **Slew and jitter:** TI's additive jitter (8 fs typ, 20 fs max at 3.3 V, 12 kHz-20 MHz)
  is specified at fIN = 156.25 MHz and **2 V/ns** input slew, about 6x faster than
  the TG2520CEN edges, and a slower edge converts more input and supply noise into
  jitter. So the "no measurable close-in degradation" statement below (Fig 10-2 /
  10-3, a fast low-noise source) does not carry over to this TCXO. The TCXO is
  also only about 4 dB inside Table 10 (see first-article verification), so the
  phase-noise measurement at the XTI pins is what closes this; nothing in the
  datasheets does. Do not add capacitance on `TCXO_OUT` (slows the edge further).
- Phase noise: Fig 10-2 (source) vs Fig 10-3 (3.3 V output) at 156.25 MHz,
  fast low-noise source (see Slew and jitter above), show no measurable close-in degradation (~-141 @ 1 kHz, ~-151 @ 10 kHz on
  both). The 1.8 V curve (Fig 10-5) shows a close-in hump -- **run it at 3.3 V**.
- 1G pulled up (R229 10k): outputs always on.

**Amplitude at XTI:** the XTI load is capacitive behind a series 2200 pF, so
the buffer swings essentially rail to rail: ~3.3 Vpp (≥ 2.6 Vpp is only the
floor from VOH ≥ 2.8 V at 1 mA). DW3000 Table 10 allows 0.8 V up to VDD2 Vpp,
and the buffer shares `+3V3` with VDD2, so the swing sits *at* the limit with
no margin; overshoot through the 22R would exceed it (analysis 2026-11-18,
`docs/decisions.md` "XTI drive amplitude"). Scope XTI at `+3V3` = 3.38 V.
If XTI shows over-drive symptoms, the cheap experiment is to lift R226 and
supply the buffer at 2.5 V through TP529 (still above its 2.375 V minimum,
CLKIN stays 3.3 V tolerant). If that fixes it, the permanent fix is a 2.5 V
LDO for the buffer.

### TCXO_EN

Omitted, as the contract allows: the TG2520CEN (ordering code N, no output enable) has no enable, and gating
U31 would stop all four DW3210 cores (they stall without a clock).

## Supplies

Each part has its own rail through a 0603 0R (R225, R226) -- the "0R/bead
option": fitted 0R, the pads take a low-DCR 0603 bead if the TCXO or buffer
supply noise shows up as phase-noise spurs (TI SNAS791D s11 recommends but
does not require a bead). No bead part number chosen. Both 0Rs double as
current-measure break points. Test pads: TP528 `+3V3_TCXO`, TP529
`+3V3_CLKBUF`. Decoupling per TI Fig 11-1 (10 µF board side, 1 µF + 0.1 µF
at the pin); TCXO 10 µF + 100 nF (a judgement value; the Epson datasheet was not checked for a decoupling recommendation).

## Terminations

R230 (TCXO -> CLKIN) and R231-R234 (Yn -> AC cap) are 22R series
source terminations. With ROUT ≈ 50 Ω the ideal on a 50 Ω line is near 0R;
22R is a starting value to tune with a scope at XTI. **All four R231-R234
must stay equal.** Put R231-R234 at the buffer pins and C24-C27 at each XTI.

## Layout

- `UWB_CLK0..3` from Yn to XTI: **equal length**, same layer, same via
  count, away from SPI and RF. Skew (≤ 50 ps) is fixed and calibrates out;
  what has to be avoided is a long or unequal run whose delay moves with
  temperature.
- Clock test pads (TP5 and TP6 on testpoints; TP7-TP9 and R404-R406 deleted
  2026-11-18) sit behind DNP 0R links R402/R403, so the only thing on the
  trace is an unfitted 0402 pad. CLK0 therefore carries more than CLK1-CLK3:
  on the A0 XTI net (`UWB_CLK0`) the netlist shows three DNP stubs, **R403**
  (probe link), **C209** (0402, A0 fallback-crystal load cap) and **Y1 pad 3**
  (2016 fallback crystal, `uwb_array_notes.md`, "A0 fallback crystal"), besides
  C24 and U4 pin 21. Keep all three tight to U4 pin 21 and length-match with
  them included. The offset is fixed and calibrates out, but A0 is one of the
  four TDoA-critical arms, so these pads are not free.

## Bring-up tests for this sheet

1. `+3V3_TCXO` / `+3V3_CLKBUF` at TP528/TP529; TCXO current by lifting R225
   (6 mA max, 26-39 MHz).
2. `TCXO_OUT` (testpoints TP5): 38.4 MHz on a counter, within the ±2 ppm
   rating (code F) plus reflow shift; duty 45-55 %.
3. Each `UWB_CLKn` at the XTI side of its cap (TP6 for A0; for A1-A3 probe the cap itself, their pads were cut): same amplitude on all four,
   within 0.8 V..VDD2 Vpp, duty 45-55 %, no ringing.
4. Skew UWB_CLK0 vs 1/2/3 on a two-channel scope with matched probes and the
   short ground spring (TP3). Record it: it is part of the calibration
   baseline, and re-measuring it hot and cold is the cheapest check that the
   clock tree is not adding temperature-dependent skew.
5. Phase noise at TCXO_OUT and at the XTI pins; compare against -132 /
   -145 dBc/Hz. Required, not optional, for the TG2520CEN: see
   "TCXO first-article verification" below.

## TCXO first-article verification (design review W8, 2026-12-23)

The TG2520CEN's phase noise is **-136 dBc/Hz at 1 kHz and -149 at 10 kHz, a
3.3 V typical read from the datasheet plot, not a guarantee** (`docs/decisions.md`,
"TCXO: part chosen 2026-12-22"). Against DW3000 DS v1.1 Table 10 (-132 / -145)
that is only about 4 dB of margin with nothing behind it. The schematic review
also found the duty cycle sitting at the 40-60 % limit (Table 10), so a part or
buffer asymmetry could push it out. Neither number is closed until measured:

- **What:** SSB phase noise at 1 kHz and 10 kHz offset, and duty cycle, at the
  **DW3210 XTI pins** of every anchor (the XTI side of the 2200 pF coupling
  caps), not only at `TCXO_OUT`. Phase noise at XTI includes the LMK1C1104
  additive noise, the AC coupling and the routing, and that is what the chip
  sees. Also record amplitude (limit 0.8 V to VDD2 Vpp).
- **How many:** at least **3-5 boards** (separate TCXO lots if possible). One
  unit shows nothing about the gap between a typical and a limit.
- **Pass / fail:** phase noise **<= -132 dBc/Hz at 1 kHz and <= -145 dBc/Hz at
  10 kHz** and duty **40-60 %** on every board and every XTI. Report the
  measured margin per unit; a pass with < ~2 dB margin on phase noise or a
  duty cycle outside 45-55 % should be logged as a risk, not signed off
  (the 2 dB and 45-55 % thresholds are this note's suggestion, not a Qorvo
  number; the 45-55 % matches bring-up test 3).
- **Instrument caveat:** the analyser's own floor and the probe must be good
  enough to resolve -145 dBc/Hz at 10 kHz; if they are not, the result is
  "not measurable", not a pass. Use a phase-noise analyser or a spectrum
  analyser with a phase-noise option and a high-impedance or very short probe on
  the pad, the same low-capacitance method as bring-up test 4.
- **Procedure and record:** `docs/verification-plan.md`, Stage 5, "TCXO
  first-article".
