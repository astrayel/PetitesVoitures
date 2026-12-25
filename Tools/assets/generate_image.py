"""Texte -> image par Z-Image-Turbo dans ComfyUI : sujets pour generate_mesh.py, affiches, étiquettes, textures.

    python generate_image.py "a wooden kitchen chair" chaise.png --object
"""
import argparse
from pathlib import Path

from comfy_client import DEFAULT_SERVER, Graph, run

# Cadrage qui convient à la reconstruction 3D : objet entier, trois-quarts, lumière neutre.
OBJECT_STYLE = (", single object, full object visible and centered, three-quarter front view slightly from above, "
                "plain light grey background, soft even studio lighting, no cast shadow, photorealistic product photo, sharp focus")


def build_graph(prompt, prefix, width, height, seed):
    graph = Graph()
    node = graph.node
    model = node("UNETLoader", unet_name="z_image_turbo_int8_convrot.safetensors", weight_dtype="default")
    clip = node("CLIPLoader", clip_name="qwen_3_4b_fp8_mixed.safetensors", type="lumina2")
    vae = node("VAELoader", vae_name="ae.safetensors")
    positive = node("CLIPTextEncode", clip=clip(), text=prompt)
    latent = node("EmptySD3LatentImage", width=width, height=height, batch_size=1)
    samples = node("KSampler", model=node("ModelSamplingAuraFlow", model=model(), shift=3.0)(), seed=seed, steps=8, cfg=1.0,
                   sampler_name="res_multistep", scheduler="simple", positive=positive(),
                   negative=node("ConditioningZeroOut", conditioning=positive())(), latent_image=latent(), denoise=1.0)
    node("SaveImage", images=node("VAEDecode", samples=samples(), vae=vae())(), filename_prefix=prefix)
    return graph


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt")
    parser.add_argument("output", type=Path)
    parser.add_argument("--object", action="store_true", help="cadrage pour la reconstruction 3D")
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--server", default=DEFAULT_SERVER)
    args = parser.parse_args()
    prompt = args.prompt + (OBJECT_STYLE if args.object else "")
    run(args.server, build_graph(prompt, f"images/{args.output.stem}", args.width, args.height, args.seed), args.output)


if __name__ == "__main__":
    main()
