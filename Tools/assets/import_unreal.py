"""Matériaux et objets vers /Game, par Scripts/import-assets.ps1.

Reprenable : seul ce qui manque est importé. Un maillage devient /Game/Props/<Nom>, un matériau /Game/Materials/<Nom>.
"""
import json
from pathlib import Path

import unreal

HERE = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())) / "Tools" / "assets"
SOURCES = HERE.parents[1] / "Saved" / "Assets"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
graph = unreal.MaterialEditingLibrary
MASTER = "/Game/Materials/M_World"


def import_file(file, folder, name=""):
    task = unreal.AssetImportTask()
    task.set_editor_properties({"filename": str(file), "destination_path": folder, "destination_name": name,
                                "automated": True, "replace_existing": True, "save": True})
    tools.import_asset_tasks([task])
    return [assets.load_asset(path) for path in task.get_editor_property("imported_object_paths")]


def texture(folder, role):
    path = f"/Game/Materials/Textures/{folder.name}_{role}"
    if not assets.does_asset_exist(path):
        result = import_file(folder / f"{role}.jpg", "/Game/Materials/Textures", f"{folder.name}_{role}")[0]
        kinds = {"normal": unreal.TextureCompressionSettings.TC_NORMALMAP, "arm": unreal.TextureCompressionSettings.TC_MASKS}
        if role in kinds:
            result.set_editor_properties({"compression_settings": kinds[role], "srgb": False})
        assets.save_loaded_asset(result)
    return assets.load_asset(path)


def master():
    """Projection selon les axes du monde : les murs et sols, de simples blocs, n'ont pas besoin d'UV."""
    material = assets.load_asset(MASTER) if assets.does_asset_exist(MASTER) else tools.create_asset("M_World", "/Game/Materials", unreal.Material, unreal.MaterialFactoryNew())
    graph.delete_all_material_expressions(material)
    folder = next((SOURCES / "textures").iterdir())

    def add(kind, x, y, **properties):
        node = graph.create_material_expression(material, kind, x, y)
        for key, value in properties.items():
            node.set_editor_property(key, value)
        return node

    size = add(unreal.MaterialExpressionScalarParameter, -1100, 0, parameter_name="Size", default_value=100.0)
    vector = add(unreal.MaterialExpressionAppendVector, -900, 0)
    pair = add(unreal.MaterialExpressionAppendVector, -1000, 0)
    for target, a, b in ((pair, size, size), (vector, pair, size)):
        graph.connect_material_expressions(a, "", target, "A")
        graph.connect_material_expressions(b, "", target, "B")

    def project(role, y, function, output, sampler):
        source = add(unreal.MaterialExpressionTextureObjectParameter, -900, y, parameter_name=role, texture=texture(folder, role), sampler_type=sampler)
        call = add(unreal.MaterialExpressionMaterialFunctionCall, -600, y)
        call.set_material_function(unreal.load_object(None, f"/Engine/Functions/Engine_MaterialFunctions01/Texturing/{function}.{function}"))
        graph.connect_material_expressions(source, "", call, "TextureObject")
        graph.connect_material_expressions(vector, "", call, "TextureSize")
        return call, output

    sampler = unreal.MaterialSamplerType
    color, xyz = project("color", -400, "WorldAlignedTexture", "XYZ Texture", sampler.SAMPLERTYPE_COLOR)
    tint = add(unreal.MaterialExpressionVectorParameter, -600, -600, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    tinted = add(unreal.MaterialExpressionMultiply, -200, -400)
    graph.connect_material_expressions(color, xyz, tinted, "A")
    graph.connect_material_expressions(tint, "", tinted, "B")
    # Paint : part de peinture unie par-dessus la texture ; 0 laisse la texture teintée.
    paint = add(unreal.MaterialExpressionScalarParameter, -200, -600, parameter_name="Paint", default_value=0.0)
    painted = add(unreal.MaterialExpressionLinearInterpolate, 0, -400)
    for source, pin in ((tinted, "A"), (tint, "B"), (paint, "Alpha")):
        graph.connect_material_expressions(source, "", painted, pin)
    graph.connect_material_property(painted, "", unreal.MaterialProperty.MP_BASE_COLOR)

    arm, xyz = project("arm", 100, "WorldAlignedTexture", "XYZ Texture", sampler.SAMPLERTYPE_MASKS)
    for index, (channel, target) in enumerate((("r", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION), ("g", unreal.MaterialProperty.MP_ROUGHNESS),
                                               ("b", unreal.MaterialProperty.MP_METALLIC))):
        mask = add(unreal.MaterialExpressionComponentMask, -200, 100 + index * 100, r=channel == "r", g=channel == "g", b=channel == "b", a=False)
        graph.connect_material_expressions(arm, xyz, mask, "")
        graph.connect_material_property(mask, "", target)

    normal, xyz = project("normal", 500, "WorldAlignedNormal", "XYZ Texture", sampler.SAMPLERTYPE_NORMAL)
    material.set_editor_property("tangent_space_normal", False)
    graph.connect_material_property(normal, xyz, unreal.MaterialProperty.MP_NORMAL)
    graph.recompile_material(material)
    assets.save_loaded_asset(material)
    return material


def materials():
    parent = master()
    for name, entry in json.loads((HERE / "materials.json").read_text(encoding="utf-8")).items():
        path = f"/Game/Materials/{name}"
        instance = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
            name, "/Game/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        graph.set_material_instance_parent(instance, parent)
        for role in ("color", "arm", "normal"):
            graph.set_material_instance_texture_parameter_value(instance, role, texture(SOURCES / "textures" / entry["polyhaven"], role))
        graph.set_material_instance_scalar_parameter_value(instance, "Size", entry["size"])
        graph.set_material_instance_scalar_parameter_value(instance, "Paint", entry.get("paint", 0))
        graph.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*entry.get("tint", (1, 1, 1)), 1))
        graph.update_material_instance(instance)
        assets.save_loaded_asset(instance)
        unreal.log(f"PV materiau {name}")


def props():
    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for file in sorted((SOURCES / "ready").glob("*.glb")):
        name = file.stem
        path = f"/Game/Props/{name}"
        if assets.does_asset_exist(path):
            continue
        parts = import_file(file, f"/Game/Props/Parts/{name}")
        mesh = next((part for part in parts if isinstance(part, unreal.StaticMesh)), None)
        if not mesh:
            unreal.log_error(f"PV sans maillage : {name}")
            continue
        assets.rename_loaded_asset(mesh, path)
        mesh = assets.load_asset(path)
        meshes.remove_collisions(mesh)
        meshes.set_convex_decomposition_collisions(mesh, 14, 24, 100000)
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.enabled = True
        meshes.set_nanite_settings(mesh, nanite, True)
        assets.save_loaded_asset(mesh)
        bounds = mesh.get_bounding_box()
        unreal.log(f"PV objet {name} {[round(v) for v in (bounds.max - bounds.min).to_tuple()]} cm")
    assets.save_directory("/Game/Props", only_if_is_dirty=True, recursive=True)


def sounds():
    manifest = json.loads((HERE / "sounds.json").read_text(encoding="utf-8"))
    for file in sorted((SOURCES / "sounds").glob("*.wav")):
        if not assets.does_asset_exist(f"/Game/Sounds/{file.stem}"):
            wave = import_file(file, "/Game/Sounds")[0]
            wave.set_editor_property("looping", manifest[file.stem].get("loop", False))
            assets.save_loaded_asset(wave)
            unreal.log(f"PV son {file.stem}")


materials()
props()
sounds()
