# Firmware

**Firmware is on the critical path**, not a phase that starts after the
boards come back. The hardware only meets its 10-30 cm target if the
software half exists -- the array calibration in particular is a
deliverable, not a bring-up nicety (`../docs/positioning.md`).

## Build the bay-station firmware

**The project targets nRF Connect SDK (NCS) v3.4.x LTS.** Both custom-board
apps compile and link from scratch on the locally installed **v3.3.0**.
Validation on v3.4.x and on physical boards is still open.

| App | Custom board target | v3.3.0 result | Image under the build directory |
|---|---|---|---|
| nRF9151 host | `bay_station_lte/nrf9151/ns` | Passed | `host/merged.hex` (TF-M and the nonsecure host app) |
| BT840 BLE bridge | `bay_station_ble/nrf52840` | Passed | `bridge/merged.hex` (nRF52840 app) |

The nRF9151 modem firmware is a separate Nordic image. See the [modem firmware notes](bay-station/README.md#modem-firmware-nordic-binary).

### Set up the target SDK on macOS

From the project checkout, save its path before entering a Nordic toolchain shell.

```sh
export UWBRL_FW="$(git rev-parse --show-toplevel)/firmware"
```

On a Mac with network access, install the SDK and matching toolchain together.
The commands below select v3.4.0 within the project's v3.4.x series. [Nordic v3.4.0 installation guide](https://github.com/nrfconnect/sdk-nrf/blob/v3.4.0/doc/nrf/installation/install_ncs.rst)

```sh
nrfutil install sdk-manager
nrfutil sdk-manager install v3.4.0
nrfutil sdk-manager toolchain launch --ncs-version v3.4.0 --shell
# Inside the launched shell
cd /opt/nordic/ncs/v3.4.0
west topdir
cat nrf/VERSION
```

The build machine had only the v3.3.0 workspace and toolchain. The
`sdk-manager` command was missing, its package index failed DNS lookup, and
the Git check for the v3.4.0 tag returned `Could not resolve host: github.com`.
The v3.4.x builds are blocked at SDK setup.

### Reproduce the v3.3.0 fallback on this Mac

With `UWBRL_FW` set from the checkout as above, launch the installed bundle.
It supplies west 1.5.0, CMake 4.2.1 and Arm GCC 12.2.0 (Zephyr SDK 0.17.0).

```sh
nrfutil toolchain-manager launch \
  --toolchain-path /opt/nordic/ncs/toolchains/0c0f19d91c \
  --chdir "$HOME/ncs/v3.3.0" --shell
# Inside the launched shell
west topdir
cat nrf/VERSION
```

### Build both images

Run from the selected SDK's west workspace. Passing the roots to sysbuild
makes the project's boards and devicetree bindings available at configure time.
Each invocation below uses its own directory outside the checkout.

```sh
UWBRL_BUILD=$(mktemp -d "$HOME/uwbrl-build-XXXXXX")
west build -p always -b bay_station_lte/nrf9151/ns -d "$UWBRL_BUILD/host" \
  "$UWBRL_FW/bay-station/nrf9151-app" -- \
  -DBOARD_ROOT="$UWBRL_FW" -DDTS_ROOT="$UWBRL_FW"
west build -p always -b bay_station_ble/nrf52840 -d "$UWBRL_BUILD/bridge" \
  "$UWBRL_FW/bay-station/ble-bridge" -- \
  -DBOARD_ROOT="$UWBRL_FW" -DDTS_ROOT="$UWBRL_FW"
ls -lh "$UWBRL_BUILD/host/merged.hex" "$UWBRL_BUILD/bridge/merged.hex"
```

On v3.3.0, both builds emit SDK warnings about deprecated Partition Manager
and duplicate peripheral addresses in the Nordic SoC devicetrees. The host
also emits TF-M experimental and CMake policy warnings. The shared protocol
test passes with `make -C "$UWBRL_FW/common/test"`.

The host devicetree resolves A0 on CS0 as the two-way-ranging center and
A1–A3 on CS1–CS3 as the outer timestamp receivers. The bridge uses the
schematic's P0.18 for `RESET_BLE_N`. One open bench check is whether the
shared SPI clock and MOSI need higher drive strength with all four DW3210s
attached. Measure the edges at bring-up before changing drive strength.

## Pinout reference

For a controller-by-controller signal inventory and firmware task breakdown, see [firmware-pinout-and-scope.md](firmware-pinout-and-scope.md). The bay-station nRF9151 assignments remain in [`bay-station/connectivity_notes.md`](../bay-station/connectivity_notes.md), section 2, and are mirrored in the board headers under `boards/uwbrl/`. Review the pinout document against those sources before changing firmware.

## Layout

```
firmware/
  bay-station/
    nrf9151-app/   nRF9151 host: lifecycle state machine, 4x DW3210, exchange, timestamps, calibration,
                   sensors, LTE-M + GNSS, 'bringup' shell
    ble-bridge/    BT840 (nRF52840): framed UART <-> BLE NUS relay to the laptop
    (modem FW)     Nordic binary, version-pinned -- see bay-station/README.md
  wristband/       nRF52833 inside the DWM3001C -- the tag
  common/          protocol + record + calibration-table definitions, host-tested
  boards/          Zephyr HWMv2 board definitions (bay_station_lte, bay_station_ble)
  dts/bindings/    project devicetree bindings (anchor role, shared UWB lines, bridge)
  tools/           laptop side: decoder, solver, calibration, analysis
```

## Milestones, in bring-up order

The states, events and transitions each milestone implements are in
[state-machines.md](state-machines.md) (proposed 2026-12-23).

Each one is usable on its own and unblocks the next. "DK" work can start
before boards exist.

| # | Milestone | Needs | Done when |
|---|---|---|---|
| fw-m0 | NCS v3.4.x installed; both skeletons build for **DK targets** (`nrf9151dk/nrf9151/ns`, `nrf52840dk/nrf52840`) with a DK overlay | nothing | `west build` clean; host test passes in CI |
| fw-m1 | Board bring-up shell on real hardware: rails cross-check, I2C scan + IDs, LEDs, button, sensor lines | pins filled in; board stage 5 of `../docs/verification-plan.md` | every `bringup` command in stage 6 runs |
| fw-m2 | Bridge link: nRF9151 <-> BT840 framing, BT840 NUS relay, laptop decoder in `tools/` | fw-m1 | `bringup bridge ping 1000` = 1000/1000; laptop receives STATUS frames |
| fw-m3 | **Multi-instance DW3000 driver**: DEV_ID x4, init to IDLE_PLL (clock check), CH5 config per anchor | fw-m1 | `bringup uwb id` and `uwb clock` pass on all four |
| fw-m4 | Timestamp collection: one frame, four RX timestamps, `uwbrl_meas_v1` assembled; first inter-anchor skew measurement | fw-m3 | skew test in verification plan runs |
| fw-m5 | Exchange: POLL/RESP/FINAL with the wristband; OTA frame formats in `common/`; DS-TWR range at A0 | fw-m4 + wristband fw | range to a tag at a taped distance |
| fw-m6 | Calibration: table store on station, fixture procedure + table generator in `tools/` | fw-m5 | table loaded, CRC in every record |
| fw-m7 | Laptop solve (sphere + 3 hyperboloids, residual as quality) + logging | fw-m6 | position at surveyed points within target |
| fw-m8 | Georeferencing: GNSS survey-in in LTE idle windows, IIS2MDC heading with IIS2DLPC tilt compensation, hard/soft-iron cal, knock detect | fw-m1 | station reports lat/lon/heading with a settled/unsettled flag |
| fw-m9 | LTE-M uplink: attach, PSM, status + quick-look positions | fw-m7, fw-m8, SIM | report received at the endpoint |
| fw-m10 | Power management, multi-tag scheduling, FOTA (app + modem) | all | battery-life target met (target still to be set) |

## Wristband

The tag is deliberately simple: transmit, participate in the ranging
exchange with A0, sleep. See `wristband/README.md`. Its first real dependency
on the station is fw-m5 (shared OTA frame formats).

## Tools

The laptop side owns the authoritative position solve and the array
calibration. See `tools/README.md`.

## Still open

- Update rate and multi-tag scheduling.
- BLE link security level (Nordic ships its own NUS bridge with BLE off by
  default for want of authentication) -- `handoff.md`.
- LTE endpoint, SIM/operator, data budget -- `handoff.md`.

Calls made here are proposed as `../docs/decisions.md` entries in
`handoff.md`; the coordinator merges them.
