# power_bms.kicad_sch -- design notes

Hierarchical sub-sheet covering the bay station's power inputs, charger and battery-pack connector:
TI **BQ25798** 1S buck-boost charger with NVDC power path, two input FET pairs (barrel + USB-C),
and the GlobTek 1S3P 21700 pack on a 4-pin Mini-Fit Jr header. Wired into `bay-station.kicad_sch` as sheet
"Power BMS" (sheet-symbol uuid `b2362bec-be69-491d-a07e-a9d16de4ad17`) and registered in
`bay-station.kicad_pro`'s `sheets` list.

Redrawn 2026-12-23, replacing the MCP73871 + MAX17048 + AO3401A circuit (decided 2026-12-22,
`docs/decisions.md`, Resolved, "Bay-station component calls made 2026-12-22"). The old charger could not
choose between two inputs, could not be limited below 1.8 A, had no thermal protection on the cell, and its
fuel gauge is now redundant: the pack carries its own BQ27742. The sheet is ERC-clean
(0 errors; 3 baseline `lib_symbol_mismatch` warnings). **Nothing has been built or measured yet.**

Source documents, cited inline as "s7.3.5" etc.:
- **SLUSDV2C** = TI BQ25798 data sheet, May 2020, revised June 2026.
- **SLPS661** = TI CSD87503Q3E, Sept 2017.
- **GlobTek spec Rev A4** = BL5000C21701S3PFTM104IBC1NN pack specification.
- **SLUSBV9D** = TI BQ27742-G1 (the pack's gauge).
- Vishay doc 88390 (Rev 09-Jan-2024) for the SMAJ15A TVS; Coilcraft Document 745-1 (rev 03/10/26) for the XFL4020.

## Scope decisions

- **No host MCU or UWB transceivers on this sheet.** It decouples only the rails it produces (`+VBUS_CHG`,
  `+VSYS`, `+VBAT`). The MCU is on `connectivity`, the anchors on `uwb_array`, the regulators on `regulation`.
- **`+VSYS` is not a regulated rail.** With an input present, SYS regulates to the battery voltage plus a
  margin, floored at VSYSMIN (3.5 V POR for 1S, SLUSDV2C Table 7-2); with charging disabled it can sit as high as
  4.268-4.55 V (s6.5). From battery alone it is the pack voltage. Downstream buck/boost stages
  (U8 TPS62A02, U40 TPS63802) live on `regulation.kicad_sch`; see `regulation_notes.md`.
- **No ship FET.** SDRV gets 1 nF to GND, as Table 5-1 instructs when the ship FET is not used, and firmware leaves
  `SFET_PRESENT` (REG14 b7) at its POR 0. The charger therefore cannot disconnect the pack, and ship/shutdown mode and
  the QON-driven system reset are unavailable. The pack's own protection (UV trip 2.80 V) is the only battery cut-off.
- **No on-board reverse-battery FET, fuel gauge or battery protection.** The pack has protection and a gauge built in
  (GlobTek spec Rev A4); the former Q1/BT1/U2 are gone. The pack is a keyed Mini-Fit Jr, so reversal is a wiring error,
  not a user action.
- **Backup mode, OTG, USB PD, HVDCP are not used.** Backup mode needs extra 33 uF POSCAPs on PMID (Fig 8-3), not fitted.

## Power tree

```
J1 barrel --D500 TVS--> VIN_BARREL --Q500 (ACFET1/RBFET1)--+
                                                           +--> +VBUS_CHG --> U1 VBUS -> [Rs, internal] -> PMID
J2 USB-C  --D501 TVS--> VBUS_USB  --Q501 (ACFET2/RBFET2)--+            (TP104)

PMID -> Q1..Q4 buck-boost (SW1 - L500 1 uH - SW2) -> SYS (+VSYS) -> loads (regulation sheet)
SYS -> internal BATFET -> BAT (+VBAT, TP415) -> J500 pin 1 (P+) -> pack
```

Which input is live is decided by the charger (ACDRV1/ACDRV2), not by diodes. Everything after the mux is one net,
`+VBUS_CHG`, so there is one converter, one ILIM_HIZ clamp and one IINDPM register for both ports.

## Inputs

| Ref | Part | Notes |
|---|---|---|
| J1 | CUI PJ-063AH barrel jack | Pin 1 = tip = `+`, per the KiCad symbol. Verify the adapter polarity convention against the PJ-063AH drawing at BOM time. |
| J2 | GCT USB4125 (`USB4125-GF-A`), power-only USB-C | VBUS to D501/C501/Q501. D+/D- not brought out. |
| R6, R7 | 5.1k 0603 | CC1/CC2 Rd to GND. A default-USB sink needs nothing else to get 5 V from any Type-C source; there is no PD negotiation, so the board only ever sees 5 V from J2. |
| D500, D501 | Vishay SMAJ15A-E3/61, DO-214AC | One per input, connector side of the FET pair. VRWM 15 V, VBR 16.7-18.5 V, VC 24.4 V at 16.4 A (doc 88390). |
| C500, C501 | 100 nF 0603 | VAC1/VAC2 bypass on the connector side (SLUSDV2C Fig 8-2 shows 0.1 uF at each VINx node). |
| Q500, Q501 | TI CSD87503Q3E | One FET pair per input (below). |

**Why SMAJ15A.** VAC1, VAC2 and VBUS are rated -2 to 30 V absolute maximum (s6.1) and the CSD87503Q3E is a 30 V part
(SLPS661). The barrel takes a 5-12 V wall adapter (the sheet label), so VRWM must clear 12 V with margin: 15 V does,
5 V parts would not. The 24.4 V clamp then stays below the 30 V ceiling of both silicon parts. The VAC_OVP threshold
(POR 26 V, REG10 b5:4, Table 7-26) sits above the clamp voltage; the TVS acts first. Hot-plugging a long cable above
15 V can ring above the clamp: the optional 2 ohm + 2.2 uF input snubber (SLUSDV2C Note 1, Fig 8-2) is **not fitted**.
Both TVS are unidirectional with the cathode on the protected net. A reverse-plugged barrel adapter would forward-bias
D500 and short the adapter through it; nothing on the board limits that current (no fuse). Treat as an open item;
mark the jack polarity on the silkscreen.

**ACFET/RBFET pair (Q500, Q501).** The BQ25798 turns each input on with a charge-pump gate drive 5 V above the
common source of a back-to-back N-FET pair (Table 5-1, ACDRV). The CSD87503Q3E is a "dual N-channel common source"
30 V device (SLPS661 p1), so one package is both ACFET and RBFET:
- D1 side faces the connector (VINx, also VACx), D2 side faces `+VBUS_CHG`. Both gates (pins 1 and 3) tie to the one
  ACDRV net. Both source pins (2 and 4) tie together. With the gate off the pair blocks in both directions.
- RDD(on) 21.9 mOhm max at VGS 4.5 V for the pair (SLPS661 Table 5.1). At 3 A that is 0.2 W, against a 2.6 W package rating.
  VGS(th) max 2.1 V is well under the 5 V drive, and VGS abs max is 20 V.
- SLUSDV2C gives **no FET requirements** (no Rdson, Qg or VDS figure); the choice above is inference from the 30 V
  abs max and the 5 V gate drive.
- Fig 8-2 draws a gate zener and a series resistor around the pair inside an "Optional" box. Whether each is
  individually optional is unclear in the data sheet; neither is fitted here. Open item.

**Port priority and what the mux does (s7.3.5, s7.3.5.4).**
- Port 1 (barrel) wins if both inputs appear at the same instant; otherwise the **first valid input wins**, and the
  second pair stays off until the first drops (VAC_UVLO, VAC_OV or IBUS_OC) at which point the charger swaps by itself.
  Firmware can swap with EN_ACDRV1/2 (REG13 b6/b7), never both at once.
- Both pairs must be detected at POR (ACDRV not shorted to GND, s7.3.4 step 2).
  Unused-pair behaviour is documented only for pair 1, not pair 2, which is why both pairs are fitted.
- Consequence for the user: plugging the barrel in while on USB does **not** switch over. USB stays until it
  is removed, unless firmware swaps.

**BC1.2 detection runs only on VAC1 (s7.3.4.5, s7.3.5).** The USB-C port is VAC2 and gets no detection at all, so a
USB source's capability is invisible to the charger. The barrel has no D+/D- lines, so detection on VAC1 would be
inconclusive. D+/D- are therefore left no-connect (SLUSDV2C Table 5-1 gives no unused-pin instruction; **not found**),
and firmware clears AUTO_INDET_EN (REG11 b6, POR 1). Even if detection runs once at plug-in (up to 2 s) and writes
IINDPM, it cannot exceed the ILIM_HIZ clamp while EN_EXTILIM = 1, so the hardware limit below is what keeps both
ports safe.

## Charger: BQ25798 (U1)

| Ref | Value | Role |
|---|---|---|
| U1 | BQ25798RQMR, QFN-29 RQM (`Texas_RQM0029A`) | 1S charger. 3D model not installed. |
| L500 | Coilcraft XFL4020-102MEC, 1 uH | DCR 11.9 mOhm max, Isat 4.5 A (10 % drop) / 5.1 A (20 %), Irms 8.0 A (20 C rise) (Coilcraft 745-1) |
| R500 | 3.0k 1 % | PROG |
| R501 / R502 | 255k / 105k 1 % | ILIM_HIZ divider from REGN |
| R503 / R504 | 9.31k / 590k 1 % | TS bias, REGN to TS / TS to GND |
| R505 | 100R | BATP series resistor to the pack + |
| R506 / Q502 / R507 | 10k / 2N7002LT1G / 100k | /CE fail-safe (below) |
| C502 / C503 | 47 nF | BTST1 / BTST2 |
| C504-C506 | 100 nF + 2x 10 uF 25 V 0805 | VBUS |
| C507-C510 | 100 nF + 3x 10 uF 25 V 0805 | PMID |
| C511-C516 | 100 nF + 5x 10 uF 0603 | SYS |
| C517 / C518 | 2x 10 uF 0603 | BAT |
| C519 | 4.7 uF 0603 | REGN |
| C520 | 1 nF 50 V 0402 | SDRV (no ship FET) |

### PROG: 1S at 1.5 MHz = 3.0 k

PROG is read once at POR and sets both cell count and switching frequency (s7.3.2, Table 7-1): 3.0 k = 1S / 1.5 MHz,
4.7 k = 1S / 750 kHz. The typical-application figures show 6.04 k, which is the **2S** / 1.5 MHz row; do not copy it.
The inductor forces the choice: 1 uH is allowed only at 1.5 MHz and 2.2 uH only at 750 kHz (s8.2.2.2). Isat must exceed
the larger of input current and ICHG plus half the ripple, and be at least 2 A for PFM pulses. Worst-case ripple at
VSYS 4.2 V, VBUS 12 V is 4.2 x 7.8 / (12 x 1.5 x 1.0) = 1.82 A p-p (Eq. 5, my arithmetic). The inductor carries the
system load as well as the charge current (NVDC buck), so the worst-case peak is ICHG 3 A + ISYS about 0.9 A (the ~1.2 A
at 3.0 V battery budget of `regulation_notes.md` Sec 3 is about 0.9 A at VSYS 4.1 V) + ripple/2 0.9 A = **about 4.8 A** at
12 V in. That is above the 4.5 A Isat (10 % drop), inside the 5.1 A Isat (20 % drop) (Coilcraft Doc 745-1), and next to the
5 A ISW recommended maximum (SLUSDV2C Table 6.3). It occurs only with a 12 V barrel, a full 3 A charge and a peak system
load together, and the inductance simply sags a little further; **accepted** for now. Firmware option if a margin is
wanted: cap ICHG to about 2.5 A whenever the barrel is above about 9 V (peak then about 4.3 A).

POR defaults for 1S (Table 7-2): ICHG 1 A, VSYSMIN 3.5 V, **VREG 4.2 V**, IINDPM 3 A (Table 7-18). 4.2 V is above the
pack's 4.125 V limit, which is the reason charging is held off in hardware until firmware has written VREG.

### Capacitor bank

Values follow SLUSDV2C Fig 8-2 (the typical circuit for the dual-input case). Datasheet minimums are **effective**
capacitance after bias derating (s6.3): VBUS 2 uF, PMID 4 uF, SYS 6 uF, BAT 3 uF. BTST caps are 47 nF (10 V or higher),
REGN is 4.7 uF 10 V (Table 5-1).
- VBUS/PMID are 25 V parts because the barrel can be 12 V ("25 V or higher preferred for up to 20 V input", s8.2.2.3).
  The datasheet says nothing about derating curves. 2x10 uF and 3x10 uF X5R at 12 V will lose a large share of their
  nominal value; the sizing assumes each part keeps well over 20 % at 12 V (estimate, **Samsung DC-bias curves not checked**).
- SYS and BAT are 10 V 0603 parts, used at up to 4.55 V (the SYS ceiling with charging disabled). Same caveat.
- The 100 nF caps at PMID and SYS are the ones SLUSDV2C s8.4.2 calls critical for noise filtering: same layer as the IC,
  closest parts to the pins. This is a layout rule for the hand-routed board.
- SLUSDV2C Table 5-1 says STAT, INT and the I2C lines each pull up through 10k; the figure shows an LED on STAT.

### Input current limit: ILIM_HIZ divider (500 mA)

**Why a hardware limit at all.** The USB-C port is VAC2: no BC1.2 detection, no PD, so IINDPM would sit at its
3 A POR value (Table 7-18) with no way to learn what the source can give. ILIM_HIZ sets a **high clamp on IINDPM**:
the host cannot program IINDPM above it after POR unless EN_EXTILIM (REG14 b1, POR 1) is cleared (s7.3.4.3). It acts on
the converter's input current, after the mux, so it limits **both** ports.

**Equation (1):** V(ILIM_HIZ) = 1 V + 0.8 Ohm x I_LIM, valid for 1 to 4 V (s6.5). Below 0.75 V the converter stops
switching (HIZ); below ~1.08 V the clamp is taken as 100 mA.

**Divider.** R501 = 255k from REGN, R502 = 105k to GND, ratio 105/360 = 0.29167:

| REGN | V(ILIM_HIZ) | I_LIM |
|---|---|---|
| 4.6 V | 1.342 V | 427 mA |
| 4.8 V (typ, VBUS 5 V) | 1.400 V | **500 mA** |
| 5.0 V | 1.458 V | 573 mA |
| 5.2 V | 1.517 V | 646 mA |

(Computed 2026-12-23 with `python3 -I`.) 1 % resistors add about +/-25 mA, so the full band is roughly 400-675 mA.
The pin leakage is a further term: ILEAK_ILIM is +/-1.5 uA (Table 6.5, specified at VILIM_HIZ = 4 V), and through the
divider's Thevenin resistance 255k || 105k = 74.4 k that shifts the pin by up to +/-0.11 V, which Eq. 1 turns into up to
**+/-140 mA** more. The specification point is 4 V rather than the 1.4 V used here, so the real figure is probably lower,
but it is not bounded by the data sheet. It only widens the power-up backstop; the IINDPM register write remains the
real limit. If a tighter backstop is wanted, scale the divider down at the same 0.29167 ratio (for example 100k / 41.2k,
Thevenin about 29 k, leakage term about +/-55 mA).

REGN is not fixed: 4.6-5.0 V (typ 4.8) at VBUS = 5 V, 4.8-5.2 V (typ 5.0) at VBUS = 15 V, with a 20 mA load (s6.5).
**No divider off REGN can be both exact and a hard cap**; a divider that never exceeds 500 mA for REGN up to 5.0 V
(107k / 41.2k) would give 418 mA at 4.8 V. 255k/105k centres on 500 mA at the USB case, and so the
clamp can be up to ~146 mA over 500 mA. **Firmware therefore also writes IINDPM = 500 mA** (the data sheet accuracy
at IINDPM = 500 mA, VBUS 9 V is 415/460/500 mA min/typ/max, never above 500 mA, s6.5). The pin clamp is the
power-up and watchdog-reset backstop; the register is the accurate limit.

The divider hangs on REGN rather than +3V3 on purpose: at cold start +3V3 is itself made from SYS, so the pin
would read low and the charger could sit in HIZ forever. The data sheet reads the pin "at POR, before the converter
starts switching" (s7.3.4.3); **whether it is re-read later is not stated**.

Fig 8-1 shows 127k/100k, which is 2.2 V and 1.5 A and does not match its own 3 A design table. Not copied.

**Cost of the limit.** Whatever is left of 500 mA at the input is shared by the system load and the charge current.
At 5 V that is about 2.5 W before converter losses, so charging a 15 Ah pack from USB with the system running will take
roughly 70 h (about 0.2 A into the cells after a 0.3 A, 5 V system load; my estimate), which is longer than the charger's
fast-charge safety timer allows: see Firmware requirements item 5. The barrel can go higher: firmware clears EN_EXTILIM, then raises IINDPM.

### TS: pack thermistor network (R503, R504, TH500, J501)

The pack has **no under-temperature charge protection** ("Under-Temperature in Charge: N/A", GlobTek spec p5-6) and
only a hot-side trip (45 C, release 40 C, cell surface). The cold side, and a second line of defence on the hot side,
is the charger's TS pin with an NTC bonded to the pack. The pack has no NTC wire, so TH500 (leaded Semitec 103AT-2,
10 k, B25/85 3435 K, `on_board=no`) is bonded to the cells and wired to J501 (JST PH, S2B-PH-K-S(LF)(SN)).

