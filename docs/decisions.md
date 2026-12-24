# Decision log

Open calls first, resolved calls below with the reasoning, so we don't
relitigate them. Keep this updated as the team decides things.

## Open

### UWB RF test switches J24-J27 in an outdoor bay station (2026-12-23)

- Hirose says the MS-156C3 is for testing only and to avoid outdoor, high-humidity and
  temperature-extreme environments (catalog Jun 1 2023, p5), but it sits in the always-on RF path of
  each anchor. Decide after first articles whether production boards keep it. Details in Resolved,
  "UWB RF test switches J24-J27 (2026-12-23)".

### UWB front end (QM14070 PA + QM14068 LNA) -- verify before fab (2026-12-24)

- **QM14070 RX through its bypass in reverse** (RFOUT -> RFIN) is implied by the datasheet, not stated.
  Bench-check or ask Qorvo before relying on it; the LNA bypass is stated bidirectional (QM14068 DS Rev L s8).
- **EXTPA lead before the first TX symbol** was not found in DW3000 DS v1.1, against the PA's turn-on of about
  0.5 us (the slowed AGC edge plus the 305 ns bypass -> PA switch). R6x2 (DNP) lets AGC follow EXTTXE instead.
- **AGC edge:** C6x8 (27 pF) sets the 400-500 ns rise time with an assumed 2-3 pF of pin capacitance, which
  the datasheet does not give. Scope it at bring-up and trim C6x8.
- **Group-delay drift vs temperature** is unpublished for both parts. Calibrate antenna delay per anchor and
  per mode, and re-measure at a second board temperature.
- **Footprints:** Qorvo's mask webs are 0.07-0.095 mm and no paste aperture is given; agree both with the fab.
- **QM14070 is not on LCSC** (consign QM14070SB/SR); QM14068 LCSC stock ~101.
- Details: Resolved, "UWB front end: QM14070 PA + QM14068 LNA on all four anchors (2026-12-24)", and
  `bay-station/uwb_frontend_notes.md`.

### nRF9151 redesign -- open risks (2026-11-17)

Raised by the five sheet/firmware handoffs (`bay-station/handoff/*.md`,
`firmware/handoff.md`). The first three block fab outright.

- ~~nRF9151 footprint is a PLACEHOLDER with invented pad positions~~ --
  **replaced 2026-11-18 with Nordic's own DK pad data**, see Resolved
  ("Footprints from vendor sources"). Residual: it has not been checked
  against the PS land-pattern figure, which still needs the PDF (next item).
- **No Nordic PDF could be fetched.** docs.nordicsemi.com served a
  Cloudflare challenge; every nRF9151 PS / HDG / DK fact in this repo was read
  from Nordic's HTML renditions through a text-extraction fetch, not with
  `pdftotext -layout/-raw` (root `CLAUDE.md` rule 1). Figures (pinout drawing,
  reference schematic, package drawing) could not be seen at all. Before fab:
  re-check the 113-pin table against the PDF in both modes, the SPIM
  FREQUENCY table (the 8 MHz figure below comes from the nrfx MDK header),
  the pinout figure (the "slow pins near the RF corner" placement rests on pin
  *numbers* only), and record the PDF revisions. Same caveat for the
  nRF91x1 PTI / `%XRFTEST` facts in `verification-plan.md`.
- ~~U40 (TPS63802) footprint is a PLACEHOLDER~~ -- **resolved 2026-11-18**
  from the rendered SLVSEU9D land-pattern and stencil pages (Resolved,
  "Footprints from vendor sources").
- ~~U3 (BT840) footprint is still missing~~ -- **resolved 2026-11-18**, from
  Fanstel's own Eagle library (same section).
- **UWB SMA launch needs EM simulation.** The SMA footprint is a
  PLACEHOLDER and its 1.52 mm centre pad is far wider than the 50 ohm line;
  the taper / ground cut-back at 6.5 GHz has to be designed, not guessed. The
  connector is now CONSMA020.062-G for the 1.5544 mm board (Resolved, "Bay-station
  component calls made 2026-12-22"); the schematic J20-J23 Value and MPN
  are now CONSMA020.062-G (2026-12-23), but the footprint is still the .042-G placeholder
  and has to be redrawn from the .062-G drawing.
  `uwb_array_notes.md`, RF front end.
- **DW3210 has NO exposed pad (found 2026-11-18; footprint fixed, land pattern still a placeholder).**
  The EP net question is closed by there being nothing to connect. Qorvo
  DW3000 Datasheet v1.1 (two byte-identical copies in `~/Downloads`),
  **Figure 38 "Package Dimensions QFN" (s9.2.1, p49)**, rendered at 300 dpi:
  the bottom view shows 40 peripheral terminals (0.20 +/- 0.05 wide, 0.40 BSC,
  "3.60 Ref." = the 10-pad row span, 0.40 +/- 0.10 side / 0.50 +/- 0.10
  terminal length) and an empty centre -- no exposed pad. Table 2 agrees: the
  QFN column lists 40 pins and the grounds are VSS pins 39 and 40 plus VSS1
  (30), VSS2 (24), VSS3 (25), with no EP row (read with `-raw`; sanity-checked:
  VDD1 = 29, VSS2 = 24, 40 pins). Note 2 on the drawing ("coplanarity applies
  to the exposed pad as well as the terminals") reads as boilerplate shared
  with the rest of the family drawing; nothing on the page dimensions a pad.
  **s7.3 / Figure 35 (p45, "Recommended QFN stack-up")** goes further: the top
  layer under the body is cleared, the text says to remove ground copper from
  under the chip on the Top layer and Inner Layer 1 ("areas shown in the
  picture"), and the first solid ground is Inner Layer 2 (at least 0.45 mm
  from the top). The figure shows Inner Layer 1 cleared under the RF half of
  the body and solid ground with stitching vias under the other half. So **a
  3.6 x 3.6 mm copper pad under the chip, as the current footprint has,
  contradicts Qorvo's own layout.**
  Footprint replaced 2026-11-18 (see Resolved): `bay_station:Qorvo_DW3210_QFN-40_5x5mm_P0.4mm_NoEP_PLACEHOLDER`.
  Still open: terminal length and pad extension against a Qorvo CAD model
  (Figure 38 is a package drawing, not a land pattern), and the Figure 35
  copper keep-out under the body, which is a layout rule, not part of the
  footprint. The Figure 35 photo was read by eye at 250 dpi, not measured.
- **FB1-FB4 (BLM03PG330SN1D): project footprint from Murata's land pattern.**
  Case size is 0201 inch / 0603 metric (0.6 x 0.3 x 0.3 mm). The stock
  `Inductor_SMD:L_0201_0603Metric` pads exceeded Murata's BLM03PG land
  pattern, so the project footprint `bay_station:Murata_BLM03PG_0201` replaced
  it on 2026-12-22, with the land pattern of Murata JENF243A-0020AC-01 s10-1
  (`bay-station/libs/components.csv`). The ENFA0020 PDF itself was never
  fetched; the pads follow the JENF drawing.
- **TCXO: part chosen 2026-12-22 (Epson TG2520CEN), phase noise unproven -- first-article
  measurement required (review W8, 2026-12-23).** The Rakon RPT1490LN had no catalogue ordering
  code for 38.4 MHz (one distributor listed E8246LF, zero stock, RFQ) and is 14.5 x 9.5 x 6 mm; its
  -151 dBc/Hz at 1 kHz was a plot marker, not a limit. TG2520CEN 38.4000M-KFGNNMB replaces it (CMOS,
  so it drops into the LMK1C1104, which wants VIH 0.7 x VDD); Resolved, "Bay-station component calls
  made 2026-12-22". DW3000 DS Table 10 asks for -132 dBc/Hz at 1 kHz and -145 at 10 kHz; the Epson
  figures (-136 / -149) are 3.3 V **typicals** off the datasheet plot, so the margin is only about
  4 dB and nothing guarantees it. The schematic review also found duty cycle sitting at the 40-60 %
  limit. **Not closed until measured**: phase noise at the DW3210 XTI pins and duty cycle on
  **>= 3-5 boards** (one unit proves nothing about the typical-vs-limit gap), pass/fail against the
  DW3000 clock-input requirements -- procedure in `verification-plan.md`, Stage 5, "TCXO first-article".
  **Symbol and footprint swap done 2026-12-23**: a new 4-pin symbol (pin 1 N.C., 2 GND, 3 OUT, 4 VCC)
  and an Epson-pattern footprint, with the Vc divider (R227/R228/C215), TP530 and `TCXO_VC` deleted
  (detail in `bay-station/clock_dist_notes.md`). The "-KFGNNMB" suffix is **confirmed as the plain
  no-Vc TCXO** against Epson's ordering brief (K 2.5-3.3 V, F +/-2.0 ppm, G -40..+85 C, N no OE,
  N no Vc, M default code); the trailing "B" is undocumented (probably packaging). DigiKey lists
  it active with a 20-26 week lead time.
  If it fails, the fallbacks are the other 38.4 MHz candidates read in 2026-11: Epson TG2016SLN
  (-133 typ at 1 kHz, clipped sine, needs the LMK00105-style universal-input buffer in
  `clock_dist_notes.md`), RFM XTC4000 (-130 max, 2 dB short of Table 10, 2.8 V only) and a Rakon quote.
  Ruled out earlier at -130 dBc/Hz: Abracon ASTX-H11, TXC 7Z, Raltron RTX-2520.
- **XTI drive amplitude -- on paper at the limit, not over it; bench-test
  still needed.** Qorvo DW3000 DS v1.1 Table 10 (`-raw`, p14): external
  reference amplitude 0.8 V min, **VDD2 max**, Vpp, AC coupled, 2200 pF
  recommended, SSB phase noise -132 dBc/Hz at 1 kHz; the table's condition is
  "all supplies at 3.0 V". TI LMK1C1104 (SNAS791D rev D, 3.3 V table): VOH
  >= 2.8 V and VOL <= 0.2 V at 1 mA, ROUT 50 ohm. The XTI load is capacitive
  behind a series 2200 pF, so there is no DC load and the output swings
  essentially rail to rail: ~3.3 Vpp at a 3.3 V buffer supply, against a
  limit of VDD2. The buffer and the DW3210s share `+3V3` (3.22-3.38 V), so
  the swing tracks VDD2 and sits at the limit rather than above it -- no
  margin, and overshoot from a fast edge through the 22R is extra. The
  earlier ">= 2.6 Vpp" was a lower bound from the 1 mA VOH, not the likely
  value. Not a certain violation, but not something to fab blind: scope XTI
  (TP6 for A0; TP7-TP9 were cut 2026-11-18, so probe the series cap for A1-A3) for overshoot beyond VDD2 at `+3V3` = 3.38 V; if it overshoots,
  lift R226 and feed the buffer at 2.5 V via TP529 (LMK1C1104 VDD min
  2.375 V, CLKIN stays 3.3 V tolerant) before designing a 2.5 V LDO.
- **Shared RSTn contention.** Four O-H RSTn pins are tied (each via 0R) to
  `UWB_RST_N`; check on first boards that a chip still in POR does not fight
  the others. Fallback is one reset GPIO per anchor, and there are none spare.
- **GNSS LNA has no pre-filter.** HDG *GNSS* warns that coupled LTE TX can
  damage an external LNA and recommends a filter ahead of it; the BGA524N6 RF
  input is 0 dBm abs max. Choose between an LTE-to-GNSS antenna isolation
  budget, a verified 1575 MHz SAW footprint, or an active antenna with an
  integrated SAW and the U24 bypass (R124).
- **No spare nRF9151 GPIO, and all four serial instances are used.** 35
  GPIO-type signals competed for 32 pins. P0.24 was freed on 2026-11-18 and spent on `CHG_EN` on
  2026-12-23, and P0.27 (the MAX17048 `FG_ALRT` pin) became `CHG_INT` (Resolved, "BQ25798 charger drawn
  on Power BMS"). Charger status reaches a GPIO only through `CHG_INT`; the STAT pin drives one LED and
  PG_STAT is read over I2C. Anything new -- a second button, a
  per-anchor reset, the `VSYS_SENSE` divider firmware asked for, a TCXO
  enable -- needs a pin freed elsewhere, an expander, or a move to the BT840.
  ETM trace pins are in use as GPIO, so trace is SWO/RTT only. Candidate ways
  to free pins, from `connectivity_notes.md` section 2, cheapest first (none
  applied; each is a firmware/hardware trade to decide):
  1. ~~`MAG_DRDY` + `MAG_INT` (P0.24/P0.25, 2 pins)~~ -- **done for one pin,
     2026-11-18:** the replacement IIS2MDC has a single INT/DRDY pin, so
     `MAG_DRDY` (P0.24) is gone and `MAG_INT` stays. P0.25 could still be freed
     by polling the magnetometer over I2C at the heading rate.
  2. `ACC_INT2` (P0.26, 1 pin): INT1 alone covers knock/move.
  3. `CHG_INT` (P0.27, 1 pin): the BQ25798 /INT is a 256 us pulse, and every flag behind it is also
     in the I2C status registers, so firmware could poll instead. It costs fault latency, not
     safety: the charger terminates and faults on its own, and `CHG_EN` / the watchdog act in hardware.
  4. `UWB_WAKEUP` (P0.20, 1 pin): DW3000 DS v1.1 Table 2 says SPICSn "can
     also act as a wake-up signal ... out of either SLEEP or DEEPSLEEP", so
     the shared WAKEUP line is redundant if sleep is used at all.
  5. `UWB_SYNC` (P0.21, 1 pin): its use is still open; if the SYNC/OSTR
     scheme is not adopted, free it (R216-R219 stay unfitted).
  6. `LED_LTE` (P0.31) or `LED_SYS` (P0.30): move one LED to the BT840 (it
     already drives `LED_LINK`) as a bridge command, or drive the LTE LED
     from the modem's COEX2 RF-activity pin, which is not a GPIO and is
     currently a test pad only. COEX output levels were not read -- check
     the HDG *COEX* text before relying on it.
  7. `BTN_USER` (P0.29): move to the BT840 and send it over the bridge.
  8. `BRIDGE_RTS` / `BRIDGE_CTS` (P0.02/P0.03, 2 pins): the framed relay is
     COBS + CRC-16 at 1 Mbaud; dropping hardware flow control saves two pins
     at the cost of overrun risk -- a protocol decision, not a free one.
  9. `DBG_UART_TX/RX` (P0.22/P0.23, 2 pins, and a serial instance): run the
     `bringup` shell over the BLE bridge instead; costs the early-boot
     console.
  10. `UWB_IRQ1..3` (3 pins): only A0's IRQ is time-critical; A1-A3 could be
      polled after A0 fires. Not a first choice: it loses the "A0 missed
      the frame but the outer anchors got it" case and the independent
      per-anchor latch the sheet was built around.
  11. An I2C GPIO expander on the existing bus for the slow outputs (LEDs,
      `UWB_WAKEUP`, `UWB_SYNC`): a normal fix; choosing a part is a BOM task
      and none was chosen or verified here.
  Items 1-5 alone free 5-6 pins with no new silicon.
- **8 MHz SPI cap -- budgeted 2026-11-18: not a throughput problem; it
  matters only for A0's reply delay, and that part is an estimate until the
  DW3000 User Manual and a bench measurement are in.** At 8 MHz one byte is
  1 us. Qorvo DW3000 DS v1.1 s4.9.4 gives the transaction formats: fast
  commands are one byte (e.g. "TX now"), fast addressed and full addressed
  headers are 1 or 2 bytes (full reaches 128-byte offsets) followed by as
  many data bytes as the transaction lasts, and a masked write does the
  read-modify-write inside the chip. Table 19 timing (t7/t8 start and end
  margins 23/24 ns, t9 idle 40 ns) is negligible at 8 MHz; the DW3000 itself
  runs to 36 MHz (20 MHz in CRC mode), so the host is the limit.
  - **Readout throughput.** A 40-bit timestamp read is 2 + 5 = 7 bytes =
    56 us on the wire. Even if each anchor needs ~100 bytes (status,
    timestamp, diagnostics), four anchors in series are ~3.2 ms of bus time
    per exchange -- under 4 % occupancy at 10 exchanges/s, perhaps double
    with driver and chip-select overhead. The shared bus serialises the
    anchors but does not limit the update rate in any plausible range.
  - **A0 reply delay (the real budget).** Critical path after A0's RX-done
    IRQ: read the poll RX timestamp (7 B, 56 us), write DX_TIME (2 + 4 = 6 B,
    48 us), one fast command (1 B, 8 us), plus the chip-select edges and the
    nRF9151 GPIOTE-ISR-to-thread and SPIM set-up latency. With the TX frame
    preloaded before the poll arrives, the wire time is ~110 us at 8 MHz
    against ~30 us at 36 MHz, so the cap costs roughly 80 us of the reply
    delay. The software latency was not measured and may exceed the wire
    time. **Not verified:** register offsets, frame lengths, Qorvo's example
    reply-delay constants (User Manual not in hand), and the 8 MHz limit
    itself (nrfx MDK header; Nordic PS PDF not obtained). Do not set the
    delay from this estimate: measure `UWB_IRQ0` (TP13) to TX start on the
    bench and size it from that.
  - If it binds: preload everything except DX_TIME, keep the SPI trace short
    (R150 gives a 33-100R series option), and keep outer-anchor reads off
    the bus during A0's reply window. A separate bus for A0 would need pins
    the GPIO item says do not exist.
- **Third-party copies stand in for several datasheets.** BGA524N6 (Rev 3.5
  from a mirror; its E6327/XTSA1 OPN seen only at distributors), IIS2MDC,
  IIS2DLPC and LIS2MDL (distributor mirrors; the IIS2MDC copy is truncated), Hirose U.FL (not read at all), MFF2 eSIM pad map
  (unverified, DNP part). Replace with manufacturer copies before ordering.
- **RF small parts not chosen:** the active-antenna bias-tee values
  (R122/L100/C122, estimates) and the L101 8.2 nH LQW MPN. (The ESD diodes are chosen:
  TPD1E0B04DPYR, DNP D100 on the GNSS input and fitted D20-D23 on the UWB SMAs; D101 on the LTE
  line must not be fitted, see "Schematic review rev4 (2026-12-23)" in Resolved.)
- **Mounting holes: ground or not.** H1-H4 are NPTH with no net. Recommended
  on the mechanical sheet: plated `MountingHole_3.2mm_M3_Pad_Via` to GND,
  optionally through a 0R per hole to break a ground loop through a metal
  frame. Decide with the enclosure.

### Design review 2026-12-23 -- items still open

From the schematic-only review (warnings W1-W13). The schematic-side fixes are in Resolved
("Design-review fixes, 2026-12-23"); what follows is not drawn, not verifiable from the schematic, or
only partly fixed. The TCXO measurement (W8) is the first-article item under "nRF9151 redesign --
open risks" above.

- **J500 (Molex 39-28-1043) footprint and pin numbering unverified.** The part is the 4-pin Mini-Fit Jr
  2x2 the GlobTek spec (Rev A4) calls for, wired 1 P+, 2 P-, 3 SCL, 4 SDA, but Molex's drawing could not
  be fetched. The footprint is the stock `Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical`. Confirm the
  pad numbering against the Molex drawing **and** the pack's mating-plug pinout before fab: a swapped
  pin would put up to 4.2 V of pack + on the shared I2C bus, above the nRF9151's 3.6 V VDD_GPIO, or
  short the pack through a logic line.
- **Reverse-polarity barrel adapter is not current-limited.** D500 (SMAJ15A, unidirectional) forward-
  conducts and holds VAC1 to one diode drop below ground; whether that stays inside the BQ25798's -2 V
  VAC abs max (SLUSDV2C s6.1) at the adapter's short-circuit current was not checked against the SMAJ15A
  forward curve. There is no fuse or series element, so a reversed adapter is shorted through D500.
  Accept for a centre-positive keyed jack, or add a PTC/fuse ahead of D500.
- **CSD87503Q3E (Q500, Q501) footprint is custom -- confirm against TI's land pattern.**
  `bay_station:TI_DTD0008A_VSON-8_3.3x3.3mm_P0.65mm_DualCommonSource` was built from the SLPS661
  (Sept 2017) s7.2 drawing as read from the rendered page, because the stock `VSON-8_..._NexFET`
  footprint merges the two drains. Which of pads 9/10 is Drain 1 versus Drain 2 comes from the drawing,
  not from words in Table 1. Check it against TI's recommended land pattern (and the symbol's pin 1/3
  gate assignment) before fab.
- **BQ25798 D+/D- left no-connect; the datasheet instruction was not found.** SLUSDV2C was searched
  for how to treat the unused D+/D- pins and no statement turned up, so they are NC (as are QON, which has
  an internal ~200 k pull-up). BC1.2 runs only on VAC1 and firmware clears AUTO_INDET_EN anyway. Confirm
  against the datasheet pin table / TI's EVM schematic before fab.
- **BQ25798 3D model not installed.** The footprint
  `Package_DFN_QFN:Texas_RQM0029A_VQFN-29_4x4mm_P0.4mm` matches the datasheet but has no 3D model here.
  The PCB was updated from the schematic and the charger placed by `place_v2.py` (2026-12-24, parity 0).
- **Wristband VDD 7.0 V abs max against the TVS clamp (W12 follow-up, open).** D3 is now a Vishay
  SMF5V0A-E3-08 (Resolved below), but its VBR max is 7.1 V and VC 9.2 V at 21.7 A, both above the
  MCP73831 VDD absolute maximum of 7.0 V (DS20001984H p2). The TVS limits the surge; it does not
  guarantee VDD stays under 7.0 V at rated current. A hard guarantee needs a series element
  (ferrite bead or resistor ahead of VDD) or an input OVP switch. Not done -- decide whether a
  hand-plugged 5 V USB port justifies it, or accept the residual risk for the prototype.
- **Wristband W13: reverse-cell protection is defeated while USB is present.** Not fixed in the
  schematic; recorded as an assembly requirement instead: a **keyed battery connector** and a
  **pack-polarity check before first connection** (meter on the pack leads against the connector
  silk). The pack is the protected pouch cell chosen 2026-12-22, which does not help against a
  reversed lead. Close this by confirming the connector part is keyed (check `wristband/libs/components.csv`)
  and adding the check to the assembly notes.

### Wristband health sensor (PPG) -- open items (2026-12-23)

The part choice and wiring are decided (Resolved, "Wristband health sensor").
What is not settled or not verifiable from the schematic:

- **VDD-after-VLED+ sequencing: first-article check.** MAX30101 DS 19-8453
  Rev 2, *Power Sequencing and Requirements* / Figure 6, recommends powering
  VDD before the LED supply VLED+. Here VLED+ is `+3V3` and VDD is `+1V8_HR`
  from U7 off `+3V3`, so VLED+ always rises first, by U7's start-up time (not
  read from SBVS277C for this pass). Accepted: it is a recommendation, not an
  absolute-maximum condition, and the LED drivers are off after power-on reset
  (the datasheet gives no failure mode, and we did not test one). On the first
  boards, probe `+3V3` / `+1V8_HR` / `HR_INT` at power-up, confirm U6 ACKs at
  0x57, that PWR_RDY (status register 0x00) is seen, and that no LED lights
  before configuration. Firmware must wait for PWR_RDY before configuring and
  treat a later PWR_RDY (brownout) as "reconfigure".
