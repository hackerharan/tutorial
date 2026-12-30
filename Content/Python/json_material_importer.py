"""JSON Material Importer for Unreal Engine 5.

Preview:  json_material_importer.preview(r"C:/path/materials.json")
Import:   json_material_importer.import_materials(r"C:/path/materials.json")
"""
import json

import unreal

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary

KINDS = ("glass", "emissive", "metallic", "color")


def detect_kind(mat):
    """Work out the material kind from its values. An optional "type" overrides it."""
    if mat.get("type"):
        kind = str(mat["type"]).lower()
        if kind not in KINDS:
            raise ValueError(f'unknown type "{kind}", use one of {KINDS}')
        return kind
    scalars = mat.get("scalars", {})
    if scalars.get("Opacity", 1.0) < 1.0:
        return "glass"
    if scalars.get("EmissiveStrength", 0.0) > 0.0:
        return "emissive"
    if scalars.get("Metallic", 0.0) >= 0.5:
        return "metallic"
    return "color"


def load_json(json_path):
    with open(json_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    for key in ("masters", "destination", "materials"):
        if key not in data:
            raise ValueError(f'"{key}" is missing from the JSON file')
    return data


def preview(json_path):
    """Return [(name, kind)] without creating anything."""
    result = [(m["name"], detect_kind(m)) for m in load_json(json_path)["materials"]]
    for name, kind in result:
        unreal.log(f"{name} -> {kind}")
    return result


def _apply_values(instance, master, mat, messages):
    def warn(text):
        unreal.log_warning(text)
        messages.append(f"WARNING {text}")

    name = mat["name"]
    groups = (
        ("scalars", MEL.get_scalar_parameter_names(master)),
        ("vectors", MEL.get_vector_parameter_names(master)),
        ("textures", MEL.get_texture_parameter_names(master)),
    )
    for group, found in groups:
        valid = {str(n) for n in found}
        for param, value in mat.get(group, {}).items():
            if value == "":
                continue  # empty texture slot: keep the master's default
            if param not in valid:
                warn(f'{name}: master has no parameter "{param}"')
                continue
            if group == "scalars":
                MEL.set_material_instance_scalar_parameter_value(instance, param, float(value))
            elif group == "vectors":
                rgba = ([float(v) for v in value] + [1.0])[:4]
                MEL.set_material_instance_vector_parameter_value(
                    instance, param, unreal.LinearColor(*rgba))
            else:
                texture = EAL.load_asset(value) if EAL.does_asset_exist(value) else None
                if texture is None:
                    warn(f"{name}: texture not found: {value}")
                    continue
                MEL.set_material_instance_texture_parameter_value(instance, param, texture)


def import_materials(json_path, only_names=None, update_existing=True, destination=None):
    """Create or update instances.

    destination: a /Game/... folder. When empty, the JSON file's own folder is used.
    Returns the counts, plus "messages" (problems) and "assets" (paths written).
    """
    data = load_json(json_path)
    counts = {"created": 0, "updated": 0, "skipped": 0, "failed": 0}
    messages, assets = [], []
    root = (destination or data["destination"]).rstrip("/")
    tools = unreal.AssetToolsHelpers.get_asset_tools()

    todo = [m for m in data["materials"] if not only_names or m.get("name") in only_names]
    with unreal.ScopedSlowTask(max(len(todo), 1), "Importing materials...") as task:
        task.make_dialog(True)
        for mat in todo:
            if task.should_cancel():
                break
            name = mat.get("name", "<no name>")
            task.enter_progress_frame(1, name)
            try:
                kind = detect_kind(mat)
                master_path = data["masters"]["glass" if kind == "glass" else "opaque"]
                if not EAL.does_asset_exist(master_path):
                    raise ValueError(f"master not found: {master_path}")
                master = EAL.load_asset(master_path)

                folder = f'{root}/{kind.capitalize()}'
                asset_path = f'{folder}/{mat["name"]}'
                exists = EAL.does_asset_exist(asset_path)
                if exists and not update_existing:
                    counts["skipped"] += 1
                    continue
                if exists:
                    instance = EAL.load_asset(asset_path)
                else:
                    instance = tools.create_asset(
                        mat["name"], folder, unreal.MaterialInstanceConstant,
                        unreal.MaterialInstanceConstantFactoryNew())
                if not isinstance(instance, unreal.MaterialInstanceConstant):
                    raise ValueError(f"could not create or load {asset_path}")

                MEL.set_material_instance_parent(instance, master)
                _apply_values(instance, master, mat, messages)
                MEL.update_material_instance(instance)
                EAL.save_loaded_asset(instance)
                counts["updated" if exists else "created"] += 1
                assets.append(asset_path)
                unreal.log(f"{name} -> {kind}")
            except Exception as error:  # one bad material must not stop the rest
                counts["failed"] += 1
                unreal.log_error(f"{name}: {error}")
                messages.append(f"FAILED {name}: {error}")

    unreal.log(f"Finished: {counts}")
    return {**counts, "messages": messages, "assets": assets}
