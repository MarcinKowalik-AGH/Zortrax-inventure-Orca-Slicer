# R0.4 audit (2026-12-03)

## Source baselines
- Prior profile/plugin baseline: 535e97f02f2e05990e1b7149f0c8057dc510cee0.
- M300 source: 56e92845d17380d194312085f7a6dd0276f8360d.
- Inventure host RFID update: 05840d06b2279b92521116f07e0b291116e307a6, branch codex/inventure-r30-rfid. Its `trial/inventure_cartridge_rfid.py` exports tag, loaded_material, filament_at_inlet, source, reader error and UID. Older R30/RC1 do not necessarily expose the same schema.
- Orca 2.5.2 tagged source PartPlate.cpp checks physical-head bit mask in manual mapping. Official AppImage digest pinned in CI. No hardware commands in tests.

## Fixes
Mode-specific masks and 64 presets for 32 materials; per-tool min/max layer height arrays; exact IDs across disjoint printer variants; explicit 1:1 mapping guard; support base assignment; no slicer PA override. Direct RFID adapter distinguishes current detected cassette, host-confirmed loaded identity, inlet presence and stale/unknown data. Exact known aliases only; Z-ESD v2 has no exact M300 profile. External spool identity is not inferred. Named RFID color is displayed verbatim, not converted to fabricated hex. Read-only default; opt-in supervised controls. Native publisher requires verified matching loaded/tag UID and profile, clears only owned lanes, never writes tags. Host v1 API remains optional. No host firmware or movement/thermal envelope changes.

## Evidence
Prior R0.3 offline CI run 47088814581 passed. After profile fix and RFID adapter, run 47095983645 passed compile, 7 plugin tests, 4 bridge tests and isolated installation/restore. Added independent RFID state tests and pinned R30 parser tests plus actual Orca 2.5.2 CLI smoke workflow, which must be evaluated by its recorded result, not assumed passed. No actual GUI or printer test. A successful CLI slice does not establish hardware qualification.

## Actual engine iteration 1
Run 47096662939 (official 2.5.2 digest verified): Dual Support passed; Single and T1-only returned -102 (G-code outside printable area; artifact coordinates reached X/Y 130.022 > 125); Multicolor returned -101 (path conflicts, two unarranged objects). Root cause for placement: inherited best_object_pos=20,20 despite Orca 2.5.2 defining normalized [0,1] positioning. Corrected to 0.5,0.5, explicit arrange in test, and added coordinate-bound checks. Existing 12..125 × 5..125 mm polygon unchanged. Re-run actual engine, no bypass of conflict or boundary checks.

## Actual engine iterations 2–3 — final evidence
Run 47097174374: Single, T1-only and Dual Support passed after normalizing best_object_pos; Multicolor still returned -101 with auto arrangement. Replaced only the Multicolor test fixture with the tagged Orca assemble-list API, explicit 60 mm spacing, and distinct filament assignments. No printer/process safety checks were relaxed.

Tested source commit: a2c2afcca272f58eb4ff268a04c78de77d51f0fb.
- [Offline CI PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47097780670): static checks, mocked plugin, RFID adapter, exporter, exact host parser, isolated installer and restore.
- [Official Orca 2.5.2 CLI PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47097780695): four cases, four passes, zero failures. Single T0; Multicolor T0/T1; T1-only T1; Dual Support T0/T1. Actual generated G-code accepted by pinned R30 print-start parser and coordinate checks. Explicit placement is a smoke-test fixture, not a general guarantee of automatic multi-object arrangement.

Qualification remains experimental, slice-only. Native GUI/dropdown behavior, actual Moonraker connection, physical RFID and print motion have not been tested. The evidence commit changes documentation/metadata only.