- **VLED+ minimum 3.1 V against end of discharge.** Red/IR need VLED+ of
  3.1 V min (3.3 typ), same table. `+3V3` is the U5 output and drops out of
  regulation once VBAT falls to about 3.3 V plus U5's dropout (about 3.4 V at
  the 96 mA peak, `wristband/regulation_notes.md`), well above the pack's cutoff,
  so below that the rail follows VBAT down. Firmware should stop PPG
  sampling on a low `VBAT_SENSE` reading before `+3V3` reaches 3.1 V; the
  threshold is not set.
- **Optical window and enclosure.** The data sheet gives no window, air-gap or
  cover-glass guidance. U6 sits on the bottom (skin) side and needs an optical
  window in the case over its aperture, with ambient-light and LED-to-detector
  crosstalk control. Design it from the ADI application notes once the
  enclosure exists; none of that is chosen. The sensor is also not a medical
  device; nothing here claims accuracy for SpO2.
- **OLGA-14 footprint vs land pattern 90-0602.** U6 uses KiCad's stock
  `OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm`. The data sheet's package table
  names land pattern **90-0602** (outline 21-1048, code F143A5+1, "14 OESIP"),
  but the drawing is not in the data sheet and was not obtained, so **pad sizes
  and the paste layer have not been compared with it.** Verify before fab.
- **MAX30101 is single-source and low stock.** Checked 2026-12-22: MAX30101EFD+T
  LCSC C2859066, 8 in stock, about USD 6.30 at 10. The MAX30102EFD+T alternate
  is pin-for-pin but also scarce (DigiKey 0 stock with a 33-week lead, about CAD
  19.48 at 10; LCSC C6454833 0 stock, about USD 14.06 at 10). analog.com showed
  Production in search snippets only (the page was not opened). Buy the
  prototype quantity early; no third source is identified.
- **Vitals over UWB: frame format undefined.** Sending HR/SpO2 bytes in the
  tag's blink/poll frame was discussed with the user as possible. Not designed:
  field layout, update rate, and the effect on air time and tag battery (the
  scheme's premise is one short transmission per fix, `docs/positioning.md`).
  Until it is, readings stay on the tag.

### Environment and georeferencing -- what the enclosure does not cover

The bay station gets an **enclosure** (resolved 2026-09-23), which settles
ingress rating and weatherproofing the SMA/coax and antenna entries.
Those are enclosure-design problems now, not board problems. What a box does
not settle:

- **The enclosure has to pass RF.** The BT840's BLE link to the laptop runs
  off an antenna printed on the module itself, which is inside the box, so a
  metal enclosure kills that link. The nRF9151's LTE-M and GNSS antennas are
  on u.FL pigtails (J10/J11): they can be mounted outside the box, or the box
  must pass 0.7-2.2 GHz as well. Neither antenna placement is decided, so an
  RF-transparent enclosure is the assumption until someone says otherwise.
  The four UWB antennas are already remote on coax and are not exposed to
  this.
- **Temperature range across the BOM.** The interior tracks ambient plus
  self-heating. Nothing has been checked against a range; several parts are
  specified at Tamb = 25 degC in the notes. (Cold *charging* is resolved: see
  the THERM entry under Resolved.)
- **GNSS survey-in warm-up.** Not environmental at all. Absolute coordinates
  are not trustworthy until the average settles, and that restarts at every
  site. With the nRF9151 the GNSS also only runs while LTE is idle (PSM /
  eDRX windows), so warm-up is longer when LTE is busy. Relative UWB
  positioning is available immediately. Decide what the operator sees during
  warm-up so a coarse early fix is not mistaken for a settled one.
- **Magnetometer calibration procedure.** Hard-iron/soft-iron calibration is
  needed per build, and the enclosure is now part of what gets calibrated
  out -- ferrous fasteners or a steel lid sit fixed relative to U10. Calibrate
  with the board in its enclosure, not on the bench. No procedure exists. The
  orientation sheet's keep-out distances (buck inductor >= 25 mm, LTE feed >=
  20 mm) are engineering guidance, not ST numbers; verify by logging heading
  while the buck, charger and LTE TX run.

### Firmware

- **Wristband GPIO.** On `dwm3001c-migration` only 12 of the DWM3001C's 48
  pins were tied (power, GND, SWD, `RESET_N`, `VBAT_SENSE`, and `P0.17` to the
  SOS button); 14 as of 2026-11-18 with `LED_SYS` on P0.14 and `FW_MARKER` on
  P0.22; 16 as of 2026-12-22 with `I2C0_SDA`/`I2C0_SCL` (pads 14/15); 17 as of
  2026-12-23 with `HR_INT` on pad 13 (P0.12) for the health sensor. The module's
  internal nRF52833-to-DW3110 wiring is fixed, so the open part is only what the
  remaining external pins do. (The bay station's allocation is resolved -- see
  Resolved.)
- **BLE link security level.** Nordic's own connectivity bridge ships its BLE
  NUS side off by default because it "is not encrypted or authenticated". The
  bridge skeleton requests encryption (L2) with bonding; decide whether L4
  (authenticated, needs passkey/OOB with no display) is required for a rescue
  deployment.
- **LTE-M service: endpoint, SIM/operator, data budget.** The laptop stays
  primary and the station must run fully with no SIM. Who receives LTE
  reports, at what rate, and on which operator/bands is undecided.
- **No rail-sense ADC net.** Firmware sees rails only indirectly (the BQ25798's ADC and the pack's
  BQ27742, both over I2C, and modem `%XVBAT`; neither register map has been read for this). A `VSYS_SENSE` divider into an nRF9151 AIN would be a
  net-contract change and needs a pin that does not exist today (see "No spare
  nRF9151 GPIOs" above).
- **Never built.** The NCS skeletons (`firmware/bay-station/`) were not built
  with `west`; Kconfig names, `SPI_DT_SPEC_GET` arity, NUS callback signatures
  and SoC dtsi paths come from docs/upstream `main`, not a pinned NCS tree.
  IIS2MDC WHO_AM_I, every BQ25798 (0x6B) and pack BQ27742 (0x55) register, and the DW3210 DEV_ID
  (from Qorvo driver source, not the User Manual) are unverified.
  `firmware/handoff.md`.

### Wristband IMU -- proposed and rejected 2026-09-28

- **No external IMU on the wristband.** Asked for directly; declined, because
  the DWM3001C already contains an ST **LIS2DH12** accelerometer and adding a
  second one costs board area and standby current on the one board in this
  system that can least afford either. The tag is the power-constrained side
  -- the whole TDoA scheme is built around it transmitting once.

  This also upholds the standing rule in `CLAUDE.md`: *"Its BLE radio and
  accelerometer are unused -- do not add parts to 'use' them."* The module was
  bought for its M4 and its UWB radio; the accelerometer is dormant silicon
  that comes along with it.

  **What the module cannot do is measure angular rate.** LIS2DH12 is a 3-axis
  accelerometer and nothing more. Motion detection, wake-on-motion, tilt,
  free-fall and impact are all covered; orientation *during* motion, and
  anything resembling dead reckoning between UWB fixes, are not. **If a gyro
  is ever genuinely required, this decision reopens** -- that would be a real
  gap rather than a duplicate.

  Note the bay station took the opposite decision on the same day, and the
  asymmetry is deliberate: the station is mains-or-large-battery powered,
  fixed, and its orientation feeds the heading that georeferences every fix.
  The tag is worn, tiny and battery-critical.

  The IMU rejection stands. The MAX30101 health sensor added 2026-12-23
  (Resolved) is a separate, explicit user decision and does not reopen it: it
  is not an IMU and not a use of the module's accelerometer.

- **OPEN: motion-gating is not free in hardware, and the pull-up question is
  still unverified.** `wristband/README.md` described motion-gating the UWB as
  "the largest battery lever available" costing "nothing in hardware". That
  was wrong, and the hardware part is now done: `I2C0_SDA` (pad 14, nRF52833
  P0.24) and `I2C0_SCL` (pad 15, P1.04) are wired out as nets of the same name
  with **R14/R15 = 4.7k external pull-ups to `+3V3`** (2026-12-22; DS Rev B
  Table 2 describes the pads as the I2C of the nRF52833 and the LIS2DH12;
  `wristband/regulation_notes.md`). The bus is now shared with the health
  sensor U6 (MAX30101, 0x57) alongside the on-module LIS2DH12 (0x19); the
  addresses do not collide.

  Still open: whether the module carries its own pull-ups. DS Rev B is silent
  and Qorvo's module schematic is behind a login wall (Nordic DevZone case
  340138 needed `bias-pull-up` on the DWM3001CDK). If it does, R14/R15 may go
  DNP after a scope check, but note that with U6 on the bus the parallel
  resistance and the total bus capacitance must be re-checked, not assumed.
  Firmware reaching the accelerometer is still unwritten; INT1 (P0.16) is not
  on any module pad, so wake-on-motion works only inside the nRF52833 firmware
  or by polling.

### Level shifting and pull-ups -- audited 2026-09-28, re-checked 2026-11-17

