# 🧪 Academic 3D-Printed Labware

This repository collects 3D-printable labware models and reconstruction scripts for academic research workflows. The current designs focus on vial plates, Opentrons-compatible well layouts, and NMR tube racks generated with Autodesk Fusion 360 Python scripts.

The files are intended as editable research tooling, not certified commercial labware. Before experimental use, verify dimensions, material compatibility, print tolerance, chemical resistance, deck clearance, and instrument fit with the specific printer, filament/resin, and lab workflow.

## 🗂️ Repository Structure

```text
.
├── docs/
│   ├── design_notes.md
│   ├── printing_notes.md
│   └── fusion_workflow.md
├── 48_well_nmr_rack/
│   └── 48_well_nmr_rack_fusion.py
├── 8_well_plate/
│   ├── 8_well_plate_fusion.py
│   ├── 8_well_plate.f3d
│   └── 8_well_plate.stl
└── 48_well_plate/
    ├── 48_well_plate_fusion.py
    ├── 48_well_plate.f3d
    └── 48_well_plate.stl
```

- `8_well_plate/`: Fusion script and generated CAD/export files for the 8-well vial holder, campatible with OT-2 platform.
- `48_well_plate/`: Fusion script and generated CAD/export files for the 48-well plate geometry, campatible with OT-2 platform.
- `48_well_nmr_rack/`: Fusion script for a 48-position 5 mm NMR tube rack, campatible with OT-2 platform.
- `docs/`: design rationale, printing guidance, and Fusion workflow notes.
- `*.stl` and `*.f3d`: printable/exported geometry and editable Fusion design files that are intentionally kept in the repo.
- `*.png`: Exported render previews, screenshots, and visual references for the Fusion design.

## 🛠️ Compatibility

- Autodesk Fusion 360 Python API, run from `Utilities > Add-ins > Scripts and Add-ins`.
- Python syntax is compatible with typical Fusion 360 Python environments and can be checked with:

```bash
python3 -m py_compile path/to/script.py
```

- Designs are parameterized in millimetres.
- Opentrons-related layouts should be checked against the matching labware JSON and physical deck constraints before use.
- The NMR rack script embeds the extracted `greenaway_48_wellplate_3750ul.json` layout values, so it does not require the JSON file at runtime.

## ⚠️ Academic Use Notes

- Print a small tolerance test before relying on tube or vial clearances.
- Use chemically compatible materials for the intended solvent, temperature, and cleaning workflow.
- Inspect printed wells for elephant foot, stringing, resin swelling, or support scars that may reduce clearance.
- Treat generated models as starting points for lab-specific validation.

## 👤 Author

Angze Li
