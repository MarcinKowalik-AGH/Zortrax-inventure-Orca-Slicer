# R0.6 — maksymalny przepływ i zaokrąglenia / integer MVS

All 32 material identities and all 64 mode-specific profiles use the following explicitly selected limits in mm³/s. The accepted upper ends of the earlier nominal Z-Suite comparison are used for PLA (14), PETG/GLASS (12), ULTRAT Plus (10), ABS (8), and Premium support/BVOH (8). SEMIFLEX 2 is rounded down from 2.5 rather than above the prior nominal maximum. Other materials use cautious family analogies or existing lower source limits; these are decisions, not measurements. For the source temperature above 270°C, the reference-only mask remains 0; the MVS value does not enable printing. Generic and OEM equivalent material families use the same ceilings, except special materials whose composition differs.

| Material | Max mm³/s | Basis |
|---|---:|---|
| Generic ABS | 8 | Accepted prior target / equivalent |
| Generic ASA | 8 | Family estimate (unqualified) |
| Generic PA | 6 | Family estimate (unqualified) |
| Generic PC | 6 | Family estimate (unqualified) |
| Generic PETG | 12 | Accepted prior target / equivalent |
| Generic PLA | 14 | Accepted prior target / equivalent |
| Generic TPU | 3 | Family estimate (unqualified) |
| Z-ABS 2 | 8 | Family estimate (unqualified) |
| Z-ABS | 8 | Accepted prior target / equivalent |
| Z-ASA Pro | 8 | Family estimate (unqualified) |
| Z-ESD | 8 | Family estimate (unqualified) |
| Z-FLEX | 3 | Family estimate (unqualified) |
| Z-GLASS | 12 | Accepted prior target / equivalent |
| Z-HIPS | 6 | Family estimate (unqualified) |
| Z-NYLON | 6 | Family estimate (unqualified) |
| Z-PCABS | 6 | Family estimate (unqualified) |
| Z-PEEK | 1 | Existing reference-only source |
| Z-PEI 1010 | 1 | Existing reference-only source |
| Z-PEI 9085 | 1 | Existing reference-only source |
| Z-PETG | 12 | Accepted prior target / equivalent |
| Z-PHA | 8 | Family estimate (unqualified) |
| Z-PLA | 14 | Accepted prior target / equivalent |
| Z-PLA Pro | 14 | Family estimate (unqualified) |
| Z-SEMIFLEX | 2 | Conservative integer below 2.5 |
| Z-ULTRAT | 10 | Family estimate (unqualified) |
| Z-ULTRAT Plus | 10 | Accepted prior target / equivalent |
| Z-SUPPORT | 4 | Family estimate (unqualified) |
| Z-SUPPORT Plus | 4 | Family estimate (unqualified) |
| Z-SUPPORT Premium | 8 | Accepted prior target / equivalent |
| Generic PVA | 4 | Family estimate (unqualified) |
| Generic BVOH | 8 | Accepted prior target / equivalent |
| Generic HIPS Support | 6 | Family estimate (unqualified) |

## Numeric formatting and regression policy
- Round scalar speeds, accelerations, jerk, angles, times and percent quantities to nearest integer (half away from zero); preserve % units. Bridge speed 66.666667 → 67 mm/s. A value 3.56888888 → 4 for integer-class quantities.
- Keep layer heights (0.08–0.30), line widths, extrusion ratios, layer/contact distances, resolution, Z offsets and calibration data. Do not round G-code coordinates/extrusion or compensate physical errors by changing geometry.
- Normalize fan speed artifacts (89.999998 → 90). Do not alter temperatures, tool change modes, source catalogs, machine geometry, motion speeds or firmware limits.
- Existing R0.5.1 cold-tray compatibility fix, P1/P2, PRINT_START, mesh, RFID integration, material identities and masks are retained.
- These limits do not force a higher speed: actual speed remains limited by the process speeds, line cross-section, planner and host. No physical qualification. Test each nozzle and material before long prints at the new ceilings.
- Actual stock/flow depends on hotend and material, not solely the theoretical host E rate (10 mm/s of 1.75 mm filament).
