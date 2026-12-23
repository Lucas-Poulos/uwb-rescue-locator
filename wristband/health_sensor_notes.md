# Health Sensor -- design notes (`health_sensor.kicad_sch`, page 9)

Heart rate + SpO2 on the bottom (skin) side of the wristband: **U6 MAX30101**
(optical pulse-oximeter / heart-rate sensor) and **U7 TPS7A0218** (1.8 V LDO that
powers its VDD), with C17-C21 and R16. Added 2026-12-23 on the user's request
(`../docs/decisions.md`, Resolved, "Wristband health sensor"). This deliberately
relaxes the "battery management plus one DWM3001C" minimalism of `README.md`;
the reason is vitals for the rescue use case, over the I2C bus that was already
wired, for eight small parts. It does not reopen the rejected external IMU.

Sources, with revisions: **MAX30101 data sheet 19-8453 Rev 2 (10/18)** (Pin
Description p.9; Electrical Characteristics; Power Sequencing and Requirements;
Table 17), read from the PDF with both `pdftotext -layout` and `-raw`; **TI
SBVS277C** (TPS7A02 family) for U7, taken from the project brief and from the
same-family U5 numbers already in `regulation_notes.md`, **not re-opened for
this sheet**; **Qorvo DWM3001C Data Sheet Rev B (May 2022)** Tables 2 and 5.
The MAX30102 (alternate) figures are from its Rev 1 data sheet as quoted in the
project brief and were not re-read here.

## Why this part, and why 1.8 V

- **MAX30101 populated, MAX30102EFD+T as the alternate.** Same I2C address
  (0x57) and the same pins on the revisions read (MAX30101 Rev 2; Rev 0 (3/16)
  labelled pins 5/6/7 R_DRV/IR_DRV/G_DRV, Rev 2 shows them N.C. -- leave them
  open). The choice is availability, checked 2026-12-22: MAX30102EFD+T had 0
  stock at DigiKey (33-week lead, about CAD 19.48 at 10) and at LCSC (C6454833,
  about USD 14.06 at 10); MAX30101EFD+T had 8 at LCSC (C2859066, about USD 6.30
  at 10). Single-source, low stock: Open item 5.
- **The extra green LED is not used.** The MAX30101 adds a green LED that needs
  VLED+ of **4.5 / 5.0 / 5.5 V** (min/typ/max); this board's rail is 3.3 V.
  Red and IR need **3.1 / 3.3 / 5.0 V**, which `+3V3` meets. Heart rate and SpO2
  both work from red + IR (Electrical Characteristics, "LED Supply Voltage").
- **VDD cannot be `+3V3`.** VDD is **1.7 / 1.8 / 2.0 V** with an absolute maximum
  of **2.2 V** (same table and Absolute Maximum Ratings). Hence U7. VLED+ is
  absolute-max 6.0 V, so `+3V3` is safe there.
- **Why an LDO:** a 1.8 V rail has to be made on the board, and U6's IDD is
  only about 0.6 mA. A TPS7A02 matches U5's family, needs no inductor, and costs
  25 nA of Iq. (No 1.8 V pad on the DWM3001C was looked for; Table 2 was not
  searched for one, so this is not a claim that none exists.)

## Pin table

U6, footprint `OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm` (KiCad stock; package
code F143A5+1, outline 21-1048, land pattern **90-0602**, "14 OESIP", DS
Package Information).
Pins from the DS Pin Description (p.9).

| Pin | Name | Function (DS) | Net here |
|---|---|---|---|
| 1, 5, 6, 7, 8, 14 | N.C. | No connection; "connect to PCB pad for mechanical stability" | unconnected (pads soldered, no net) |
| 2 | SCL | I2C clock input | `I2C0_SCL` |
| 3 | SDA | I2C data, bidirectional, open-drain | `I2C0_SDA` |
| 4 | PGND | Power ground of the LED driver blocks | `GND` (own return, see layout) |
| 9, 10 | VLED+ | LED power supply (anode connection); bypass to PGND | `+3V3` |
| 11 | VDD | Analog supply input; bypass to GND | `+1V8_HR` |
| 12 | GND | Analog ground | `GND` |
| 13 | INT | Active-low interrupt, open-drain; needs an external pull-up | `HR_INT` |