**Topology (s7.3.9.5.1, Fig 7-12):** R503 (RT1) from REGN to TS; R504 (RT2) from TS to GND; the NTC in parallel with
RT2. V(TS)/REGN = Rp / (RT1 + Rp), Rp = R_NTC || RT2. The datasheet's own example for a 0-60 C window uses
RT1 = 5.24k and RT2 = 30.31k (Eq. 2/3); here RT1 = 9.31k and RT2 = 590k is a deliberate **0-45 C** window matching the
pack (GlobTek: 0-45 C in charge). RT2 = 590k is almost open, so the network is effectively RT1 + NTC.

TS comparators are percentages of REGN (Table 6.5): T1 73.3 % rising (cold suspend) / 72.0 % falling; T5 34.2 %
falling (hot suspend) / 35.5 % rising. T2 (cool) and T3 (warm) are programmable. Threshold temperatures:

| Threshold | %REGN | B = 3435 K model (on the sheet) | Semitec table, log-interpolated |
|---|---|---|---|
| T1 rising: cold suspend | 73.3 | 1.6 C | 0.5 C |
| T1 falling: cold resume | 72.0 | 3.1 C | 2.1 C |
| T5 falling: hot suspend | 34.2 | 44.8 C | 45.3 C |
| T5 rising: hot resume | 35.5 | 43.1 C | 43.6 C |

