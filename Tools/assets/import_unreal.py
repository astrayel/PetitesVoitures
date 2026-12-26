"""Matériaux et objets vers /Game, par Scripts/import-assets.ps1.

Reprenable : seul ce qui manque est importé. Un maillage devient /Game/Props/<Nom>, un matériau /Game/Materials/<Nom>.
"""
import hashlib
import json
from pathlib import Path

import unreal

HERE = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())) / "Tools" / "assets"
SOURCES = HERE.parents[1] / "Saved" / "Assets"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
graph = unreal.MaterialEditingLibrary


def import_file(file, folder, name=""):
    task = unreal.AssetImportTask()
    task.set_editor_properties({"filename": str(file), "destination_path": folder, "destination_name": name,
                                "automated": True, "replace_existing": True, "save": True})
    tools.import_asset_tasks([task])
    return [assets.load_asset(path) for path in task.get_editor_property("imported_object_paths")]


def texture(folder, role):
    path = f"/Game/Materials/Textures/{folder.name}_{role}"
    if not assets.does_asset_exist(path):
        result = import_file(next(folder.glob(f"{role}.*")), "/Game/Materials/Textures", f"{folder.name}_{role}")[0]
        kinds = {"normal": unreal.TextureCompressionSettings.TC_NORMALMAP, "arm": unreal.TextureCompressionSettings.TC_MASKS}
        if role in kinds:
            result.set_editor_properties({"compression_settings": kinds[role], "srgb": False})
        assets.save_loaded_asset(result)
    return assets.load_asset(path)


def create(name, kind, factory):
    path = f"/Game/Materials/{name}"
    return assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name, "/Game/Materials", kind, factory)


def master(name, panel):
    """M_World projette selon les axes du monde : murs et sols, de simples blocs, n'ont pas besoin d'UV.
    M_Panel étale son image sur chaque face : affiches, rayonnages, façades, écrans."""
    material = create(name, unreal.Material, unreal.MaterialFactoryNew())
    graph.delete_all_material_expressions(material)
    folder = SOURCES / "textures" / "white_stucco"
    output, sampler = unreal.MaterialProperty, unreal.MaterialSamplerType

    def add(kind, x, y, **properties):
        node = graph.create_material_expression(material, kind, x, y)
        for key, value in properties.items():
            node.set_editor_property(key, value)
        return node

    def link(source, target, pin, output=""):
        graph.connect_material_expressions(source, output, target, pin)

    def scalar(name, x, y, value=0.0):
        return add(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=value)

    def blend(a, b, alpha, x, y):
        node = add(unreal.MaterialExpressionLinearInterpolate, x, y)
        for source, pin in ((a, "A"), (b, "B"), (alpha, "Alpha")):
            link(source, node, pin)
        return node

    if panel:
        place = add(unreal.MaterialExpressionTextureCoordinate, -1100, -400)
        axes = [scalar(f"Repeat{axis}", -1300, -300 + 100 * i, 1.0) for i, axis in enumerate("XY")]
        repeat = add(unreal.MaterialExpressionAppendVector, -1100, -250)
        scaled = add(unreal.MaterialExpressionMultiply, -950, -400)
        for source, target, pin in ((axes[0], repeat, "A"), (axes[1], repeat, "B"), (place, scaled, "A"), (repeat, scaled, "B")):
            link(source, target, pin)
        color = add(unreal.MaterialExpressionTextureSampleParameter2D, -700, -400, parameter_name="color", texture=texture(folder, "color"))
        link(scaled, color, "UVs")
        color_pin, rough, metal = "RGB", add(unreal.MaterialExpressionConstant, -200, 200, r=0.6), add(unreal.MaterialExpressionConstant, -200, 300, r=0.0)
    else:
        size = scalar("Size", -1100, 0, 100.0)
        pair, vector = (add(unreal.MaterialExpressionAppendVector, x, 0) for x in (-1000, -900))
        for target, a in ((pair, size), (vector, pair)):
            link(a, target, "A")
            link(size, target, "B")

        def project(role, y, function, kind):
            source = add(unreal.MaterialExpressionTextureObjectParameter, -900, y, parameter_name=role, texture=texture(folder, role), sampler_type=kind)
            call = add(unreal.MaterialExpressionMaterialFunctionCall, -600, y)
            call.set_material_function(unreal.load_object(None, f"/Engine/Functions/Engine_MaterialFunctions01/Texturing/{function}.{function}"))
            link(source, call, "TextureObject")
            link(vector, call, "TextureSize")
            return call

        color, color_pin = project("color", -400, "WorldAlignedTexture", sampler.SAMPLERTYPE_COLOR), "XYZ Texture"
        arm = project("arm", 100, "WorldAlignedTexture", sampler.SAMPLERTYPE_MASKS)
        occlusion, rough, metal = (add(unreal.MaterialExpressionComponentMask, -200, 100 + 100 * i, r=i == 0, g=i == 1, b=i == 2, a=False) for i in range(3))
        for mask in (occlusion, rough, metal):
            link(arm, mask, "", "XYZ Texture")
        graph.connect_material_property(occlusion, "", output.MP_AMBIENT_OCCLUSION)
        normal = project("normal", 500, "WorldAlignedNormal", sampler.SAMPLERTYPE_NORMAL)
        material.set_editor_property("tangent_space_normal", False)
        graph.connect_material_property(normal, "XYZ Texture", output.MP_NORMAL)

    tint = add(unreal.MaterialExpressionVectorParameter, -600, -600, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1))
    tinted = add(unreal.MaterialExpressionMultiply, -200, -400)
    link(color, tinted, "A", color_pin)
    link(tint, tinted, "B")
    # Paint : part de peinture unie par-dessus la texture ; 0 laisse la texture teintée.
    painted = blend(tinted, tint, scalar("Paint", -200, -600), 0, -400)
    graph.connect_material_property(painted, "", output.MP_BASE_COLOR)
    glow = add(unreal.MaterialExpressionMultiply, 200, -500)
    link(painted, glow, "A")
    link(scalar("Glow", 0, -600), glow, "B")
    graph.connect_material_property(glow, "", output.MP_EMISSIVE_COLOR)
    # Gloss : 1 donne une surface polie, vitre ou carrosserie ; Metal s'ajoute à la texture.
    graph.connect_material_property(blend(rough, add(unreal.MaterialExpressionConstant, 0, 250, r=0.06), scalar("Gloss", 0, 320), 200, 200), "", output.MP_ROUGHNESS)
    graph.connect_material_property(blend(metal, add(unreal.MaterialExpressionConstant, 0, 450, r=1.0), scalar("Metal", 0, 520), 200, 400), "", output.MP_METALLIC)
    material.set_editor_property("used_with_instanced_static_meshes", True)
    material.set_editor_property("used_with_nanite", True)
    graph.recompile_material(material)
    assets.save_loaded_asset(material)
    return material


