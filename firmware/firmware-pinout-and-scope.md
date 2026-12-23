# Controller pinout and firmware scope

This is a working inventory from the current schematic and pin-allocation notes. It records the intended hardware interface; re-export the KiCad netlist and verify device documentation before treating it as a released pin map.

## Bay station: nRF9151 host (U20)

| Pin | Port | Net | Firmware use | Notes |
|---:|---|---|---|---|
| 56 | P0.00 | BRIDGE_TXD | UARTE1 TX | To BT840 RX |
| 57 | P0.01 | BRIDGE_RXD | UARTE1 RX | From BT840 TX; pull-up |
| 58 | P0.02 | BRIDGE_RTS | UARTE1 RTS | To BT840 CTS |
| 59 | P0.03 | BRIDGE_CTS | UARTE1 CTS | From BT840 RTS; pull-up |
| 61 | P0.04 | BRIDGE_IRQ | GPIO interrupt | BT840 attention |
| 62–63 | P0.05–06 | I2C_SCL/SDA | TWIM2 | 100/400 kHz; 3.3 kΩ pull-ups |
| 64 | P0.07 | ACC_INT1 | GPIO interrupt | IIS2DLPC motion/knock |
| 67–70 | P0.08–11 | UWB_IRQ0–3 | GPIO interrupts | DW3210 A0–A3 |
| 72 | P0.12 | UWB_RST_N | GPIO output | Shared, open-drain only |
| 73–75 | P0.13–15 | UWB_SCK/MOSI/MISO | SPIM3 | SPI mode 0, documented 8 MHz host cap |
| 77–80 | P0.16–19 | UWB_CS0_N–CS3_N | GPIO outputs | One select per DW3210, A0–A3 |
| 2 | P0.20 | UWB_WAKEUP | GPIO output | Shared wake line |
| 5 | P0.21 | UWB_SYNC | GPIO/timer output | Shared SYNC/OSTR; timing implementation open |
| 6, 8 | P0.22–23 | DBG_UART_TX/RX | UARTE0 | Bring-up console |
| 11 | P0.24 | — | Spare | No-connect in schematic |
| 12 | P0.25 | MAG_INT | GPIO interrupt | IIS2MDC data-ready/interrupt |
| 44 | P0.26 | ACC_INT2 | GPIO interrupt | IIS2DLPC second interrupt |
| 45 | P0.27 | FG_ALRT | GPIO interrupt | MAX17048 alert |
| 47 | P0.28 | RESET_BLE_N | GPIO output | Open-drain BT840 reset |
| 48 | P0.29 | BTN_USER | GPIO input | Active low |
| 49–50 | P0.30–31 | LED_SYS/LED_LTE | GPIO outputs | Active high |
| 3, 4 | SWDCLK/SWDIO | SWD | Debug interface | J3 |
| 9 | nRESET | RESET_MCU_N | Reset/debug | nRF9151 reset pin, not GPIO |
| 52 | COEX0 | GNSS_LNA_EN | Modem coexistence output | Enables GNSS LNA; configure through modem AT command |
| 53–54 | COEX1/2 | — | Not connected | GNSS 1PPS and RF activity are not currently used |

### nRF9151 firmware responsibilities

- Configure SPIM3 and manage four DW3210 instances: A0 two-way ranging, A1–A3 reception timestamps, per-chip CS and IRQ, shared reset/wakeup/SYNC.
- Implement and validate external SYNC/OSTR startup and per-anchor timing calibration. Shared clock alone does not align timestamp counters.
- Implement TWIM2 sensor and fuel-gauge reads, interrupt handling, and heading/tilt compensation.
- Implement LTE/GNSS scheduling, survey-in state, GNSS LNA control, and no-SIM operation.
- Implement UARTE1 bridge framing, flow control and reset/attention behavior; implement UARTE0 bring-up shell/logging.
- Drive user/system/LTE indicators and button input.
- Multi-instance DW3000 driver and Zephyr/NCS device-tree integration are major bring-up tasks.

## Bay station: BT840 (U3, nRF52840 BLE bridge)

The bridge signal names below are from the host's perspective. Directions and UART functions are from the BT840's perspective.

| Module pad | BT840 port | Host signal | BT840 function |
|---:|---|---|---|
| 1 | P0.26 | BRIDGE_TXD | UART RX input from host |
| 2 | P0.27 | BRIDGE_RXD | UART TX output to host |
| 11 | P0.11 | BRIDGE_CTS | UART RTS output to host |
| 12 | P1.00 | BRIDGE_RTS | UART CTS input from host |
| 13 | P0.13 | BRIDGE_IRQ | Attention output to host |
| 14 | P0.18/RESET | RESET_BLE_N | Reset input, host pulls low |
| 5 | P0.02 | LED_LINK | Active-high BLE link indicator |
| 15, 16 | SWDCLK, SWDIO | SWDCLK_BLE, SWDIO_BLE | Programming/debug |

