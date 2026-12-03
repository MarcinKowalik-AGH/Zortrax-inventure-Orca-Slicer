# R0.2 visual tray geometry

Source: operator-supplied top-down image, 239 × 211 pixels (2026-12-03). Four circular fields at approximately (55,58), (182,58), (55,170), (182,170) px. Scale estimate uses recovered nominal OEM probe positions X=7.5/127.5 and Y=13/118 mm, centre (67.5,65.5); assumes the handle is at front (low Y), no perspective correction. X=7.5+(px-55)*120/127; Y=13+(py-58)*105/112. These are engineering estimates, not measured tray dimensions. Body width 169.13 mm, depth 152.81 mm, total depth 188.44 mm including handle and rear tabs; assumed thickness 3 mm. Nine black squares are represented as through apertures for visual purposes only; physical depth unknown. Five silver round pads in SVG, radius 3.3 mm estimate. The STL has its origin at the R0.1 printable polygon centre (68.5,65), following Orca's M300 bed centering method; top z=0.41 mm. The SVG is cropped to the unchanged R0.1 polygon X12–125 Y5–125 (113 × 120 mm); full drawing shows excluded area and handle. No homing, offsets, print-area, thermal or process changes. OEM nominal printing volume 135 × 135 × 130 mm is not the physical tray size. Never use this model as a replacement manufacturing drawing.

Mesh construction verification: 424 nondegenerate triangles, each undirected mesh edge shared by exactly two oppositely oriented facets, signed volume 79818.75 mm³. Orca rendering not yet visually tested. STL is monochrome; color comes from separate SVG within the printable polygon, as in M300.

- [Full visual layout](Inventure_tray_layout.svg)
- [STL](../assets/Inventure_visual_tray.stl)
- [Printable texture](../assets/Inventure_tray.svg)
