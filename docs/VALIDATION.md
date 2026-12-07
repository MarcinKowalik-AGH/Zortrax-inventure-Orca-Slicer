# Validation
Generator includes static checks: exact 26 M300 sources, 6 support candidates, unique names and IDs, 3 models, 18 processes, catalog references, zero plate targets, 0.4 nozzles, zero slicer offsets, support index 2. These checks must be run locally; no actual Orca import, CLI slice or hardware test has been executed. R30 marker source and Orca placeholder documentation inspected: https://github.com/OrcaSlicer/OrcaSlicer/wiki/built_in_placeholders_variables . Next: import, verify physical mapping, slice single cube, dual color cube, dual support overhang, inspect actual T commands and PRINT_START declarations, compare live R30 limits and calibrations, run host preflight, then supervised print only after safe homing confirmed.

## R0.2 tray and installer
The published ASCII STL was re-read from GitHub: 424 facets, each edge shared by two opposite directed facets. Model references and asset copy were checked in the published generator. Run `python3 tests/test_install.py` with Orca closed for an isolated local smoke test; it creates a temporary configuration, verifies the three machine asset paths, catalog counts, unchanged reinstall, cache handling, M300/global sentinel files and restoration. Test script provided; not executed here because the runtime cannot clone GitHub. This is not a GUI/import or physical print validation. R0.2 restore tolerates a recompiled Inventure cache but refuses changed profile/asset files. Old R0.1 backup format is not supported by R0.2 restore.

## R0.3 plugin and host sync candidate
Run `python3 -m unittest discover -s tests -p 'test_plugin.py'` and `python3 -m unittest discover -s tests -p 'test_bridge.py'` plus `python3 tests/test_install.py`. The tests cover fail-closed status, command allowlist, current material prompts, exact ID mapping, foreign-lane ownership, and integrated installation/rollback. GUI, live Moonraker, real RFID and hardware tests remain pending. The publisher requires a future qualified host v1 object and is not enabled by installation.

## R0.4
See [R0.4 audit](AUDIT_R04.md) for precise source and test evidence. The offline workflow now exercises all regression tests. The pinned real-engine workflow slices actual test jobs and feeds their G-code to the exact R30 pure parser. Do not infer success until workflow evidence is available.

## R0.5 — 2026-12-05
[25 offline tests PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372210) and [7/7 actual 2.5.2 slice checks PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372203). See [lifecycle audit](PRINT_LIFECYCLE_R05.md) and [evidence](../evidence/VALIDATION_R05.json). Hardware, live Moonraker/Orca GUI are still unqualified.

## R0.6
Offline tests cover every material and mode variant, integer-class process fields and preservation of fractional geometry. Real 2.5.2 smoke cases also inspect effective filament MVS and rounded bridge speed. Results recorded after CI; no hardware validation.