The B-model is the same as `bq/ts_calc.py`; on the datasheet's own 5.24k/30.31k network it reads 1.0 C where the
datasheet says 0 C, so it is about 1 C high at the cold end. The table column interpolates Semitec's published R-T
points (Cat.No.112 L: 0 C 27.28k, 10 C 17.96k, 40 C 5.827k, 50 C 4.160k), which is more faithful at 0 C because B25/85
is up to 5 % off the table near 0 C. Real cold suspend is therefore **about 0.5 C typical** (Semitec table) to 1.6 C
(B-model), and hot suspend **about 45 C**. Comparator tolerance is on top: with T1 rising at 72.4 / 73.3 / 74.2 %REGN
(Table 6.5 min / typ / max) and the Semitec 0 C 27.28k / 10 C 17.96k points, the cold edge is **+1.6 / +0.5 / -0.7 C**
(my arithmetic, 2026-12-23: Rp = 9.31k x r / (1 - r), R_NTC = Rp || 590k removed, log-interpolated). T5 (+/-0.5 %REGN) adds
roughly another +/-1 C on the hot side, and resistor and NTC tolerance are not in the data sheet.
**The cold cut-off can land about 0.7 C below 0 C at the comparator's worst edge**; the pack's lower limit is 0 C and the
pack has no under-temperature protection of its own. Unverified until measured on a chilled pack. If it is too low, bias
the window up a little at bring-up (the hot edge moves with it, so check both on the chilled and heated pack).