The bridge firmware relays framed data between the host and laptop over BLE, reports link state, handles IRQ/reset, and uses UART RTS/CTS. BLE service, security/bonding policy, queue sizing, and recovery behavior still need implementation and validation.

## Wristband: DWM3001C (U4, nRF52833 + DW3110 module)

| Module pin | MCU port / function | Net | Firmware use |
|---:|---|---|---|
| 2 | SWD_CLK | SWDCLK | Debug/programming |
| 3 | SWD_DIO | SWDIO | Debug/programming |
| 12 | VDD | +3V3 | Supply |
| 13 | P0.12 | HR_INT | GPIO input, falling-edge interrupt from the MAX30101 (open-drain, active low; external 4.7 k pull-up R16 to +3V3, so no internal pull needed) |
| 14–15 | I2C0_SDA/SCL (P0.24 / P1.04) | I2C0_SDA, I2C0_SCL | TWIM to the MAX30101 (U6) at 0x57 (7-bit); the on-module LIS2DH12 at 0x19 is on the same bus. External 4.7 k pull-ups R14/R15; 400 kHz max for the MAX30101 |
| 6 | P0.17 | SOS_BTN | Button input, active low (net renamed from the SOS_BNT typo 2026-12-23) |
| 7 | P0.14 | LED_SYS | Active-high status LED |
| 46 | P0.02/AIN0 | VBAT_SENSE | Battery ADC input through divider |
| 47 | RESET | RESET_N | Reset |
| 8 | P0.22 | FW_MARKER | Timing/test marker output |
| 28 | P1.00 | SWO | Debug trace output |
| 1, 11, 21, 38, 48 | GND | GND | Ground |

The schematic routes only the listed external control/debug pins; the DW3110-to-nRF52833 UWB interface is internal to the module. Do not invent external SPI or IRQ assignments for it.

### Wristband firmware responsibilities

