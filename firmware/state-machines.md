# Firmware state machines

Proposed 2026-12-23 as the starting point for the firmware team. It turns the
behaviour already decided in `bay-station/README.md`, `wristband/README.md`,
`firmware-pinout-and-scope.md` and `../docs/positioning.md` into explicit states,
events and transitions. Nothing here is built or bench-tested. Every number
marked **TBD** or **estimate** is a placeholder to measure, not a requirement.
Pin and net names follow `../docs/net-contract.md`; pins come only from the
`*_pins.h` files (`CLAUDE.md`, "Do not invent pin assignments").

Three images, three machines:

| Image | MCU | Machine | Section |
|---|---|---|---|
| `bay-station/nrf9151-app` | nRF9151 | Station host: one lifecycle plus five concurrent regions | 1 |
| `bay-station/ble-bridge` | BT840 (nRF52840) | Bridge relay | 2 |
| `wristband/` (not started) | nRF52833 in DWM3001C | Tag | 3 |

Section 4 is the over-the-air exchange the station and tag share, and section 5
is how to implement and test all of it.

## Rules that every machine obeys

These come from decisions already made. A transition that breaks one is a bug,
whatever the diagram says.

1. **The four anchors are not peers.** A0 does two-way ranging and has a reply
   deadline; A1-A3 only timestamp. Capability is judged by role: losing A0 loses
   range (no fix at all); losing an outer anchor loses direction.
2. **Timestamps stay raw.** 40-bit DW3000 device units end to end, no
   conversion and no calibration on the station (`common/include/uwbrl/meas.h`).
3. **UWB never waits for anything slower.** A full BLE queue, a busy modem or a
   slow I2C read drops or delays *its own* output, counted, never the exchange.
4. **Charging is off unless firmware has proven it safe** (section 1.4). `CHG_EN`
   is LOW at reset and goes HIGH only from the charger region's `CHARGING` state.
5. **The station works with no laptop, no SIM and no GNSS.** Every external
   dependency has a "not available" state that is a normal operating state,
   not a fault.
6. **ISRs only post events.** The one exception is the A0 POLL path, which runs
   in the highest-priority UWB thread because of the reply deadline (1.3).

---

## 1. Bay station host (nRF9151)

### 1.1 Structure

One **lifecycle** machine decides what the station as a whole is doing. Five
**regions** run concurrently under it, each with its own small machine. They
talk only through events on queues, never by reading each other's state.

```mermaid
flowchart LR
    subgraph ISR["ISRs / timers"]
        I1[UWB_IRQ0..3]
        I2[CHG_INT]
        I3[ACC_INT1 / MAG_INT]
        I4[BRIDGE UART RX]
        I5[modem callbacks]
        I6[k_timer expiries]
    end
    subgraph T1["uwb thread (highest prio)"]
        X[Exchange region 1.3]
    end
    subgraph T2["sm thread"]
        L[Lifecycle 1.2]
        C[Charger region 1.4]
        G[Georef region 1.5]
        M[Modem region 1.6]
        B[Laptop-link region 1.7]
    end
    I1 --> X
    I2 & I3 & I4 & I5 & I6 --> Q[(event queue)]
    Q --> L & C & G & M & B
    X -- "MEAS records (non-blocking)" --> B
    X -- "EXCH_* health events" --> Q
    C & G & M & B -- "capability / health events" --> L
    L -- "mode commands" --> X & M
```

The lifecycle reacts to region health; it does not micro-manage regions.
`station_sm.c` becomes the lifecycle. Each region gets its own file
(`exchange_sm.c`, `charger_sm.c`, `georef_sm.c`, `modem_sm.c`, `link_sm.c`).