U7, `Package_TO_SOT_SMD:SOT-23-5`, TPS7A0218PDBVR (SBVS277C; Active, DBV
package, marking 21LF): 1 IN = `+3V3`, 2 GND, 3 EN = `+3V3` (tied to IN),
4 NC, 5 OUT = `+1V8_HR`. Same pinout as U5.

Host side: DWM3001C U4 pad 13 = nRF52833 **P0.12**, "General purpose I/O"
(DS Rev B Table 2), carries `HR_INT`. Pads 14/15 (`I2C0_SDA` P0.24 /
`I2C0_SCL` P1.04, `regulation_notes.md` 2026-12-22) were already wired with
R14/R15.

## Rails and decoupling

| Ref | Value | Where | Why |
|---|---|---|---|
| C17 | 1 uF | U7 IN to GND | TPS7A02 family CIN of 1 uF, as C11 on U5 |
| C18 | 4.7 uF | `+1V8_HR` to GND | U7 COUT needs >= 0.5 uF *effective* and <= 22 uF; also the DS typical circuit's 4.7 uF on VDD, so one part does both |
| C19 | 100 nF | U6 pin 11 to GND | VDD high-frequency bypass at the pin; added beyond the datasheet |
| C20 | 10 uF | VLED+ to PGND | The LEDs are pulsed at low duty and the pulse current ripples VLED+; the DS asks for supply R and L "much smaller than 1 ohm" and at least 1 uF at the IC (Power Considerations). 10 uF is the typical-circuit value |
| C21 | 100 nF | U6 pins 9/10 to PGND | High-frequency bypass of the LED supply at the pins; added beyond the datasheet |
| R16 | 47 k | `HR_INT` to `+3V3` | INT is open-drain. 47 k rather than the bus's 4.7 k because INT sits low from every power-up until register 0x00 is read, and PWR_RDY "cannot be disabled" (DS, Interrupt Enable 0x02-0x03): 4.7 k would draw 0.7 mA while it is unread, 47 k draws 70 uA. Edge rate is irrelevant for an interrupt (about 0.7 us with ~15 pF) |

The capacitor MPNs are reused from parts already on the wristband (C17 = the C11 part,
C18 = C7, C19/C21 = C6/C4, C20 = C4); R16 is Yageo RC0603FR-0747KL, the same
series as R14 in 47 k (LCSC C105579, checked 2026-12-23); see
`../docs/passives-reference.md`. Capacitor DC-bias derating on C18 and C20 was
**not** checked against Samsung's curves; both are 10 V X5R, so C20 at 3.3 V
probably loses a good fraction of its 10 uF (estimate) and still clears the 1 uF
floor.

The `+1V8_HR` rail is sheet-local and should not be probed or shared with
anything else; `+3V3` is the U5 output (`regulation_notes.md`).

## Sequencing

**What the data sheet asks.** "It is recommended to power the VDD supply first,
before the LED power supplies (VLED+). The interrupt and I2C pins can be pulled
up to an external voltage even when the power supplies are not powered up." After
power-up a **PWR_RDY** interrupt is raised and cleared by reading the interrupt
status register (0x00). Power-down is "tolerant of any power supply sequencing"
(Power Sequencing and Requirements, Figure 6).