- Configure and test the nRF52833 GPIO, ADC battery measurement, button debounce/long press, LED, SWD/reset and timing marker.
- Bring up the on-module DW3110 and implement the wristband side of the agreed POLL/RESP/FINAL ranging exchange.
- Define low-power states and wake behavior; assess whether motion-gating is possible through the on-module LIS2DH12 (same I2C0 bus as the MAX30101; the module's own internal pull-ups are still unverified, external R14/R15 are fitted).
- MAX30101 PPG bring-up (user-requested health sensor, 2026-12-23; `wristband/health_sensor.kicad_sch`): read the PWR_RDY interrupt at boot and clear it by reading the interrupt status register before configuring (VLED+ on +3V3 rises slightly before VDD, against the recommended order); use red + IR only (heart rate and SpO2) because the green LED needs VLED+ of 4.5 V minimum and is out of spec at 3.3 V; put the part in shutdown (MODE = 0x80, ~0.7 uA typ) whenever it is not sampling, and spot-sample (for example a few seconds per minute) rather than run continuously, since average draw depends on sample rate, pulse width and LED current (MAX30101 Rev 2: IDD 600 uA typ at 50 sps, PW 215 us). Whether vitals are sent over UWB in the tag's blink/poll frame is an open item: no frame format is defined yet.
- Add a wristband pin header and devicetree board configuration from verified pin assignments; none is currently present in the firmware board definitions.

## Shared firmware interface and bring-up order

1. Verify exported schematic nets and device pins against the controller tables and module documentation.
2. Freeze the frame protocol, timestamp units, ranging schedule, error/status codes and calibration table format in `firmware/common/`.
3. Build the wristband single-device UWB driver path and test radio initialization and two-way ranging with A0.
4. Build the nRF9151 four-device driver and validate each anchor independently, then SPI/CS/IRQ concurrency.
5. Implement SYNC/OSTR and measure repeatable differential timestamp offsets; attach the approved calibration procedure.
6. Bring up the host/BT840 framed bridge, then add sensors, GNSS/LTE scheduling, enclosure-related behavior and power-state tests.

## Hardware-imposed init requirements (design review 2026-12-23)

Things the schematic cannot do for firmware; each one is a silent failure if skipped. "Status" is what the repo contains today, checked by grep over `firmware/` (nothing here has been built, see `handoff.md`, "Unverified / risks").

| Device | Requirement | Status |
|---|---|---|
| BT840 (nRF52840) | Program **UICR.PSELRESET[0..1] = P0.18**. P0.18 is a plain GPIO until then, so SW11, J32 and the nRF9151 cannot reset the bridge on `RESET_BLE_N` (review W11). | Declared, not verified: `&uicr { gpio-as-nreset; }` in `boards/uwbrl/bay_station_ble/bay_station_ble.dts`, rationale in `bay_station_ble_pins.h`. Confirm on first hardware that the UICR value actually lands (read `UICR.PSELRESET` after flashing; check the flash runner does not skip UICR) and that pulling `RESET_BLE_N` low resets the module. |
| BT840 (nRF52840) | **LFCLK source = internal RC.** No 32.768 kHz crystal on the plain BT840 (Fanstel Ver 1.15 model summary, per `bay-station/connectivity_notes.md` section 1 and 5); P0.00/P0.01 are left free for an optional one. | Already handled: `CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y` in `boards/uwbrl/bay_station_ble/bay_station_ble_defconfig`. Docs and brief agree. |
| IIS2MDC (U10, 0x1E) | Set **`INT_on_PIN` / `DRDY_on_PIN` in `CFG_REG_C` (62h)** before relying on `MAG_INT`; until then the pin is high-Z (IIS2MDC DocID030986 Rev 1 Table 14 pin 7, "Default: output high impedance"). | Not yet implemented: no driver, only the `bringup i2c id` WHO_AM_I read in `bay-station/nrf9151-app/src/bringup_shell.c`. The register address and bit names are quoted from `docs/verification-plan.md` and are not checked against the IIS2MDC datasheet (the copy obtained stops before the register pages; `handoff.md` risk 2). Read them from the PDF before coding. |
| DW3210 x4 (SPIM3) | SPI clock **at or below 4 MHz until the chip reaches IDLE_RC**, then raise it. | Partly handled: `CONFIG_UWBRL_UWB_SPI_SLOW_HZ` defaults to 2 MHz and is used for the DEV_ID read in `bay-station/nrf9151-app/src/uwb_array.c`; the DTS `spi-max-frequency` is 8 MHz (nRF91 SPIM ceiling). The switch from slow to fast after IDLE_RC belongs to the multi-instance driver, not yet written. Limit is **7 MHz in INIT_RC** (DW3000 DS v1.1 Table 21, "SPI comms @ 7MHz"; IDLE_RC allows full speed), as the repo already cites; "4 MHz" is just the nearest nRF SPIM setting below it (fixed steps are 8 / 4 MHz). The 2 MHz default satisfies it. |
| Wristband I2C (nRF52833 TWIM to the on-module LIS2DH12) | Run at **100 kHz**. | Not yet implemented: no wristband firmware or board definition exists. The bay station's TWIM2 is already 100 kHz (`I2C_BITRATE_STANDARD` in `bay_station_lte_nrf9151_common.dtsi`), a different bus. The wristband bus has external 4.7 k pull-ups R14/R15 (`wristband/regulation_notes.md`, 2026-12-22 update); the MAX30101 (0x57) shares it, 400 kHz max, so 100 kHz suits both. |
| MAX30101 (U6, 0x57) | Wait for **PWR_RDY** after power-up and clear it by reading the interrupt status register; keep the part in **shutdown** when idle; configure **red + IR only**. | Not yet implemented (no wristband firmware). Power-up order VDD vs VLED+ is an open first-article check (`docs/verification-plan.md`). Source: MAX30101 data sheet 19-8453 Rev 2 (10/18); the PWR_RDY / sequencing wording is from the MAX30102 Rev 1 data sheet (same family), not re-checked in the MAX30101 copy. |
| Inputs that are undriven in some states | Enable an internal pull, or confirm an external one, on every input that can float. | Partly handled. Done: UARTE0/UARTE1 RX and CTS `bias-pull-up` in `bay_station_lte_nrf9151-pinctrl.dtsi`; BT840 UART RX/CTS in `bay_station_ble.dts`; `BTN_USER` `GPIO_PULL_UP`. External: `UWB_IRQn` 100 k pull-downs R25-R28, `FG_ALRT` R39. **Not yet handled:** `MAG_INT` (floats until `CFG_REG_C` is written, row above) and `BRIDGE_IRQ` on the nRF9151 (BT840 output is Hi-Z while the BT840 is in reset); the `sensor_irqs` and `bridge_ctrl` nodes carry no pull flags. Charger STAT lines are not routed to any MCU today (`connectivity_notes.md` section 2), so there is nothing to configure until the BQ25798 redesign picks its INT pin. |
| DW3210 x4 GPIO0-4 (pins 3,4,6,7,8, no-connect) | Enable the **internal pull-downs** at init. DS v1.1 s4.9.5 makes them software-controllable, not default-on (review UWB-04). | Not yet implemented (multi-instance driver not written). |
| BTN_USER (P0.29, SW12) | Internal pull-up, **20 ms firmware debounce**: the B3U bounce is 5 ms max and the DNP R315/C304 RC (1 ms) would not cover it (review PER-05). | `GPIO_PULL_UP` already set; debounce not yet implemented. |

## Existing source files

- Pin assignments: `bay-station/connectivity_notes.md` section 2.
- Cross-sheet signal names: `docs/net-contract.md`.
- Bay-station headers: `firmware/boards/uwbrl/bay_station_lte/bay_station_lte_pins.h` and `bay_station_ble_pins.h`.
- System responsibilities and open hardware decisions: `firmware/bay-station/README.md`, `firmware/wristband/README.md`, and `docs/decisions.md`.