### 1.2 Lifecycle

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> SELF_TEST: EV_START
    SELF_TEST --> ARRAY_SYNC: EV_SELFTEST_DONE [A0 ok]
    SELF_TEST --> FAULT: EV_SELFTEST_DONE [A0 or SPI bus dead]
    ARRAY_SYNC --> OPERATIONAL: EV_SYNC_OK [cap = FULL]
    ARRAY_SYNC --> DEGRADED: EV_SYNC_OK [cap < FULL] / EV_SYNC_TIMEOUT
    ARRAY_SYNC --> FAULT: EV_SYNC_FAILED [A0 has no PLL lock]

    state OPERATIONAL {
        [*] --> LISTEN
        LISTEN --> ARRAY_SLEEP: EV_IDLE_TIMEOUT [fw-m10]
        ARRAY_SLEEP --> LISTEN: EV_WAKE_SCHEDULE
    }

    OPERATIONAL --> DEGRADED: EV_CAP_LOST [outer anchor, calib, link, modem, georef]
    OPERATIONAL --> FAULT: EV_CAP_LOST [A0]
    DEGRADED --> SELF_TEST: EV_RECOVERY_TIMER
    DEGRADED --> FAULT: EV_CAP_LOST [A0]
    FAULT --> SELF_TEST: EV_RECOVERY_TIMER / EV_CMD_RETRY

    OPERATIONAL --> LOW_POWER: EV_BATT_CRITICAL
    DEGRADED --> LOW_POWER: EV_BATT_CRITICAL
    FAULT --> LOW_POWER: EV_BATT_CRITICAL
    LOW_POWER --> SELF_TEST: EV_POWER_RESTORED
```

**Capability**, held by the lifecycle and reported in every `UWBRL_T_STATUS`:

| Level | Condition | What the laptop can do |
|---|---|---|
| `CAP_FULL` | A0 + A1 + A2 + A3 locked, calibration table loaded | range + direction = 3D fix |
| `CAP_REDUCED` | A0 + two outer anchors | range + two TDoA: the fix has a mirror ambiguity (the laptop solver must flag it) |
| `CAP_RANGE_ONLY` | A0 only | range sphere, no direction |
| `CAP_NONE` | A0 missing or unlocked | no fix -> lifecycle `FAULT` |

Independent of capability, these flags travel in STATUS and change nothing about
the lifecycle: `NO_CALIB` (raw stream continues, CRC = 0), `NO_LAPTOP`,
`NO_LTE`, `GEO_UNSETTLED`, `NO_PACK`, `CHARGING`.

| State | Entry actions | Runs while here | Leaves on |
|---|---|---|---|
| `BOOT` | `CHG_EN` LOW (already a `SYS_INIT` in `bringup_shell.c`); log reset reason; start the nRF9151 hardware watchdog | -- | `EV_START` from `main()` |
| `SELF_TEST` | Run each probe once, record the result; never block on one probe | `uwb_read_dev_id_raw()` x4 (works without the TCXO); I2C ACK at 0x1E, 0x19, 0x6B, 0x55 (0x55 absent = `NO_PACK`, not a failure); bridge HELLO (1.7); modem `AT+CGMR` vs the pinned 2.0.4; load the calibration table and check its CRC | `EV_SELFTEST_DONE` with a result bitmap |
| `ARRAY_SYNC` | Bring every anchor that passed DEV_ID to IDLE_PLL; SPI at `CONFIG_UWBRL_UWB_SPI_SLOW_HZ` until each leaves INIT_RC, then fast | PLL-lock check per anchor (`uwb_clock_check()`); program antenna-delay registers to the fixed value (proposed 0, `calib.h`); CH5 config; SYNC/OSTR pulse **if the open item says it is needed** (`../docs/decisions.md`, "Timestamp synchronization") | `EV_SYNC_OK` with the locked-anchor set; `EV_SYNC_TIMEOUT` (**TBD**, start 2 s) |
| `OPERATIONAL.LISTEN` | Exchange region: arm RX on all locked anchors | Exchange region runs (1.3) | `EV_CAP_LOST`, `EV_BATT_CRITICAL`, `EV_IDLE_TIMEOUT` |
| `OPERATIONAL.ARRAY_SLEEP` | Anchors to DEEPSLEEP (the TCXO stays on, it has no enable) | Wake on a beacon schedule | Deferred to fw-m10: a sleeping array misses tag-initiated POLLs, so this needs the multi-tag schedule first |
| `DEGRADED` | Publish the reduced capability; keep everything that still works running | Recovery timer with backoff (**TBD**, start 10 s, double to 5 min) | Recovery timer -> `SELF_TEST`; worse loss -> `FAULT` |
| `FAULT` | Stop UWB RX; keep the shell, bridge, STATUS and LEDs alive | Recovery timer as above; laptop `CMD retry` | Recovery or command -> `SELF_TEST` |
| `LOW_POWER` | Stop UWB RX; LTE to `RADIO_OFF`; send a last STATUS; charger region **keeps running** (input may be present) | Wait | `EV_POWER_RESTORED` (charger reports PG + SOC above the restore threshold) |

**Battery thresholds.** `EV_BATT_CRITICAL` fires when the BQ25798 VSYS ADC
(REG3D, 1 mV LSB) reads below **3.30 V**, or when the reading is stale or missing.
`EV_POWER_RESTORED` needs it back above **3.45 V**. Both values are starting points,
to retune at bring-up. This is the W1 fix (`../docs/decisions.md`, Resolved, "W1 closed
by a firmware cut-off"). Below about 3.23 V, `+3V3` takes the LMK1C1104 clock buffer
out of its 3.135 V spec, so ranging must stop first. The hardware UVLO stays at
2.91 V off / 3.20 V on so a flat pack on external power still boots. Keep the
ADC running in continuous mode (REG2E ADC_EN). On battery, set TS_ADC_DIS
(REG2F), because with the TS channel on the ADC stops below VBAT 3.2 V
(SLUSDV2C s7.3.10). The pack gauge SOC (BQ27742, at most 2 reads/s) is for
reporting, not for this decision.

### 1.3 Exchange region (UWB, highest-priority thread)

One instance per exchange. v1 handles **one tag exchange at a time**. A POLL
that arrives mid-exchange is counted and dropped. Multi-tag scheduling is open
(`../docs/decisions.md`, "UWB link parameters").

```mermaid
stateDiagram-v2
    [*] --> RX_ARMED
    RX_ARMED --> POLL_RX: A0 RX-done (POLL)
    RX_ARMED --> RX_ARMED: outer-only POLL / RX error / CRC fail [count]
    POLL_RX --> RESP_SCHEDULED: A0 RX ts read, delayed TX written [before deadline]
    POLL_RX --> ABORT: deadline missed
    RESP_SCHEDULED --> AWAIT_FINAL: A0 TX-done, read A1-A3 POLL ts, re-arm their RX
    AWAIT_FINAL --> FINAL_RX: A0 RX-done (FINAL, same tag + seq)
    AWAIT_FINAL --> ABORT: final timeout
    FINAL_RX --> COLLECT: read A0 FINAL ts + tag payload
    COLLECT --> EMIT: all expected outer IRQs seen
    COLLECT --> EMIT: collect timeout [mark missing as invalid]
    ABORT --> EMIT: partial record [valid bits say what exists]
    EMIT --> RX_ARMED: post MEAS to link queue (never blocks)
