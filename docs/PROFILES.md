# Profiles
Single T0 only; Dual Multicolor either M300 material on both physical heads; two logical filaments maximum. Dual Support: assign all objects to filament 1 (T0), support and interface to filament 2 (T1), choose dedicated support. Orca compatible_printers is machine-level, not a verified per-tool filter. Do not select support for T0 or model filament for T1 in Dual Support.

M300 baseline: Z-ABS, Z-ABS 2, Z-ASA Pro, Z-ESD, Z-FLEX, Z-GLASS, Z-HIPS, Z-NYLON, Z-PCABS, Z-PEEK, Z-PEI 1010, Z-PEI 9085, Z-PETG, Z-PHA, Z-PLA, Z-PLA Pro, Z-SEMIFLEX, Z-ULTRAT, Z-ULTRAT Plus, Generic ABS, ASA, PA, PC, PETG, PLA, TPU.

Support candidates: Z-SUPPORT, Z-SUPPORT Plus, Z-SUPPORT Premium, Generic PVA, Generic BVOH, Generic HIPS Support. Temperatures and material classifications provisional. No bed heater; chamber targets provisional. Above 270 C reference only. No prime tower or slicer offsets. PRINT_START declares actual used tools via Orca placeholders, PRINT_END terminates. Verify rendered G-code and physical mapping before use. No automatic upload/print.

## R0.4 per-head compatibility
32 material types, 64 generated presets (32 base plus 32 disjoint Dual Support variants). Base model materials compatible with Single and Multicolor, bitmask 3; base support materials compatible with Multicolor, bitmask 3. Dual Support names end in ` [Dual Support]`, model bitmask 1, support bitmask 2. Identical material IDs across disjoint mode variants, distinct setting IDs. Above 270 C mask 0. Orca source PartPlate.cpp checks `filament_printable >> extruder_idx & 1` for explicit manual mapping; exact UI filtering untested. Always manually map logical 1→T0 and 2→T1. Invalid size/mapping generates PRINT_START TOOL=INVALID (R30 refuses it). No motion or bed geometry changed. PA override disabled, prior PA 0 retained. `support_interface_not_for_body=0` avoids conflict with explicit support-base assignment.

## R0.6
See [integer MVS and rounding policy](FLOW_R06.md). The 64 presets retain IDs, head masks and temperatures. The new flow ceilings are not physical qualifications.
