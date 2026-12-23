# Schematic review — 2026-12-21

Status: power-symbol cleanup verified; schematic design sign-off remains open.

## Verified scope

The saved working tree was the baseline, including existing uncommitted changes.
No circuit redesign or wholesale restoration of the previous commit was performed.
Converted 318 bay-station labels and 19 wristband labels. Three bay-station
power flags mark previously implicit sources (BATT_RAW, removed 2026-12-23,
BARREL_VIN and the local +3V3_REG rail). Power symbols replace supply labels; signals remain labels. Sheet-local
supplies retain local scope rather than becoming global connections.

- Bay station: 335 named nets / 360 exported component entries; compare before
  and after by exact net name and component-pin membership, including net class.
- Wristband: 63 named nets / 47 exported component entries, including its
  pre-existing power flags; exact net names and component-pin membership retained.
- ERC: bay station 0 errors / 7 pre-existing library-symbol mismatch warnings;
  wristband 0 errors / 2 pre-existing library-symbol mismatch warnings.
- Corrected wristband title-block comments that still named the removed NINA/DWM3000
  architecture and incorrectly described wired sheets as placement-only.
- Existing cached-symbol differences were not blindly updated or suppressed.
  In particular, the flattened AO3401A cache was an intentional workaround. **Resolved 2026-12-23:**
Q1 (AO3401A) was removed with the MCP73871 charger, so the workaround no longer applies.
- PDF exports were generated for visual review. This is not a complete
  page-by-page drafting or datasheet audit.

## Checks still required before sign-off

1. Clock: choose an orderable U30 variant and close U30/U31 compatibility and
   XTI drive-margin questions in `decisions.md` and `../bay-station/clock_dist_notes.md`.
2. Synchronization: close the SYNC/OSTR distribution, reset and population decision;
   do not assume the shared reference alone aligns timestamps (see `decisions.md`).
3. GNSS input protection: resolve the existing LTE isolation / GNSS pre-filter
   choice before freezing connectivity.
4. Manufacturer verification: close the outstanding Nordic pin/land-pattern PDF
   review and other open component checks in `decisions.md`.
5. Footprints: exported bay-station netlist still identifies placeholders on U23
   (DNP), U30, U4-U7 and J20-J23. **Resolved 2026-12-23:** U2 was the MAX17048 placeholder, and that part is removed. The notes describe a 1.07 mm SMA connector
   while the PCB documentation now specifies 1.554 mm thickness; reconcile that
   mismatch before selecting/finalizing the edge launch.
6. PCB synchronization: current PCB files were not updated by this cleanup.
   Run Update PCB from Schematic and DRC after the circuit/footprint review.

## Validation limitation

`kicad-cli pcb drc` exited 255 with "Unhandled exception of unknown type" on
both untouched baseline boards. A sequential bay-station retry without schematic
parity also failed. No successful DRC or PCB parity result is claimed. Schematic
ERC and netlist export succeeded. ERC does not validate RF performance, power
sequencing margins, component availability or timestamp calibration.