```

| Step | Hard rule | Source |
|---|---|---|
| `POLL_RX` | Read **A0 first**: its RX timestamp feeds the RESP delayed-TX time. A1-A3 POLL IRQs are latched in the chip and read after RESP is scheduled. Read order changes latency, not precision. | `bay-station/README.md`, "Timestamp collection" |
| `RESP_SCHEDULED` | Reply delay must cover IRQ latency + A0 timestamp read + delayed-TX write over SPI. **Budget 1 ms to start (estimate)**, tighten after measuring with `FW_MARKER`-style GPIO toggles on a scope. | `bay-station/README.md`, "Exchange scheduling" |
| `AWAIT_FINAL` | Timeout = tag's FINAL reply delay + margin, **TBD** (a constant in `common/`, shared with the tag). | -- |
| `COLLECT` | Key everything by (tag_id, frame seq). A POLL heard by only some anchors gives a partial record, never one mixed with the next exchange. | `meas.h` header comment |
| `EMIT` | One `uwbrl_meas_v1` per exchange, `calib_crc` set, no corrections applied. `flags` bit0 = station moving (from the georef region's last `ACC_INT1`). | `meas.h` |
| Any | Anchors outside the locked set are never armed. An anchor that errors N times in a row (**TBD**, start 20) posts `EV_ANCHOR_FAILED(idx)` and the lifecycle recomputes capability. | -- |

Counters, reported in STATUS: POLLs seen per anchor, RESP deadline misses,
FINAL timeouts, partial records, records dropped at the link queue.

### 1.4 Charger region (BQ25798 + pack gauge)

This region is safety logic: the hardware makes "off" the default
(`firmware-pinout-and-scope.md`, "Charger bring-up and safety requirements").
Pack limits (GlobTek spec Rev A4): CV 4.125 V max, 4.000 V below 5 C and above
35 C; CC 1.125 A below 10 C, 3.0 A from 10 to 45 C; termination 0.75 A (programmed as 0.76 A, the nearest 40 mA step); no
under-temperature protection in the pack. The TS network cuts charging in
hardware at about 0.5 C typ (-0.7..+1.6 C over comparator tolerance) cold and 44.8-45.3 C hot (`../bay-station/power_bms_notes.md`).

```mermaid
stateDiagram-v2
    [*] --> SAFE_OFF
    SAFE_OFF --> PROBE: EV_START
    PROBE --> UNAVAILABLE: no ACK at 0x6B
    UNAVAILABLE --> PROBE: retry timer
    PROBE --> NO_INPUT: PG_STAT = 0
    PROBE --> NO_PACK: PG_STAT = 1, no pack (no 0x55 ACK / VBAT ADC low)
    PROBE --> CONFIGURE: PG_STAT = 1, pack present
    NO_INPUT --> CONFIGURE: CHG_INT, PG_STAT = 1
    NO_PACK --> PROBE: pack detect timer
    CONFIGURE --> CHG_FAULT: write/readback mismatch or I2C error
    CONFIGURE --> TEMP_HOLD: config verified, temp outside a charge band
    CONFIGURE --> CHARGING: config verified, temp inside a band
    CHARGING --> CONFIGURE: temp band changed
    CHARGING --> TEMP_HOLD: temp left all bands
    TEMP_HOLD --> CONFIGURE: temp back inside a band
    CHARGING --> DONE: charge-done status
    DONE --> CHARGING: recharge started (chip-driven)
    CHARGING --> NO_INPUT: PG_STAT = 0
    DONE --> NO_INPUT: PG_STAT = 0
    CHARGING --> CONFIGURE: CHG_TMR_STAT, toggle EN_CHG to restart the timer
    CHARGING --> CHG_FAULT: fault flag
    CHG_FAULT --> SAFE_OFF: backoff timer / input replugged
    CHARGING --> SAFE_OFF: WD_STAT set (registers reset)