**Failure modes of the network (my arithmetic):** an unplugged or broken NTC reads RT2/(RT1+RT2) = 98.4 % of REGN, far
above T1, so charging suspends (also "TS pin fault due to missing thermistor", s7.3.6). A shorted NTC reads 0 %, below
T5, so charging also suspends. Both fail safe.

**JEITA zones do not line up with the default settings.** The default TS_WARM "45 C" setting maps to about 32 C on this
network, and the default JEITA_VSET is VREG - 400 mV, which would cut VREG to 3.72 V from about 32 C. Setting TS_WARM to
its 50 C option puts the warm zone entry near 36 C (B-model 36.2, table 36.6), which matches the pack's 35 C CV step.
Cool side (T1-T2): JEITA lowers **ICHG only**, never VREG (default ISETC 20 %), but the pack wants 4.000 V below 5 C.
JEITA lowers VREG on the warm side only (s7.3.9.5.1). JEITA registers and TS_IGNORE are **reset by watchdog expiry**
(Tables 7-33/34), back to the defaults above.
See Firmware requirements for what firmware must do.

### /CE fail-safe

EN_CHG POR is **1** (REG0F b5, Table 7-25), so with nothing else, a charger that has just powered up will charge to
the POR VREG of 4.2 V at 1 A. The /CE pin is the only hardware default-off: charging needs EN_CHG = 1 **and** CE low
(s7.3.9.1), and the data sheet lists no internal bias on CE, so it must be pulled one way or the other (Table 5-1:
"do not leave floating").
- R506 10k pulls /CE up to REGN, so CE high (disabled) is the default.
- Q502 (2N7002LT1G) pulls /CE low when the nRF9151 drives **CHG_EN (P0.24)** high. R507 100k holds the gate low while
  P0.24 is a floating input or the MCU is in reset, brown-out or dead (+3V3 gone), so charging then stays off.
