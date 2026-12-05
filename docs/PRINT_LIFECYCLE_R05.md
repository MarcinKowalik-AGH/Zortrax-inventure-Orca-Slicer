# R0.5 print lifecycle and cleaning (2026-12-05)

Source: https://github.com/MarcinKowalik-AGH/Zortrax-Inventure-Klipper/blob/c2931fafb7f95bde5fa8fa2f55552e4b62bce2fa/docs/INVENTURE_R30_PRINT_LIFECYCLE_PL.md and trial/inventure_print_start.py / trial/inventure_tools.py at the same commit.

- All existing three 0.4 mm machines, 18 processes, 64 filament presets retain their IDs and geometry.
- PRINT_START with used heads, first-layer temperatures, overall chamber temperature, LOAD=1, PRIME=1, MESH=AUTO. Automatic loading applies to cassette sources only; external spools must be prepared and verified by host. LOAD=0 is an intentional operator override for already loaded paths. No extra slicer prime line.
- Dual default Change filament G-code:
```gcode
{if layer_num >= 0}
T{next_extruder} P1
{else}
T{next_extruder}
{endif}
```
- Full cleaning: replace P1 with P2 in a user copy in Orca Printer settings → Machine G-code → Change filament G-code, or install with `python3 install.py --apply --cleaning full` (sets both Dual presets; default installer restores short). Single profile has no change macro. The initial selection is plain Tn and same-tool requests are no-ops on host.
- P1: 20 mm park retraction, refill, 3 s dwell, wiping. P2: 25 mm park retraction, full oscillating purge nominal 50 mm, wipe, restore model fan. Klipper owns actual refill, XYZ/E restoration, thermal checks and stock. No explicit XYZ/E service moves, no extra Orca toolchange retraction/ramming, no wipe tower.
- Orca ooze prevention/preheat disabled for these process presets; host schedules standby and preheat (default drop 20°C, lead 8 s). Ordinary filament retraction remains unchanged.
- PRINT_END remains host-owned park/shutdown. PAUSE and M600 (T0/T1 optional) use host print lifecycle. Do not generate G28, offsets, mesh or physical feeder macros in slicer.
- Older hosts may reject new start parameters or P1/P2. Update the host independently; installer never flashes or changes Klipper. No hardware qualification.
