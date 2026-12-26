"""Texte -> bruitage ou musique par Stable Audio 3 dans ComfyUI, puis mise en forme par ffmpeg (WAV 48 kHz, niveau, bouclage).

    python generate_sound.py "glass bottle breaking" verre.wav --seconds 2 [--loop] [--music]
"""
import argparse
import array
import math
import random
import re
import subprocess
import tempfile
import wave
from pathlib import Path

from comfy_client import DEFAULT_SERVER, Graph, run

FADE = 2.0


def build_graph(prompt, seconds, music, seed):
    graph = Graph()
    node = graph.node
    model = node("CheckpointLoaderSimple", ckpt_name="stable_audio_3_medium.safetensors" if music else "stable_audio_3_small_sfx.safetensors")
    clip = node("CLIPLoader", clip_name="t5gemma_b_b_ul2.safetensors", type="stable_audio")
    positive = node("CLIPTextEncode", clip=clip(), text=prompt if "Length:" in prompt else f"{prompt}. Length: {seconds} seconds")
    samples = node("KSampler", model=model(), seed=seed, steps=8, cfg=1.0, sampler_name="lcm", scheduler="simple", positive=positive(),
                   negative=node("CLIPTextEncode", clip=clip(), text="")(), latent_image=node("EmptyLatentAudio", seconds=float(seconds), batch_size=1)(), denoise=1.0)
    node("SaveAudio", audio=node("VAEDecodeAudioTiled", samples=samples(), vae=model(2), tile_size=512, overlap=64)(), filename_prefix="sons/son")
    return graph


def motor(output, rate=48000, seconds=2):
    """Moteur électrique et pignons à régime constant : fréquences entières, donc boucle parfaite. Le jeu en change la hauteur."""
    noise = random.Random(7)
    hiss = [noise.uniform(-1, 1) for _ in range(997)]
    partials = [(110, 0.16), (220, 0.30), (330, 0.12), (440, 0.20), (660, 0.10), (880, 0.12), (1540, 0.10), (1547, 0.07), (3080, 0.05), (4620, 0.025)]
    frames = array.array("h")
    for i in range(rate * seconds):
        t = i / rate
        rasp = 0.75 + 0.25 * math.sin(math.tau * 55 * t)
        value = sum(gain * math.sin(math.tau * f * t + 0.3 * math.sin(math.tau * 55 * t)) for f, gain in partials) * rasp + 0.03 * hiss[i % 997]
        frames.append(int(14000 * math.tanh(value)))
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", ""))
        file.writeframes(frames.tobytes())


def peak_gain(file, filters, target=-1.5):
    """Gain qui amène la crête du son filtré à `target` dB : un bruit bref n'a pas de niveau moyen exploitable."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", file, "-af", f"{filters},volumedetect", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    return target - float(re.search(r"max_volume: ([-\d.]+)", log).group(1))


def generate(server, prompt, output, seconds, music=False, loop=False, seed=42):
    """Une boucle est générée plus longue : son début se fond dans son dépassement, la reprise ne s'entend pas."""
    with tempfile.TemporaryDirectory() as folder:
        raw = Path(folder) / "brut.flac"
        run(server, build_graph(prompt, seconds + (FADE if loop else 0), music, seed), raw)
        if music or loop:
            level = "loudnorm=I=-16:TP=-1.5"
        else:
            level = "silenceremove=start_periods=1:start_threshold=-45dB"
            level += f",volume={peak_gain(raw, level):.1f}dB"
        if loop:
            filters = (f"[0]{level},aresample=48000,asplit[a][b];[a]atrim=start={FADE},asetpts=PTS-STARTPTS[corps];"
                       f"[b]atrim=end={FADE},asetpts=PTS-STARTPTS[tete];[corps][tete]acrossfade=d={FADE}:c1=qsin:c2=qsin[out]")
        else:
            filters = f"[0]{level},aresample=48000,areverse,afade=d=0.08,areverse[out]"
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-filter_complex", filters, "-map", "[out]",
                        "-ac", "2" if music or loop else "1", "-c:a", "pcm_s16le", output], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("prompt")
    parser.add_argument("output", type=Path)
    parser.add_argument("--seconds", type=float, default=2)
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--music", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--server", default=DEFAULT_SERVER)
    args = parser.parse_args()
    generate(args.server, args.prompt, args.output, args.seconds, args.music, args.loop, args.seed)


if __name__ == "__main__":
    main()