- **No level shifters are needed anywhere in this design, on either board.**
  Audited in answer to a direct question, and re-checked for the nRF9151 host.
  The result depends on one choice, recorded here so it does not get reversed
  by accident: **pull the I2C bus up to `+3V3`, never to `+VBAT` or `+VSYS`.**

  Every digital part is 3.3 V-native or 3.3 V-tolerant: DW3210 (VDD1
  1.62-3.6 V, and VDD1 supplies the I/O), nRF9151 (`VDD_GPIO` 1.7-3.6 V, fed
  from `+3V3`; nRF9151 PS *Operating conditions*, HTML), Fanstel BT840 /
  nRF52840 (1.7-3.6 V), IIS2MDC and IIS2DLPC (separate VDD_IO, on `+3V3_SNS`),
  LMK1C1104 (CLKIN 3.3 V-tolerant at every VDD). The nRF9151's only sub-3.3 V I/O -- the 1.8 V SIM, MAGPIO and
  MIPI RFFE pins -- are sheet-local and talk to 1.8 V parts or nothing.

  Two parts hang off the battery rail and so look like a problem: the **BQ25798 charger** (BAT is
  its supply side) and the **pack's BQ27742 gauge** on the `J500` lead. Neither is, from SLUSDV2C and
  the GlobTek spec (Rev A4):
  - I2C is **open-drain**. No device drives the bus high; the bus voltage is set entirely by the
    pull-up rail. A part on a 4.2 V supply still sees a 3.3 V bus.
  - The BQ25798 reads **VIH 1.3 V / VIL 0.4 V**, so 3.3 V is read correctly, and its logic pins are
    rated -0.3 to 6 V absolute max (s6.1). The pack's SDA/SCL are rated 5.5 V absolute max and the
    pack has **no pull-ups of its own**, so the board's pull-ups are the only ones.

  The hazard runs the *other* way: pulling the bus to `+VBAT` (up to 4.2 V, 4.125 V at the pack's CV)
  would put that voltage on Nordic GPIO rated to 3.6 V.

  The same over-voltage reasoning is why charger status is **not** routed to a GPIO as a level:
  STAT (open-drain, 6 V abs max) drives D5 through R30 from `+VSYS` and nothing else, and the one
  line that does reach the nRF9151, `CHG_INT`, is an open-drain pulse pulled up to `+3V3` by R39.
  (`connectivity_notes.md` section 2.)

- **Pull-ups: three are required.** Placed 2026-09-28 as R37 (SDA), R38
  (SCL), R39 (the interrupt line, `CHG_INT` since 2026-12-23) to `+3V3` on `connectivity.kicad_sch`;
  before that the bay station had **zero** I2C pull-ups. The bus now carries four devices: BQ25798 0x6B,
  the pack's BQ27742 0x55, IIS2MDC 0x1E and IIS2DLPC 0x19. I2C is open-drain and cannot return high
  without pull-ups; `CHG_INT` is separately open-drain and needs its own.

  **R37/R38 are 3.3k, R39 is 2.2k -- derived, not defaulted** (changed from
  2.2k on 2026-11-17 for the nRF9151):
  - Lower bound, from the weakest sink on the bus: the nRF9151 standard-drive
    IOL is >= 1 mA at 0.4 V (PS *GPIO*, HTML), so Rp(min) = (3.3 - 0.4)/1 mA =
    **2.9k**. The old 2.2k was sized for the nRF52840.
  - Upper bound, from the I2C-bus specification (NXP UM10204,
    tr = 0.8473 x Rp x Cb, 300 ns): 3.3k allows **~107 pF** at 400 kHz. The bus
    now also leaves the board on the pack lead, which adds capacitance nobody has measured: check the
    rise time at bring-up, and run 100 kHz if it is above that.
  - R39 stays 2.2k: only the BQ25798 sinks `CHG_INT` and the nRF9151 only reads it.

  The existing pulls elsewhere are all correct and unrelated: R10-R17 (10k
  DW3210 SPI-mode straps), R25-R28 (100k DW3210 IRQ pull-downs, Qorvo
  Figure 11), R224 (100k `UWB_WAKEUP` pull-down), and the wristband's 5.1k CC
  resistors, which are mandatory USB-C pull-*downs*. `RESET_MCU_N` has **no
  pull-up anywhere**: Nordic's HDG *nRESET* says an external pull-up is not
  allowed (13k internal to 2.2 V).

### Critical path for the bay station

- **Baseline length: 1 m as specified, but bigger is nearly free.** Corrected
  2026-09-19: cable loss was previously recorded as the constraint on
  baseline. It is not. With ~17 dB of link margin and ~1 dB/m for decent coax
  at CH5, even 5 m spends under a third of the budget. **The real cap is the
  size of rigid frame the team is willing to build.** This matters because at
  1 m the 10 cm target depends on averaging, while at 3 m it falls out of a
  single shot -- the cheapest accuracy in the design, costing no parts and no
  firmware. Decide the frame size deliberately rather than defaulting.
- **Cable loss per metre at 6.5 GHz for the chosen coax** -- still worth
  verifying (every figure quoted so far is an estimate), but it is no longer
  a gating number. It sets how much of the 17 dB you spend, which feeds
  timestamp precision via SNR.
- ~~Import vendor footprints for BT840 and DWM3001C~~ -- **done 2026-11-18**,
  from the vendors' own files (Resolved, "Footprints from vendor sources").
  Pad naming was checked programmatically: the BT840 footprint has exactly
  the symbol's 65 pad names and the DWM3001C footprint exactly pads 1-48.
  Vendor DWM3001C pin 18 is simply pad "18" in Qorvo's library -- it carries
  no extra information about the pin's function, which the datasheet still
  leaves undocumented in Table 2.
- ~~Reconcile the BT840 pin count~~ -- **resolved at 65, after a wrong turn.**
  The datasheet summary says 45 LGA while its own Pin Function table lists
  49 designators. An intermediate revision of this symbol dropped F0-F3 to
  reach 61, reasoning that they are bare "Ground pad" entries with no ball
  reference and that 16+45=61 matched Fanstel's library component. **That was
  wrong.** A real BT840 footprint shows F0-F3 as 1.4986mm SQUARE pads, far
  larger than the 0.6mm circular signal pads -- physical pads that must be
  soldered and grounded. The stated 45 evidently counts only signal pads.
  Symbol models all 65. Three agreeing numbers were agreeing with each other,
  not with the part.
- **Array calibration procedure and fixture.** Not optional -- the design
  does not close without it. Table 14's +/-6 cm generic-calibration residual
  would give ~85 cm of position error at a 1 m baseline, three times worse
  than the loosest target. Measured once at manufacture, since the rigid
  frame fixes both geometry and cable lengths.

  **Note the two halves are not the same job** (full treatment in
  `positioning.md`):
  - **A0** needs its *absolute* antenna+cable delay. Error maps 1:1 into
    radial range error. Needs a known true distance to measure against.
  - **A1-A3** need their delay *relative to A0*. Error is amplified by
    `range/B` -- 10x at 10 m on a 1 m baseline -- so these must be ~10x
    tighter than A0's (~1 cm equivalent path, vs ~10 cm for A0). They do
    *not* need a known distance, only the same signal observed
    simultaneously, so tag-position error largely cancels.

  The harder target is also the one needing less reference equipment. Design
  the fixture around that. The procedure is drafted in
  `verification-plan.md` ("Array calibration procedure").
- **Captive vs. detachable antenna assembly.** A user-swappable cable
  invalidates the delay calibration. Leaning captive; confirm against
  serviceability requirements. (This used to be partly a regulatory question
  too -- see the certification entry under Resolved, which removes that half
  of it.)
- **Multi-instance DW3000 driver.** This design drives four DW3210s from one
  host; the common community driver (`br101/dw3000-decadriver-source`) was
  trimmed to one DW3000 per board, and the trimmed Qorvo 08.02.02 API is
  implicitly single-instance. Find the per-chip selector in the untrimmed
  source, else wrap it and swap the global context under a mutex. **The move
  to the nRF9151 removes the old "vendor grain" argument**: Qorvo's reference
  stack targets the nRF52840, and Qorvo publishes no Zephyr/NCS support and no
  TDoA reference for this use (staff reply on the Qorvo forum, 2026-08-10).
  Scope it before it surprises anyone.
- **Timestamp synchronization remains a schematic sign-off gate (reviewed 2026-12-21).**
  The DW3000 Family User Manual v1.1, section 7.1, pp66-67
  ([PDF mirror](https://manuals.plus/m/d7a25b05c0c68d4de68137529f9ece5bd34dbf96c4ca611715e06b86733c0a94.pdf)),
  is now readable. Its OSTR method uses a shared reference plus an external
  SYNC event to align internal timebases; sharing the oscillator alone is
  not evidence of aligned timestamps. Distribution and device delays still
  require calibration. Keep `UWB_SYNC` and R216-R219 available. Before
  finalizing their population, verify the applicable silicon/manual revision,
  SYNC timing/distribution, reset sequence, and repeatability. This review
  does not change DNP flags or claim bench validation.
- **Mechanical frame design**: the rigid structure carrying the four
  antennas, including the A0 out-of-plane offset (see `positioning.md`).
- **Firmware is on the critical path.** The NCS skeletons, board definitions
  and bridge protocol exist (`firmware/`, Resolved below) but nothing has been
  built or run, and the accuracy target is not met without the array
  calibration routine. Task list in `../firmware/README.md`.

### Everything else

- **Bay station LTE-M uplink backend** -- see "LTE-M service" under Firmware.
  The laptop side is resolved: a framed relay over BLE carrying raw
  timestamps, solved on the laptop (Resolved below).
- **UWB link parameters**: PRF, preamble, data rate, update rate, and
  multi-tag scheduling. (Channel is resolved -- CH5, see below.)
- **Antenna part selection.** UWB candidates covering CH5, existence and band
  confirmed from vendor product pages but full datasheets not yet pulled:
  Taoglas UWC.01 (6-8 GHz SMD chip), ILA.68 (LTCC 6-8.5 GHz), UWCCP.01
  (circularly polarized). Abracon ACR1004U is 3-6 GHz and does **not** cover
  CH5. Verify before BOM. The LTE-M and GNSS antennas are not selected either
  (`components.csv`).
- **PCB layer count / stackup for the WRISTBAND** -- still a layout-phase
  call, likely 4-layer for RF. The bay station's is resolved and is now in
  the board file; see Resolved below.
- **Wristband module keep-out and edge spacing** -- two real DWM3001C
  datasheet requirements, neither actionable until layout starts:
  - **Section 7.1**: minimum 10mm with no metal either side of the module
    antenna, nothing above, below or beside it. Do not place the battery
    under the antenna. Ground flooded everywhere else.
  - **Section 7.2**: keep the module at least 1cm from the PCB edge. The
    antenna is cross-polarized in some regions, which helps link budget as a
    worn tag changes orientation, but that diversity can make ranging
    accuracy vary in harsh multipath. Qorvo's stated mitigation is the 1cm
    edge spacing, which reduces the horizontally polarized component.

  Moot for the bay station, which uses discrete ICs with remote antennas.

## Resolved

### UWB front end: QM14070 PA + QM14068 LNA on all four anchors (2026-12-24)

- **User decision:** add a PA and LNA to every anchor to increase range. The user stated this build is
  tested in a shielded environment only, so the UWB emission limits (FCC 15.517/15.519, EU 2019/785) are not
  a design constraint for it. This **reverses "30 m range target: no on-board LNAs" (2026-11-23)** below; the
  costs listed there (group delay that drifts, A0's TX path, close-tag overload, Wi-Fi 6E blocking) are
  accepted and handled as below. No band-pass filter (user decision; APS304 s1 calls it optional, and in a
  shielded room there is no Wi-Fi blocker).
- **Parts.** Qorvo **QM14068** LNA with bidirectional bypass (DS Rev L, Mar 2026: 15 dB, NF 1.85 dB, bypass
  -0.86 dB, 1.8 V) and Qorvo **QM14070** PA with bypass (DS Rev G: 14.2 dB on CH5, bypass -0.84 dB, 145 mA,
  2.5-4.75 V). They are the pair on Qorvo's QM33120WDK2 kit, and the QM14068 is the part in Qorvo's
  **APS304** Rev 1.0 (13 Feb 2024) "Increasing Range Using an External LNA, DW3000/QM33100", which claims
  4-6 dB of sensitivity. The Wi-Fi 6E FEMs and standalone LNAs looked at have no TX bypass, need 5 V, or
  publish only 2-page briefs (search notes not kept in the repo).
- **Chain:** DW3210 RF1 -> 2.0pF -> 0R -> QM14070 (PA side) -> QM14068 (LNA side) -> J24-J27 -> ESD -> SMA.
  TX goes through the LNA bypass in reverse and RX through the PA bypass in reverse. Both parts have internal
  DC blocks. With both in bypass the chain costs about 1.7 dB each way.
- **Control from the DW3210's own strobes**, through 12k/15k dividers (3.3 V -> 1.83 V; the 15k is also the
  reset-state pull-down): GPIO4/EXTPA -> PA AGC, GPIO6/EXTRXE -> LNA VCTRL; a DNP 12k lets AGC follow
  GPIO5/EXTTXE instead. A 27 pF cap on AGC (C6x8) slows its edge to the QM14070's required 400-500 ns rise
  time (DS Rev G, Recommended Operating Conditions). That requirement was missed at first and found by the
  ngspice run (`uwb_frontend_notes.md`, "Control and supply simulation"); the bare divider gave 15-73 ns.
  The SPI-mode straps on GPIO5/6 still read 0. Firmware:
  `dwt_setlnapamode(DWT_LNA_ENABLE | DWT_PA_ENABLE)` (APS304 s3.3).
- **Power:** PA straight from `+3V3` through a 0R link (current-measure point); a TPS7A0218 1.8 V LDO per
  anchor for the LNA. `+3V3` peak becomes ~0.64 A with A0's PA on (2 A converter); `regulation_notes.md` s3.
- **Drawn as one sheet file used four times** (`bay-station/uwb_frontend.kicad_sch`, sheet symbols
  "A0 Front End" .. "A3 Front End", pages 12-15), so the four chains cannot drift apart in the schematic.
  On UWB Array, J24-J27, D20-D23 and J20-J23 moved right to make room. 72 new parts (U80-U91,
  R600-R635, C600-C638), 4 DNP. New footprints `bay_station:Qorvo_QM14068_LGA-9_1.0x1.2mm` and
  `bay_station:Qorvo_QM14070_LGA-12-1EP_1.4x1.4mm`, built from Qorvo's recommended land patterns.
- **Calibration:** antenna delay per anchor with the chain fitted, and A0's TX and RX delays separately (the
  modes differ). This uses the existing calibration table (`firmware/handoff.md`).
- **PCB:** updated from the schematic 2026-12-24 (commit 1606868, parity 0); the 68 footprints are parked at the
  top-left corner, not yet placed. The four C6x8 added afterwards still need Update PCB from Schematic. Place
  the four chains identically.
- Open items are listed under Open. Details: `bay-station/uwb_frontend_notes.md`.

### Schematic review rev5 (2026-12-24)

- **No blockers.** ERC at the known baseline (bay station 3 and wristband 2 `lib_symbol_mismatch`). Since
  rev4, the only wiring changes are the TCXO swap and J24-J27. Three passes: MPN audit, LCSC check (92 codes,
  83 clean), and a re-check of the circuits changed since rev4.
- **Fixed (text and properties only, no wiring):**
  - Bay U6 (DW3210 A2) carried LCSC C2859066, which is the wristband's MAX30101. Removed (DW3210TR13 is not
    at LCSC).
  - L1 Irms corrected to 8.0 A (Isat 4.5/5.1/5.4 A at 10/20/30 %); C21 is X5R 16 V, not X7R (11 uF effective
    after DC bias, above the TPS62A02's 10 uF minimum on a thin margin); C300/C301 are 16 V, not 10 V.
  - clock_dist text: the Rakon size and placeholder sentences, "TP5-TP9", C211 "pin 6" (it is pin 4, VCC),
    and R225's ferrite-bead suggestion (Epson s6 note 13 warns a series filter may stop the oscillator).
  - uwb_array text: the exposed-pad paragraph and BLM03 open item (both resolved 2026-11-18), the GPIO0-4
    test-pad line, and "Datasheet v1.3" in the four DW3210 descriptions (the file on hand is v1.1).
  - Wristband U5 note "45mA worst case" -> about 96 mA peak (`regulation_notes.md`), in the sheet and the
    library copy.
  - `programming_debug_notes.md` J3/J32 now name FTSH-105-01-L-D-K.
- **Left open (minor):** passive-size exceptions to the CLAUDE.md 0603 rule; U20 MPN suffix `-R` vs `-R7`;
  the TG2520CEN `-KFGNNMB` suffix cannot be decoded from Epson's datasheet; the FTSH THT ordering code is not
  in the datasheet on file; 24 parts have no Manufacturer property; J20-J23 SMA LCSC stock 1 and IIS2MDC 26;
  TPS62A02 LCSC lists SOT-23-THIN against the SOT-23-6 footprint; SMF5V0A (SMF) vs a SOD-123F footprint and
  the LED package sizes need a footprint check at layout.

### Silkscreen text 24 mil high / 4 mil stroke (2026-12-24)

- **User decision:** all generated silk text (references, values, labels, bottom test-pad labels) at
  0.6096 mm high / 0.1016 mm stroke. The user has had boards made at JLCPCB with this size and it reads fine.
  JLCPCB's capabilities page lists 1.0 mm / 0.15 mm, so a DFM remark at order time is possible; accepted.
- Applied in `scripts/layout/silkscreen.py` (`SILK_H`, `SILK_W`; no smaller fallback, a reference that
  does not fit goes to F.Fab), `fab_checks.py`, and `bay-station.kicad_pro` (default silk text 24/4 mil, DRC
  min text height 0.6 mm / stroke 0.1 mm). Silk pass run on the v2 board: DRC silk overlaps 0, 3 references
  on F.Fab. Details: `docs/silkscreen-notes.md`.

### Bay-station placement v2: scripted, with rework rings (2026-12-24)

- **User request:** unplace everything and re-place by script with room around each chip for rework, passives
  close enough to keep loops short, a compact board, and the stackup intent (In1/In4 solid GND, In2/In3 slow
  signals, F.Cu/B.Cu 50 ohm for fast signals and fanout, clock on F.Cu, orthogonal routing). Placement first;
  routing only after the placement is accepted. The outline is drawn after that.
- **Generator:** `scripts/layout/place_v2.py` (passive-to-owner map `scripts/layout/satellites_bay.json`,
  renderer `render_v2.py`). Each IC gets a fanout ring of pad length + 0.65 mm stagger + via + 0.25 mm (fine
  pitch), modules courtyard + 1.5 mm; passives sit just outside it, 0.5 mm apart; clusters 1.0 mm apart.
  Rules, results and open points: `docs/layout-notes.md`.
- **Result:** 391 footprints in **115.5 x 82.2 mm** (the 2026-11-18 placement was 128 x 68 mm but without
  the rework rings, the 0402 change or the RF test switches). Decoupling 3.1-6.8 mm for 100 nF and below on
  A1-A3. Clock buffer -> XTI paths 30.6 / 34.2 / 31.7 / 34.1 mm (spread 3.5, was 4.8), no crossings. All four
  UWB RF chains identical (16.1 mm pin to SMA). DRC 420 (silk, the J24-J27 mask openings, no outline yet, the
  U20 library mismatch); no courtyard, clearance or short errors; parity 0.
- **Anchor slots changed: A0 now SW (was SE), A2 now SE (was SW).** The LMK1C1104 outputs reach the anchors
  in the cyclic order Y0/A0, Y2/A2, Y3/A3, Y1/A1; only slots with the same cyclic order let the four clock
  lines run on F.Cu without crossing. Each anchor keeps its own SMA and coax (J20 = A0 ... J23 = A3), so
  the antenna geometry is unchanged.
- **Removed from the board:** the old GND pours and `DW3210_CUTOUT_*` rule areas and the Edge.Cuts outline,
  which were made for the old positions. Kept and redrawn: `KO_DW3210_A0..A3_body`, `KO_BT840_antenna`.
- **Placement is scripted now; this does not by itself reverse "Both PCBs will be hand-routed
  (2026-12-22)".** How routing is done is decided when placement is accepted.
- **OPEN: test-pad arrangement.** v2 puts the 61 B.Cu pads under a pin of their net (short, but unlabelled
  and scattered), not in the labelled function rows of 2026-11-18 (`place_testpads_bottom.py`). Pick one
  before the silk pass.
- **OPEN: BQ25798 decoupling** reaches 14.5 mm for the furthest bulk cap (19 caps on one QFN); check against
  TI's layout guidance before routing.

### UWB RF test switches J24-J27 (2026-12-23)

- **Each anchor's RF path now has a Hirose MS-156C3 RF test switch** (J24 = A0, J25 = A1, J26 = A2,
  J27 = A3): RF1 -> 2.0pF (C47/C55/C63/C71) -> DNP shunt (C200/C202/C204/C206) -> 0R (R220-R223) ->
  **J24-J27** -> ESD D20-D23 -> SMA J20-J23. C terminal is the chip side, A terminal the SMA side, G is
  GND. Drawn in `bay-station/uwb_array.kicad_sch`; details in `bay-station/uwb_array_notes.md`.
- **Parts.** Symbol `Connector:CoaxialSwitch_Testpoint` and footprint
  `Connector_Coaxial:CoaxialSwitch_Hirose_MS-156C3_Horizontal`, both KiCad stock; the footprint was checked
  against Hirose's PCB mounting pattern (A/C pads 0.48 x 0.5 mm at 1.92 mm centres, includes the no-copper
  area under the part). MPN MS-156C3, HRS No. 358-0346-0, LCSC C424673 (~14k stock, ~$0.18, 2026-12-23).
  New nets `Net-(J24-PadC)` .. `Net-(J27-PadC)`; `bay-station.kicad_pro` got an RF50 netclass pattern
  `Net-(J2?-PadC)`; the A-side net keeps its name `Net-(D2x-A2)`.
- **Why a plain u.FL/MMCX tap is still not allowed but this is.** Those are rated to 6 GHz, below CH5. The
  MS-156C3 is rated DC-11 GHz unmated and DC-8 GHz mated (Hirose MS-156C Series catalog, Jun 1 2023):
  unmated IL 0.4 dB max and VSWR 1.5 max at 6-11 GHz, isolation 12 dB min; mated with the MS-156-HRMJ-3
  plug (SMA conversion adapter) IL 0.9 dB max and VSWR 1.8 max at 6-8 GHz. CH5 (6489.6 MHz) is inside both;
  CH9 (7987.2 MHz) is just inside the mated 8 GHz. The mated plug connects to C and opens A, so the analyser
  sees RF1 + 2.0pF + shunt pad + 0R with the antenna side disconnected. While probing, terminate the SMA in
  50 ohm (or disconnect the antenna): 12 dB isolation is not much.
- **Layout.** All four switches are placed identically so the four paths stay identical (length-matching
  rule). The switch adds ~2.3 mm of path and up to 0.4 dB per direction.
- **OPEN: Hirose's outdoor/humidity precaution vs an outdoor-deployed bay station.** The catalog (p5) says
  test use only ("cannot be used as an interface") and to refrain from use in environments such as outdoor
  equipment (vibration, dust, high humidity, temperature extremes); also reflow only, no hand soldering,
  keep away from panel web tabs, no washing. Operating temperature is -40..+85 C, rated power 2 W, 100
  mating cycles. The switch is in the always-on RF path, so decide after first article whether production
  boards keep it.
- **PCB:** updated from the schematic 2026-12-23 (commit 61350cf); placed identically on all four anchors by
  `place_v2.py` (2026-12-24, entry above).

### MPNs for every fitted part; bay decoupling caps to 0402 (2026-12-23)

- **Every fitted part on both boards now has an MPN** as a schematic property (MPN, Manufacturer, LCSC where
  LCSC carries it), and the per-row text is in `bay-station/libs/components.csv` and
  `wristband/libs/components.csv`. Each MPN was confirmed by an exact-MPN LCSC hit or the manufacturer's
  page; LCSC stock was checked through jlcsearch only, on 2026-12-23. Not covered, on purpose: mounting holes,
  fiducials, test pads, the Tag-Connect pad footprints (bay J34/J35, wristband J3; mark them DNL), and
  the DNP parts that have no MPN yet (U23 eSIM, R110-R113, C112, the DNP RF pads, R216-R219, R402/R403).
- **0402 policy (bay station only).** The 54 decoupling caps of 100 nF (30), 4.7 nF (13), 220 nF (5) and
  1 uF (6) moved 0603 to 0402 (CL05B104KO5NNNC, CL05B472KB5NNNC, CL05B224KO5NNNC, CL05A105KA5NQNC; all
  >= 16 V). Not moved: the Power BMS sheet, the clock coupling caps C24-C27 (C0G), 10 uF / 4.7 uF / 2.2 uF
  (DC bias), 0805 parts, and every resistor and 0R link (rework and tuning points). Why now: the bay PCB has
  no routing yet, so it costs no rework. The wristband keeps its footprints because its PCB is partly routed.
- **The bay PCB needs Update from Schematic** (Tools, then Update PCB from Schematic) so the 54 footprints
  change; nothing in the repo does it for you.
- **C127/C128/C129 (TPS7A0228) stay 0402 on a thin margin.** TI SBVS277C needs 0.5 uF effective at OUT.
  The Samsung CL05A105KA5NQNC DC-bias curve, read by eye from a graph with no table, gives about -40 % at
  3.3 V (~0.6 uF each); C127 and C128 in parallel give ~1.2 uF. Measure at bring-up.
- **R302 (+VBAT_LTE break, 0.5 A TX) is fine at 0805, and would be at 0603.** Yageo RC_L V.14
  (Nov 14 2025) Table 2: 0805 jumper 2.0 A rated / 5.0 A max; 0603 and 0402 1.0 A / 2.0 A.
- **Open parts.** J3/J32 are Samtec FTSH-105-01-L-D-K (keyed shroud, same THT pin grid, no copper
  change), but the stock footprint does not draw the shroud: check courtyard and pin 1 at layout. J20-J23
  are CONSMA020.062-G (LCSC stock 1, DigiKey ~7 week lead): a supply risk for 4 per board. U10 IIS2MDCTR
  showed 0 stock at LCSC (buy at DigiKey/Mouser) and U8 117; DW3210TR13 is not at LCSC. C20's first-named
  Murata part is obsolete, so it is Samsung CL21B475KOFNNNE. C303 is Murata GRM188R71A225KE15D (the Samsung
  2.2 uF option had ~7k stock). BT1's PCM S-8261AAJMD is confirmed on Pkcell's drawing (p7); one retailer
  lists a different PCM for the same model, so check the pack you receive.

### Schematic review rev4 (2026-12-23)

- **No blockers on either board.** What it found is below; details live in the notes files, not here.
  - **D101 (TPD1E0B04, DNP) must not be fitted on the LTE antenna line.** Its VRWM is 3.6 V against the
    swing of a 23 dBm TX, so it would clamp the transmit signal. If ESD is wanted there, the part needs
    a working voltage above that swing. `bay-station/connectivity_notes.md` section 4.
  - **The BQ25798 fast-charge safety timer has to be handled by firmware.** The longest setting is 24 h
    (x2 when the timer runs at half rate in input-current regulation), while a 15 Ah pack filling at
    about 500 mA in needs about 70 h. `bay-station/power_bms_notes.md`; SLUSDV2C s7.3.9.4, Table 7-24.
  - **The TCXO swap is drawn (2026-12-23).** New 4-pin symbol, Vc divider and `TCXO_VC` net deleted.
    `bay-station/clock_dist_notes.md`.

