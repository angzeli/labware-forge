# 🧭 Design Notes

This repository contains academic labware models for 3D printing and CAD iteration. The main design goal is to keep geometry parametric, readable, and easy to adapt for experimental workflows.

## 🧩 Current Designs

- `8_well_plate/`: vial holder plate with a 2 x 4 well layout, side-wall labels, and Fusion-generated editable geometry.
- `48_well_plate/`: compact 48-well plate geometry using an 8 x 6 grid and Opentrons-style spacing.
- `48_well_nmr_rack/`: tall 48-position rack for 5 mm NMR tubes, using embedded coordinates extracted from `greenaway_48_wellplate_3750ul.json`.

## 📐 Positioning Conventions

- Dimensions are in millimetres.
- Plate and rack XY origins are centred on the model footprint unless a script states otherwise.
- Opentrons-derived positions are stored in JSON-style coordinates first, then converted to centred model coordinates.
- For the NMR rack, the embedded footprint is `127.38 x 85.28 mm`, and the 48 tube centers preserve the original A1-F8 layout.

## ↔️ Clearance Philosophy

- Tube and vial wells should include printable radial clearance rather than matching nominal glass/plastic diameters exactly.
- Clearance should be verified with the target printer, material, nozzle/resin settings, and post-processing method.
- Text labels are engraved into vertical side faces where possible so top functional surfaces remain clean.

## ✅ Validation Priorities

- Check hole diameter and depth against real tubes/vials.
- Check bottom thickness for print strength.
- Check wall thickness between adjacent wells.
- Check external dimensions against robot deck, storage rack, or instrument constraints before lab use.
