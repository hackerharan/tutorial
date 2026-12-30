# JSON Material Importer for Unreal Engine 5.8

Create 24 material instances from one JSON file, with one click. This is the project from the video tutorial "Welcome to JSON Material Importer Tutorial" by Hariharan, Unreal Authorized Instructor.

**Watch the tutorial:** [Epic Developer Community](https://dev.epicgames.com/community/learning/tutorials/mXG31/unreal-engine-welcome-to-json-material-importer-tutorial)

## What is inside

| Path | What it is |
|---|---|
| `Data/materials.json` | The 24 materials: colors, metals, emissive and glass |
| `Content/Python/json_material_importer.py` | Reads the JSON file and creates the material instances |
| `Content/Python/json_material_ui.py` | The functions behind the Preview and Import buttons |
| `Content/JsonMaterials/Masters` | The two master materials, opaque and glass |
| `Content/Widget/EUW_JsonMaterialImporter` | The tool window (Editor Utility Widget) |
| `Content/Showcase/L_Showcase` | A level that shows all 24 materials |

## How to use it

1. Click **Code > Download ZIP** and extract it, or clone the repository.
2. Open `JsonMaterialBuilder.uproject` in Unreal Engine 5.8. The two plugins it needs, Python Editor Script Plugin and Editor Scripting Utilities, are already turned on.
3. In the Content Browser, open `Content/Widget`, right-click `EUW_JsonMaterialImporter` and choose **Run Editor Utility Widget**.
4. For **Json File**, pick `Data/materials.json`. For **Output Folder**, pick a folder inside the project's `Content` folder.
5. Click **Preview** to check the list, then **Import Json**.

To run it from the Output Log instead, switch the box from Cmd to Python and use your own path:

```python
import json_material_importer as jmi
jmi.preview(r"C:/path/to/Data/materials.json")
jmi.import_materials(r"C:/path/to/Data/materials.json")
```

## Add your own materials

Copy one block in `materials.json`, change the name and values, and import again. The script chooses the kind from the values:

- `Opacity` below 1: glass
- `EmissiveStrength` above 0: emissive
- `Metallic` 0.5 or more: metallic
- anything else: color

Parameter names in the JSON file must match the names in the master materials exactly.