### W1 closed by a firmware cut-off, not the U40 EN divider (2026-12-23)

- **Why the divider re-pick was dropped.** W1 asked to raise U40's EN off point from 2.91 V to about
  3.25 V `+VSYS` so `+3V3` (U8 at 100 % duty, tracking `+VSYS`) never sinks below 3.135 V. That floor is
  real: the LMK1C1104 clock buffer is specified at 3.135-3.465 V on a 3.3 V supply (SNAS791D s7.3), and
  it is on the precision clock path. But the TPS63802 EN comparator has a fixed ~10 % hysteresis
  (rising 1.07/1.10/1.13 V, falling 0.97/1.00/1.03 V, SLVSEU9D s8.5), so the restart point moves with
  the off point: a 3.25 V off point restarts at 3.58 V typ and up to ~3.73 V with 1 % resistors. With
  a flat pack on external power the BQ25798 holds VSYS at its POR VSYSMIN (3.5 V setting for 1S,
  regulated 3.5/3.7/4.1 V, SLUSDV2C s6.5 and REG00), and charging stays off until firmware drives
  `CHG_EN`. Above 3.5 V the board could stay off for good with a flat pack, and so never charge it.
  No ratio satisfies both ends: an off point high enough for the buffer at worst case (~3.22 V, with U8's
  ~0.1 V dropout at its 446 mA peak) forces a restart point near 3.8 V.
- **What was done instead.** R308/R309 stay 191k/100k (off 2.82-3.00 V, on 3.11-3.29 V, comfortably
  under 3.5 V, so a flat pack on external power always boots). The 3V3-tolerance job moves to
  firmware: the station leaves ranging (lifecycle `LOW_POWER`, `firmware/state-machines.md` s1.2) when
  the BQ25798 VSYS ADC (REG3D, 1 mV LSB; ADC on via REG2E ADC_EN) reads below **3.30 V**, and resumes
  above **3.45 V**. Margin: 3.135 V + ~0.095 V U8 dropout (0.446 A x (HS FET, 100 mOhm at VIN 5 V and
  higher at 3.2 V, assumed 150 mOhm) + L1 DCR 11.9 mOhm + R300) = ~3.23 V, plus ~70 mV for ADC error and
  ripple. Both numbers are starting points, to be set at bring-up against `+3V3` measured at a load-side
  pad. On battery, firmware disables the TS ADC channel (REG2F TS_ADC_DIS), because with it on the ADC
  stops below VBAT 3.2 V (SLUSDV2C s7.3.10). A stale or missing VSYS reading counts as low.
- **What this costs.** Between 3.30 V and the 2.91 V hardware cut the station is alive but not ranging
  (bridge, STATUS and LTE keep working), and the clock buffer is out of spec only while nothing uses it.
  A dead or hung MCU does not enforce the cut-off, so a hung station near empty could produce
  out-of-spec timestamps. The nRF9151 hardware watchdog bounds that.

### BQ25798 charger drawn on Power BMS (2026-12-23)

- **What was drawn.** `bay-station/power_bms.kicad_sch` now holds the 2026-12-22 charger decision.
  Removed: U1 MCP73871, U2 MAX17048, Q1 AO3401A, BT1, D1-D3, TH1, C1-C4, R1-R5, and on Indicators
  D4/R29 and D6/R31. New (500-series refs, U1 reused): **U1 BQ25798RQMR** (SLUSDV2C, QFN-29 RQM),
  **Q500 / Q501 CSD87503Q3E** (TI SLPS661; barrel and USB-C ACFET/RBFET pairs), **L500** XFL4020-102MEC
  1 uH (DCR 11.9 mOhm max, Isat 4.5 A; 1 uH is only allowed at 1.5 MHz, s8.2.2.2), **D500 / D501**
  SMAJ15A-E3/61 TVS (VRWM 15 V, VC 24.4 V; VAC/VBUS abs max is 30 V, s6.1), **Q502** 2N7002LT1G,
  R500-R507, C500-C520, **J500** Molex 39-28-1043 (pack: 1 P+, 2 P-, 3 SCL, 4 SDA), **J501** JST
  S2B-PH-K-S(LF)(SN) and **TH500** Semitec 103AT-2 (leaded, bonded to the pack, feeds TS). J1, J2, R6, R7
  and TP415-TP417 are kept. Parts and values: `bay-station/libs/components.csv`.
  - **Programming resistors.** R500 3.0k sets 1S and 1.5 MHz (Table 7-1). R501/R502 255k/105k divide
    REGN into ILIM_HIZ: V = 1 V + 0.8 Ohm x I, so 500 mA at REGN 4.8 V (427-646 mA over REGN 4.6-5.2 V).
    R503/R504 9.31k/590k bias TS with the 103AT-2 (cold cut-off about 0.5 C typ (-0.7..+1.6 C over the BQ25798 T1 comparator tolerance, SLUSDV2C Table 6.5), hot about 44.8 C). R505 100R
    takes BATP to the pack +.
- **`/CE` fail-safe.** R506 pulls /CE to REGN (charging disabled by default); Q502, gated by `CHG_EN`
  through a 100k pull-down (R507), pulls it low. CHG_EN high allows charging (EN_CHG=1 in REG0F is also
  needed). A reset, brown-out or dead `+3V3` leaves /CE high. The reason is the 4.2 V POR / watchdog
  default VREG (Table 7-2) against the pack's 4.125 V maximum.
- **INT / CHG_EN pin assignment -- differs from the earlier plan.** The review's open item said to
  route INT to P0.24. As drawn, **/INT (pin 21) took P0.27** (U20 pin 45), freed by the MAX17048 ALRT,
  with R39 2.2k to `+3V3` (net `CHG_INT`, was `FG_ALRT`), and **P0.24 (U20 pin 11) became `CHG_EN`**.
  Why: the charger must default off, so the enable needs its own pin (a register bit alone
  would leave charging on after a reset at the 4.2 V POR VREG). This spends the last spare GPIO.
  /INT is an active-low **256 us pulse** (s7.3.11.2), not a level, so firmware needs a falling-edge
  interrupt. STAT (`CHG_STAT`, was `nSTAT2`) drives the one remaining charger LED, D5, through R30
  from `+VSYS`: low = charging, high = done / HIZ / disabled, 1 Hz blink = charge-suspend fault
  (Table 7-11). `nPG` and `nSTAT1_LBO` are gone: the BQ25798 has no PG or LBO pin, so firmware reads
  PG_STAT in REG1B. Net renames: `+5V_IN` -> `+VBUS_CHG`, `+VBATT_PROT` -> `+VBAT`, `THERM` -> `CHG_TS`;
  POWER_HI patterns updated in `.kicad_pro` and `scripts/layout/hs_nets.json`.
- **W9 and W10 (design review 2026-12-23) are closed.** W9 (one STAT pin, INT to a GPIO): D5 stays on
  STAT, D4/D6 are gone, INT is `CHG_INT` as above. W10 (input limit, OR-ing): the static 500 mA
  USB-safe limit is the R501/R502 ILIM_HIZ divider, and ACDRV1/ACDRV2 drive the Q500/Q501 pairs to
  select between barrel (VAC1) and USB-C (VAC2). Port 1 wins a tie, otherwise first-valid wins.
  ILIM_HIZ clamps IINDPM on **both** inputs until firmware clears EN_EXTILIM (REG14 bit 1). W1 is not
  part of this change (closed separately, "W1 closed by a firmware cut-off" above).
- **Firmware requirements recorded on the sheet** (GlobTek spec Rev A4: CV 4.000 V at 0-5 C and
  35-45 C, 4.125 V at 5-35 C; CC 1.125 A at 0-10 C, 3.0 A at 10-45 C; termination 0.75 A; no
  under-temperature protection): (1) write VREG = 4.12 V (10 mV steps), ICHG, ITERM 0.75 A and
  IINDPM = 500 mA, then drive `CHG_EN` high; (2) set STOP_WD_CHG (REG09 bit 5), kick the 40 s watchdog
  and run the nRF9151 hardware watchdog, so a hung MCU drops `CHG_EN`; (3) JEITA only lowers VREG on
  the warm side, so firmware reads TS temperature and rewrites VREG/ICHG for the cold CV and the CC
  steps; (4) for barrel input above 500 mA, clear EN_EXTILIM and then raise IINDPM, and clear
  AUTO_INDET_EN (BC1.2 runs only on VAC1); (5) registers reset on watchdog expiry (s7.3.2 resets VREG
  to 4.2 V, while the REG01 table lists only REG_RST, so treat 4.2 V as the worst case): re-apply
  1-4 after any watchdog fault.
- **Checks.** ERC: 0 errors, 3 baseline `lib_symbol_mismatch` warnings. The exported netlist was
  diffed pin-by-pin. I2C bus is now BQ25798 0x6B, pack BQ27742 0x55, IIS2MDC 0x1E, IIS2DLPC 0x19
  (MAX17048 0x36 gone). Library changes (MAX17048 symbol and footprint deleted; `CSD87503Q3E`,
  `2N7002L`, `TI_DTD0008A_..._DualCommonSource` added): `bay-station/libs/README.md`.
  Not closed, in Open: J500 footprint/pinout, the CSD87503Q3E land pattern, the D+/D- pins, the
  BQ25798 3D model and the PCB update (the PCB update was done by 2026-12-24).
- **MCP73871 orderable variant / LBO item is moot** -- the part is removed.

### Bay-station top sheet shows the sheet connections (2026-12-23)

- **Cross-sheet signals are hierarchical ports, wired on the top sheet.** User request: the top
  sheet was ten bare boxes, so nothing showed how sheets connect. The 45 signals that crossed
  sheets by global label (156 label instances) became hierarchical labels; each sheet box got
  matching ports (114), placed so connected boxes sit side by side, and the top sheet wires them
  (Programming/Debug -> Connectivity -> UWB Array <- Clock Distribution; Connectivity down to
  Orientation, Power BMS and Indicators; Power BMS -> Indicators). Test Points taps its 28 nets
  by global label instead of 28 more wires. Power rails stay power symbols. The page went A3 -> A2.
- **Net names did not change.** One global label per top-sheet net keeps the
  `docs/net-contract.md` name, because the netclass patterns in `bay-station.kicad_pro` match
  names literally -- a hierarchical net would otherwise be renamed (e.g. `/UWB_SCK`) and silently
  fall out of FASTDIG/CLK. Checked: exported netlist identical before and after (374 parts,
  335 nets, same names and pins); ERC unchanged (6 library-copy warnings). No PCB update needed.
- Port shapes give direction as seen from each sheet (host outputs on Connectivity, IRQ/MISO
  from UWB Array, INTs from Orientation, status from Power BMS); open-drain resets and SWDIO are
  bidirectional, Test Points ports are passive.

- **Wristband health sensor: heart rate + SpO2, MAX30101 (2026-12-23).** User decision: the wristband gets
  a simple, cheap health tracker on the bottom (skin) side, and the user chose "heart rate + SpO2" from the
  options offered. This deliberately relaxes the "battery management plus one DWM3001C" minimalism of
  `wristband/README.md` and `CLAUDE.md`: the reason is vitals for the rescue use case, through the I2C bus that
  is already wired (2026-12-22), for about eight small parts. It is not a reversal of the IMU rejection
  (Open, "Wristband IMU"). New sheet `wristband/health_sensor.kicad_sch` (page 9); detail and math in
  `wristband/health_sensor_notes.md`; ERC 0 errors and netlist verified. **PCB not updated yet:** the team hand-routes,
  so run Update PCB from Schematic and place U6 on B.Cu.
  - **Part: Analog Devices (Maxim) MAX30101EFD+T populated (U6), MAX30102EFD+T as the alternate.** Both are
    14-pin OESIP/OLGA 3.3 x 5.6 mm with the same I2C address (0x57) and the same pinout on the data-sheet
    revisions read (MAX30101 DS 19-8453 Rev 2 10/18, Pin Description p.9; MAX30102 Rev 1 per the project
    brief, not re-opened here). The MAX30101 is the populated part for availability: on 2026-12-22 MAX30102
    was 0 stock at DigiKey (33-week lead) and LCSC, MAX30101 had 8 at LCSC (about USD 6.30 at 10 against
    about USD 14-19 for the MAX30102). The MAX30101 adds a green LED, which is **unused**: the green LED
    needs VLED+ of 4.5/5.0/5.5 V and the rail is 3.3 V, out of spec; HR and SpO2 use the red and IR LEDs only
    (VLED+ 3.1/3.3/5.0 V, DS Electrical Characteristics). The Rev 0 (3/16) MAX30101 copy labelled pins 5/6/7
    R_DRV/IR_DRV/G_DRV; Rev 2 shows them N.C., so they are left open, as are pins 1, 8 and 14.
  - **U7 TI TPS7A0218PDBVR, 1.8 V LDO (SOT-23-5) for VDD**, because MAX30101 VDD is 1.7/1.8/2.0 V
    (absolute maximum 2.2 V) and cannot sit on `+3V3`. Same family and pinout as U5 TPS7A0233 (SBVS277C: 200 mA,
    Iq 25 nA typ), so it adds about 25 nA to the standby floor; EN is tied to IN because it must not float. C17 1 uF in,
    C18 4.7 uF out (also U6's VDD bulk, the data sheet's typical-circuit value). `+1V8_HR` is local to this sheet.
  - **Interrupt: `HR_INT` on DWM3001C pad 13 = nRF52833 P0.12**, previously no-connect ("General purpose I/O",
    DS Rev B Table 2). U6 INT (pin 13) is open-drain active-low, so R16 pulls it to `+3V3`; firmware takes a
    falling-edge interrupt and needs no internal pull. **R16 is 47k (changed from 4.7k, 2026-12-23):** PWR_RDY
    "cannot be disabled" (DS, Interrupt Enable 0x02-0x03), so INT is low from every power-up or brownout until
    register 0x00 is read; at 4.7k that is 0.7 mA for as long as firmware leaves it, at 47k 70 uA.
  - **I2C0 is shared**, not duplicated: pads 14/15 (`I2C0_SDA`/`I2C0_SCL`, with R14/R15 4.7k to `+3V3`) now also
    reach U6 SDA/SCL (pins 3/2). The on-module LIS2DH12 is at 0x19 and U6 at 0x57 (DS Table 17: slave ID
    0b1010111, write 0xAE), so there is no address conflict; U6 supports up to 400 kHz, and firmware planning
    still assumes 100 kHz (`firmware/firmware-pinout-and-scope.md`).
  - **Load on U5.** `+3V3` now also feeds U7 and U6 VLED+. Worst-case peak is the DWM3001C's 45 mA (DS Rev B
    Table 5) plus one LED pulse of up to 50 mA (the LEDs are time-multiplexed), about 96 mA against U5's 200 mA;
    arithmetic in `wristband/regulation_notes.md`.
  - **New capacitors (C17-C21) reuse MPNs already on the board** (`docs/passives-reference.md`); R16 is a new
    part number, RC0603FR-0747KL (LCSC C105579), since the 47k change.
  - Sequencing, window, footprint, sourcing and frame-format items are in Open, "Wristband health sensor".
  - Not touched by this entry and still describing the board before the health sensor: `wristband/README.md`,
    `firmware/firmware-pinout-and-scope.md` (pads 14-15 row, already stale since 2026-12-22),
    `wristband/libs/components.csv` and the `CLAUDE.md` scope paragraph.

