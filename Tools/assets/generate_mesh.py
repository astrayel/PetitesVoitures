"""Image -> objet 3D texturé (GLB, PBR) par Pixal3D/TRELLIS.2 dans ComfyUI.

    python generate_mesh.py chaise.png chaise.glb --faces 8000 --texture 2048
"""
import argparse
from pathlib import Path

from comfy_client import DEFAULT_SERVER, Graph, run, upload


def build_graph(image, prefix, faces, texture, resolution, seed):
    """Même chaîne que le modèle officiel « 3d_pixal3d_trellis2_image_to_model », sans les aperçus."""
    graph = Graph()
    node = graph.node

    def sample(model, stage, steps, cfg, scheduler="normal"):
        return node("KSampler", model=model(), seed=seed, steps=steps, cfg=cfg, sampler_name="euler", scheduler=scheduler,
                    positive=stage(0), negative=stage(1), latent_image=stage(2), denoise=1.0)

    source = node("LoadImage", image=image)
    remover = node("LoadBackgroundRemovalModel", bg_removal_name="birefnet.safetensors")
    mask = node("RemoveBackground", bg_removal_model=remover(), image=source(), resolution=1024)
    subject = node("ImageCropToMask", images=source(), masks=mask(), width=1024, height=1024, pad_factor=1.1, grow_mask=0, background="#000000")
    vision = node("CLIPVisionLoader", clip_name="dino_v3_L_naf_fp32.safetensors")
    # Une ouverture fixe penche et cisaille l'objet quand la photo a une autre focale : MoGe la mesure.
    geometry = node("MoGeInference", moge_model=node("LoadMoGeModel", model_name="moge_2_vitl_normal_fp16.safetensors")(), image=subject(),
                    resolution_level=9, fov_x_degrees=0.0, batch_size=1, force_projection=True, apply_mask=True, refine_steps=0)
    opening = node("MoGeGeometryToFOV", moge_geometry=geometry(), axis="horizontal", unit="degrees")
    condition = node("Pixal3DConditioning", clip_vision_model=vision(), image=subject(), camera_angle_x=opening())
    model = node("UNETLoader", unet_name="pixal3d_int8_convrot.safetensors", weight_dtype="default")
    shape_vae = node("VAELoader", vae_name="trellis_2_shape_vae_bf16.safetensors")
    texture_vae = node("VAELoader", vae_name="trellis_2_texture_vae_bf16.safetensors")

    structure_model = node("ModelSamplingSD3", shift=5.0, model=node("RescaleCFG", multiplier=0.7, model=node(
        "CFGOverride", model=model(), cfg=1.0, start_percent=0.667, end_percent=1.0)())())
    shape_model = node("RescaleCFG", multiplier=0.5, model=node(
        "CFGOverride", model=model(), cfg=1.0, start_percent=0.769, end_percent=1.0)())

    empty = node("EmptyTrellis2LatentStructure", batch_size=1)
    structure = sample(structure_model, lambda i: empty() if i == 2 else condition(i), 12, 7.5)
    voxel = node("VaeDecodeStructureTrellis2", samples=structure(), vae=shape_vae(), resolution="32")
    coarse_stage = node("Trellis2ShapeStage", positive=condition(0), negative=condition(1), voxel=voxel())
    coarse = sample(shape_model, coarse_stage, 20, 7.5)
    if resolution > 512:
        fine_stage = node("Trellis2UpsampleStage", positive=coarse_stage(0), negative=coarse_stage(1), shape_latent=coarse(),
                          vae=shape_vae(), target_resolution=resolution)
        fine = sample(shape_model, fine_stage, 12, 7.5, "simple")
    else:
        fine_stage, fine = coarse_stage, coarse
    raw = node("VaeDecodeShapeTrellis", samples=fine(), vae=shape_vae())
    paint_stage = node("Trellis2TextureStage", positive=fine_stage(0), negative=fine_stage(1), shape_latent=fine())
    paint = sample(model, paint_stage, 12, 1.0)
    colors = node("VaeDecodeTextureTrellis", samples=paint(), vae=texture_vae(), shape_subdivides=raw(1))

    high = node("RemeshMesh", mesh=raw(), resolution=768, sign_mode="solid", band=1.0, project_back=0.0, fix_poles=False,
                smooth_iters=20, drop_small_components=0.01, precluster_max_verts=20000000,
                **{"sign_mode.fill": 20.0, "sign_mode.qef": False})
    low = node("DecimateMesh", mesh=high(), target_face_count=faces, placement_mode="midpoint")
    low = node("MeshSmoothNormals", mesh=low(), crease_angle=180.0)
    low = node("UnwrapMesh", mesh=low(), segmenter="pec", resolution=texture, padding=2, weld_distance=0.0002)
    maps = node("BakeTextureFromVoxel", mesh=low(), voxel_colors=colors(), texture_size=texture, reference_mesh=raw())
    normal = node("BakeNormalMapFromMesh", low_poly=low(), high_poly=high(), resolution=texture, cage_distance=0.05, ignore_backfaces=True)
    occlusion = node("BakeAmbientOcclusion", low_poly=low(), high_poly=high(), resolution=1024, samples=64, max_distance=0.71, strength=1.0, bias=0.01)
    textured = node("ApplyTextureToMesh", mesh=low(), base_color=maps(0), metallic=maps(1), roughness=maps(2), occlusion=occlusion(), normal_map=normal())
    node("SaveGLB", mesh=node("MeshSmoothNormals", mesh=textured(), crease_angle=180.0)(), filename_prefix=prefix)
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--faces", type=int, default=20000)
    parser.add_argument("--texture", type=int, default=2048)
    parser.add_argument("--resolution", type=int, default=1024, help="512 : 4 fois plus rapide, formes simples ; 1024 ; 1536 pour les objets détaillés")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--server", default=DEFAULT_SERVER)
    args = parser.parse_args()

    run(args.server, build_graph(upload(args.server, args.image), f"3d/{args.output.stem}", args.faces, args.texture, args.resolution, args.seed), args.output)


if __name__ == "__main__":
    main()
