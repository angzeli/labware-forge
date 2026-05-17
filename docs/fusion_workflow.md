# ⚙️ Fusion Workflow

The scripts in this repository are intended to be run from Autodesk Fusion 360's Python script interface.

## ▶️ Running A Script

1. Open Autodesk Fusion 360.
2. Go to `Utilities > Add-ins > Scripts and Add-ins`.
3. Open the `Scripts` tab.
4. Add the folder containing the target script.
5. Select the script and click `Run`.

Each script creates a new Fusion design document and builds the model with Fusion API operations.

## ✏️ Editing Parameters

Most geometry values are collected near the top of each script:

- footprint dimensions
- well/tube diameters
- well depth or seat depth
- label text and label size
- structural support dimensions

Change parameters first, then rerun the script in Fusion.

## ✅ Recommended Checks

- Run a Python syntax check before opening Fusion:

```bash
python3 -m py_compile path/to/script.py
```

- After running in Fusion, inspect:
  - number of wells or holes
  - label placement and orientation
  - wall thickness
  - whether cuts are blind or through as intended
  - whether generated bodies are joined or separate as expected

## 📦 Exports

Fusion scripts in this repo primarily generate editable Fusion geometry. Export STL, STEP, or F3D files from Fusion after inspecting the generated model.

When adding automated export later, keep exported filenames explicit and avoid overwriting confirmed working versions.
