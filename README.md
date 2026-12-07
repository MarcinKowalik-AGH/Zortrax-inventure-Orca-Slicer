# Zortrax Inventure — OrcaSlicer

**R0.6.0 · OrcaSlicer 2.5.x · Experimental / slice-only.**

Community native presets for [Inventure Klipper R30](https://github.com/MarcinKowalik-AGH/Zortrax-Inventure-Klipper), based on the [M300 OrcaSlicer project](https://github.com/MarcinKowalik-AGH/Zortrax-m300-Orca-Slicer). Not compatible with OEM firmware. No MCU, host or bootloader changes.

| Mode | T0 | T1 |
|---|---|---|
| Single 0.4 | all 26 M300 materials | absent |
| Dual Multicolor 0.4 | all 26 M300 materials | all 26 plus supports |
| Dual Support 0.4 | all 26 M300 materials | dedicated support only (mask 2 in Dual Support presets) |

3 models, 18 processes (0.08/0.10/0.15/0.20/0.25/0.30 mm), 26 M300 materials (19 Zortrax, 7 Generic), 6 support candidates, with 64 JSON presets for disjoint mode compatibility. Exactly one logical filament per physical head. Dual Support: assign objects to filament 1, supports and interface to filament 2. No AMS/IDEX, no slicer XYZ offsets, no purge tower. R30 owns mechanical tool changes, homing and purge.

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

## R0.5.1 — Unheated tray in Orca 2.5

Orca 2.5.2 and 2.5.3 mark a zero first-layer plate setting as incompatible in the preview. The Inventure filament presets use `1°C` for first-layer plate compatibility and `0°C` for later layers. The Klipper profile delegates startup to `PRINT_START` and emits only a zero bed target if Orca needs a bed command between objects. Select the updated filament presets in existing projects and slice again.

## R0.6 — integer flow limits and process quantities

32 material families have explicit integer max volumetric speeds (64 mode-specific presets). PLA 14, PETG/GLASS 12, ULTRAT 10, ABS/ASA 8, SEMIFLEX 2, Premium/BVOH 8 mm³/s. Other materials use conservative family estimates. The 270°C reference-only masks remain unchanged; these are experimental slicer ceilings, not measured hotend throughput. Process speeds, accelerations and percentages use integer values; layer heights, widths, tolerances and flow ratios retain precision. [Full material table and scope](docs/FLOW_R06.md).

## R0.5 — current print lifecycle and cleaning

**Requires Inventure Klipper `c2931fa` (2026-12-04) or a compatible later host. Older RC2 does not implement the complete P1/P2 contract.** Start uses `PRINT_START` with actual used tool temperatures, `CHAMBER_TEMP`, `LOAD=1`, `PRIME=1`, `MESH=AUTO`. Dual tool changes call P1 by default; choose P2 by saving a user copy of the printer and replacing P1 with P2 in Change filament G-code, or install with `--apply --cleaning full`. Host owns cleaning/retraction, prime, temperature readiness, cassette loading and stock accounting. Explicit Orca temperature targets keep outgoing nozzle hot until the switch, then lower it to standby. No additional wipe tower. [Lifecycle and cleaning](docs/PRINT_LIFECYCLE_R05.md).

## Filament Manager — experimental R0.5

The existing Git installer now installs a native Orca plugin alongside the profiles and tray. Activate it in Plugins, open the Inventure tab, and connect to the printer's Moonraker address. The plugin detects current host commands/objects, reads T0/T1 source and sensor status, actual R30 RFID cassette and confirmed loaded material independently, including live effective stock and stock state, opens existing Load/Unload menus, including supported parked pause service, and forwards current tokenized operator prompts. No Klipper or MCU changes, no automatic motion. Native lane_data metadata is read-only in the panel. The optional native sync exporter understands the new R30 RFID status contract, publishes only matching verified cassette and confirmed load, and never writes RFID tags. Default is read-only. External spool identity/write-back and hardware qualification remain pending. Current R30 T1 external load catalogue remains support-only; cassette material is determined by RFID and host qualification. [Plugin installation and limitations](docs/FILAMENT_MANAGER.md) · [Host compatibility contract](docs/PLUGIN_COMPATIBILITY.md).

## R0.5 software validation — 5 December 2026

[25 offline tests PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372210) and [7/7 real OrcaSlicer 2.5.2 slicing cases PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47512372203), tested commit `c8ebd59`. P1/P2 produce identical model motion in the two dual fixtures (50 and 39 changes), correct working/standby order, and distinct stock requirements through the actual R30 parser. See [R0.5 lifecycle audit](docs/PRINT_LIFECYCLE_R05.md). No physical or live plugin test.

## Qualification
Slice-only, **not qualified for physical printing**. R0.4 historical evidence: [Offline integration checks PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47097780670); [official Orca 2.5.2 CLI smoke checks 4/4 PASS](https://github.com/MarcinKowalik-AGH/Zortrax-inventure-Orca-Slicer/actions/runs/47097780695) at tested source a2c2afc. See [R0.4 audit](docs/AUDIT_R04.md). No hardware or real user GUI test. Provisional XY polygon 12–125 × 5–125 mm, not measured common T0/T1 envelope; OEM nominal 135×135×130. The Inventure tray is unheated. Chamber targets provisional. High-temperature references above 270°C marked non-printable; do not bypass host limits. Photo-derived visual tray STL and SVG included; dimensions are estimated, not measured. Dual Support uses separate mode-specific material presets and native per-head masks; manual 1:1 map is mandatory. G-code expansion passed the four real CLI smoke cases; exact GUI dropdown behavior is untested. Reject unsupported G-code and verify R30 preflight.

## Polski
Pierwsza wersja eksperymentalna do cięcia i kontroli G-code. Trzy tryby, wszystkie 26 materiałów M300, sześć podporowych. T0/T1 Multicolor korzystają z tych samych materiałów. Dual Support: T0 modelowy, T1 podporowy; maski zgodności T0/T1, lista rozwijana jeszcze niezweryfikowana. Nie uruchamiać wydruku przed kwalifikacją. Instalator nie zmienia drukarki.

## Visual build tray — R0.2

[Full tray layout](docs/Inventure_tray_layout.svg) · [STL](assets/Inventure_visual_tray.stl) · [Geometry and assumptions](docs/TRAY_GEOMETRY.md). Handle, two rear tabs, nine dark squares, five circular contact fields. The 3 mm thickness and photo scale are estimates. Existing print polygon and firmware are unchanged.

[R0.4 audit and validation](docs/AUDIT_R04.md)

## Layout
- sources/m300 — exact pinned M300 0.4 JSON snapshots
- tools/generate.py — deterministic native preset generator + static checks
- install.py — local isolated install and rollback
- plugins/inventure.py — local native Orca plugin
- moonraker/probe.py — read-only compatibility probe
- moonraker/bridge.py — optional native lane exporter candidate (actual R30 RFID schema or proposed host v1 API)
- docs — selection, validation and installation
- CURRENT.json / CHANGELOG.md — current baseline