- **Design-review fixes, 2026-12-23 (schematic only, from review W1-W13).** Schematic edits netlist-diffed
  and ERC-checked (bay 0 errors / 7 warnings, wristband 0 / 2, both unchanged). **Not yet on the PCBs:**
  both are hand-routed, so the team must run **Update PCB from Schematic** and place the new parts
  (C132, R156, C216-C227, D20-D23, plus the footprint change on wristband D3). Bay PCB updated by the team
  the same day (schematic parity 232 -> 1, the one left being J2's shield pin, fixed below).
  **Follow-up simple fixes, same day:** J2 shield pin renamed S1 -> SH to match the GCT USB4125 footprint
  pads (as wristband J1 already does; KiCad 10's stock symbol uses SH too). R150/R151 (UWB SCK/MOSI)
  0R -> 33R for edge rate (HDG GPIOs; 8 MHz x 197 = 1576 MHz sits 0.58 MHz from GNSS L1; review NRF-04).
  Wristband net `SOS_BNT` -> `SOS_BTN` (typo) and power flags FLG01/FLG02 -> #FLG01/#FLG02. Sheet-note
  corrections: IIS2MDC INT/DRDY is high-Z until CFG_REG_C (DocID030986 Rev 1 Table 14), R411/R407-R410
  rework rule, R122 >= 15R if the bias tee is fitted. Needs one more Update PCB on both boards. Open follow-ups are in
  Open, "Design review 2026-12-23".
  - **C132 68 pF 0402 C0G added** (Murata GRM1555C1H680JA01D), `+2V8_GNSS` to GND at U24 BGA525N6 pin 2.
    Infineon BGA525N6 DS Rev 1.2 Table 11 lists "C2 68 pF 0402 bypass" and does not mark it optional
    (only C1 is); C129 1 uF stays as bulk. Murata lists the part in production (datasheet as of
    2026-06-17). W5.
  - **R156 100k added**, `GNSS_LNA_EN` (nRF9151 COEX0) to GND. nRF9151 HDG *COEX*: COEX0 floats while the
    modem is inactive and wants an external ~100 k pull-down, or U25 TPS7A0228 EN floats. W7.
  - **C303 1 uF -> 2.2 uF** (EN_3V3 delay, R303 100k). EN sits at 0.16 V while U40 PG is low; U8 TPS62A02
    SLUSEG9E Table 6.5 gives the rising threshold only as 1.2 V in the MIN column and the falling one as
    0.4 V in the MAX column, so the real threshold is only bounded to 0.4-1.2 V. At 1 uF (tau 100 ms) the
    delay to the 0.4 V corner was 100 ms x ln(3.428/3.188) = 7.3 ms nominal, ~5.4 ms at -25 % RC: under
    the 6 ms HDG *VDD_GPIO* minimum. At 2.2 uF (tau 220 ms): ~16 ms (0.4 V) to ~80 ms (1.2 V) nominal,
    12-99 ms with +/-25 % RC. W2. The 3.428 / 3.188 V terms are 3.588 V (U40 output feeding R303) minus the
    0.16 V start and minus the 0.4 V threshold. (The earlier 11.8 / 40.7 ms figures charged from 0 V and
    ignored the 0.16 V the R304 divider holds; `regulation_notes.md` section 4 is rewritten to match.)
  - **Per-anchor VDD2b decoupling, C216-C227 (10 uF 0603, 100 nF and 4.7 nF 0402; MPNs set 2026-12-23).** DW3000 DS Figure 32 C6/C7/C8 on pin 23:
    10 uF + 100 nF + 4.7 nF on each anchor's `+3V3_An`. A0 C216-C218, A1 C219-C221, A2 C222-C224,
    A3 C225-C227. Layout must put them at pin 23. W3.
  - **RF ESD on the four UWB SMAs: D20-D23 TI TPD1E0B04DPYR (fitted) replace the DNP shunt pads
    C201/C203/C205/C207.** Centre pin to GND at J20-J23 (D20 at J20 ... D23 at J23). TI SLVSDG9C: 0.15 pF
    typ, -3 dB bandwidth > 30 GHz, IEC 61000-4-2 +/-8 kV contact / +/-9 kV air, VRWM +/-3.6 V, bidirectional.
    My estimate of the load at CH5 is |Gamma| ~0.15 at 6.5 GHz, ~0.1 dB mismatch loss -- an estimate,
    not a measurement; check return loss with the diodes fitted (`verification-plan.md`). The chip-side
    DNP pads C200/C202/C204/C206 remain. KiCad renamed the RF net at each SMA from `Net-(J2x-In)` to
    `Net-(D2x-A2)`; `Net-(D2?-*)` -> RF50 was added to `bay-station.kicad_pro` beside the old pattern,
    which now matches nothing and was left in place. W4.
  - **Wristband D3 ESD5B5.0ST1G -> Vishay SMF5V0A-E3-08** (unidirectional TVS, SMF / DO-219AB, KiCad
    footprint `Diode_SMD:D_SOD-123F`, symbol `Device:D_Zener`, K on VBUS). Vishay DS 85881 Rev 2.4
    (2023-07-04): VRWM 5 V, VBR 6.40-7.1 V at 10 mA, IR 5 uA max at 5 V, VC 9.2 V max at 21.7 A, 200 W
    10/1000 us. Review W12. The caveat that even this part's clamp exceeds the MCP73831 VDD abs max is the
    Open item above. Stock footprint is 1.1 x 1.1 mm pads
    at 2.8 mm; Vishay's land is 1.3 x 1.4 mm at 2.9 mm -- workable for a prototype, make a custom
    footprint if Vishay's land is wanted. Littelfuse SMF5.0A was the first idea but its datasheet could
    not be fetched (403), so it was not used. D1 (battery rail) is unchanged.
  - **Wristband C2/C3 CL10A475KO8NNNC -> Murata GRM188R61C475KE11** (4.7 uF, 16 V, X5R, 0603, +/-10 %).
    The Samsung part is NRND (lifecycle audit); KE11 is in production per Murata (datasheet as of
    2026-06-15). The Samsung part was already 16 V ("O" voltage code), so the review's "C2 needs a
    >= 16 V rating" came from the CSV not listing a rating, not from a real under-rating.
    GRM188R61C475KAAJ (first idea) is not in Murata's catalogue. Murata DC-bias data gives ~2.6 uF at 5 V
    (about -48 %): read the MCP73831 "4.7 uF minimum" as nominal. A note, not a blocker.

- **The 2026-12-16 rail names are restored; the 2026-12-21 revert was a stale KiCad window (2026-12-22).**
  The bay-station lock file was written at 2026-12-16 13:29 and 990ac09 was committed headless at
  14:16, so the open window still held the old names and later saved them back. Netlist comparison
  of 990ac09 against 599e559: identical components, values, footprints and all 335 connectivity
  groups; only 23 net names differ. Restored the `+<volts>_<suffix>` names (and the matching five
  `.kicad_pro` netclass patterns, plus the `L1_LTE`/`L2_LTE` labels whose loss had left the TPS63802
  switch nodes on the 0.2 mm Default class). The 12-21 local-scope `Local_Power` symbols are kept, so
  sheet-local rails keep their `/Sheet/` prefix. ERC unchanged (0 errors, 7 warnings).

- **Both PCBs will be hand-routed (2026-12-22).** User decision; supersedes the "Freerouting approved"
  item of 2026-11-23. The routing stages of `scripts/layout/run_pipeline.py` must not be run on a
  hand-routed board (they rewrite copper); `stackup.py`, `apply_rules.py` and `check_gates.py` remain
  the references for widths, rules and length matching.

- **Wristband: protected cell, on-board DW01A/FS8205 stage removed, Q1 corrected (2026-12-22).**
  The protection stage could never start on battery alone: DW01A VCC came from VBAT, downstream of
  Q1, while Q1's gate needed the pack-negative GND that only exists once the DW01A turns the FS8205
  on; `power_bms_notes.md` had the AO3401A body diode backwards. User chose a 1S LiPo pouch with its
  own protection board instead. Q1 now has D = CELL_P, S = VBAT, G via R1 to GND (it was reversed).
  Also: DWM3001C pins 14/15 (I2C0, shared with the internal LIS2DH12, DS Rev B Table 2) wired with
  4.7k pull-ups so firmware can read motion; VBAT sense divider 1M -> 4.7M (~2.1 -> 0.45 uA);
  J3 is now TC2030-IDC-NL pads. ERC 0 errors.

- **GNSS LNA BGA524N6 -> BGA525N6 (2026-12-22).** infineon.com lists BGA524N6 as end of life with no
  replacement; BGA525N6 is "Active and preferred", fits the same TSNP-6-2 land, and the existing
  pin 4 = GND / pin 6 = +2V8 wiring selects Standard mode (BGA525N6 DS Table 10). L101 -> 11 nH.

- **Bay-station component calls made 2026-12-22 (charger drawn 2026-12-23, see above; TCXO swap drawn 2026-12-23; SMA and SYNC edits still to do).**
  - Battery: GlobTek BL5000C21701S3PFTM104IBC1NN (1S3P 21700, 15 Ah, protection + BQ27742 gauge on
    I2C, 4-pin Mini-Fit Jr, no NTC wire; GlobTek spec Rev A4) for multi-day runtime. Parallel cells
    only, so no balancing. Charger: TI BQ25798 (SLUSDV2C) with its dual-input ACDRV selection, which
    replaces MCP73871, D1 and the barrel OVP problem. **Its POR / watchdog default VREG is 4.2 V
    (Table 7-2) but the pack allows 4.125 V max (OV trip 4.225 +/- 0.05 V)**, so CE defaults to
    charging-disabled and firmware enables charging only after setting VREG; a leaded 10k NTC bonded
    to the pack feeds TS because the pack has no under-temperature charge protection. MAX17048 and
    Q1 are removed (pack gauge; keyed connector, single specified pack); drawn 2026-12-23.
  - TCXO: Epson TG2520CEN 38.4000M-KFGNNMB (CMOS, +/-2 ppm -40..+85 C) replaces the unorderable
    RPT1490LN; phase noise -136 / -149 dBc/Hz at 1 / 10 kHz is a 39 MHz **typical**, against
    DW3000 Table 10's -132 / -145, so measure it on first articles. No Vc pin: the TCXO_VC divider goes.
  - SMA: TE/Linx CONSMA020.062-G (0.062 in board; C-CONSMA020.062-G Rev A) replaces the 1 mm
    CONSMA020.042-G, which cannot fit the 1.5544 mm board. Launch still needs EM simulation.
  - SYNC: retimed SYNC (one flip-flop clocked by the 38.4 MHz reference, fanned out to all four
    DW3210s) with DNP bypass links, so OSTR offsets repeat across power cycles (User Manual v1.1 s7.1).

- **Power symbols preserve the saved working circuit (2026-12-21).** The
  current working tree had reverted much of the December 16 conversion.
  Replaced remaining general supply labels with symbols without restoring
  old files or renaming nets. Bay-station local supplies use a local-scope
  power symbol to retain their sheet-qualified names; signal labels stay
  labels. The earlier globalizing/renaming convention below describes the
  December 16 commit, not this working-tree cleanup. Validation and remaining
  design gates are in `schematic-review.md`.

- **Bay-station power nets are power symbols named `+<volts>_<suffix>` (2026-12-16).**
  All 316 supply and `GND` global/local labels on the nine bay-station sheets are now KiCad
  power symbols (stock `power:+3V3` / `+BATT` / `+1V8` / `+5V` / `GND` graphics with the rail
  name as Value), so every rail reads as a supply on the page and gets the same global
  behaviour regardless of which sheet it is on. Off-convention rails were renamed:
  `BARREL_VIN` -> `+VIN_BARREL`, `VBATT_PROT` -> `+VBATT_PROT`, `NRF_VDD` -> `+VBAT_LTE_NRF`,
  `NRF_VDD_GPIO` -> `+3V3_NRF`, `SIM_1V8` -> `+1V8_SIM`, `SIM_CARD_VCC` -> `+SIM_VCC`,
  `ESIM_VCC` -> `+ESIM_VCC`, `GNSS_LNA_VCC` -> `+2V8_GNSS`, `A0..A3_VDD2A` ->
  `+3V3_A0..A3_VDD2A`. Sheet-local rails (`+3V3_A0..3`, `+3V3_TCXO`, `+3V3_CLKBUF`,
  `+3V3_SNS`, `+3V3_REG`, `+VBAT_LTE_REG`) lose their `/Sheet/` prefix because a power
  symbol is global; `power_nets.json`, `hs_nets.json` (hence the `.kicad_pro` patterns),
  `testpoint_labels.json`, `route_power.py` and the PCB net names were updated to match.
  Control and switch-node nets (`EN_3V3`, `FB_3V3`, `PG_3V3`, `SW_3V3`) keep their names.
  The nRF9151 *pin* `SIM_1V8` keeps Nordic's name.
  - **Checked against the pre-change tree** (`kicad-cli` 10.0.5): the netlist has the same 335
    nets with identical pin sets (21 renamed, none merged or split); ERC is unchanged at the 7
    `lib_symbol_mismatch` warnings; PCB-vs-schematic parity is unchanged at the 27 existing
    `net_conflict` items; no net changed netclass; `check_gates.py --skip-drc` output is identical.
  - **Two `PWR_FLAG`s added** (`+VIN_BARREL` on power_bms, `+3V3_REG` on regulation): neither net
    has a power-output pin, and a power symbol is a power input, so ERC otherwise reports
    "power pin not driven".
  - **Not done:** `+1V8_SIM`, `+SIM_VCC`, `+ESIM_VCC` and `+3V3_A?_VDD2A` still have no `POWER_*`
    netclass pattern (they were Default before too). Symbol text is placed by rule, not by eye,
    so some values overlap on crowded stubs (e.g. around J30/J31); only the regulation sheet
    has been looked at.
  - Older entries below still use the pre-rename names.

- **30 m range target: no on-board LNAs; PCB goes to 6 layers; Freerouting approved (2026-11-23).**
  **The "no on-board LNAs" part is superseded 2026-12-24** by "UWB front end: QM14070 PA + QM14068 LNA on
  all four anchors" (top of Resolved); the reasoning below is kept as the record of what that accepts.
  - **Range.** The station must work at about 30 m. DW3000 Datasheet v1.1 Table 12
    gives an 86 dB link budget at CH5 (850 kbps, 1024-symbol preamble; 0 dBi
    antennas, no loss at the pins). Free-space loss at 30 m and 6489.6 MHz is
    78.2 dB, so margin is about 8 dB minus 2-5 dB of cable, roughly 3-6 dB before
    body shadowing, polarisation and multipath. RX level at the pins is about
    -92.5 dBm (-95.5 dBm after cable) against -100 dBm/500 MHz sensitivity
    (Table 8) and the -85 dBm at which Table 14's 1.5 cm figure was measured.
  - **No LNA on each UWB input.** It would add group delay that drifts with
    part and temperature on a measurement where 1 cm of path error is about
    33 ps, A0 also transmits (needs a T/R switch or bypass, so the four anchors
    stop being identical), the wristband is often close (compression headroom),
    and CH5 overlaps 6 GHz Wi-Fi (needs a band-pass filter). A board-end LNA
    only trims the DW3210's own noise contribution, and the datasheet gives no
    noise-figure number to size it. An antenna-end LNA would recover the cable
    loss but needs DC power at the antenna: Rev B at the earliest.
  - **Instead, in order:** higher-gain antennas on all four anchors (no timing
    penalty, no PCB change; part not yet selected), shorter or lower-loss coax,
    a baseline wider than 1 m (the accuracy at 30 m depends on it: about 30 cm
    of position error per centimetre of path error at 30 m, against about 10 cm
    at 10 m), and averaging. My rough estimate of single-shot error at 30 m with
    the 1 m baseline is about 1.4 m, about 14 cm after 100 averaged shots; it
    assumes jitter scales inversely with received amplitude, which is not a
    datasheet figure. Check at bring-up.
  - **6 layers (user decision), stackup designed 2026-11-23.** More routing layers for the ordinary nets and inner
    power pours for the di/dt loops.  Chosen: the JLCPCB-listed build **JLC06161H-7628**, 1.554 mm:
    F.Cu 35 um / 7628 prepreg 210.4 um (Dk 4.4) / In1 15.2 um **GND plane**, the RF reference / core 400 um (4.6) /
    In2 15.2 um signal (V) + **GND island under each DW3210** / 7628 prepreg 202.8 um / In3 15.2 um signal (H) + power
    pours / core 400 um / In4 15.2 um **GND plane** / 7628 prepreg 210.4 um / B.Cu 35 um; through vias only.
    - *Qorvo rule kept.* DW3000 Datasheet v1.1 s7.3 (text under "Recommended chip layout and Stack-up", read with
      `pdftotext -raw`) and Fig 35: ground removed under the chip on Top and Inner Layer 1, "if different stack-up
      will be used - this first solid copper layer should be at least 0.45mm away from the Top Layer, any inner layers
      close to the Top Layer should have the ground removed in the same manner".  F.Cu and In1 are cleared (5.5 mm
      square, no vias); the first solid ground is the In2 island 0.6256 mm below the F.Cu copper (0.2104 + 0.0152 +
      0.400), checked by `check_gates.py` against the stackup written in the board file.
    - *50 ohm line.* h = 0.2104 mm, Dk 4.4: 0.372 mm closed form (Hammerstad-Jensen), 0.367 mm bare / 0.348 mm under
      a 20 um mask coat from `stackup.py`'s finite-element solve; **0.35 mm adopted** (was 0.45 mm on the old stack,
      which would now be about 41 ohm).  The thin standard builds (JLC06161H-3313: L1-L2 0.0994 mm, Dk 4.1) need
      0.155-0.175 mm, twice as sensitive to etch tolerance and a 26 ohm (against 42) discontinuity at the 0.5 mm wide
      2 pF pad; kept only as the fall-back (`docs/routing-plan.md` s1).
    - *Provenance, unverified.* The build, thicknesses and Dk are from jlcpcb.com/impedance read on 2026-11-23
      through a summarising web fetch, not from a fab-issued stackup or impedance report; tan d 0.02, mask and the
      etch tolerance are my assumptions.  Open fab questions are listed in `docs/routing-plan.md` s9 (build
      availability, inner copper weight, 0.20 mm drill at 7.8:1 aspect, impedance report, finish, board thickness
      against the SMA connector).
    - *Direction per layer:* F.Cu H, In2 V, In3 H, B.Cu V.  *Power pours:* In3.  Both inner GND layers stay solid.
  - **Freerouting approved** by the user for the ordinary nets only; hand-routed
    RF/clock/power-loop/fan-out copper stays locked. See `docs/routing-plan.md`.

- **Bay-station test pads cut from 127 to 62, and moving to the bottom side (2026-11-18).**
  The 127-pad top-side placement (`docs/layout-notes.md`, "Test pads") cost 548 mm of ratsnest and
  was the first thing to trim if the board needed room; the board is now growing to **150 x 80 mm**
  (placement and reroute are separate later stages) with the pads in function rows on the
  bottom side. Decision from the user: remove the pads we can do without. 65 TP symbols were
  deleted from `testpoints`, `connectivity`, `regulation`, `power_bms`, `uwb_array` (28) and their
  footprints from `bay-station.kicad_pcb`; refs of the 62 kept pads were not renumbered. Rule:
  keep a pad if it is the only convenient probe of a rail, a verification-plan signal, an
  interrupt/reset or a scope ground; cut it if the same net has another probe point (SWD/UART
  header, LED, button, break-link or resistor pad) or if no stage reads it. Per-pad reasons and
  where to probe instead: `docs/verification-plan.md`, "Cut pads and why".
  - **Kept (62):** power 18 (`+3V3` x3, `+VSYS` x2, `+VBAT_LTE`, `+5V_IN`, regulator-side
    `+3V3_REG`/`+VBAT_LTE_REG`, VBATT_PROT, BATT_RAW, THERM, FB/EN/PG of both regulators), gnd 7,
    clock 5 (TCXO_OUT, UWB_CLK0, three clock-block rails), spi 5, a0-a3 2 each (CSn, IRQ),
    sensors 7 (I2C, three interrupts, FG_ALRT, `+3V3_SNS`), host 6 (bridge UART, `RESET_BLE_N`),
    modem 6 (`RESET_MCU_N`, GNSS LNA enable and rail, nRF VDD, VDD_GPIO, ENABLE). Silk labels and
    groups: `scripts/layout/testpoint_labels.json`.
  - **Cut (65):** all 28 per-anchor `+3V3_An`/`EXTON`/`GPIO0-4` pads; TP7-TP9 clock pads together
    with R404-R406 (three fewer stubs on the CLK nets); 5 duplicate GNDs; SWD/UART/button/LED/
    charger-status pads (probe the header, button or LED pad); both break-link load sides; the
    switch-node and MODE pads; SIM, COEX1/2, DEC0 and VGPIO_IN pads; second `+5V_IN`; `UWB_SYNC`.
  - **Side effects.** EXTON, GPIO0-4 and COEX1/COEX2 pins are now explicit no-connect flags (they
    were wired only to their pad). Only CLK0 keeps an unfitted R403 pad, so the reroute must
    length-match CLK0 to CLK1-3 with that pad counted. No kept pad is on an RF50 or CLK-class net.
  - **Not covered any more, honestly:** per-anchor XTI amplitude/overshoot (see the TP6-TP9 item in
    Open) now needs a probe tip on the 2200 pF cap; the HDG *UICC* recommendation for SIM_RST/CLK/IO
    pads is not followed (the J12 socket pads are the probe points); nothing probes the DW3210 spare
    GPIOs as timing strobes unless a wire is soldered on. The `bay-station/handoff/*.md` session
    logs still describe the 127-pad state and were left as history.

- **Bay-station board outline and floorplan (placement only), 2026-11-18. Superseded 2026-12-24 by
  placement v2 (top of Resolved); kept as the record of why the array is a 2 x 2.** 128 x 68 mm, 3 mm corner
  radius, everything on the top side; UWB array as a 2 x 2 block at the west end with SMA J20-J23 on the
  north and south edges (chosen over a row of four for clock-path equality: spread ~10 mm instead of
  ~22 mm), host in the middle, power at the east edge. Generated by `scripts/layout/place_bay_station.py`;
  rationale, metrics and open assumptions in `docs/layout-notes.md`. Not verified: connector mating
  faces, BT840 antenna end, SMA edge launch (20 expected copper-to-edge DRC errors), TCXO footprint.

