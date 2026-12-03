# Zortrax Inventure — OrcaSlicer

**R0.2.0 · OrcaSlicer 2.5.x · Experimental / slice-only.**

Community native presets for [Inventure Klipper R30](https://github.com/MarcinKowalik-AGH/Zortrax-Inventure-Klipper), based on the [M300 OrcaSlicer project](https://github.com/MarcinKowalik-AGH/Zortrax-m300-Orca-Slicer). Not compatible with OEM firmware. No MCU, host or bootloader changes.

| Mode | T0 | T1 |
|---|---|---|
| Single 0.4 | all 26 M300 materials | absent |
| Dual Multicolor 0.4 | all 26 M300 materials | all 26 plus supports |
| Dual Support 0.4 | all 26 M300 materials | dedicated support only (operator policy; dropdown enforcement not established) |

3 models, 18 processes (0.08/0.10/0.15/0.20/0.25/0.30 mm), 26 M300 materials (19 Zortrax, 7 Generic), 6 support candidates. Exactly one logical filament per physical head. Dual Support: assign objects to filament 1, supports and interface to filament 2. No AMS/IDEX, no slicer XYZ offsets, no purge tower. R30 owns mechanical tool changes, homing and purge.

## Install on macOS
Quit OrcaSlicer (Cmd+Q). Local Mac Terminal, not SSH:
```bash
git clone https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer.git "$HOME/Zortrax-inventure-Orca-Slicer"
python3 "$HOME/Zortrax-inventure-Orca-Slicer/install.py" --apply
```
Update:
```bash
git -C "$HOME/Zortrax-inventure-Orca-Slicer" pull --ff-only origin main
python3 "$HOME/Zortrax-inventure-Orca-Slicer/install.py" --apply
```
Select/Remove printers → Zortrax Inventure → desired mode. Independent vendor namespace preserves M300. Installer builds presets locally from archived exact M300 sources, installs the visual STL and SVG with absolute local paths, and refreshes only the Inventure cache when files change. To generate JSON without installing: `python3 tools/generate.py`. See [installation](docs/INSTALLATION.md), [profiles](docs/PROFILES.md), [validation](docs/VALIDATION.md).

## Qualification
Slice-only, **not qualified for physical printing**. No actual Orca GUI/CLI or hardware testing. Provisional XY polygon 12–125 × 5–125 mm, not measured common T0/T1 envelope; OEM nominal 135×135×130. No heated bed; zero plate temperatures. Chamber targets provisional. High-temperature references above 270°C marked non-printable; do not bypass host limits. Photo-derived visual tray STL and SVG included; dimensions are estimated, not measured. Head-specific dropdown filtering is not established; use documented selection policy. Reject unsupported G-code and verify R30 preflight.

## Polski
Pierwsza wersja eksperymentalna do cięcia i kontroli G-code. Trzy tryby, wszystkie 26 materiałów M300, sześć podporowych. T0/T1 Multicolor korzystają z tych samych materiałów. Dual Support: T0 modelowy, T1 podporowy; ograniczenie listy rozwijanej niepotwierdzone. Nie uruchamiać wydruku przed kwalifikacją. Instalator nie zmienia drukarki.

## Visual build tray — R0.2

[Full tray layout](docs/Inventure_tray_layout.svg) · [STL](assets/Inventure_visual_tray.stl) · [Geometry and assumptions](docs/TRAY_GEOMETRY.md). Handle, two rear tabs, nine dark squares, five circular contact fields. The 3 mm thickness and photo scale are estimates. Existing print polygon and firmware are unchanged.

## Layout
- sources/m300 — exact pinned M300 0.4 JSON snapshots
- tools/generate.py — deterministic native preset generator + static checks
- install.py — local isolated install and rollback
- docs — selection, validation and installation
- CURRENT.json / CHANGELOG.md — current baseline