- CE threshold: VIH 1.3 V / VIL 0.4 V, abs max 6 V (Tables 6.5, 6.1); REGN is at most 5.2 V.
- Why not pull /CE up to +3V3: a pull-up on a rail that is itself dead in the failure case gives a floating pin. REGN
  exists whenever the charger has a source.

A hung MCU that leaves CHG_EN high is **not** caught by this alone; see watchdog requirements below. The pack's OV
trip is 4.225 +/- 0.05 V (GlobTek spec p5), while VREG at the 4.2 V POR default can be up to 0.95 % high
(Table 6.5, about 4.24 V), which is inside the trip band.

### STAT and INT

- **STAT** (pin 1): open drain, abs max 6 V and 6 mA sink (Tables 6.1/6.5, VOL 0.4 V at 5 mA). Drives the green charge
  LED **D5** through **R30 1.5k from `+VSYS`** (Indicators sheet). Low = charging (including recharge and
  top-off), high = done, HIZ or disabled, 1 Hz blink = fault that suspends charging (s7.3.11.1, Table 7-11). VSYS stays
  within 3.5-4.55 V, under the 6 V limit. LED current at that VSYS is roughly 1-2 mA (not recomputed
  for the BQ25798; check brightness on the bench).
- **INT** (pin 21): open drain, an active-low **256 us pulse**, not a level (Table 5-1, s7.3.11.2). It fires for the
  18 sources listed there, including watchdog expiry and power-up ("I2C is ready"). Routed as **`CHG_INT` to nRF9151
  P0.27** (U20 pin 45), with **R39 2.2k to +3V3** on Connectivity and TP146. Firmware needs an **edge-triggered
  (falling) GPIO interrupt** and must read the FLAG registers, which clear on read. Pull up to +3V3, never `+VSYS` or
  `+VBAT` (the rule from the former MAX17048 pull-ups: `+VBAT` reaches 4.2 V, above the nRF I/O limit). TI suggests
  10k; 2.2k draws 1.5 mA only while the 256 us pulse is low, well under the 5 mA VOL limit.
