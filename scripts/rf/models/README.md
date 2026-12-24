# Touchstone models for `uwb_frontend_cascade.py`

Put real 2-port `.s2p` files here under these exact names. Any file present replaces the
script's placeholder for that block; anything missing stays a placeholder, and the script's
output says which is which. Files must cover 5.5-7.5 GHz (they are interpolated onto 1 MHz steps).

| File | Block | Port 1 | Port 2 | Where to get it |
|---|---|---|---|---|
| `QM14070_pa.s2p` | QM14070, PA mode (AGC high) | RFIN (pin 5) | RFOUT (pin 11) | Qorvo (myQorvo design files or FAE) |
| `QM14070_bypass.s2p` | QM14070, bypass (AGC low) | RFIN | RFOUT | Qorvo |
| `QM14068_hg.s2p` | QM14068, high gain (VCTRL high) | LNA IN (pin 2) | LNA OUT (pin 6) | Qorvo |
| `QM14068_bypass.s2p` | QM14068, bypass (VCTRL low) | LNA IN | LNA OUT | Qorvo |
| `MS156C3_thru.s2p` | Hirose MS-156C3, unmated | C (chip side) | A (SMA side) | Hirose |
| `C47.s2p` | Murata GRM1555C1H2R0BA01D, 2.0 pF series | either | either | Murata SimSurfing |
| `R220.s2p` | Yageo RC0402JR-070RL, 0R series | either | either | Yageo, or measure |
| `C200_pad.s2p` | empty 0402 shunt pad | -- | -- | EM simulation |
| `D20.s2p` | TI TPD1E0B04DPYR as a shunt 2-port | line in | line out | TI (or a de-embedded measurement) |
| `SMA_launch.s2p` | CONSMA020.062-G + PCB launch | board side | connector side | EM simulation of the launch (openEMS), or a VNA measurement |

Keep the vendor's own port convention in the file and match it to the table; the script
flips the QM14068 itself, because its OUT faces the PA. Record each file's source and
revision in this README when you add it (repo rule: cite the source).
