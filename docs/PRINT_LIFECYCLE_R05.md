# R0.5 print lifecycle and cleaning (2026-12-05)

Source: https://github.com/MarcinKowalik-AGH/Zortrax-Inventure-Klipper/blob/c2931fafb7f95bde5fa8fa2f55552e4b62bce2fa/docs/INVENTURE_R30_PRINT_LIFECYCLE_PL.md and trial/inventure_print_start.py / trial/inventure_tools.py at the same commit.

- All existing three 0.4 mm machines, 18 processes, 64 filament presets retain their IDs and geometry.
- PRINT_START with used heads, first-layer temperatures, overall chamber temperature, LOAD=1, PRIME=1, MESH=AUTO. Automatic loading applies to cassette sources only; external spools must be prepared and verified by host. LOAD=0 is an intentional operator override for already loaded paths. No extra slicer prime line.
- Dual default Change filament G-code:
```gcode
{if layer_num >= 0}
M104 T{next_extruder} S{new_filament_temp}
T{next_extruder} P1
{if previous_extruder >= 0 and previous_extruder != next_extruder}
{if layer_num == 0}
M104 T{previous_extruder} S{first_layer_temperature[previous_extruder]-20}
{else}
M104 T{previous_extruder} S{nozzle_temperature[previous_extruder]-20}
{endif}
{endif}
{else}
T{next_extruder}
{endif}
```
- Full cleaning: replace P1 with P2 in a user copy in Orca Printer settings → Machine G-code → Change filament G-code, or install with `python3 install.py --apply --cleaning full` (sets both Dual presets; default installer restores short). Single profile has no change macro. The initial selection is plain Tn and same-tool requests are no-ops on host.
- P1: 20 mm park retraction, refill, 3 s dwell, wiping. P2: 25 mm park retraction, full oscillating purge nominal 50 mm, wipe, restore model fan. Klipper owns actual refill, XYZ/E restoration, thermal checks and stock. No explicit XYZ/E service moves, no extra Orca toolchange retraction/ramming, no wipe tower.
- Thermal ownership correction after real Orca test: Orca 2.5.2 emits both second-layer targets even when automatic ooze prevention is off, causing R30 to opt out of its predictive schedule. The profile now explicitly requests incoming working temperature before P1/P2, then requests outgoing standby (-20°C) only after the switch and retraction are complete. R30 waits at P1/P2 for target minus 1°C and extrusion readiness. The host's predictive 8 s lead is not used for these files; the safe explicit sequence takes precedence. Ordinary filament retraction remains unchanged.
- PRINT_END remains host-owned park/shutdown. PAUSE and M600 (T0/T1 optional) use host print lifecycle. Do not generate G28, offsets, mesh or physical feeder macros in slicer.
- Older hosts may reject new start parameters or P1/P2. Update the host independently; installer never flashes or changes Klipper. No hardware qualification.

First real-engine audit run 47511738844: all P1/P2 selections and stock parsing worked, but four dual cases failed the thermal scheduler assertion. Actual output contained M104 for both heads at layer transition. R0.5 fixes the command ordering rather than hiding that discrepancy. The repeated test checks working target before each switch, outgoing temperature while retracting, standby only after switch, and no competing host scheduler.

Real-engine iteration 2 (47512148672): explicit nozzle targets and standby order worked; Dual Support short/full passed. The two multicolor checks falsely rejected `M106` inserted by Orca's fan mover between incoming M104 and Tn. Validation now permits only M106/M107 within the custom block, not motion or nozzle target changes. It additionally compares the short/full model-motion stream hashes and host stock fixture estimates; P2 must not alter model paths.

## Final R0.5 evidence
Tested source commit `c8ebd5900bca8af6776b38bd90cbc6fdcf558710`.

| Scenario | Cleaning | Switches | Result |
|---|---|---:|---|
| Single T0 | startup | 0 | PASS |
| T1 only | startup | 0 | PASS |
| Single ABS heated chamber | startup | 0 | PASS |
| Dual Multicolor | P1 | 50 | PASS |
| Dual Multicolor | P2 | 50 | PASS |
| Dual Support | P1 | 39 | PASS |
| Dual Support | P2 | 39 | PASS |

- [Real Orca 2.5.2 run](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372203): 7/7. Actual generated G-code passed pinned R30 parser, used-tool checks, thermal ordering, bounds, and stock parser. Short/full model-motion SHA256 identical for both dual fixtures. Stock fixture uses representative purge lengths, not a physical consumption measurement.
- [Offline CI](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372210): 25/25, plus isolated install/update/restore check.
- No native GUI or live printer qualification. The host repository and firmware were not changed. The evidence commit changes docs and metadata only.