- **No PG, no LBO pin.** PG is the register bit PG_STAT (REG1B b3); the old nPG/nSTAT1_LBO LEDs are gone. Firmware reads
  REG1B over I2C. Battery low is the pack gauge's job.
- GPIO assignment record: `docs/decisions.md` (open item, W9) originally said to route INT to P0.24. As drawn, INT took P0.27
  (freed by the MAX17048 ALRT) and **P0.24 became CHG_EN**. That spends the last spare nRF9151 GPIO.

### BATP and QON

- **R505 100R** from BATP to the pack positive terminal: "place 100 ohm series resistance" (Table 5-1, BATP). The optional
  47 nF BATP-to-GND cap of Figs 8-2/8-3 is not fitted. Route BATP and TS away from SW1/SW2 (s8.4.1 rule 7).
- **QON** is left unconnected: it has an internal pull-up (about 200 k, s6.5); tying it low for 10 s resets system power
  (s7.3.12.3). Whether that reset works with no ship FET declared is not stated.
- D+/D- no-connect flags as above.

## Battery pack and J500

| Ref | Part | Notes |
|---|---|---|
| J500 | Molex 39-28-1043 (Mini-Fit Jr, 2x2, 4.20 mm) | Footprint: stock `Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical`. **Pin numbering and footprint unverified.** |
| TP415 | `+VBAT` | |
| TP416 | `CHG_TS` | |
| TP417 | `CHG_REGN` | Was `BATT_RAW` on the old sheet. |

Pack: **GlobTek BL5000C21701S3PFTM104IBC1NN**, 1S3P LR2170 (21700), 15 Ah, 3.60 V nominal, built-in protection and a
BQ27742 gauge (spec Rev A4, p2/p4). It is charged CC/CV by an external charger (the BQ25798) and has no built-in charger.

Connector pins (spec p8, p11): **1 P+, 2 P-, 3 SCL, 4 SDA**, mating Molex housing 39-01-2040 with terminal
39-00-0038 "or equal". Wire: 18 AWG power, 22 AWG signal, about 100 mm. J500 pin 1 goes to `+VBAT`, pin 2 to GND,
pins 3/4 to `I2C_SCL`/`I2C_SDA`.

**Unverified:** Molex's own drawing could not be fetched. 39-28-1043 is the former 5566-04A, without a peg, per distributor
listings. The stock KiCad footprint was drawn from Molex's 39281043 sales drawing, with pads 1/2 on one row and 3/4 on
the other (1 across from 3, per the Mini-Fit convention). I could not confirm the pin-1 side or the latch/key
orientation. **Verify against the sales drawing before fab.**

**Pack charge limits (GlobTek spec Rev A4, p4-6):**

| Condition | Limit |
|---|---|
| CV, 0-5 C | 4.000 V |
| CV, 5-35 C | 4.125 V |
| CV, 35-45 C | 4.000 V |
| CC, 0-10 C (1S3P) | 1.125 A |
| CC, 10-45 C (1S3P) | 3.0 A |
| Pre-charge (any cell < 3.00 V) | 1.125 A or less |
| Termination | 0.75 A |
| OV trip / release | 4.225 +/- 0.05 V / 4.100 +/- 0.05 V |
| UV trip / release (discharge) | 2.80 +/- 0.05 V / 3.10 +/- 0.05 V |
| Charge temperature | 0 to 45 C ambient; over-temp trip 45 C, release 40 C; under-temp **none** |

