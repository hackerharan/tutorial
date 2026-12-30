"""Functions called by the EUW_JsonMaterialImporter buttons.

Each one returns plain text for the widget's status box and never raises,
so a bad file shows a readable message instead of a Blueprint error.
"""
import os

import unreal

import json_material_importer as importer


def _json_file(path):
    path = str(path).strip().strip('"')
    if not path:
        raise ValueError("Choose a JSON file first.")
    path = unreal.Paths.convert_relative_path_to_full(path)
    if not path.lower().endswith(".json"):
        raise ValueError("That is not a .json file.")
    if not os.path.isfile(path):
        raise ValueError(f"File not found: {path}")
    return path


def _game_folder(folder):
    """Turn a picked Windows folder into /Game/... Empty means: use the JSON's folder."""
    folder = str(folder).strip().strip('"').replace("\\", "/").rstrip("/")
    if not folder:
        return None
    if folder != "/Game" and not folder.startswith("/Game/"):
        content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
        content = content.replace("\\", "/").rstrip("/")
        full = unreal.Paths.convert_relative_path_to_full(folder).replace("\\", "/").rstrip("/")
        if full.lower() != content.lower() and not full.lower().startswith(content.lower() + "/"):
            raise ValueError("Choose a folder inside this project's Content folder.")
        folder = "/Game" + full[len(content):]
    if " " in folder:
        raise ValueError(f"Folder names cannot contain spaces: {folder}")
    return folder


def preview(json_file):
    try:
        found = importer.preview(_json_file(json_file))
        groups = {}
        for name, kind in found:
            groups.setdefault(kind, []).append(name)
        lines = [f"Found {len(found)} materials"]
        for kind, names in groups.items():
            lines += ["", f"{kind.upper()} ({len(names)})"] + [f"  {n}" for n in names]
        return "\n".join(lines)
    except Exception as error:
        return f"ERROR: {error}"


def run_import(json_file, output_folder="", update_existing=True):
    try:
        result = importer.import_materials(
            _json_file(json_file),
            update_existing=bool(update_existing),
            destination=_game_folder(output_folder))
        if result["assets"]:
            unreal.EditorAssetLibrary.sync_browser_to_objects(result["assets"])
        lines = [f"{key.capitalize()}: {result[key]}"
                 for key in ("created", "updated", "skipped", "failed")]
        return "\n".join(lines + ([""] + result["messages"] if result["messages"] else []))
    except Exception as error:
        return f"ERROR: {error}"
