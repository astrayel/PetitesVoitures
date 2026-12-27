"""Modèles de cars.BASES, des packs Fab installés vers Saved/Assets/fabcars : à lancer dans l'éditeur (Scripts/import-assets.ps1 -Extract).

Un .fbx par maillage ; slots.json donne le nom d'emplacement de chaque matière ; <matière>/<rôle>.png pour les peintures dessinées dans une texture.
"""
import json
import sys
from pathlib import Path

import unreal

ROOT = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
sys.path.insert(0, str(ROOT / "Tools" / "cars"))
import cars  # noqa: E402

TARGET = ROOT / "Saved" / "Assets" / "fabcars"
ROLES = {"Diffuse": "color", "ORM": "arm", "Normal": "normal"}
TARGET.mkdir(parents=True, exist_ok=True)


def save(item, file, exporter, options=None):
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        task = unreal.AssetExportTask()
        task.set_editor_properties({"object": item, "filename": str(file), "automated": True, "prompt": False, "replace_identical": True, "exporter": exporter, "options": options})
        unreal.log(f"PV base {file.name} {unreal.Exporter.run_asset_export_task(task)}")


options = unreal.FbxExportOption()
options.set_editor_properties({"collision": False, "level_of_detail": False})
slots = {}
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
registry = unreal.AssetRegistryHelpers.get_asset_registry()
for base in cars.BASES.values():
    for path in base.get("meshes", []) + base.get("wheels", []):
        mesh = unreal.EditorAssetLibrary.load_asset(f"/Game/{path}")
        if not isinstance(mesh, unreal.StaticMesh):
            unreal.log_error(f"PV sans maillage : {path}")
            continue
        # L'export prend le maillage affiché : sous Nanite, un repli simplifié et troué. L'original revient, sans rien enregistrer dans le pack.
        nanite = mesh.get_editor_property("nanite_settings")
        if nanite.enabled:
            nanite.enabled = False
            meshes.set_nanite_settings(mesh, nanite, True)
        save(mesh, TARGET / f"{mesh.get_name()}.fbx", unreal.StaticMeshExporterFBX(), options)
        for slot in mesh.get_editor_property("static_materials"):
            material = slot.get_editor_property("material_interface")
            label = str(slot.get_editor_property("material_slot_name"))
            if not material:
                continue
            slots[material.get_name()] = label
            if base.get("skin") and base["skin"] in label:
                # Sans rendu, un matériau ne sait pas dire ses textures : l'inventaire du projet les connaît.
                for package in registry.get_dependencies(material.get_outermost().get_name(), unreal.AssetRegistryDependencyOptions()) or []:
                    role = next((ROLES[key] for key in ROLES if key in str(package)), None)
                    if role and str(package).startswith("/Game/"):
                        save(unreal.EditorAssetLibrary.load_asset(str(package)), TARGET / material.get_name() / f"{role}.png", unreal.TextureExporterPNG())
(TARGET / "slots.json").write_text(json.dumps(slots, indent="\t"))
unreal.log("PV bases extraites")
