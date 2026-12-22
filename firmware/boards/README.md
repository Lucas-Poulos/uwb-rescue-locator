# Custom boards (Zephyr hardware model v2)

Out-of-tree board definitions for the bay station's two MCUs. Applications
find them by adding `firmware/` to `BOARD_ROOT` (and to `DTS_ROOT` for the
project bindings in `../dts/bindings/`) in their `CMakeLists.txt`, before
`find_package(Zephyr)`.

| Board | Target(s) | MCU |
|---|---|---|
| `uwbrl/bay_station_lte/` | `bay_station_lte/nrf9151` (secure-only, bring-up), `bay_station_lte/nrf9151/ns` (TF-M, production) | nRF9151 SiP |
| `uwbrl/bay_station_ble/` | `bay_station_ble/nrf52840` | Fanstel BT840 (nRF52840) |

Layout follows the Zephyr Board Porting Guide (mandatory `board.yml`,
`Kconfig.<board>`, `<board>_<qualifiers>.dts`) and is modelled file-for-file
on upstream `boards/nordic/nrf9151dk/` and `boards/nordic/nrf52840dk/`
(Zephyr `main`, read 2026-11-17). `vendor: others` is the Porting Guide's
fallback for vendors not in `vendor-prefixes.txt`; the subdirectory name
`uwbrl/` is free-form for out-of-tree boards.

**Re-diff against the pinned NCS release before first build.** Upstream
`main` is mid-migration on SoC include paths (`<nordic/...>` vs
`<arm/nordic/...>`) and these files copy whichever `main` used on that day.

## Pins: one file per MCU

- `bay_station_lte/bay_station_lte_pins.h`
- `bay_station_ble/bay_station_ble_pins.h`

Each `#define` is a `docs/net-contract.md` net. The numbers were filled on
2026-11-17 from `bay-station/connectivity_notes.md` section 2 and checked
against a `kicad-cli` netlist of the merged schematic. Both headers still
`#error` if their `*_PINS_ASSIGNED` flag is cleared. Nothing else in the tree
contains a pin number, so a schematic pin move is a one-line change here.

## What has been checked

The nRF9151 nonsecure and BT840 targets passed full application builds with
the schematic pin headers on NCS v3.3.0. The nRF9151 secure-only target has
had a devicetree syntax check with stub SoC nodes. See the [SDK setup and
custom-board build commands](../README.md#build-the-bay-station-firmware).