- **Magnetometer and accelerometer re-picked: ST IIS2MDC (U10) and ST IIS2DLPC
  (U11), 2026-11-18.** Replaces the LIS3MDL (terminated: ST PCN 15054, last
  order 2025-05-13, last delivery 2025-11-13, both past) and the LIS2DH
  (listed obsolete by DigiKey, Findchips and RS; no ST notice found).
  - **Why these two.** Both are ST industrial-grade parts, and ST's product
    pages show a 10-year longevity commitment for them (IIS2MDC from
    2020-01-01, IIS2DLPC from 2023-01-01; ST's longevity PDF instead dates them
    from their 2017/2018 introductions, so the start dates disagree between
    sources). The commercial LIS2MDL, LIS2DH12 and LIS2DW12 pages show Active
    but no longevity commitment. All of that is from search summaries of st.com, which
    could not be fetched here, so ST's own status is not confirmed first-hand.
  - **IIS2MDC (heading).** Same pinout and I2C address as the LIS2MDL
    (DocID030986 Rev 1 Table 2 and Table 21 read against DocID030621 Rev 5):
    LGA-12 2x2x0.7 mm, 0x1E fixed, supply 1.71-3.6 V. Resolution is coarser than
    the LIS3MDL (1.5 mgauss/LSB; noise 3 mgauss RMS typ, 4.6 max, Table 3), which
    does not matter for a compass: against an assumed ~200 mgauss horizontal
    Earth field it is under 1 degree, and the real error is the hard/soft-iron
    calibration (Open). Drops the SA1 strap.
  - **IIS2DLPC (tilt, knock).** 14-bit, +/-2/4/8/16 g, 0.244 mg/digit at +/-2 g,
    90 ug/rtHz, INT1/INT2, tap / double-tap / wake-up, LGA-12 2x2x0.7 mm,
    0x18/0x19 by SA0 (DocID031788 Rev 4, read in full, pin table checked against
    the rendered Figure 2). Rejected: LIS2DH12 / LIS2DW12 (no longevity
    commitment found), LIS2DE12 (8-bit: 16 mg/LSB at +/-2 g by my arithmetic, about 1 degree of tilt) and
    LIS3DH (distributor-obsolete). KiCad has no symbol for any of the LGA-12
    candidates, so U11's is hand-authored; U10's is derived from KiCad's stock
    LIS2MDL.
  - **Wiring consequences (the part-swap traps).** The pin numbering is not
    the old parts', so every pin was re-mapped and the netlist re-read
    pin by pin. **C1 is 220 nF, not the LIS3MDL's 100 nF** (Table 2; low ESR,
    max 200 mOhm, right at pins 5/6: C400 changed). Vdd bulk C401 went 1 uF to
    10 uF (sec 5 asks for 100 nF + 10 uF). R412/R413 (the SA1 strap) are gone.
    IIS2DLPC: CS (pin 2) high for I2C, RES (pin 7) to GND, NC pin 5 open.
  - **One interrupt pin.** The IIS2MDC has a single INT/DRDY output, so
    `MAG_DRDY` and TP142 were deleted and `MAG_INT` stays (P0.25). **P0.24 is the
    first spare nRF9151 GPIO** (no-connect flag on `connectivity.kicad_sch`).
    The pin is not driven until `INT_on_PIN` or `DRDY_on_PIN` is set in
    `CFG_REG_C` (62h), then push-pull (LIS2MDL DocID030621 Rev 5 note and
    CFG_REG_C text; the IIS2MDC copy has the same note).
  - **Checks.** Whole-project ERC unchanged (0 errors, 7 `lib_symbol_mismatch`),
    BOM 425 -> 422 (R412, R413, TP142), every U10/U11 pin on the right net in the
    exported netlist, `MAG_DRDY` absent from it. Both footprints are KiCad's
    stock `LGA-12_2x2mm_P0.5mm`: its pad numbering and 0.5 mm pitch match ST's
    Figure 2 bottom view and package outline (Figure 21: 2.0 x 2.0 x 0.7 mm), but
    its 0.375 x 0.35 mm pads are KiCad's generic size and ST's own land pattern
    ("available at www.st.com") was not read.
  - **Not verified.** IIS2MDC register pages (the mirror stops in the SPI
    section), so its WHO_AM_I is the LIS2MDL's 0x40, marked UNVERIFIED in the
    shell; ST's lifecycle pages; the Zephyr/NCS devicetree bindings
    `st,iis2mdc` / `st,iis2dlpc` (firmware has never been built); capacitor MPNs (chosen 2026-12-23, see
    "MPNs for every fitted part").
    Firmware pins header, devicetree, shell, verification plan, passives
    reference, net contract and BOM were updated in the same commit.

- **U8 lib_id renamed to `TPS62A02PDDC` (2026-11-18).** Applied in
  `regulation.kicad_sch` only (cache symbol name, its two unit sub-symbols, the
  U8 instance `lib_id`, and the description text); both `Value` properties stay
  `TPS62A02PDDCR`, the orderable part. Whole-project ERC before -> after:
  `lib_symbol_issues` 1 -> 0 and `lib_symbol_mismatch` 6 -> 7 (U8 now in the same
  "doesn't match copy in library" state as AO3401A and the other flattened
  parts); BOM stayed at 425 lines with U8 present, so the `extends` silent-empty
  failure did not occur. The earlier test and edit list were removed from Open.

### Process (2026-11-18)

- **PR #7 / `feat/bay-station-wifi` (ESP32-C5 Wi-Fi co-processor) is
  SUPERSEDED; do not merge it.** Marked 2026-11-18. The PR (open on GitHub,
  branch last touched 2026-09-28, based on the pre-redesign `main`) adds a
  dual-band Wi-Fi uplink as an SPI co-processor beside the ESP32-S3-era /
  BT840 host. That host no longer exists: the nRF9151 redesign (2026-11-17,
  below) made LTE-M the second uplink on top of BLE-to-a-laptop, and its
  GPIO allocation uses every pin, so the PR's own "PROPOSED" GPIO table
  cannot be applied. The branch is not an ancestor of
  `redesign/nrf9151-host` and predates the rewrite of every bay-station
  sheet, so there is nothing to merge.
  If Wi-Fi is ever wanted again it is a fresh design against the current net
  contract (`docs/net-contract.md`), not a rebase. The GitHub PR was left
  open on purpose; close it from the web UI when convenient.
- **No-PR workflow** (2026-11-18): commit straight to the trunk branch
  (`redesign/nrf9151-host` until it replaces `main`) -- `CONTRIBUTING.md`.

### Footprints from vendor sources (2026-11-18)

Rule applied: take pad geometry from a file the vendor itself publishes, then
confirm it against a second artifact (datasheet drawing or Gerber). Nothing
from SnapEDA / SnapMagic / Ultra Librarian / Flux was used.

- **nRF9151 (U20) -- real, from Nordic's DK.** The PDFs on docs.nordicsemi.com
  are behind Cloudflare, but Nordic's *nRF9151 DK Hardware files 1_0_0* ZIP
  (nordicsemi.com > nRF9151-DK > Download, hosted on Nordic's own blob
  storage) holds the DK's Altium `400797.PcbDoc` and Gerbers. The DK's M1 is
  `LGA50P1210X1110X130-113N`. Its 113 pads were parsed out of the binary
  PcbDoc (un-rotating the 270 degree placement) and **all 113 positions and
  sizes were matched against flashes in the same ZIP's top-copper Gerber
  `400797.GTL`**. Pad numbers agree with our symbol: the corner pads 1/20/41/60
  and centre pads 105-113 are all GND in `bay_station:nRF9151`, 81-104 are
  RSVD. Edge pitch is 0.5 mm; the PS "e 0.55" recorded earlier is the pitch of
  the inner RSVD pads. Mask and paste are Altium rules and are not in the
  data, so the large ground pads need a reduced paste aperture chosen with the
  stencil. **Not checked against the PS mechanical figure** (PDF
  unobtainable), so a last look when the PS is in hand is still warranted --
  but this is the footprint Nordic shipped on its own board.
  Footprint `Nordic_nRF9151_LGA-113_12.1x11.1mm_P0.5mm`.
- **BT840 (U3) -- real, from Fanstel.** Fanstel's download page offers
  `BT840.lbr` (Eagle). Package `BT840` has exactly 65 pads and its geometry
  reproduces the datasheet's pp. 9-10 drawings: castellations 1.10 mm pitch
  (1.5 x 0.7 mm, centred on the edge, so 0.75 mm outside the body as the
  "0.75 mm" dimension shows), LGA columns 1.50 mm and rows 1.20 mm apart,
  0.6 mm round signal pads, F0-F3 1.5 x 1.5 mm ground pads at 3.625/2.25 mm,
  F6 a 0.6 mm square. Eagle names (`P$1`, `P$A5`) were renamed to the
  datasheet's (`1`, `A5`), identical to the symbol's pin numbers. This also
  confirms F0-F3 are real pads (see the 65-pin item). The library's extra
  20.8 mm outline is the BT840F's and was not used; the body is the 14 x 16
  mm of Ver 1.15 p. 10. Footprint `Fanstel_BT840_Module_14x16mm_16Cast_49LGA`.
- **DWM3001C (U4, wristband) -- real, from Qorvo.** A Qorvo staff member
  posted Qorvo's own Altium library (`DWM3001C.IntLib` + STEP) on
  forum.qorvo.com (thread 12741, file dated 2023-03-09). The 48 pads were
  parsed from its embedded PcbLib and match DWM3001C Data Sheet Rev B
  Fig. 5: 2.54 x 0.75 mm pads, **1.00 mm pitch on all three edges**, 16.27 mm
  inner gap, last bottom pad 3.10 mm from the right edge. The earlier
  PLACEHOLDER's "1.06375 mm back-derived pitch" was wrong: the 17.77 mm on
  Fig. 5 is the ground-region extent, not the pad span. Pin 1 top-left,
  18-31 bottom, 32-48 right, as in Fig. 1. Footprint
  `Qorvo_DWM3001C_Module_19.13x27.1mm_48Pad`. The datasheet's NON-GROUND
  region above the antenna end still has to be honoured in layout. Only the
  U4 footprint assignment was changed on the wristband sheets.
  `wristband.kicad_pcb` still embeds the old placeholder footprint; run
  *Update PCB from Schematic* with the footprint replaced.
- **TPS63802DLA (U40) -- real land pattern.** The previous estimate came from
  `pdftotext`, which drops the dimension leaders. Reading the *rendered*
  SLVSEU9D pages (drawing 4223750/D) gives: pins 1-5 lands 0.6 x 0.25 mm
  centred 0.9 mm left of the package centreline; pins 6, 7, 9, 10 lands
  0.9 x 0.25 mm centred 0.75 mm right; **pin 8 (GND) a 1.3 x 0.25 mm land**
  spanning from 0.11 mm left of the centreline to 1.2 mm right, with its paste
  as two 0.55 mm apertures. The old placeholder had pin 8 as just another
  0.9 mm land. TI's "Example Board Layout" is itself an example, not a
  mandate, but it is TI's. Footprint `TI_DLA0010A_VSON-HR-10_2x3mm_P0.5mm`.
- **FB1-FB4 (BLM03PG330SN1D) -- case size resolved 2026-11-18; land pattern resolved 2026-12-22.** 0201
  inch (0603 metric), 0.6 x 0.3 x 0.3 mm, per Murata's naming and every
  distributor listing seen (DigiKey: "0201 (0603 Metric)"; TTI/SnapEDA
  dimensions agree). Assigned stock `Inductor_SMD:L_0201_0603Metric` on
  2026-11-18; replaced 2026-12-22 by `bay_station:Murata_BLM03PG_0201` with
  Murata's own land pattern (JENF243A-0020AC-01 s10-1), see the Open entry.

### nRF9151 host redesign (2026-11-17)

- **Bay station host: Nordic nRF9151 SiP; the BT840 stays as a UART BLE
  bridge; the MAX-M10S is removed.** The user's call, 2026-11-17. Reasons:
  - **LTE-M uplink plus built-in GNSS in one part.** The nRF9151 (LTE-M /
    NB-IoT modem + GNSS + Cortex-M33 application core) gives the station a
    cellular path for reports when no laptop is in range, and its GNSS
    replaces the MAX-M10S, so the board loses a module rather than gaining
    one.
  - **The nRF91 has no Bluetooth radio, so the BT840 is kept** -- demoted from
    host to a bridge that relays frames between the nRF9151 (UART, RTS/CTS)
    and the laptop (BLE). Same split as Nordic's Thingy:91 X (nRF9151 +
    nRF5340). The laptop link survives unchanged from the operator's side.
  - **GNSS time-shares with LTE** (fixes only while LTE is idle / PSM /
    eDRX). That is acceptable here because the station is stationary and
    georeferences by survey-in averaging, not by tracking.

  Supersedes the 2026-09-19 "Bay station MCU: Fanstel BT840" entry (as host)
  and widens the "BLE to a laptop, not WiFi to the internet" entry: the
  laptop stays primary and the station must work with no SIM. The net
  contract all sheets wired against is `net-contract.md`; the GPIO allocation
  is `bay-station/connectivity_notes.md` section 2. The MAX-M10S's sheet
  `gnss.kicad_sch` became `orientation.kicad_sch` (entry below).
- **Toolchain: nRF Connect SDK v3.4.x (LTS) for every image**, replacing the
  open "nRF5 SDK vs. Zephyr / NCS" item. Forced by the nRF9151 host: Nordic
  describes the nRF5 SDK as the "Software development kit for the nRF52 Series
  and nRF51 Series SoCs", "in maintenance mode", and recommends NCS "for new
  projects" (nRF5 SDK product page); the nRF9151 download page lists only NCS.
  The BT840 bridge and the wristband's nRF52833 follow for one toolchain. The
  generated pin map is therefore a devicetree, filled from one `*_pins.h` per
  MCU under `firmware/boards/`. `firmware/bay-station/README.md`, "Toolchain".
- **nRF9151 modem firmware pinned at 2.0.4 with NCS 3.4.x.** Nordic's nRF9151
  compatibility matrix (Table 1) lists mfw 2.0.4 against NCS 3.1.0-3.4.0 LTS.
  Modem FW changes only together with NCS, is logged with every test result,
  and is checked by the app at boot via `AT+CGMR`.
- **nRF9151 <-> BT840 link is our own framed relay**, not HCI-over-UART and
  not a transparent NUS pipe. COBS + CRC-16/CCITT-FALSE frames at 1 Mbaud with
  RTS/CTS; the BT840 forwards end-to-end frames verbatim to/from BLE NUS. Keeps
  the BLE host stack off the chip running the modem and the UWB exchange (HCI
  would put it there), and unlike Nordic's connectivity bridge it carries
  message boundaries, integrity and link state.
  `firmware/common/include/uwbrl/bridge_proto.h`.
- **Raw timestamps end to end; the laptop solve is authoritative.** The
  station streams 40-bit DW3000 timestamps with the calibration table's CRC,
  not corrected values; the laptop applies calibration and solves. The station
  runs a quick-look solve only for LTE reports. Raw logs stay re-processable
  with a better calibration. (Closes "where the position solve runs".)
- **All antenna/cable delay lives in the calibration table; the DW3000
  antenna-delay registers are fixed (proposed 0) on all four anchors.**
  Prevents a delay being applied twice. A0 absolute and A1-A3 relative delays
  are separate fields.
- **GNSS first, then LTE; steady state LTE in PSM with GNSS in idle windows;
  A-GNSS optional.** `%XSYSTEMMODE=1,0,1,1` (LTE-M + GNSS, no NB-IoT --
  revisit if coverage needs NB-IoT). GNSS priority mode only after repeated
  `NOT_ENOUGH_WINDOW_TIME` flags, per Nordic's GNSS API guidance.
- **nRF9151 serial instances: UARTE0 = debug UART, UARTE1 = BLE bridge, TWIM2
  = I2C sensors, SPIM3 = UWB.** SPIM/SPIS/TWIM/TWIS/UARTE share four IDs (PS
  *Peripheral instances*) and four serial functions are needed, so every ID is
  used -- there is no spare SPI/UART for anything added later. NCS defaults
  UART **modem trace** and TF-M's log UART to UARTE1, which is the bridge: use
  the RTT trace backend, and the `/ns` builds silence TF-M logging.
- **nRF9151 GPIO allocation is fixed** in `bay-station/connectivity_notes.md`
  section 2, the single source of truth (copied into
  `firmware/boards/.../*_pins.h`). The three MCP73871 status nets go to LEDs
  only: the chip is out of pins, and the nodes idle near `+VSYS`, above
  `VDD_GPIO`. Charge state stays visible through the MAX17048. `LED_LINK` is on
  the BT840. Zero spare GPIOs remained (Open; one freed 2026-11-18 by the sensor re-pick).
- **UWB SPI is 8 MHz max.** That is every nRF91 SPIM instance -- the nrfx MDK
  (`nrf9120_peripherals.h`, `SPIMn_MAX_DATARATE 8`; the nRF9151 uses the
  nRF9120 die in nrfx) -- and no faster instance exists. The DW3000 accepts
  36 MHz, so the host is now the limit. The firmware handoff had this as an
  unverified belief (the PS SPIM page did not load past the 500 kbps rows);
  the MDK settles it, with the PS table still to be read (Open, Nordic PDFs).
  The 32 MHz SPIM3 figure in older notes was nRF52840-specific. Consequence
  for the reply-delay budget is Open.
- **DW3210 SPI mode 0.** R10-R17 are pull-downs on GPIO5/SPIPOL and
  GPIO6/SPIPHA (DW3000 DS v1.1 Table 20), so firmware must use CPOL=0/CPHA=0.
  Start DEV_ID reads slow (2 MHz) -- the DW3000 runs SPI at only 7 MHz in
  INIT_RC (DS v1.1 Table 21).
- **GNSS front end copies the nRF9151 DK.** BGA524N6 LNA (U24) on a
  TPS7A0228 2.8 V LDO (U25) switched by COEX0 (`AT%XCOEX0`), mandatory 1 nF
  DC block (LNA input abs max 0.9 V), DNP bias-tee for an active antenna, DNP
  LNA bypass. No pre-filter (Open). `connectivity_notes.md` section 4.
- **SIM: TI TPD3F303 ESD/EMI filter + GCT SIM8060 nano-SIM**, both named or
  matched against Nordic's HDG *UICC*, with a DNP MFF2 eSIM footprint steered
  by 0R links, as on the nRF9151 DK.
- **nRF9151 `VDD` gets its own buck-boost (`+VBAT_LTE`, TI TPS63802,
  3.59 V).** On battery `+VSYS` is the cell minus Q1 and the MCP73871
  BAT-to-OUT FET (200 mOhm typ, DS20002090E), ~0.3 V at board peak, so a direct
  feed falls under Nordic's 3.2 V LTE recommendation (3.0 V floor "includes all
  voltage drops, ripple, and spikes", nRF9151 HDG) late in the discharge, and
  the path impedance already exceeds the HDG's 0.2 ohm target. The TPS63802
  regulates through the whole 2.9-5.25 V input range, and its PG sequences
  `+3V3` (= nRF9151 `VDD_GPIO`) 12-41 ms later against the HDG's >= 6 ms.
  That sequencing assumes ENABLE is tied to VDD through R101 10k, as wired; if
  host control of ENABLE is ever wanted, redo the `+3V3` delay. Rejected:
  direct jumper (above); TPS63000 (800 mA boost rating too close to 505 mA).
  `bay-station/regulation_notes.md` sections 1-4.
- **Board-level battery UVLO at `+VSYS` = 2.91 V** (TPS63802 EN divider
  191k/100k; on again at 3.20 V). Turns both rails off together. Tune R308
  when the cell and protection IC are chosen.
- **Bay station power budget re-run for the nRF9151 architecture.** `+3V3`:
  ~356 mA peak (~446 mA if the nRF9151 `VDD_GPIO` hits Nordic's 100 mA
  momentary ceiling) vs the TPS62A02's 2 A. `+VBAT_LTE`: 505 mA LTE-M TX
  subframe (nRF9151 HDG, B1, 3.0 V, 85 C, VSWR 3:1) vs the TPS63802's 2 A.
  Table in `bay-station/handoff/power.md`. The budget used ~2 mA / ~25 mA
  estimates for the TCXO and buffer; the proposed parts are 10 mA typ / 15 mA
  max (RPT1490LN) and ~33 mA typ at 100 MHz, less at 38.4 MHz (LMK1C1104),
  about +21 mA worst case -- well inside the >= 4.5x headroom. Still
  estimates: BT840 total and nRF9151 `VDD_GPIO`.
- **SW2 footprint, BOM rows for U8 / SW2 / J3, and L1's footprint.** SW2 (and
  the new SW11/SW12) are Omron B3U-1000P on
  `Button_Switch_SMD:SW_SPST_B3U-1000P`; rows for U8, J3 and the new
  buttons/headers were added to `components.csv`. L1 is now a Coilcraft
  XFL4020-102MEC on KiCad's `L_Coilcraft_XxL4020` instead of the
  footprint-less XGL3520-102MEC. The U8 flattened-symbol warning itself stays
  Open.
- **Li-Ion charging below 0 degC (MCP73871 THERM).** With the MCP73871's own
  tolerances (DS20002090E sec 1.0: ITHERM 47-53 uA, VT1 1.20-1.26 V, VT2
  0.23-0.27 V) a plain 10k NTC with B25/50 = 3380-3435 K suspends charging
  below +1.1..+5.3 C and above +40..+49 C. No trim resistors. The remaining
  requirement is mechanical: the NTC must sit on the cell (use the pack's
  NTC). `bay-station/power_bms_notes.md`, "THERM cold-charge window".