**What this board does.** Both rails come from `+3V3`: VLED+ directly, VDD through
U7. So `+3V3` and VLED+ rise together and VDD follows after U7's start-up time
(not read from SBVS277C; C18's 4.7 uF stretches it). **VLED+ is therefore always
ahead of VDD**, the opposite of the recommended order.

**Why it is accepted, and what is not known:**
- It is a *recommendation*, not an absolute-maximum condition; the abs-max table
  has no cross-supply sequencing rule, only VDD -0.3..+2.2 V and VLED+
  -0.3..+6.0 V (DS Absolute Maximum Ratings), and neither is exceeded.
- With VDD absent the LED registers are in reset, so no LED current is
  programmed and the LED anodes have no sink path. The data sheet does **not**
  state the LED driver state with VDD below its UVLO; this is an inference, so
  it is a first-article check, not a settled fact (`../docs/decisions.md`, Open).
- I2C and INT are pulled to `+3V3` (R14/R15/R16) while VDD is still rising,
  which the data sheet explicitly allows; those pins' abs max is 6.0 V.
- There is no way to reorder without a second switch (a load switch on VLED+
  enabled from `+1V8_HR` good, i.e. more parts) or sourcing VLED+ from a rail
  that is gated by firmware; neither was justified for a recommendation.

**First-article check:** scope `+3V3`, `+1V8_HR`, `HR_INT` and SDA at power-up;
confirm U6 ACKs at 0x57, PWR_RDY appears in status register 0x00, and no LED
lights before configuration.

**Firmware consequences:**
- `HR_INT` is **low from power-up until firmware reads the status register**
  (PWR_RDY), so the line is already asserted when P0.12 is configured. Read the
  interrupt status registers (0x00, 0x01) at boot *before* enabling the
  falling-edge interrupt, otherwise the first edge is missed and the line stays low.
- PWR_RDY also fires after any VDD brownout (VDD crossing back above UVLO), and the
  FIFO pointers are cleared when VDD drops below UVLO (DS, FIFO description).
  Treat a PWR_RDY seen mid-run as "the device reset: reconfigure".
- Wait for PWR_RDY before the first configuration write.

## I2C and INT

- **Shared bus.** `I2C0_SDA`/`I2C0_SCL` go to U4 pads 14/15, R14/R15 (4.7 k to
  `+3V3`, on `radio_mcu`) and U6 pins 3/2. The on-module LIS2DH12 is at 0x19
  (Qorvo's Zephyr dts, a board-support file); U6 is at **0x57** (DS Table 17:
  0b1010111, write 0xAE, read 0xAF). No conflict. U6 supports up to 400 kHz
  (DS I2C timing, fSCL 0-400 kHz); `../firmware/firmware-pinout-and-scope.md`
  plans 100 kHz for this bus.
- **No level shifter.** U6's SCL/SDA/INT are rated -0.3..+6.0 V (DS Absolute
  Maximum Ratings, "All other pins"), with VIH = 0.7 x VDD (1.26 V at 1.8 V), so
  the 3.3 V bus is read correctly. This follows the repo rule: pull I2C up to
  `+3V3` (`../docs/decisions.md`, "Level shifting and pull-ups").
- **Sink current and rise time.** U6 sinks 3 mA at VOL <= 0.4 V (DS), so the
  lowest usable pull-up is (3.3 - 0.4) / 3 mA = 0.97 k; 4.7 k is far above it.
  By t_r = 0.8473 x Rp x Cb (NXP UM10204): 4.7 k allows about **75 pF at 400
  kHz** (300 ns) and about **250 pF at 100 kHz** (1000 ns). The bus now carries
  the module, its LIS2DH12 and U6 (CIN = 10 pF, DS) plus the traces; total Cb has
  not been estimated. Run 100 kHz until it is measured.
- **`HR_INT`.** P0.12, input, falling-edge, no internal pull (R16 47 k is fitted).
  INT is open-drain so there is no contention and no level issue.
- **Module pull-ups.** Whether the DWM3001C carries its own SDA/SCL pull-ups
  is still unverified (`regulation_notes.md`, 2026-12-22); if it does, R14/R15
  are in parallel and the numbers above change.

## Power estimate (an estimate, not a measurement)

Every figure here depends on firmware settings that do not exist yet.

