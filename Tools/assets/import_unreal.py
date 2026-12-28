"""Matériaux et objets vers /Game, par Scripts/import-assets.ps1.

Reprenable : seul ce qui manque est importé. Un maillage devient /Game/Props/<Nom>, un matériau /Game/Materials/<Nom>.
"""
import hashlib
import inspect
import json
import re
import sys
from pathlib import Path

import unreal

HERE = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())) / "Tools" / "assets"
sys.path.insert(0, str(HERE))
from packs import packs  # noqa: E402

SOURCES = HERE.parents[1] / "Saved" / "Assets"
CONTENT = HERE.parents[1] / "Content"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
graph = unreal.MaterialEditingLibrary
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def import_file(file, folder, name=""):
    task = unreal.AssetImportTask()
    task.set_editor_properties({"filename": str(file), "destination_path": folder, "destination_name": name,
                                "automated": True, "replace_existing": True, "save": True})
    tools.import_asset_tasks([task])
    return [assets.load_asset(path) for path in task.get_editor_property("imported_object_paths")]


def texture(folder, role, renew=False):
    path = f"/Game/Materials/Textures/{folder.name}_{role}"
    if renew or not assets.does_asset_exist(path):
        result = import_file(next(folder.glob(f"{role}.*")), "/Game/Materials/Textures", f"{folder.name}_{role}")[0]
        kinds = {"normal": unreal.TextureCompressionSettings.TC_NORMALMAP, "arm": unreal.TextureCompressionSettings.TC_MASKS, "alpha": unreal.TextureCompressionSettings.TC_MASKS}
        if role in kinds:
            result.set_editor_properties({"compression_settings": kinds[role], "srgb": False})
        assets.save_loaded_asset(result)
    return assets.load_asset(path)


def create(name, kind, factory):
    path = f"/Game/Materials/{name}"
    return assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(name, "/Game/Materials", kind, factory)


def drawing(material):
    """Outils de tracé d'un graphe de matériau, vidé au préalable."""
    graph.delete_all_material_expressions(material)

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

    return add, link, scalar, blend


def shareable(material):
    material.set_editor_property("used_with_instanced_static_meshes", True)
    material.set_editor_property("used_with_nanite", True)
    graph.recompile_material(material)
    assets.save_loaded_asset(material)
    return material