```

| State | `CHG_EN` | Entry / periodic actions |
|---|---|---|
| `SAFE_OFF` | LOW | Initial state and the target of every error path |
| `PROBE` | LOW | Read part info at 0x6B; read PG_STAT (REG1B bit 3); look for the gauge at 0x55 |
| `UNAVAILABLE` | LOW | Report `CHG_UNAVAILABLE`; retry every **TBD** (start 30 s) |
| `NO_INPUT` | LOW | On battery. Set TS_ADC_DIS so the ADC keeps working down to VBAT 2.9 V; watch VSYS_ADC and post `EV_BATT_CRITICAL` / `EV_POWER_RESTORED` (1.2); read gauge SOC for STATUS (no more than 2 reads/s) |
| `NO_PACK` | LOW | Running from the input with no pack: never enable charging |
| `CONFIGURE` | LOW | In order: STOP_WD_CHG (REG09 bit 5); VREG and ICHG for the temperature band; ITERM 0.76 A; IINDPM 500 mA; CHG_TMR 24 h (REG0E; EN_CHG_TMR and TMR2X_EN left at POR 1); clear AUTO_INDET_EN; on the barrel input, clear EN_EXTILIM (REG14 bit 1) and then raise IINDPM. **Read every register back.** All offsets from SLUSDV2C Table 7-12, as already used in `bringup_shell.c` |
| `CHARGING` | **HIGH** (EN_CHG = 1) | Kick the BQ25798 watchdog (REG10 WD_RST) every **10 s** (its timeout is 40 s); re-read temperature every **TBD** (start 10 s); kick the nRF9151 watchdog from this same loop, so a hung MCU drops `CHG_EN` through reset. On INT, read `CHG_TMR_STAT` (REG1E bit 3): if set, the fast-charge timer has expired and charging has stopped, so go through `CONFIGURE` (EN_CHG low, then high again restarts the timer; 24 h x 2 in IINDPM is still shorter than a ~70 h USB fill, SLUSDV2C s7.3.9.4) |
| `TEMP_HOLD` | LOW | Input present, pack too cold or hot; re-check temperature every 10 s |
| `DONE` | HIGH | Charge terminated; the chip handles recharge itself; keep kicking the watchdog |
| `CHG_FAULT` | LOW | Log the fault flags; retry after backoff (**TBD**, start 60 s) or on input replug |

Temperature bands come from the pack spec and are applied by firmware, because
the BQ25798's JEITA only lowers VREG on the warm side:

| Pack temperature | VREG | ICHG | Notes |
|---|---|---|---|
| below hardware cold cut-off (~0.5 C typ, -0.7..+1.6 C) | -- | -- | TS stops charging in hardware; firmware is in `TEMP_HOLD` |
| up to 5 C | 4.00 V | 1.125 A | |
| 5 to 10 C | 4.12 V | 1.125 A | |
| 10 to 35 C | 4.12 V | 3.0 A | Input limit caps the real current far lower on USB (500 mA IINDPM) |
| 35 to 45 C | 4.00 V | 3.0 A | |
| above 45 C | -- | -- | Pack over-temperature trip and TS hot cut-off |

Use about 1 C of hysteresis on each boundary (**TBD**) so a pack sitting on a
boundary does not loop through `CONFIGURE`. **Not yet looked up:** the TS ADC
scaling (REG3F), the AUTO_INDET_EN bit position, and the fault and charge-status
register layout. Read them from SLUSDV2C before coding (`firmware-pinout-and-scope.md`).

**Invariant for unit tests:** `CHG_EN` is HIGH only in `CHARGING` or `DONE`,
and only after a `CONFIGURE` whose readback passed in the current power-good
session. Every I2C error, from any state, goes to `SAFE_OFF`.

### 1.5 Georeference region (GNSS + IIS2MDC + IIS2DLPC)

Position **and** heading are both required (root `CLAUDE.md`). Survey-in
averaging is the chosen method.

```mermaid
stateDiagram-v2
    [*] --> UNSETTLED
    UNSETTLED --> SURVEY_IN: modem grants a GNSS window
    SURVEY_IN --> SURVEY_IN: PVT fix [add to average]
    SURVEY_IN --> SETTLED: N fixes and spread < limit
    SURVEY_IN --> NO_FIX: survey timeout
    NO_FIX --> SURVEY_IN: retry timer
    SETTLED --> RECHECK: recheck timer
    RECHECK --> SETTLED: fix agrees
    RECHECK --> SURVEY_IN: fix disagrees
    SETTLED --> UNSETTLED: ACC_INT1 knock
    SURVEY_IN --> UNSETTLED: ACC_INT1 knock