| Case | Draw from `+3V3` | Basis |
|---|---|---|
| Shutdown (SHDN, MODE = 0x80) | about **0.7 uA typ, 2.5 uA max** (U6) + 25 nA (U7 Iq) | DS ISHDN at 25 C; U7 per SBVS277C |
| Sampling, example | about **1.2 mA** mean | below |
| Peak, one LED pulse | up to **50 mA** + IDD up to 1.1 mA | DS: LED current programmable 0-50 mA; IDD typ 0.6 / max 1.1 mA |

Example (illustrative settings only): 100 sps, 411 us pulses, red and IR each at
about 7 mA. LED mean = 100 x 2 x 411 us x 7 mA = **0.58 mA**; plus IDD about
**0.6 mA** = about **1.2 mA**. The 0.6 mA IDD is the datasheet typical for
"SpO2 and HR mode, PW = 215 us, 50 sps" (VDD = 1.8 V), so it is probably low at
100 sps / 411 us; the IDD-versus-rate behaviour was not read. U7 passes IDD from
`+3V3` straight through, so there is no conversion loss to add (about 1.5 V x 0.6
mA = 0.9 mW dissipated in U7).

Against the 350 mAh candidate pouch cell (Pkcell LP552035, `power_bms_notes.md`),
1.2 mA continuous is roughly 290 hours from the PPG alone, before the DWM3001C.
**Recommendation: spot-sample, not continuous** -- a few seconds per minute
(about 8 % duty, about 0.1 mA mean) and SHDN between runs. Peak load on U5 and
the dropout consequence are worked in `regulation_notes.md` (about 96 mA of
200 mA peak).

## Layout guidance (the team routes by hand)

- **U6 on the bottom side, optical face toward the skin**, centred under the
  enclosure's optical window. Place it with the board edge/enclosure in mind:
  the window is not designed yet (Open item 3).
- Keep the area around U6 **free of tall parts** so the skin contact is flat; no
  silkscreen, solder-mask islands or copper over the optical apertures.
- **C19 at pin 11, C21 at pins 9/10, C20 close behind them.** Keep the VLED+ loop
  (C20/C21 to PGND pin 4) short and low-inductance: the LED pulse current should
  circulate there and not in the shared ground. Join PGND (pin 4) and GND (pin 12)
  to the ground plane near U6 (the DS limits GND to PGND to +/-0.3 V).
- Keep `+1V8_HR` short and local: U7 and C18 near U6, not a long rail.
- The six N.C. pads are for mechanical stability: solder them to pads, no net.

## Open items

1. **VDD-after-VLED+ first-article check** (above). Also decide the PWR_RDY / boot
   handling in firmware.
2. **VLED+ minimum 3.1 V** versus end of discharge: `+3V3` follows VBAT down once
   U5 drops out (about 3.43 V at the 96 mA peak, an estimate), so firmware must
   stop PPG sampling on a low `VBAT_SENSE` reading before `+3V3` reaches 3.1 V.
3. **Optical window and enclosure design.** The data sheet gives no window, air
   gap or cover-glass guidance; take it from the ADI application notes (not read).
4. **OLGA-14 footprint vs land pattern 90-0602.** The KiCad stock footprint has
   not been compared with Maxim's drawing (pad sizes, paste): the drawing is not
   in the data sheet and has not been obtained. Verify before fab.
5. **MAX30101 single-source and low stock** (see top); lifecycle shown as
   Production on analog.com in search snippets only (the page was not opened).
6. **Vitals over UWB: frame format.** Whether and how HR/SpO2 bytes ride in the
   tag's blink/poll frame is undefined; keep the single short transmission per fix
   (`../docs/positioning.md`) in mind.
7. **The first PCB pass is pending:** run Update PCB from Schematic in the
   wristband project (adds U6, U7, C17-C21, R16), place U6 on B.Cu, and check the
   reference designators the GUI may have renamed.