- **TCXO + 1:4 buffer: Rakon RPT1490LN (38.4 MHz, CMOS) + TI LMK1C1104PWR,
  PROPOSED pending availability.** *(TCXO half superseded 2026-12-22 by the Epson TG2520CEN, see "TCXO: part chosen"; the buffer choice stands.)* Checked against DW3000 DS Table 10 from
  both PDFs: RPT1490LN typ -151 dBc/Hz @ 1 kHz / -166 @ 10 kHz (Rakon Issue B
  plot), duty 49-51 %; LMK1C1104 skew 50 ps max, ODC 45-55 %, no measurable
  close-in degradation at 3.3 V (SNAS791D Fig 10-3). The Qorvo-listed TCXO
  (TXC 7Z, DS Table 22) was rejected: TXC's own sheet gives -130 dBc/Hz @
  1 kHz, outside Table 10, and its clipped-sine output does not meet an LVCMOS
  buffer input. **`TCXO_EN` omitted**: the RPT1490LN has no enable pin, and
  stopping the clock would stall all four cores anyway. Availability is Open.
  `bay-station/clock_dist_notes.md`.
- **UWB SMA: Linx/TE CONSMA020.042-G edge-mount, PROPOSED (superseded 2026-12-22 by CONSMA020.062-G, see "Bay-station component calls made 2026-12-22").** 0-18 GHz, rated
  IL 0.23 dB / VSWR 1.1 over 5-7.125 GHz (DS21264 Table 3), sized for
  0.042 in boards (this one is 1.048 mm). Footprint PLACEHOLDER; the launch
  needs EM simulation (Open).
- **Status LED drive rails and series resistors** (replaces the indicative
  1k). MCP73871 STAT1/STAT2/PG are open-drain sinks (DS20002090E sec
  3.10-3.12; ISINK max 35 mA, VOL 0.4 V typ @ 4 mA), so the LED anode rail is a
  choice, constrained two ways: every pin's abs max is -0.3 V to VDD+0.3 V with
  VDD = VIN or VBAT, and **PG "must not be pulled up higher than VIN because
  there is a diode path back to VIN"** (sec 5.2.4). Hence D4 (STAT1, red) and
  D5 (STAT2, green) from `+VSYS` through 1.5k (~2 mA on adapter, ~1.1 mA on
  battery), D6 (PG, blue) from `+5V_IN` through 1k (~2.2 mA). The host/radio
  LEDs D7 `LED_SYS`, D400 `LED_LTE`, D401 `LED_LINK` are GPIO-sourced, active
  high, 1.2k for ~1.1 mA (0.7-1.5 mA spread). The io handoff's caveat that this
  assumed 3.3 V I/O is closed by the connectivity sheet: `VDD_GPIO` = `+3V3`,
  and nRF9151 standard drive guarantees IOH >= 1 mA at VDD-0.4 V (typ 2 mA;
  PS *GPIO*) -- at the edge of the guaranteed minimum, so firmware may set
  H0H1 if the LEDs look dim. Parts are Kingbright low-current 0805s specified
  at IF = 2 mA, VF read from each datasheet (`components.csv`).
- **Clock test pads behind DNP 0R** *(partly superseded 2026-11-18: only TP5/TP6 and R402/R403 remain)*. Supersedes "keep TP5-TP9 as minimal pads
  on the existing routing" (test-points entry below). TP5-TP9 reach `TCXO_OUT`
  / `UWB_CLK0-3` only through DNP 0402 0R links R402-R406 whose pad sits on
  the trace; the default build carries one unfitted 0402 pad per clock net
  and no probe stub. Fit to probe, then remove. If layout cannot take all four
  anchor links, keep A0/A1 (R403/R404).
- **Test-point coverage: every net-contract net** *(superseded 2026-11-18: cut to 62 pads project-wide; see the first Resolved entry)*. 66 pads: all of
  `net-contract.md` sections 1-7 on `testpoints.kicad_sch` (TP1-TP21,
  TP100-TP175), far-end rail pads, GND spring pairs at the clock and SPI bus,
  one GND per area, plus TP121 on `+3V3_SNS`. Rails/GND D1.5, signals D1.0.
  TP135 (`TCXO_EN`) was deleted with the enable. Also fixed: TP1-TP14 had been
  stacked on shared coordinates, which shorted unrelated test points together
  on the schematic. Sheet-local pads use their own blocks (mcu TP40-TP53,
  power TP400-TP417, uwb TP500-TP530, the last renumbered from TP400-TP430 at
  merge). Index: `verification-plan.md`, "Test-point index".
- **Orientation sheet (was GNSS / Orientation).** MAX-M10S U9 and its C32-C34
  removed (GNSS now from the nRF9151); `gnss.kicad_sch` renamed
  `orientation.kicad_sch`, same sheet UUID. LIS3MDL strapped to 0x1C and LIS2DH
  to 0x19 (IIS2MDC 0x1E fixed and IIS2DLPC 0x19 since the 2026-11-18 re-pick), distinct from the MAX17048's fixed 0x36 (19-6171 Rev 7); each
  sensor has its own SCL/SDA 0R and a shared `+3V3_SNS` current break.

### Earlier decisions
- **Wristband indicators, test points and GPIO allocation.** Resolved
  2026-11-18, wiring the last two placement-only wristband sheets. DWM3001C
  (U4) pin 7 = P0.14 -> `LED_SYS` -> R13 1k -> D4 -> GND (active high, ~1.2 mA
  at 3.3 V); pin 8 = P0.22 -> `FW_MARKER` -> TP5. Both are listed as plain
  "General purpose I/O for nRF52833 processor" in Qorvo DWM3001C Data Sheet
  Rev B Table 2, not NFC/reset/USB/I2C pins. **Not verified:** nRF52833
  per-pin drive strength (Product Specification not obtained; Qorvo Table 5
  only gives it for DW3110 pins), so 1.2 mA is believed but not confirmed
  to be within the default drive. The charge LED was **not** duplicated: the
  wired D2/R10 on `power_bms` is the charge LED (VBUS -> R10 -> D2 ->
  `CHG_STAT`, Microchip DS20001984H Fig. 6-1; STAT low while charging, VOL 1 V
  max at 4 mA, Table 5-1). `indicators` had carried a second D2/R10 plus
  D3/R11 that collided with `power_bms` D2/R10/D3 and `radio_mcu` R11, so the
  duplicate pair was deleted and the system LED renumbered D4/R13. TP1-TP5
  are on `+3V3`, `VBAT`, `GND` x2, `FW_MARKER`. The wristband PCB still has no
  footprints for D4, R13 or TP1-TP5. Net count on U4 is now 14 of 48 pins.

- **Footprint convention: component Value on real silkscreen (F.SilkS), for
  every part, both boards.** Decided 2026-11-06. Previously inconsistent on
  the wristband (the only board with footprints placed): some Values hidden
  entirely, some visible but on F.Fab (CAD/Gerber-viewer only, not printed on
  the physical board) -- a non-obvious, undocumented split rather than a
  deliberate choice.

  **Known cost, accepted rather than worked around:** 0402/0603 passive
  values often don't fit cleanly in real silkscreen text at standard size.
  Applying this to the wristband's 36 already-placed footprints moved DRC's
  `silk_over_copper` from 57 to 91 and `silk_overlap` from 7 to 71 (kicad-cli
  10.0.5, 2026-11-06). Resolving those overlaps is layout work (repositioning
  text, shrinking font, or moving some values to F.Fab after all on a
  per-part basis) -- it is not a reason to hide the values again, and no
  such per-part exception has been made yet.

  Applies going forward to the bay station too, which has no footprints
  placed yet -- when they land, Value should go straight to F.SilkS rather
  than needing a second pass.

- **Bay-station stackup: 4 layers, 1.048 mm, controlled impedance.** Resolved
  2026-09-23; **superseded 2026-11-23 by the 6-layer stack** (entry "30 m range target" above;
  `docs/routing-plan.md` s1).  Kept for the Qorvo Fig 35 facts below, which still hold.

  Taken from DW3000 Datasheet v1.3, Section 7.3.2 Figure 35 "Recommended QFN
  Stack-up". The QFN variant is the one that applies -- this board uses the
  DW3210 (QFN40), not the WLCSP DW3110 that Figure 34 covers:

      F.Cu     35 um
      prepreg 254 um
      In1.Cu   35 um
      core    400 um
      In2.Cu   35 um
      prepreg 254 um
      B.Cu     35 um     = 1.048 mm finished

  Section 7.3's remaining requirements are recorded as a text note on the
  board's `Cmts.User` layer rather than repeated here, because they are
  layout instructions and that is where whoever does layout will see them:
  50 ohm impedance-controlled RF1/RF2 with the 2 pF DC-block pads embedded
  in the track at full width; ground copper removed under each DW3210 on
  F.Cu and In1.Cu, with In2.Cu as the first solid plane; analog, power and
  digital groups kept apart. If the stackup is ever changed, that first solid
  plane must stay at least 0.45 mm below the top layer (v1.1 text, read in the local PDF; the 0.25 mm
  recorded earlier came from v1.3, which could not be re-read).

  **The dielectric constants are NOT from the datasheet**, which gives
  thicknesses only. KiCad's FR4 defaults (er 4.5, tan d 0.02) sit in the file
  as placeholders. Controlled impedance means the fab's stackup governs, and
  1.048 mm is not a catalogue thickness -- expect to take their numbers and
  re-solve trace widths rather than trusting anything geometric in the file.

- **Default netclass clearance cut from 0.2 mm to 0.15 mm.** Resolved
  2026-09-23. The DW3210 cannot physically satisfy 0.2 mm: KiCad's
  `QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm` has 0.25 mm pads on a 0.4 mm pitch,
  leaving exactly 0.15 mm between neighbours. At 0.2 mm every adjacent pad
  pair on all four anchors would have failed DRC the moment footprints were
  placed. 0.15 mm leaves zero margin on that one geometry -- which is the
  part dictating the number -- and is comfortably inside standard fab
  capability everywhere else on the board.

- **The bay station gets an enclosure.** Resolved 2026-09-23. This closes the
  items that opened when outdoor deployment was confirmed: ingress rating,
  weatherproofing the four UWB SMA entries and the GNSS antenna entry, and
  weather exposure of the rigid antenna frame. All of it is enclosure design
  rather than board design, and it is not tracked here any further.

  Not selected or costed yet, and it does not cover what a box cannot: BOM
  temperature range and RF transparency (for the BT840's on-module BLE
  antenna, and for the LTE-M/GNSS antennas unless they are mounted outside).
  Both stay Open above; cold charging was resolved separately on the THERM
  side (2026-11-17).

- **GNSS + orientation added to the bay station** (`gnss.kicad_sch`, new
  sheet). Resolved 2026-09-23. **The GNSS half was superseded 2026-11-17**:
  the MAX-M10S (U9) was removed in favour of the nRF9151's built-in GNSS and
  the sheet is now `orientation.kicad_sch` (see the redesign entries above).
  The reasoning for position *plus heading* below still holds unchanged; the
  MAX-M10S-specific paragraphs are kept as history.

  The station is deployed outdoors and moved
  between sites, and the array only ever produced position RELATIVE to its
  own frame -- fine for an operator standing at it, useless as a coordinate
  to hand anyone else.

  **Position alone was not enough, and this is the part that is easy to
  miss.** A GNSS fix says where the station is, not which way it faces. The
  array reports a bearing relative to the frame, so without heading you get a
  circle of possible tag locations rather than a point. Hence three parts,
  not one:
  - **U9 u-blox MAX-M10S** -- where the station is. *(Removed 2026-11-17;
    the nRF9151 GNSS does this now.)*
  - **U10 ST LIS3MDL** magnetometer -- which way it faces. *(Re-picked to the
    IIS2MDC 2026-11-18; the LIS3MDL was terminated.)*
  - **U11 ST LIS2DH** accelerometer *(re-picked to the IIS2DLPC 2026-11-18)* -- tilt compensation, because a
    magnetometer only reads heading correctly when level and this station is
    set down on varying terrain. It also detects the station being knocked,
    which silently invalidates both the fix and the heading.

  **All three are KiCad stock symbols AND footprints** -- deliberate. The
  board already carries two outstanding vendor-footprint imports; a third was
  not worth it. u-blox SAM-M10Q with its integrated patch antenna was the
  alternative and would have deleted the GNSS antenna entirely, but KiCad has
  neither symbol nor footprint for it. MAX-M10S needs an external antenna at
  1.575 GHz, which is far easier routing than the 6.5 GHz UWB work already on
  this board.

  **Accuracy, recorded so it is not a surprise.** Uncorrected GNSS is 2-5 m
  against the array's 10-30 cm -- the world-frame anchor is 10-30x coarser
  than the relative fix hanging off it. Team chose **survey-in**: firmware
  averages the station's own fix while stationary to reach sub-metre.
  Operational cost, given the station moves between deployments: that
  averaging restarts at every site, so absolute coordinates have a warm-up
  that relative UWB positioning does not. Averaging is host-side (on the
  BT840 then, on the nRF9151 now) -- u-blox's own "Survey-In" is a
  timing/RTK-part feature, not M10
  standard-precision, and host averaging is equivalent for static
  self-positioning without a pricier module.

  *(History, MAX-M10S only.)* Pin data verified against u-blox Data Sheet
  UBX-20035208 R02 Table 9:
  KiCad's symbol matches 17 of 18 pins. **Pin 15 differs** -- "Reserved" in
  R02, `VIO_SEL` in KiCad, probably a later revision. Leave it open and check
  the current datasheet. Datasheet also requires VCC (8) and V_IO (7) tied
  together, and SAFEBOOT_N (18) left open.

- **No power switch on the wristband.** Confirmed 2026-09-19. The tag is live
  from the moment a cell is connected, and the only thing that ever cuts the
  rail is the DW01A protection IC at overdischarge. Recorded because the
  absence of a switch previously looked like an oversight rather than a
  choice, and because it has two consequences worth knowing: shelf life is
  bounded by self-discharge plus quiescent draw rather than by being switched
  off, and the only way to check rail state without disconnecting the cell is
  TP1/TP2 on `testpoints.kicad_sch`.

- **Test points added to both boards** (`testpoints.kicad_sch`, new sheet on
  each). Zero existed before, on a design whose central difficulty is
  sub-nanosecond timing and per-anchor delay calibration -- bring-up would
  have meant measuring a board with nowhere to attach a probe. Free now,
  impossible after layout.

  Bay station, originally 14 points chosen against this design's actual
  risks: the shared clock (TP5 at the TCXO, TP6-TP9 at each DW3210 XTI -- if
  the reference is missing at one anchor, TDoA produces nonsense rather than
  failing loudly), the SPI bus and anchor IRQ/reset for the multi-instance
  driver work, both power rails, and **two** grounds. TP3 is deliberately
  sited next to the clock points so a scope can use a short ground spring:
  at 38.4MHz a flying clip lead's inductance distorts the measurement.

  **Expanded to 21 points, 2026-11-06.** The original 14 probed the shared
  SPI bus and only A0's IRQ -- enough to see traffic, not enough to debug the
  multi-instance driver, since the bus alone doesn't show which anchor is
  being addressed and only one of four IRQs was visible. Added TP15-TP18
  (CS_A0-CS_A3) and TP19-TP21 (IRQ_A1-IRQ_A3): every anchor's chip-select and
  interrupt now has its own point instead of one anchor standing in for all
  four. None of these touch the clock network, so the stub caution below is
  unaffected.

  Wristband, 5: both rails, two grounds, and a firmware timing marker on a
  spare GPIO so tag-side exchange timing is visible on a scope.

  **Layout caveat recorded on the sheet** *(superseded 2026-11-17: the clock
  pads now sit behind DNP 0R links, see "Clock test pads behind DNP 0R"
  above)*: a test point on the clock network is a stub, and stubs degrade
  the very signal integrity this design depends
  on. Keep TP5-TP9 as minimal pads on the existing routing; if layout cannot
  take all four anchor clock points, keep TP6/TP7 and drop TP8/TP9 -- two is
  enough to compare skew.

- **DW3210 footprint: no-EP QFN-40, `Qorvo_DW3210_QFN-40_5x5mm_P0.4mm_NoEP_PLACEHOLDER`
  (2026-11-18).** Supersedes the 2026-09 choice of KiCad stock
  `QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm`, whose 3.6 x 3.6 mm centre pad was an
  unverified guess from a generic Microchip spec; Qorvo DW3000 DS v1.1
  Figure 38 and s7.3 / Figure 35 show no exposed pad (Open entry above has the
  evidence). KiCad ships no no-EP 5x5 mm 0.4 mm QFN-40, so the new file is the
  stock one with the centre pad, its nine paste pads and the 3D model (which
  draws the EP) removed: 40 pads, numbered 1-40 as in the symbol, so the
  netlist is unchanged. The terminal pads are still 0.25 mm on 0.4 mm pitch, so
  the 0.15 mm default clearance above is unaffected. Kept `_PLACEHOLDER`
  because the terminal length / pad extension is KiCad's generic IPC value, not
  Qorvo's.

- **Superseded parts are removed from schematics, not left in place.**
  Convention set 2026-09-19 after the bay station ended up with three sheets
  holding silicon that two architecture decisions had already replaced
  (ESP32-S3 on `connectivity`, 4x DWM3000 on `uwb_array`, ESP32-specific
  programming circuitry on `programming_debug`).

  The problem with leaving them: **a schematic containing the wrong part
  emits a wrong BOM and a wrong ERC.** `libs/components.csv` said DW3210 and
  BT840 while the schematic said DWM3000 and ESP32-S3 -- two checked-in files
  confidently disagreeing about the two most expensive parts on the board.
  A "pending rework" label in a README does not reach anyone generating a
  BOM from KiCad.

  **The rule: when a part is superseded, delete it from the sheet and leave a
  specification note in its place** -- what the replacement is, why, and what
  the person placing it needs to know. An empty sheet carrying a correct spec
  is strictly better than a populated sheet carrying a wrong one. Keep any
  passives whose requirement genuinely survives the change, and say which
  ones and why.

  Applied: `uwb_array` kept R10-R17 (GPIO5/6 straps) and R25-R28 (Figure 11
  IRQ pulldowns) because both are DW3000-core requirements unchanged by the
  module-to-IC move, and dropped C8-C19 because module decoupling does not
  map onto a bare IC with separate VDD1/VDD2/VDD3 rails. `connectivity` kept
  its generic 3V3 decoupling. `programming_debug` was rebuilt outright.

- **Bay station uplink: BLE to a laptop, not WiFi to the internet.** Resolved
  2026-09-19. **Widened 2026-11-17**: the nRF9151 host adds an LTE-M path on
  top, while the BLE laptop link stays primary and the station must work with
  no SIM (redesign entries above). The rest of this entry is the 2026-09-19
  reasoning. The station now talks Bluetooth LE to a nearby computer. Note
  this is a real scope change from the original concept, which had the bay
  station uploading position data to the internet -- that is no longer what
  it does, and `system-overview.md` has been corrected accordingly.

  Confirmed with the team that a laptop will always be present, which is what
  made the MCU change below possible. **If that ever stops being true, both
  decisions reopen together.** (They did reopen together on 2026-11-17, in the
  direction of adding LTE-M rather than WiFi.)

  Two consequences worth knowing: BLE range reaches a nearby laptop, not a
  router, and Nordic parts are BLE-only with no Classic/SPP -- so the link is
  a GATT service (or USB-CDC over a cable, which is simpler still and worth
  considering since the station is wired for power anyway).