```

Heading runs alongside position as a sub-state (`HEADING_INVALID` ->
`HEADING_VALID`), computed from IIS2MDC with IIS2DLPC tilt compensation. A knock
invalidates both. Hard- and soft-iron calibration is per build and done in the
enclosure; the procedure is still open (`../docs/decisions.md`, "Magnetometer
calibration procedure").

Init requirement before trusting `MAG_INT`: set `INT_on_PIN` in IIS2MDC
`CFG_REG_C`; until then the pin is high-Z. The register address is unverified
(`firmware-pinout-and-scope.md`). Thresholds: N fixes, spread limit, survey
timeout, recheck period and knock threshold are all **TBD**. The output is
`UWBRL_T_GEOREF`, with lat/lon/heading and a settled flag.

### 1.6 Modem region (LTE-M + GNSS on one radio)

```mermaid
stateDiagram-v2
    [*] --> INIT
    INIT --> RADIO_OFF: nrf_modem_lib_init ok, CGMR logged, XSYSTEMMODE set
    INIT --> MODEM_FAULT: init error
    RADIO_OFF --> GNSS_ONLY: georef needs survey-in
    GNSS_ONLY --> LTE_SEARCH: survey-in settled or timed out [SIM present]
    GNSS_ONLY --> RADIO_OFF: survey-in done [no SIM]
    RADIO_OFF --> LTE_SEARCH: uplink wanted [SIM present]
    LTE_SEARCH --> REGISTERED: attach
    LTE_SEARCH --> LTE_BACKOFF: search timeout
    LTE_BACKOFF --> LTE_SEARCH: backoff timer
    REGISTERED --> PSM_IDLE: PSM granted
    PSM_IDLE --> UPLINK: report due
    UPLINK --> PSM_IDLE: sent / send timeout
    PSM_IDLE --> PSM_IDLE: GNSS recheck in idle window
    REGISTERED --> LTE_SEARCH: lost registration