def car_master():
    """M_Car : les panneaux générés en vert vif prennent la peinture du joueur, nuances comprises ; "Cover" peint tout (jantes)."""
    material = create("M_Car", unreal.Material, unreal.MaterialFactoryNew())
    add, link, scalar, _ = drawing(material)
    output, sampler = unreal.MaterialProperty, unreal.MaterialSamplerType
    images = {"color": ("/Engine/EngineResources/WhiteSquareTexture", sampler.SAMPLERTYPE_COLOR),
              "arm": (None, sampler.SAMPLERTYPE_MASKS),
              "normal": ("/Engine/EngineMaterials/FlatNormal", sampler.SAMPLERTYPE_NORMAL)}
    color, arm, normal = (add(unreal.MaterialExpressionTextureSampleParameter2D, -900, 300 * i, parameter_name=role, texture=assets.load_asset(path) if path else texture(SOURCES / "textures" / "white_stucco", role), sampler_type=kind)
                          for i, (role, (path, kind)) in enumerate(images.items()))
    vectors = [add(unreal.MaterialExpressionVectorParameter, -900, -600 + 200 * i, parameter_name=name, default_value=unreal.LinearColor(1, 1, 1, 1))
               for i, name in enumerate(("Tint", "Paint"))]
    values = [scalar(name, -600, 100 * i, value) for i, (name, value) in enumerate((("Cover", 0), ("Plain", 0), ("Rough", 1), ("Metal", 0), ("PaintRoughness", 0.25), ("PaintMetallic", 0)))]
    sources = dict(zip(("Tint", "Paint", "Cover", "Plain", "Rough", "Metal", "PaintRoughness", "PaintMetallic"), vectors + values), Color=color, Arm=arm)

    def custom(y, kind, code):
        inputs = [name for name in sources if re.search(rf"\b{name}\b", KEY + code)]
        pins = [unreal.CustomInput() for _ in inputs]
        for pin, name in zip(pins, inputs):
            pin.set_editor_property("input_name", name)
        node = add(unreal.MaterialExpressionCustom, -200, y, code=KEY + code, output_type=kind, inputs=pins)
        for name in inputs:
            link(sources[name], node, name, "RGB" if sources[name] in (color, arm) else "")
        return node

    KEY = "float Rest = max(Color.r, Color.b); float Key = max(Cover, smoothstep(0.35, 0.65, (Color.g - Rest) / max(Color.g, 0.02)));\n"
    single, triple = unreal.CustomMaterialOutputType.CMOT_FLOAT1, unreal.CustomMaterialOutputType.CMOT_FLOAT3
    # Vernis sur la peinture, sauf mate : le reflet net par-dessus la couleur d'une vraie carrosserie. Python n'expose ses entrées que par ce nœud.
    material.set_editor_properties({"shading_model": unreal.MaterialShadingModel.MSM_CLEAR_COAT, "use_material_attributes": True})
    sheet = add(unreal.MaterialExpressionMakeMaterialAttributes, 200, 0)
    graph.connect_material_property(sheet, "", output.MP_MATERIAL_ATTRIBUTES)
    # Hors peinture, le reflet vert des bords est ramené au neutre.
    link(custom(-400, triple, "float Shade = lerp(clamp(Color.g / 0.4, 0.4, 1.1), 1, Cover);\n"
        "return lerp(float3(Color.r, min(Color.g, lerp(Color.g, Rest, saturate(Key * 4))), Color.b) * Tint.rgb, Paint.rgb * Shade, Key);"), sheet, "BaseColor")
    link(custom(0, single, "return lerp(lerp(Arm.g, Rough, Plain), PaintRoughness, Key);"), sheet, "Roughness")
    link(custom(200, single, "return lerp(lerp(Arm.b, Metal, Plain), PaintMetallic, Key);"), sheet, "Metallic")
    link(custom(400, single, "return Key * saturate(1.5 - 2 * PaintRoughness);"), sheet, "ClearCoat")
    link(custom(600, single, "return 0.04 + 0 * Key;"), sheet, "ClearCoatRoughness")
    link(normal, sheet, "Normal", "RGB")
    # Bras de suspension : la seconde couche d'UV donne la part suivie (u) et la roue (v) ; APVCar::PlaceWheels fournit les quatre débattements.
    rise = add(unreal.MaterialExpressionVectorParameter, -900, 1200, parameter_name="Travel", use_custom_primitive_data=True, primitive_data_index=0, default_value=unreal.LinearColor(0, 0, 0, 0))
    pins = [unreal.CustomInput() for _ in range(3)]
    for pin, name in zip(pins, ("Travel", "Last", "Follow")):
        pin.set_editor_property("input_name", name)
    bend = add(unreal.MaterialExpressionCustom, -500, 1200, output_type=triple, inputs=pins,
               code="float4 Rise = float4(Travel, Last); return float3(0, 0, Follow.x * Rise[clamp(int(Follow.y + 0.5), 0, 3)]);")
    link(rise, bend, "Travel")
    link(rise, bend, "Last", "A")
    link(add(unreal.MaterialExpressionTextureCoordinate, -900, 1450, coordinate_index=1), bend, "Follow")
    turn = add(unreal.MaterialExpressionTransform, -200, 1200, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
               transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    link(bend, turn, "")
    link(turn, sheet, "WorldPositionOffset")
    return shareable(material)


def master(name, panel):
    """M_World projette selon les axes du monde : murs et sols, de simples blocs, n'ont pas besoin d'UV.
    M_Panel étale son image sur chaque face : affiches, rayonnages, façades, écrans."""
    material = create(name, unreal.Material, unreal.MaterialFactoryNew())
    folder = SOURCES / "textures" / "white_stucco"
    output, sampler = unreal.MaterialProperty, unreal.MaterialSamplerType

    add, link, scalar, blend = drawing(material)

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
        # La projection ignore le sens de la face : sans ce renvoi, un plafond est éclairé par le ciel au-dessus de lui.
        pins = [unreal.CustomInput() for _ in "NV"]
        for pin, label in zip(pins, "NV"):
            pin.set_editor_property("input_name", label)
        facing = add(unreal.MaterialExpressionCustom, -200, 500, code="return N - 2 * min(dot(N, V), 0) * V;", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, inputs=pins)
        link(normal, facing, "N", "XYZ Texture")
        link(add(unreal.MaterialExpressionVertexNormalWS, -500, 700), facing, "V")
        graph.connect_material_property(facing, "", output.MP_NORMAL)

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
    return shareable(material)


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


def surface(file, path):
    """Une surface à collision exacte : les roues touchent chaque triangle."""
    parts = import_file(file, f"/Game/Surfaces/Parts/{file.stem}")
    assets.rename_loaded_asset(next(part for part in parts if isinstance(part, unreal.StaticMesh)), path)
    mesh = assets.load_asset(path)
    mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    # Les roues touchent le maillage de repli : simplifié d'office à 5 % des triangles, il met des marches là où l'œil voit une pente.
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_properties({"fallback_target": unreal.NaniteFallbackTarget.PERCENT_TRIANGLES, "fallback_percent_triangles": 1.0, "fallback_relative_error": 0.0})
    meshes.set_nanite_settings(mesh, nanite, True)
    bounds = mesh.get_bounding_box()
    unreal.log(f"PV surface {file.stem} {[round(v) for v in (bounds.max - bounds.min).to_tuple()]} cm, {mesh.get_num_triangles(0)} triangles")
    return mesh


def surfaces():
    """Pistes, routes et reliefs de Tools/circuits/mesh.py : réimportés quand le fichier ou `surface` changent, retirés avec leur fichier."""
    recipe = inspect.getsource(surface).encode()
    files = sorted((SOURCES / "surfaces").glob("*.glb"))
    for path in assets.list_assets("/Game/Surfaces", recursive=False):
        if path.rsplit(".", 1)[-1] not in {file.stem for file in files}:
            assets.delete_asset(path)
            unreal.log(f"PV surface retirée {path}")
    for file in files:
        path = f"/Game/Surfaces/{file.stem}"
        mark = hashlib.sha1(recipe + file.read_bytes()).hexdigest()
        if assets.does_asset_exist(path):
            if assets.get_metadata_tag(assets.load_asset(path), "PVSource") == mark:
                continue
            assets.delete_asset(path)
        mesh = surface(file, path)
        assets.set_metadata_tag(mesh, "PVSource", mark)
        assets.save_loaded_asset(mesh)


def cutout(label, foliage):
    """Instance de M_Cutout pour une matière découpée : Nanite refuse celles que l'import tire du glTF."""
    output, sampler = unreal.MaterialProperty, unreal.MaterialSamplerType
    folder = SOURCES / "textures" / label
    parent = f"/Game/Materials/M_Cutout{'_Leaf' if foliage else ''}"
    if not assets.does_asset_exist(parent):
        material = create(parent.rsplit("/", 1)[-1], unreal.Material, unreal.MaterialFactoryNew())
        add, link, scalar, _ = drawing(material)
        material.set_editor_properties({"two_sided": True, "blend_mode": unreal.BlendMode.BLEND_MASKED, "opacity_mask_clip_value": 0.35})
        color, arm, normal, alpha = (
            add(unreal.MaterialExpressionTextureSampleParameter2D, -700, 300 * i, parameter_name=role, texture=texture(folder if role == "alpha" else SOURCES / "textures" / "white_stucco", role), sampler_type=kind)
            for i, (role, kind) in enumerate((("color", sampler.SAMPLERTYPE_COLOR), ("arm", sampler.SAMPLERTYPE_MASKS), ("normal", sampler.SAMPLERTYPE_NORMAL), ("alpha", sampler.SAMPLERTYPE_MASKS))))
        for node, pin, target in ((color, "RGB", output.MP_BASE_COLOR), (arm, "R", output.MP_AMBIENT_OCCLUSION), (arm, "G", output.MP_ROUGHNESS),
                                  (normal, "RGB", output.MP_NORMAL), (alpha, "R", output.MP_OPACITY_MASK)):
            graph.connect_material_property(node, pin, target)
        if foliage:
            material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
            through = add(unreal.MaterialExpressionMultiply, -300, -200)
            link(color, through, "A", "RGB")
            link(scalar("Through", -500, -200, 0.6), through, "B")
            graph.connect_material_property(through, "", output.MP_SUBSURFACE_COLOR)
        shareable(material)
    instance = create(label, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    graph.set_material_instance_parent(instance, assets.load_asset(parent))
    for role in ("color", "arm", "normal", "alpha"):
        if any(folder.glob(f"{role}.*")):
            graph.set_material_instance_texture_parameter_value(instance, role, texture(folder, role))
    graph.update_material_instance(instance)
    assets.save_loaded_asset(instance)
    return instance


def props():
    described = json.loads((HERE / "props.json").read_text(encoding="utf-8"))
    for file in sorted((SOURCES / "ready").glob("*.glb")):
        name = file.stem
        path = f"/Game/Props/{name}"
        if assets.does_asset_exist(path):
            if (CONTENT / "Props" / f"{name}.uasset").stat().st_mtime > file.stat().st_mtime:
                continue
            assets.delete_asset(path)
        parts = import_file(file, f"/Game/Props/Parts/{name}")
        mesh = next((part for part in parts if isinstance(part, unreal.StaticMesh)), None)
        if not mesh:
            unreal.log_error(f"PV sans maillage : {name}")
            continue
        assets.rename_loaded_asset(mesh, path)
        mesh = assets.load_asset(path)
        meshes.remove_collisions(mesh)
        foliage = described.get(name, {}).get("foliage", False)
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            label = str(slot.get_editor_property("material_slot_name"))
            if label.startswith("Cut_"):
                mesh.set_material(index, cutout(label, foliage))
        if not foliage:
            meshes.set_convex_decomposition_collisions(mesh, 14, 24, 100000)
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.enabled = True
        if foliage:
            nanite.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
        meshes.set_nanite_settings(mesh, nanite, True)
        assets.save_loaded_asset(mesh)
        bounds = mesh.get_bounding_box()
        unreal.log(f"PV objet {name} {[round(v) for v in (bounds.max - bounds.min).to_tuple()]} cm")
    assets.save_directory("/Game/Props", only_if_is_dirty=True, recursive=True)


def pack_props():
    """Objets de packs.json qu'un circuit emploie : la copie garde les matières du pack, reçoit Nanite et les collisions qui lui manquent."""
    used = {piece["mesh"] for file in (CONTENT / "Circuits").glob("*.json") for piece in json.loads(file.read_text(encoding="utf-8"))["pieces"]}
    for name, (source, _) in packs().items():
        path, origin = f"/Game/Props/{name}", f"/Game/{source}"
        if name not in used or assets.does_asset_exist(path):
            continue
        mesh = assets.duplicate_asset(origin, path) if assets.does_asset_exist(origin) else None
        if not isinstance(mesh, unreal.StaticMesh):
            unreal.log_error(f"PV sans maillage : {origin}")
            continue
        exact = mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag") == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        if not exact and not meshes.get_simple_collision_count(mesh) + meshes.get_convex_collision_count(mesh):
            meshes.set_convex_decomposition_collisions(mesh, 14, 24, 100000)
        looks = [slot.get_editor_property("material_interface") for slot in mesh.get_editor_property("static_materials")]
        nanite = mesh.get_editor_property("nanite_settings")
        if not nanite.enabled and all(look and look.get_blend_mode() in (unreal.BlendMode.BLEND_OPAQUE, unreal.BlendMode.BLEND_MASKED) for look in looks):
            nanite.enabled = True
            meshes.set_nanite_settings(mesh, nanite, True)
        assets.save_loaded_asset(mesh)
        unreal.log(f"PV objet {name}")


def cars():
    """Carrosseries et roues de Tools/cars vers /Game/Cars, réimportées quand le modèle change ; l'origine reste celle des essieux."""
    trims = json.loads((HERE.parent / "cars" / "trim.json").read_text(encoding="utf-8"))
    recipe = (HERE / "import_unreal.py").read_bytes() + json.dumps(trims).encode()
    parent = None
    for file in sorted((SOURCES / "ready_cars").glob("*.glb")):
        path = f"/Game/Cars/{file.stem}"
        mark = hashlib.sha1(SURFACE_RECIPE + file.read_bytes()).hexdigest()
        if assets.does_asset_exist(path):
            if assets.get_metadata_tag(assets.load_asset(path), "PVSource") == mark:
                continue
            assets.delete_asset(path)
        parent = parent or car_master()
        parts = import_file(file, f"/Game/Cars/Parts/{file.stem}")
        assets.rename_loaded_asset(next(part for part in parts if isinstance(part, unreal.StaticMesh)), path)
        mesh = assets.load_asset(path)
        # Les livrées portent des lignes d'un pixel sur 2048 : les coordonnées de texture à demi-précision les font onduler.
        build = meshes.get_lod_build_settings(mesh, 0)
        build.set_editor_property("use_full_precision_u_vs", True)
        meshes.set_lod_build_settings(mesh, 0, build)
        folder = SOURCES / "textures" / file.stem
        for index, slot in enumerate(mesh.get_editor_property("static_materials")):
            label = str(slot.get_editor_property("material_slot_name"))
            trim = trims.get(next((key for key in trims if label.startswith(key)), ""), {})
            name = f"Car_{label if trim else file.stem}"
            instance = create(name, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            graph.set_material_instance_parent(instance, parent)
            for role in () if trim else ("color", "arm", "normal"):
                if any(folder.glob(f"{role}.*")):
                    graph.set_material_instance_texture_parameter_value(instance, role, texture(folder, role, renew=True))
            graph.set_material_instance_scalar_parameter_value(instance, "Plain", 1 if trim else 0)
            for key in ("cover", "rough", "metal") if trim else ():
                graph.set_material_instance_scalar_parameter_value(instance, key.capitalize(), trim[key])
            graph.set_material_instance_vector_parameter_value(instance, "Tint", unreal.LinearColor(*trim.get("tint", (1, 1, 1)), 1))
            graph.update_material_instance(instance)
            assets.save_loaded_asset(instance)
            mesh.set_material(index, instance)
        assets.set_metadata_tag(mesh, "PVSource", mark)
        assets.save_loaded_asset(mesh)
        bounds = mesh.get_bounding_box()
        unreal.log(f"PV voiture {file.stem} {[round(v, 1) for v in (bounds.max - bounds.min).to_tuple()]} cm")


def sounds():
    manifest = json.loads((HERE / "sounds.json").read_text(encoding="utf-8"))
    for file in sorted((SOURCES / "sounds").glob("*.wav")):
        if not assets.does_asset_exist(f"/Game/Sounds/{file.stem}"):
            wave = import_file(file, "/Game/Sounds")[0]
            wave.set_editor_property("looping", manifest[file.stem].get("loop", False))
            assets.save_loaded_asset(wave)
            unreal.log(f"PV son {file.stem}")


def owned(material, known={}):
    """Matière telle que le jeu peut l'afficher : racine dans /Game, marquée pour Nanite et les instances ; sans cela il montre la matière par défaut.
    Les racines des glTF appartiennent au moteur, qu'on ne modifie pas : elles sont copiées une fois dans /Game/Materials/Shared."""
    path = material.get_path_name().split(".")[0]
    if path not in known:
        mine = material
        if not path.startswith("/Game/"):
            copy = f"/Game/Materials/Shared/{material.get_name()}"
            mine = assets.load_asset(copy) if assets.does_asset_exist(copy) else assets.duplicate_asset(path, copy)
            assets.save_loaded_asset(mine)
        known[path] = mine
        if isinstance(mine, unreal.MaterialInstanceConstant):
            parent = mine.get_editor_property("parent")
            if parent and owned(parent) != parent:
                graph.set_material_instance_parent(mine, owned(parent))
                graph.update_material_instance(mine)
                assets.save_loaded_asset(mine)
        elif isinstance(mine, unreal.Material) and not (mine.get_editor_property("used_with_nanite") and mine.get_editor_property("used_with_instanced_static_meshes")):
            unreal.log(f"PV matiere marquee {mine.get_path_name()}")
            shareable(mine)
    return known[path]


def finish():
    """Matières affichables, et dimensions réelles des objets dont Tools/circuits se sert pour vérifier que la piste est dégagée."""
    found = json.loads((HERE / "sizes.json").read_text(encoding="utf-8"))
    for path in assets.list_assets("/Game/Props", recursive=False):
        mesh = assets.load_asset(path)
        if isinstance(mesh, unreal.StaticMesh):
            for index, slot in enumerate(mesh.get_editor_property("static_materials")):
                material = slot.get_editor_property("material_interface")
                if material and owned(material) != material:
                    mesh.set_material(index, owned(material))
            assets.save_loaded_asset(mesh)
            bounds = mesh.get_bounding_box()
            found[mesh.get_name()] = [round(v, 1) for v in (bounds.max - bounds.min).to_tuple()]
    (HERE / "sizes.json").write_text(json.dumps(dict(sorted(found.items())), separators=(",", ":")).replace("],", "],\n") + "\n", encoding="utf-8")


materials()
props()
pack_props()
cars()
surfaces()
sounds()
finish()
