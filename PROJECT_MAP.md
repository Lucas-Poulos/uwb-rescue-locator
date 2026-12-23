# Project map

Use this page as the starting point for finding project information. The root `README.md` is the contributor setup and project handoff; this file is the short navigation index.

## Start here

1. [System overview and repository status](README.md)
2. [Positioning architecture and error budget](docs/positioning.md)
3. [Open and resolved design decisions](docs/decisions.md)
4. [Current schematic review and sign-off gates](docs/schematic-review.md)
5. [Cross-sheet electrical net contract](docs/net-contract.md)

## Hardware

| Area | KiCad project | Board guide | Pin / signal reference |
|---|---|---|---|
| Bay station | [`bay-station/bay-station.kicad_pro`](bay-station/bay-station.kicad_pro) | [`bay-station/README.md`](bay-station/README.md) | [`bay-station/connectivity_notes.md`](bay-station/connectivity_notes.md), section 2 |
| Wristband | [`wristband/wristband.kicad_pro`](wristband/wristband.kicad_pro) | [`wristband/README.md`](wristband/README.md) | [`firmware/firmware-pinout-and-scope.md`](firmware/firmware-pinout-and-scope.md) |

The main schematic file in each project is named after its board (`bay-station.kicad_sch`, `wristband.kicad_sch`). Individual circuit sheets sit beside it. Sheet-specific engineering notes use the matching `*_notes.md` name.

Wristband sheets: `power_bms`, `radio_mcu`, `regulation`, `programming_debug`, `indicators`, `testpoints`, `mechanical`, and [`health_sensor`](wristband/health_sensor.kicad_sch) (MAX30101 PPG sensor + 1.8 V LDO, user-requested 2026-12-23; notes in [`wristband/health_sensor_notes.md`](wristband/health_sensor_notes.md), BOM rows in [`wristband/libs/components.csv`](wristband/libs/components.csv)).

Shared symbols and footprints are in [`shared/`](shared/README.md). Board-specific symbols, footprints and BOMs are under each board's `libs/` directory.

## Firmware and software

- [Firmware overview and milestone plan](firmware/README.md)
- [Controller pinouts and firmware scope](firmware/firmware-pinout-and-scope.md)
- [Firmware state machines (station, bridge, tag)](firmware/state-machines.md)
- [Firmware agent working rules](firmware/CLAUDE.md)
- [Bay station firmware](firmware/bay-station/README.md)
- [Wristband firmware](firmware/wristband/README.md)
- [Shared message and calibration code](firmware/common/README.md)
- [Laptop tools, solver and calibration](firmware/tools/README.md)
- [Zephyr board definitions](firmware/boards/README.md)

## Bring-up and validation

- [Hardware verification plan](docs/verification-plan.md)
- [Layout status and constraints](docs/layout-notes.md)
- [Routing plan](docs/routing-plan.md)
- [Power layout](docs/power-layout.md)
- [Project contribution rules](CONTRIBUTING.md)

## Keeping information current

`docs/decisions.md` records decisions and unresolved calls. Detailed component and sheet reasoning belongs in board `*_notes.md` files. Update the relevant README and this map when adding or moving major project references. Pin assignments belong in `bay-station/connectivity_notes.md` and the corresponding firmware pin header; do not create a second independent pin map.