```

- `AT%XSYSTEMMODE` goes **before** `+CFUN=1`; set it in `INIT` and never again
  (`bay-station/README.md`, "Modem and GNSS time-sharing").
- **No SIM, or no coverage, is a normal state.** `LTE_SEARCH` has a timeout and
  `LTE_BACKOFF` grows (**TBD**, start 5 min, cap 6 h), so the modem never scans
  forever.
- GNSS priority mode only after several consecutive PVT frames with
  `NOT_ENOUGH_WINDOW_TIME`.
- `UPLINK` sends STATUS and rate-limited quick-look positions only, never the
  raw stream (`bay-station/README.md`, "LTE-M vs BLE"). The endpoint, SIM and
  data budget are open (`handoff.md`).

### 1.7 Laptop-link region (host side of the BT840 bridge)

```mermaid
stateDiagram-v2
    [*] --> BRIDGE_UNKNOWN
    BRIDGE_UNKNOWN --> BRIDGE_UP: HELLO from bridge
    BRIDGE_UNKNOWN --> BRIDGE_RESET: HELLO timeout
    BRIDGE_RESET --> BRIDGE_UNKNOWN: RESET_BLE_N pulse [retries left]
    BRIDGE_RESET --> BRIDGE_DEAD: retries exhausted
    BRIDGE_DEAD --> BRIDGE_UNKNOWN: recovery timer
    state BRIDGE_UP {
        [*] --> NO_LAPTOP
        NO_LAPTOP --> HANDSHAKE: BLE_STATE connected
        HANDSHAKE --> STREAMING: CALIB_TABLE + STATUS + GEOREF sent
        STREAMING --> NO_LAPTOP: BLE_STATE disconnected
    }
    BRIDGE_UP --> BRIDGE_UNKNOWN: PING timeout x3
```

- On connect, send the calibration table (`UWBRL_T_CALIB_TABLE`), then STATUS,
  then GEOREF, before any MEAS record, so the laptop can decode from the
  first record.
- MEAS records go into a bounded queue (depth **TBD**). Full queue = drop and
  count. Rule 3: this region never back-pressures the exchange.
- Liveness: PING every **TBD** (start 2 s) while BRIDGE_UP.
- `BRIDGE_DEAD` makes `NO_LAPTOP` permanent until recovery. The station keeps
  ranging and LTE reports keep working (rule 5).

### 1.8 Events

| Event | Source | Consumed by |
|---|---|---|
| `EV_START` | `main()` after kernel init | lifecycle, charger |
| `EV_SELFTEST_DONE(result)` | lifecycle's own probe run | lifecycle |
| `EV_SYNC_OK(locked_set)` / `EV_SYNC_TIMEOUT` / `EV_SYNC_FAILED` | exchange region during `ARRAY_SYNC` | lifecycle |
| `EV_ANCHOR_FAILED(idx)` | exchange region | lifecycle (recompute capability) |
| `EV_CAP_LOST(what)` / `EV_CAP_RESTORED(what)` | any region | lifecycle |
| `EV_CHG_INT` | `CHG_INT` falling-edge ISR (256 µs pulse, not a level) | charger |
| `EV_BATT_CRITICAL` / `EV_POWER_RESTORED` | charger (BQ25798 VSYS ADC < 3.30 V / > 3.45 V, stale counts as low) | lifecycle |
| `EV_KNOCK` | `ACC_INT1` ISR | georef, exchange (moving flag) |
| `EV_MAG_DRDY` | `MAG_INT` ISR | georef |
| `EV_GNSS_PVT`, `EV_LTE_REG(state)`, `EV_PSM` | modem library callbacks | modem, georef |
| `EV_BRIDGE_FRAME(type)` | UART RX framer (`uwbrl_rx_feed`) | link |
| `EV_CMD(op)` | `UWBRL_T_CMD` from the laptop, or the shell | lifecycle (retry, reboot, reload calibration) |
| `EV_TIMER(id)` | `k_timer` expiry | the region that owns the timer |

### 1.9 LEDs (proposal)

| LED | Driven by | Pattern |
|---|---|---|
| `LED_SYS` | lifecycle | slow blink = SELF_TEST/ARRAY_SYNC; on = OPERATIONAL; double blink = DEGRADED; fast blink = FAULT; off = LOW_POWER |
| `LED_LTE` | modem | off = RADIO_OFF/no SIM; blink = searching or GNSS-only; on = registered |
| `LED_LINK` | BT840 (`uwbrl_ble_ctrl.led_link_mode` = auto) | follows the BLE connection |
| D5 (`CHG_STAT`) | BQ25798 hardware | on = charging, 1 Hz = charge-suspend fault; not readable by firmware |

---

## 2. BT840 bridge (nRF52840)

Small by design: it relays frames and must not need re-flashing when the
measurement format changes (`common/include/uwbrl/bridge_proto.h`).

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> HOST_SYNC: UART up (RTS/CTS, 1 Mbaud)
    HOST_SYNC --> ADVERTISING: HELLO exchanged with host
    HOST_SYNC --> HOST_SYNC: HELLO retry timer
    ADVERTISING --> CONNECTED: central connects
    CONNECTED --> SECURED: security level reached [policy TBD]
    SECURED --> RELAY: NUS notifications enabled
    CONNECTED --> RELAY: [if no security policy, v1 only]
    RELAY --> ADVERTISING: disconnect
    CONNECTED --> ADVERTISING: disconnect
    ADVERTISING --> ADVERTISING: BLE_CTRL from host (adv on/off)
```