def materials():
    """Refaits seulement quand la description ou ce script changent."""
    parents = {}
    recipe = hashlib.sha1((HERE / "import_unreal.py").read_bytes()).hexdigest()
    for name, entry in json.loads((HERE / "materials.json").read_text(encoding="utf-8")).items():
        folder = SOURCES / "textures" / entry.get("polyhaven", name)
        if not any(folder.glob("color.*")):
            continue
        mark = hashlib.sha1((recipe + json.dumps(entry)).encode()).hexdigest()
        path = f"/Game/Materials/{name}"
        if assets.does_asset_exist(path) and assets.get_metadata_tag(assets.load_asset(path), "PVSource") == mark:
            continue
        panel = entry.get("panel", False)
        if panel not in parents:
            parents[panel] = master("M_Panel" if panel else "M_World", panel)
        instance = create(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        graph.set_material_instance_parent(instance, parents[panel])
        relief = folder if "polyhaven" in entry else SOURCES / "textures" / entry.get("relief", "white_stucco")
        for role, source in (("color", folder),) if panel else (("color", folder), ("arm", relief), ("normal", relief)):
            graph.set_material_instance_texture_parameter_value(instance, role, texture(source, role))
        values = {"Paint": entry.get("paint", 0), "Gloss": entry.get("gloss", 0), "Metal": entry.get("metal", 0), "Glow": entry.get("glow", 0)}
        values.update(zip(("RepeatX", "RepeatY"), entry.get("repeat", (1, 1))) if panel else {"Size": entry["size"]}.items())
        for key, value in values.items():
            graph.set_material_instance_scalar_parameter_value(instance, key, value)
        graph.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*entry.get("tint", (1, 1, 1)), 1))
        graph.update_material_instance(instance)
        assets.set_metadata_tag(instance, "PVSource", mark)
        assets.save_loaded_asset(instance)
        unreal.log(f"PV materiau {name}")


def surfaces():
    """Pistes, routes et reliefs de Tools/circuits/mesh.py : collision exacte, réimportés quand le fichier change."""
    for file in sorted((SOURCES / "surfaces").glob("*.glb")):
        path = f"/Game/Surfaces/{file.stem}"
        mark = hashlib.sha1(file.read_bytes()).hexdigest()
        if assets.does_asset_exist(path):
            if assets.get_metadata_tag(assets.load_asset(path), "PVSource") == mark:
                continue
            assets.delete_asset(path)
        parts = import_file(file, f"/Game/Surfaces/Parts/{file.stem}")
        assets.rename_loaded_asset(next(part for part in parts if isinstance(part, unreal.StaticMesh)), path)
        mesh = assets.load_asset(path)
        mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assets.set_metadata_tag(mesh, "PVSource", mark)
        assets.save_loaded_asset(mesh)
        bounds = mesh.get_bounding_box()
        unreal.log(f"PV surface {file.stem} {[round(v) for v in (bounds.max - bounds.min).to_tuple()]} cm")


def props():
    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    described = json.loads((HERE / "props.json").read_text(encoding="utf-8"))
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
        if not described.get(name, {}).get("foliage"):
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




def sizes():
    """Dimensions réelles des objets, dont Tools/circuits se sert pour vérifier que la piste est dégagée."""
    found = {}
    for path in assets.list_assets("/Game/Props", recursive=False):
        mesh = assets.load_asset(path)
        if isinstance(mesh, unreal.StaticMesh):
            bounds = mesh.get_bounding_box()
            found[mesh.get_name()] = [round(v, 1) for v in (bounds.max - bounds.min).to_tuple()]
    (HERE / "sizes.json").write_text(json.dumps(dict(sorted(found.items())), separators=(",", ":")).replace("],", "],\n") + "\n", encoding="utf-8")


materials()
props()
surfaces()
sounds()
sizes()