The BQ25798 steps VREG in 10 mV, from 3.00 V, so 4.125 V cannot be programmed. **VREG = 4.12 V** it is. At the data
sheet's -0.45/+0.95 % accuracy (Table 6.5) that is up to about 4.159 V, below the 4.175 V lower edge of the OV trip band.

**I2C bus.** Pack gauge BQ27742 at **0x55** (SLUSBV9D s7.6.2), BQ25798 at **0x6B** (s7.3.14.5), IIS2MDC 0x1E,
IIS2DLPC 0x19. The old MAX17048 (0x36) is gone. The bus pull-ups are **R37/R38 3.3k to +3V3** on Connectivity: the pack
has no pull-ups (the spec never mentions any). The gauge's SDA/SCL abs max is 5.5 V and VIH 1.2 V min, so 3.3 V
logic is fine; the BQ25798's VIH/VIL are 1.3 V / 0.4 V. 3.3 k at 3.3 V sinks about 1 mA, at the gauge's VOL test
condition (0.4 V at 1 mA). Things to check at bring-up, because the bus now leaves the board on a 100 mm cable:
rise time (the gauge's tR/tF max is 300 ns at 400 kHz); and the gauge can hold SCL low for up to **4 ms** in FULLSLEEP
(SLUSBV9D s7.3.3.3), plus a 250 ms power-up communication delay (tPUCD), so the I2C driver must tolerate stretching and
retry. Any bus activity wakes it. There is no ESD protection on SDA/SCL at J500.

**Open:** after a pack OV/OC/UV trip the gauge needs to see a charger on PACKP before it re-closes
(SLUSBV9D s7.4.1.2-4); the BQ25798 behaviour into an open or 0 V BAT, and whether this pack recovers from UV with it,
is **not verified** and is a first-article test. Cold start from the pack: VBAT_UVLOZ without a ship FET is
2.50-2.71 V (Table 6.5), below the pack's 2.80 V UV trip, so the charger will POR whenever the pack is closed.
Battery-only quiescent is 17 uA typ (ADC off, 24 uA max) at a **VBAT = 8 V** test point; no 1S figure is given. With
the ADC enabled it is 540 uA typ, so leave `ADC_EN` at its POR 0 unless needed.

## Firmware requirements

These are also written on the sheet. Charging stays off until firmware does them. In order:

1. Write **VREG = 4.12 V**, ICHG, **ITERM = 0.76 A**, **IINDPM = 500 mA**; then drive **CHG_EN** (P0.24) high. Do not raise
   CHG_EN before VREG is written. ITERM 0.76 A is the nearest legal value to the pack's 0.75 A (0.05C x 3 cells)
   termination: REG09 steps are 40 mA from 40 mA (Table 7-20), so 0.75 A cannot be programmed (0.72 or 0.76 A; accuracy is
   +/-14-20 %, Table 6.5). In "default mode" (power-up, before the first I2C write) the charger will charge on its
   own at 4.2 V and 1 A (s7.4.1) if /CE is low.
2. Set **STOP_WD_CHG = 1** (REG09 b5) so a watchdog expiry clears EN_CHG, and kick the watchdog (WD_RST, REG10 b3; 40 s
   default, s7.4.1). Run the **nRF9151 hardware watchdog** so a hung MCU resets, drops P0.24 and returns /CE to REGN.
   s7.3.2 says watchdog expiry resets VREG to the 1S default of 4.2 V, while the REG01 table lists only REG_RST as the
   reset source; **the data sheet contradicts itself, so treat 4.2 V as the worst case.** Whether STOP_WD_CHG itself is
   cleared by expiry is not listed.
3. Pack CV is 4.000 V at 0-5 C and 35-45 C, 4.125 V at 5-35 C; CC 1.125 A at 0-10 C, 3.0 A at 10-45 C. Charger JEITA
   lowers VREG on the **warm side only**, so firmware reads the pack temperature (TS_ADC, REG3F, LSB 0.098 % of REGN, or
   the gauge) and rewrites VREG/ICHG. Program TS_WARM to its 50 C option for a warm zone near 36 C. For JEITA_VSET,
   -100 mV gives 4.02 V, **20 mV above the pack's 4.000 V**; -200 mV gives 3.92 V. The default (-400 mV, 3.72 V) is far too
   low. Cool side: JEITA_ISETC is a current limit only; either suspend there or lower VREG in firmware below 5 C.
4. Barrel above 500 mA: clear **EN_EXTILIM** (REG14 b1), then raise IINDPM. Clear **AUTO_INDET_EN** (REG11 b6).
5. **Fast-charge safety timer.** REG0E POR is EN_CHG_TMR = 1, CHG_TMR = 12 h, TMR2X_EN = 1 (Table 7-24); the options are
   5 / 8 / 12 / 24 h only. The timer counts at half rate while in input-current regulation (s7.3.9.4), which is the
   normal state on the 500 mA USB limit, so 24 h of timer is up to 48 h of wall clock and the default 12 h is 24 h. Filling
   15 Ah at about 0.2 A takes roughly 70 h, so the timer expires first: CHG_TMR_STAT (REG1E b3, Table 7-39) is set, INT pulses, and
   charging stops (a safety timer fault blocks charging, s7.3.9.1) until EN_CHG or /CE is toggled (s7.3.9.4). Set
   **CHG_TMR = 24 h**, and on CHG_TMR_STAT (INT, then read REG1E) **toggle EN_CHG** to restart the cycle; or clear
   EN_CHG_TMR and rely on firmware Ah accounting plus the pack's own protection. Do not set TMR2X_EN = 0: it makes the
   timer run in wall-clock time and expire sooner. EN_CHG_TMR, CHG_TMR and TMR2X_EN are reset by WATCHDOG and REG_RST
   (Table 7-24), so they revert to 12 h after any watchdog fault, and changing CHG_TMR also restarts the timer.
6. Registers reset on watchdog expiry (ICHG, EN_CHG, JEITA and TS settings, AUTO_INDET_EN, the timer settings): re-apply
   1-5 after any watchdog fault. The INT pulse reports the expiry.
7. Leave the ADC off (POR) unless it is needed; read PG_STAT from REG1B.

## Verification status and open items

Nothing here has been built. Every number above is from the data sheets or my arithmetic. The schematic was checked
with `kicad-cli sch erc` only.

- **J500 (Molex 39-28-1043)** footprint and pin numbering unverified, as above.
- **CSD87503Q3E footprint** `bay_station:TI_DTD0008A_VSON-8_3.3x3.3mm_P0.65mm_DualCommonSource` is custom, built
  from the SLPS661 drawing, because the stock `VSON-8_..._NexFET` footprint has one merged pad for pins 5-8 and would
  tie Drain 1 to Drain 2. The datasheet gives pad dimensions (pins 0.63 x 0.30 mm at 0.65 mm pitch, 3.07 mm column spacing,
  two exposed pads about 2.09 x 1.18 mm) but not pad centres; that pad 9 is D1 and pad 10 is D2 is read from the drawing,
  not stated in words. Confirm against TI's recommended land pattern before fab.
- **SMAJ15A** footprint is `D_SMA`; confirm the cathode band against the Vishay outline before layout.
- **BQ25798 3D model** not installed (footprint `Package_DFN_QFN:Texas_RQM0029A` matches the data sheet).
- **D+/D- unused** pin instruction not found in SLUSDV2C; left no-connect.
- **ILIM_HIZ**: REGN spread and 1 % resistors give about 400-675 mA at the pin; whether the pin is re-read after
  POR is not stated; firmware writes IINDPM.
- **Capacitor DC-bias** at 12 V (VBUS/PMID) and 4.5 V (SYS/BAT) not checked against Samsung curves.
- **TS**: 0 C cold edge margin and the JEITA zone settings need a chilled-pack test. 103AT-2 sourcing not checked
  (DigiKey may not stock it).
- **STOP_WD_CHG / VREG-on-watchdog** behaviour: bench test or a TI E2E question.
- **Reverse-plugged barrel**: no fuse; D500 forward-conducts.
- **Pack recovery after a protection trip**, and **I2C rise time** with the pack cable: first-article tests.
- **Input snubber** and **gate zener/resistor** of Fig 8-2: not fitted; reasoning above.
- **W1** closed in firmware (2026-12-23): the U40 EN divider stays, because a higher off point would
  restart above the 3.5 V VSYSMIN this charger holds with a flat pack (`regulation_notes.md`).
- The PCB needs "Update PCB from Schematic" (hand-routed board): 37 new footprints, 20 removed.

Test pads: TP415 `+VBAT`, TP416 `CHG_TS`, TP417 `CHG_REGN`; TP104 `+VBUS_CHG` and `+VSYS` are on
`testpoints.kicad_sch`; TP146 `CHG_INT` is on Connectivity. No current-break link was added: the two regulator break
points (`regulation_notes.md` Sec 5) cover the loads, and a battery-side break would carry up to 3 A of charge current.