- ~~**Bay station MCU: Fanstel BT840 (Nordic nRF52840)**~~ -- **SUPERSEDED AS
  HOST 2026-11-17 by the nRF9151**; the BT840 stays on the board as the UART
  BLE bridge (redesign entries above). Kept for the reasoning, and because the
  package and symbol notes below still apply to U3. Replaced
  ESP32-S3-WROOM-1. Resolved 2026-09-19, and only possible because of the
  decision below it: the uplink moved from WiFi to BLE-to-a-laptop, and the
  team confirmed the station will never need to reach the internet without a
  laptop present. WiFi was the single reason Nordic was excluded.

  What it buys:
  - **One toolchain for the whole project.** The wristband already runs an
    nRF52833 inside its DWM3001C. Both boards become Nordic -- one SDK, one
    debug workflow -- instead of Nordic on one and ESP-IDF on the other.
    This matters because firmware is unstaffed and on the critical path.
  - **It attacks the hardest open firmware item head-on.** "Restore
    multi-instance DW3000 driver support" is critical path precisely because
    the community ESP-IDF port was trimmed to one chip per board. Qorvo's own
    reference stack targets Nordic (the QM33120WDK1 ships on nRF52840 DKs),
    so this works with the vendor grain rather than against it.
  - **`programming_debug.kicad_sch` collapses.** Nordic programs over SWD,
    which deletes the ESP32-S3 boot-strap resistors on GPIO0/3/45/46, the EN
    RC delay, and the native-USB flashing path -- see the two-USB-C item,
    now resolved by deletion.

  Costs, accepted: about +$3.40 per board ($6.88 vs ~$3.50); WiFi is gone
  structurally rather than provisionally; and `connectivity.kicad_sch` plus
  `programming_debug.kicad_sch` both need rebuilding.

  **Package note.** BT840 is 14 x 16 x 1.9mm with *hybrid* pins -- 16
  castellated plus 45 LGA. The datasheet notes SMT equipment is not needed
  for the castellated pins alone, but this design needs roughly 17-20 signals
  (3 SPI + 4 CS + 4 IRQ + reset + 2 SWD + 2 I2C + LED + power), so **the LGA
  pads are required** and the part must be reflowed. That is not a new
  constraint: the DW3210 is a QFN40 at 0.4mm pitch, so this board already
  needed reflow.

  **Symbol authored 2026-09-19** -- all 61 pins from the real Fanstel Pin
  Function table, once it was extracted with `pdftotext -raw`. An earlier
  pass wrongly concluded this was blocked: it had only tried `-layout`, which
  interleaves the BT840 and BT832 columns. The lesson is now a hard rule in
  `CLAUDE.md` -- a scrambled table means the wrong extraction mode, not
  missing data. Footprint should be imported from a vendor library rather
  than hand-authored; see Open.

- **Positioning scheme**: hybrid **two-way ranging + TDoA**. One center
  anchor does two-way ranging with the wristband for absolute range; three
  outer anchors timestamp the same tag transmission and yield TDoA against
  the center anchor for direction. Chosen over pure TWR-from-four-anchors
  (four bidirectional exchanges would cost tag air time and battery, and the
  wristband is the power-constrained side) and over pure TDoA (no absolute
  scale from a single burst). One tag transmission yields four measurements.
  Full writeup, math, and error budget: `positioning.md`.
- **No regulatory certification.** This is a **university prototype** -- not
  marketed, not sold, not deployed as a product -- so it does not go through
  FCC/CE intentional-radiator testing. Confirmed 2026-09-19.

  This matters more than it sounds: losing the DWM3000 module's pre-certified
  status was previously the single largest cost of moving to discrete
  DW3210s, and it is now simply not a cost. The discrete decision gets
  materially cheaper and lower-risk as a result.

  **If this ever becomes a product, certification comes straight back**, and
  it is not a small retrofit -- an intentional radiator has to be tested as
  the assembly it ships as, including the antenna and cable. Anyone reviving
  this for production should treat certification as a first-class schedule
  item, not a finishing step. Two design choices made here point that way
  anyway (a BPF on RF1/RF2 per the datasheet's note about regions mandating
  conducted testing, and a captive antenna assembly), so the door is left
  open rather than closed.
- **Performance target**: **10-30 cm accuracy at ~10 m range.** Set
  2026-09-19. This had been missing from the repo entirely; everything in
  `positioning.md` is derived from it, so changing it changes the design.
- **Status indication added to both boards.** Until 2026-09-19 the system had
  **zero LEDs** -- no way to tell whether either board was powered, charging,
  charged, or working -- while MCP73831's `STAT` and MCP73871's
  `STAT1`/`STAT2`/`~PG` all sat unconnected. Poor for a device whose purpose
  is locating someone in trouble, and much cheaper to fix at schematic stage
  than after layout. New `indicators.kicad_sch` on each board: wristband
  `D2`/`D3` (0603), bay station `D4`-`D7` (0805), each with a 0603 series
  resistor. Both boards also get one MCU-driven system-status LED so firmware
  can signal ranging/fault. Resistor values and drive rails were indicative
  here; the bay station's were resolved 2026-11-17 ("Status LED drive rails
  and series resistors" above), and the board now also has D400 `LED_LTE` and
  D401 `LED_LINK`.
- **New sheets for the reworked architecture.** `uwb_anchors.kicad_sch`
  renamed to `uwb_array.kicad_sch` (the four receivers are one on-board
  array, not distributed anchor units), and `clock_dist.kicad_sch` added to
  hold the shared-reference network that defines this architecture. Both
  boards gained `indicators.kicad_sch`. Bay station is now 8 sheets,
  wristband 8.
- **UWB channel: Channel 5 (6489.6 MHz)**, not Channel 9. Chosen because the
  architecture is coax-fed: cable loss and free-space path loss both scale
  with frequency, so CH5 directly buys baseline length and range. Also sets
  antenna selection and connector rating. Revisit only if regulatory rules in
  a target market forbid it.
- **Anchor topology: all four transceivers on the one bay-station PCB
  sharing a single clock, with the four antennas remote on ~1-2 m coax.**
  Chosen 2026-09-19 over three alternatives:
  - *Four DWM3000 modules on one PCB* -- impossible. No clock pin, and a
    board-sized ~0.1 m baseline gives ~17 degrees of bearing error.
  - *Four discrete anchors on satellite boards, clock over the harness* --
    works, but pushes the timing problem into cables and multiplies BOM.
  - *Wireless clock-calibration-packet sync between independent anchors* --
    works, keeps the modules and their certification, but moves the entire
    problem into firmware.

  A shared oscillator removes independent reference drift; it does not
  establish timestamp alignment. See the open timestamp synchronization
  sign-off gate above. Remote antennas also consume RF link margin.
- **UWB: module vs. discrete IC** -- the bay station moves from the DWM3000
  module to the **bare DW3000-family IC** so all four anchors can share one
  38.4 MHz reference. TDoA compares timestamps across receivers, and 1 ns of
  clock error is 30 cm of position error. The DWM3000 module makes that
  impossible: its 24 pins (verified symbol in `shared/symbols/`) include no
  clock pin, and its crystal is internal and unreachable. The bare IC does
  support it -- DW3000 Datasheet v1.3 Table 10: "A 38.4 MHz signal can be
  provided from an external reference in place of a crystal if desired", with
  XTI documented as the "external reference overdrive pin" and XTO needing
  "1pF to the ground, only if external clock is used." **The wristband keeps
  the DWM3000 module** -- a single transceiver has nothing to synchronize
  against, so none of this applies.
- **Clock implementation: one TCXO + a 1:4 low-skew fan-out buffer**, not a
  shared passive crystal. A crystal cannot be shared -- each chip's XTI/XTO
  pair forms its own oscillator, so four chips would be four oscillators,
  which is the problem rather than the fix. Buffer output skew is a fixed
  per-chip offset and calibrates out with cable delay; only skew *stability*
  matters, which on-board is negligible. Selection spec in `positioning.md`.
- **Mechanical: rigid antenna frame, not field-installed anchors.** At 1-2 m
  spacing the four antennas mount on one rigid structure. Geometry is then
  fixed at manufacture to sub-millimetre, so there is **no install-time
  survey** (anchor position error otherwise feeds one-for-one into tag
  position error), cable lengths are fixed so the delay calibration stays
  valid, and the product is one unit rather than an installation job. **A0
  must be offset out of the plane of A1-A3** (20-30 cm on a standoff) --
  four coplanar antennas have a mirror ambiguity about that plane and
  degrade badly in elevation near it. Free at design time, impossible to
  retrofit.
- **UWB connectors: SMA.** CH5 at 6489.6 MHz is *above* the DC-6 GHz rating
  of U.FL, W.FL, MMCX and MCX; SMB is DC-4 GHz. SMA is DC-18 GHz. Prefer
  antennas with integral pigtails over a connector at each end -- every
  mated pair costs ~0.1-0.3 dB at 6.5 GHz plus a reflection. **The
  wristband's 2.4 GHz BLE U.FL (`J2`) is unaffected and stays** -- well
  inside rating, and the right choice for a wearable.
- ~~**Host MCU: ESP32-S3-WROOM-1 retained**, no second MCU.~~ **SUPERSEDED
  2026-09-19 by the Fanstel BT840** once the WiFi requirement was dropped --
  see that entry above. Kept for the reasoning, which still holds on its own
  terms: it was correct *while* WiFi was a requirement. Considered and
  rejected: switching to nRF52840 for native Qorvo driver support (loses
  WiFi, which is why the ESP32-S3 is there) and a dual-MCU split (permanent
  BOM, second toolchain, and an inter-MCU protocol to maintain, to avoid a
  one-time integration cost). A maintained ESP-IDF driver port exists
  (`br101/dw3000-decadriver-source`, wrapping Qorvo's own `dwt_uwb_driver`);
  its one-chip-per-board limitation is tracked under Open. MCU timing jitter
  does not affect accuracy -- timestamps are latched in hardware and read
  over SPI afterwards, and delayed-TX schedules transmissions in the chip.
  Four chips share one SPI bus with four chip selects; DW3000 runs to 36 MHz
  (20 MHz in CRC mode).
- **DW3000 variant: DW3210 (QFN40), not DW3110.** Per DW3000 Datasheet Table
  1, DW3110 is a **52-ball WLCSP, 3.1 x 3.5 mm** -- chip-scale, not
  realistically hand-assemblable. DW3210 is the same non-PDoA part in QFN40
  (5x5mm). Same hand-assembly reasoning already applied to the MAX17048
  TDFN-vs-WLP choice. Accepted tradeoff: the datasheet states QFN variants
  output about **2 dB less maximum TX power** than WLCSP. The PDoA variants
  (DW3120/DW3220) were considered and set aside -- PDoA on a single IC with
  two antenna ports is a different way to get bearing without cross-receiver
  synchronization, but it changes the whole architecture, and the team's call
  is the shared-clock TDoA array.
- **Wristband: one DWM3001C replaces NINA-B111 + DWM3000 + the whole antenna
  sheet.** Resolved 2026-09-19 after establishing that the tag's BLE radio
  serves no purpose in this system -- it talks only over UWB. Once BLE is not
  a requirement, the question stops being "which BLE module" and becomes
  "what is the simplest way to get a Cortex-M4 talking to a DW3110".

  The DWM3001C is exactly that in one part: DW3110 UWB transceiver, Nordic
  nRF52833 MCU, ST LIS2DH12 accelerometer, planar UWB antenna, Bluetooth chip
  antenna, power management and the 38.4MHz crystal. 48-pin side-castellated,
  27.1 x 19.13 x 3.2mm, VDD 2.5-3.6V. Its datasheet states it "requires no RF
  design as the antenna and associated analog and RF components are on the
  module" (Section 8).

  **Counterintuitively this is the simpler board, not the more complex one.**
  A discrete MCU would have meant a second part plus its crystal, decoupling,
  layout and an inter-chip SPI bus to design. Deleted instead: NINA-B111,
  DWM3000, `antenna.kicad_sch` in full (ProAnt InSide-2400, U.FL connector,
  L/C matching network), the GPIO5/6 SPI-mode straps R7/R8, and the R9 IRQ
  pulldown -- the host-to-transceiver link is internal now. Wristband went
  from 8 sheets to 6.

  **BLE and the accelerometer are deliberately unused.** They are dormant
  silicon on a module bought for its M4 and its UWB radio: no firmware, and no
  parts added to exploit them. (As of 2026-12-22 the I2C0 pads 14/15 are wired
  out with R14/R15 pull-ups so the accelerometer is reachable, and as of
  2026-12-23 the same bus carries the MAX30101 health sensor; neither changes
  that the module's accelerometer is not used by design.) The accelerometer is
  worth revisiting as a way to motion-gate the UWB, which is the largest
  battery lever available on the power-constrained side of the system.

  Also true and not the reason: the LDO budget got easier (70mA -> 43mA,
  headroom 3.6x -> 5.8x), and the module ships factory-calibrated for crystal
  trim, TX power and antenna delay.

  Symbol hand-authored in `wristband/libs/` from the real DWM3001C Data Sheet
  Rev B (May 2022) Table 2. **Footprint not yet authored** -- the land pattern
  is in Figure 5, which does not extract as text; read the figure. Pin 18 is
  undocumented in Table 2 and is modelled as a passive NC -- confirm before
  fab.

  Superseded by this: the earlier NINA-B111 choice (u-blox NINA-B1-series
  external-antenna variant, datasheet UBX-15019243-R15) and its symbol and
  footprint, which stay in `wristband/libs/` unused for now.
- **UWB module (as currently drawn)**: Qorvo/Decawave **DWM3000** -- a bare
  UWB transceiver module with no onboard host MCU. Still correct for the
  wristband; superseded for the bay station by the discrete decision above.
  An earlier pass of this doc used the name "DWM3000C", which isn't a real
  Qorvo part number -- see `shared/README.md` for the correction writeup.
  Symbol in `shared/symbols/` (verified against Qorvo DWM3000 Data Sheet Rev
  B, May 2021); footprint is a flagged `DWM3000_PLACEHOLDER` pending one
  land-pattern dimension -- verify before fab.
- **Wristband BMS**: MCP73831 (LiPo linear charger) + DW01A/FS8205
  protection pair -- same proven pattern as the team's other wristband
  project (alarm-band). Symbols in `wristband/libs/`; battery connector and
  USB-C charging receptacle reuse KiCad's own default libraries.
- ~~**Bay station connectivity**: ESP32-S3-WROOM-1 module~~ -- **SUPERSEDED
  2026-09-19 by the Fanstel BT840**. The original reasoning (one part instead
  of discrete BLE+WiFi ICs) was sound, and the "revisit if 2.4GHz-only WiFi
  matters" caveat resolved in an unexpected direction: WiFi stopped being
  needed at all.
- **Bay station BMS**: MCP73871 (charge + power-path management, so the
  station can run continuously on external power while its battery tops off
  in the background) + MAX17048 fuel gauge (proven on alarm-band).
- **Repo structure**: monorepo, two KiCad projects (`wristband/`,
  `bay-station/`) + a `shared/` library folder. KiCad has no native
  multi-board project, and a monorepo keeps shared parts/docs/history in one
  place for a small team.
- **Voltage regulation** (a gap found by checking real datasheets: NINA-B111
  abs-max VCC is 3.9V, DWM3000 abs-max VDD3V3 is 4.0V, but a charged LiPo
  hits 4.2V -- both ICs were about to be fed straight off the unregulated
  battery/system rail with no margin against permanent damage):
  - Wristband: **TI TPS7A0233PDBVR** LDO (fixed 3.3V, SOT-23-5),
    `wristband/regulation.kicad_sch`. **Replaced Microchip MCP1700T-3302E/TT
    on 2026-09-23.** The regulator is still required (battery reaches 4.2V,
    DWM3001C tops out at 3.6V operating / 4.0V abs max), but the MCP1700's
    1.6uA typ / 4uA max quiescent current had become the largest single
    standby draw on the board -- more than the DWM3001C's own 850nA sleep.
    TPS7A02 is 25nA typ / 46nA max at 25C, 3nA shut down, and also improves
    accuracy to +/-1.5% over temperature. Board standby ~4.3uA -> ~2.7uA.
    Verified against TI SBVS277C.

    Trade-offs accepted: 200mA rating instead of 250mA, ~$0.78 instead of
    ~$0.16, and a 5-pin package with an EN input that must be tied high
    (TPS7A02 is disabled when EN floats; it cannot be GPIO-driven, because
    the MCU it powers cannot enable its own supply). A buck converter was
    considered and rejected -- at this load it trades a few points of
    efficiency for an inductor, higher Iq and switching noise next to a UWB
    receiver.

    Load re-run 2026-09-19 for the DWM3001C: module 40mA (CH5 TX or RX,
    DWM3001C Datasheet Rev B Table 5) + D3 status LED ~3mA = **~43mA**,
    against the TPS7A02's 200mA rating -- 4.6x headroom.

    **Open follow-up:** with the LDO down to tens of nA, the 2MOhm R11/R12
    battery-sense divider (~1.85uA) is now the dominant standby term.
  - Bay station: **TI TPS62A02PDDCR** buck converter (2A, single-cell-Li-Ion
    input range), `bay-station/regulation.kicad_sch`. Current budget:
    **Re-run 2026-09-19 for the discrete architecture**: ESP32-S3-WROOM-1
    (~355mA peak TX) + 4x DW3210 (72mA each, CH5 RX peak, DW3000 Datasheet
    v1.3 Table 5) + clock network (~27mA, estimated) + status LEDs (~12mA)
    = **~682mA vs. 2A rating, ~2.9x headroom**. The part choice survives;
    no regulator change needed. Full working in
    `bay-station/regulation_notes.md`. *(This ESP32-era budget is superseded
    by the 2026-11-17 re-run for the nRF9151 architecture above, which also
    adds the TPS63802 `+VBAT_LTE` rail.)*
- **Wristband antenna** -- ~~ProAnt InSide-2400 patch antenna on U.FL, chosen
  from u-blox's NINA-B1 approved-antenna list~~. **Superseded 2026-09-19**:
  the DWM3001C carries both its UWB and Bluetooth antennas on-module, so the
  external antenna, its U.FL connector, its matching network and the whole
  `antenna.kicad_sch` sheet were deleted. This also closed the open
  "matching-network values pending prototype RF tuning" item -- there is
  nothing left to tune.
- **DWM3000 GPIO5/GPIO6 SPI-mode strapping**: the power-up sequence requires
  these sampled at boot (per Qorvo's own timing diagrams) -- 10k pull-downs
  per instance (`wristband/radio_mcu.kicad_sch`;
  `bay-station/uwb_array.kicad_sch` x4).
- **ESP32-S3-WROOM-1 boot-strapping + programming**: pull resistors on
  GPIO0/3/45/46 per Espressif's real hardware design guidelines, an EN
  RC-delay network, BOOT/RESET buttons, and a native-USB flashing interface
  -- `bay-station/programming_debug.kicad_sch`. Surfaced the "two USB-C
  connectors" open item above.
- **Wristband programming**: standard 2x5 1.27mm ARM Cortex Debug SWD header,
  `wristband/programming_debug.kicad_sch`. Now targets the nRF52833 inside the
  DWM3001C via SWD_CLK (pin 2) and SWD_DIO (pin 3); unchanged otherwise.
- **KiCad version**: team standardizes on **KiCad 10.0.5** (current stable;
  supersedes an earlier, since-corrected plan to target 9.x). Files on disk
  are still KiCad 8.0 format -- re-checked and confirmed clean under 10.0.5
  via `kicad-cli` on 2026-08-14. See root `README.md`'s Toolchain section.
- **Passives audit against every chip's real reference design**: compiled in
  `passives-reference.md`. Found and fixed one real gap (100k IRQ/GPIO8
  pulldowns missing on all 5 DWM3000 instances, per Qorvo's own Figure 11 --
  added as R9 on the wristband, R25-R28 on the bay station). Also documented,
  not changed: DWM3000's placed decoupling exceeds Qorvo's own minimal
  application circuit (kept as conservative practice), and its GPIO5/6
  external straps are redundant with the chip's internal pulls (kept
  deliberately for tighter timing margin).