- Send `UWBRL_T_BLE_STATE` to the host on every connection, MTU or security change.
- Relay is blind for types >= 0x40. A notification that cannot be queued is
  dropped and counted in `e2e_frames_dropped`.
- A host HELLO arriving in any state means the host rebooted: answer it and stay
  in the current BLE state.
- The BLE security level is open (`handoff.md`). Do not ship v1 with
  `CONNECTED -> RELAY` without that decision being recorded.
- Hardware init: `UICR.PSELRESET` = P0.18 must actually land, so check it on
  first hardware (`firmware-pinout-and-scope.md`).

---

## 3. Wristband tag (nRF52833 in the DWM3001C)

The tag is the power-constrained side: one exchange per fix, then sleep.

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> SLEEP: DW3110 init ok, MAX30101 PWR_RDY cleared + shutdown
    BOOT --> TAG_FAULT: DW3110 init failed
    SLEEP --> WAKE: ranging timer
    SLEEP --> WAKE: motion [if motion-gating is possible]
    SLEEP --> SOS_ARMED: SOS_BTN long press
    SLEEP --> VITALS: vitals timer
    SOS_ARMED --> WAKE: immediately
    WAKE --> RANGING: DW3110 out of DEEPSLEEP, configured
    state RANGING {
        [*] --> TX_POLL
        TX_POLL --> AWAIT_RESP
        AWAIT_RESP --> TX_FINAL: RESP from A0 [timestamps read]
        AWAIT_RESP --> RETRY: RX timeout
        RETRY --> TX_POLL: random backoff [retries left]
    }
    RANGING --> SLEEP: FINAL sent
    RANGING --> SLEEP: retries exhausted [count a miss]
    VITALS --> SLEEP: sample window done, result held for next FINAL
    SLEEP --> LOW_BATT: VBAT_SENSE below warn
    LOW_BATT --> SLEEP: rate reduced, vitals off
    LOW_BATT --> CRITICAL: VBAT_SENSE below critical
    CRITICAL --> CRITICAL: no TX, wake only on charger/button
    TAG_FAULT --> BOOT: watchdog reset
```

| State | Hardware state | Notes |
|---|---|---|
| `BOOT` | All on | MAX30101: wait for PWR_RDY, clear it by reading the interrupt status, then shutdown (MODE = 0x80). VBAT_SENSE first read |
| `SLEEP` | nRF52833 System ON idle, DW3110 DEEPSLEEP, MAX30101 shutdown (~0.7 µA typ) | Wake sources below |
| `WAKE` | DW3110 waking | DEEPSLEEP wake time from the driver, not recalled |
| `RANGING` | DW3110 active | POLL -> RESP -> FINAL, section 4. FINAL carries the tag's three timestamps and the status/vitals fields |
| `RETRY` | DW3110 idle | Random backoff (**TBD**) so two tags that collide do not collide again. Max retries **TBD** (start 2) |
| `VITALS` | MAX30101 on: red + IR only, never green (green needs VLED+ >= 4.5 V) | Spot-sample a few seconds per period (**TBD**). Whether HR/SpO2 is computed on the tag or sent raw is open |
| `SOS_ARMED` | -- | **Proposal, behaviour not specified anywhere yet:** long press sets an SOS flag carried in the next N FINAL frames and raises the ranging rate. Confirm with the team before coding |
| `LOW_BATT` / `CRITICAL` | -- | Thresholds **TBD** from the cell curve. `CRITICAL` stops TX so the cell is not run down into the protection IC |

Wake sources: a `k_timer` for the ranging period (update rate open), the
`SOS_BTN` GPIO (P0.17, active low; 20 ms debounce, the same rule as the station's `BTN_USER`), the vitals timer and,
**if it turns out to be wired**, a LIS2DH12 motion interrupt. Motion-gating is
the largest battery lever, but whether the accelerometer's interrupt reaches an
nRF52833 GPIO inside the module is still open (`wristband/README.md`). Until
then the tag ranges on a timer.

`LED_SYS` (P0.14): short flash per successful exchange, double flash on a miss,
steady blink while SOS is armed. `FW_MARKER` (P0.22) toggles around TX and RX
for scope timing of the reply delays.

---

## 4. Over-the-air exchange (station and tag)

```mermaid
sequenceDiagram
    participant T as Tag (DW3110)
    participant A0 as A0 (center)
    participant AO as A1-A3 (outer)
    Note over A0,AO: all four in RX (shared 38.4 MHz clock)
    T->>A0: POLL (tag_id, seq)
    T-->>AO: same POLL, timestamped (TDoA sample 1)
    Note over A0: read A0 RX ts first, schedule delayed TX
    A0->>T: RESP (reply delay, 1 ms budget, estimate)
    Note over AO: A1-A3 POLL ts read, RX re-armed
    T->>A0: FINAL (tag POLL-TX, RESP-RX, FINAL-TX ts + status/vitals)
    T-->>AO: same FINAL, timestamped (TDoA sample 2)
    Note over A0: DS-TWR range terms complete
    A0-->>A0: one uwbrl_meas_v1 -> laptop (raw, uncorrected)
