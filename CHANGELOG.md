# Changelog

## R0.6.0 — 2026-12-07
- Explicit integer MVS for all 32 material identities (64 presets), replacing the 5/3 mm³/s cap; family estimates clearly documented.
- Integer process speeds, accelerations, jerk, angles, time and percentages; preserve fractional geometry and flow ratios. Clean fan percentage artifacts.
- Preserve cold-tray compatibility, material IDs/masks, cleaning P1/P2 and host firmware. Add all-profile and effective-configuration checks.

## R0.5.1 — 2026-12-06

- Correct the Orca 2.5 preview error for the unheated build tray. Use a first-layer compatibility value in the printable filament presets and a zero target for later layers and between sequential objects.
- Passed 25 offline checks and eight Orca 2.5.2 slicing cases, including High Temp Plate in a sequential fixture. The G-code checks reject any bed command other than `M140 S0`.

## R0.5.0 — 2026-12-05
- Adopt current R30 PRINT_START including chamber, auto cassette load and prime.
- Short P1 by default; selectable full P2; no double purge or tool-change retraction.
- Explicit working/standby setpoints and host-owned temperature readiness after detecting Orca second-layer inactive M104; exact new host parser and stock tests; real Orca matrix expanded.

## R0.4.0 — 2026-12-03
- Fixed M300 single-head filament bitmask inheritance; 32 material types, 64 mode-specific presets with stable material IDs.
- Added dual per-tool vector validation, identity mapping guard, explicit support-base policy and disabled uncalibrated PA override.
- Direct updated R30 cassette RFID adapter; separate detected and loaded material, safe native lane publishing candidate, read-only default.
- Corrected inherited out-of-range best_object_pos to normalized center; actual Orca detected off-bed paths in first iteration. Kept provisional XY limits unchanged.
- Added source-pinned R30 parser tests and official checksum-pinned Orca 2.5.2 CLI slicing workflow.

## R0.3.0 — 2026-12-03
- Added experimental native Orca Filament Manager page, direct Moonraker capability discovery and guarded existing material-menu requests.
- Integrated local plugin installation with profiles/tray and generated exact filament ID map; R0.3 backup format includes plugin.
- Read-only lane_data inspection, read-only host probe and proposed versioned sync contract. Native publisher, host T1 catalogue expansion and physical testing pending.

## R0.2.0 — 2026-12-03
- Added photo-derived watertight visual STL and separate SVG texture for all three modes.
- Local installer now sets absolute bed asset paths, preserves other vendors, verifies backup, and skips unchanged installs.
- No print polygon, process or thermal changes. Native Orca rendering remains untested.

## R0.1.0 — 2026-12-03
- First experimental profile generator and isolated installer.
- 26 pinned M300 materials, 6 support candidates, 3 modes, 18 processes.
- R30 marker contract; zero bed targets; no slicer offsets.
- Native Orca loading/slicing and hardware validation pending.

R0.4.0 validation evidence: official Orca 2.5.2 smoke cases 4/4 PASS (Single, Multicolor, T1-only, Dual Support), offline CI PASS. Corrected normalized object position; multicolor fixture uses explicit object spacing. See docs/AUDIT_R04.md. No hardware qualification.

R0.5 final software evidence: 25 offline tests PASS, 7 actual Orca 2.5.2 slice cases PASS. Short/full model paths identical, stock parser reflects cleaning differences. See docs/PRINT_LIFECYCLE_R05.md.