```

What has to be frozen in `common/` before either side codes beyond bring-up
(fw-m5):

- POLL / RESP / FINAL frame formats: tag_id, seq, the FINAL timestamp fields
  (raw 40-bit, LSB first like `uwbrl_ts40`) and a status byte (SOS, low battery,
  motion).
- Vitals fields in FINAL, or a separate frame. Open: `../docs/decisions.md`,
  "Vitals over UWB: frame format undefined".
- RESP reply delay, FINAL reply delay and both timeouts, as one set of shared
  constants.
- UWB link parameters (PRF, preamble, data rate, STS) on CH5. Open in
  `../docs/decisions.md`.

---

## 5. Implementing and testing

- **Pure transition functions.** Each machine is
  `next = step(state, event, &ctx, &actions)` with no Zephyr calls inside, like
  the existing `station_sm.c`. Side effects come back as an action list the
  caller executes. That keeps every machine host-testable with the existing
  `common/test` Makefile pattern.
- **One test per transition, plus the invariants:** rule 4 for the charger (no
  path reaches `CHG_EN` HIGH without a passing readback), "an I2C error from
  any charger state goes to `SAFE_OFF`", "a MEAS record never blocks
  `EMIT`", "capability never reads FULL with A0 unlocked".
- **Threads:** the UWB thread runs at the highest application priority, and its
  ISRs give a semaphore rather than posting to the shared queue. Everything
  else runs in one sm thread fed by a `k_msgq`. The modem library's callbacks
  only post events.
- **Watchdog:** feed the nRF9151 hardware watchdog only from the sm thread's
  main loop, and only while the charger region is not stuck in I2C. A hang
  anywhere resets the MCU, which drops `CHG_EN`.
- **Shell:** add `bringup sm` to print every region's state, counters and
  capability. It is the first thing to look at on a misbehaving board.

### Mapping from today's `station_sm.c`

| Today | In this spec |
|---|---|
| `BOOT`, `SELF_TEST` | Same |
| `WAIT_FOR_SYNC` | `ARRAY_SYNC` (PLL lock + CH5 config + optional OSTR) |
| `READY` / `RANGING` | `OPERATIONAL.LISTEN`; the per-exchange `RANGING` moves into the exchange region (1.3), so the lifecycle no longer flips on every POLL |
| `DEGRADED`, `FAULT` | Same, plus the explicit capability levels |
| `SHUTDOWN -> FAULT` | `LOW_POWER`, a separate state that keeps the charger running |
| events `RANGE_*` | `EXCH_*` events inside the exchange region; the lifecycle only sees `EV_ANCHOR_FAILED` / `EV_CAP_*` |

### Suggested order (follows the milestones in `README.md`)

1. Lifecycle + charger region on the host (fw-m1). The charger is a safety item
   that matters as soon as a pack is plugged in.
2. Laptop-link region + bridge machine (fw-m2).
3. `ARRAY_SYNC` and the exchange region against one anchor, then four (fw-m3/m4).
4. Tag machine `BOOT -> SLEEP -> RANGING` on a DWM3001CDK, then the joint
   exchange (fw-m5).
5. Georef and modem regions (fw-m8/m9), then tag vitals, SOS and power work (fw-m10).

### Open items this spec depends on

Update rate and multi-tag scheduling; UWB link parameters; the vitals frame
format; SOS behaviour; whether SYNC/OSTR is needed; wristband motion-interrupt
wiring; tuning the 3.30/3.45 V cut-off; BLE security level; LTE endpoint. All are
tracked in `../docs/decisions.md` or `handoff.md`. None blocks steps 1-3.
