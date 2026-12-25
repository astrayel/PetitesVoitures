"""Compare l'attention par tranches à celle de PyTorch : écart numérique et durée. À lancer depuis le dossier de ComfyUI."""
import sys
import time
from pathlib import Path

import torch

sys.path[:0] = [str(Path.cwd()), str(Path(__file__).parent)]
import comfy_rdna2  # noqa: E402

for tokens in (1024, 4096, 16384):
    q, k, v = (torch.randn(1, 12, tokens, 128, device="cuda", dtype=torch.float16) for _ in range(3))
    results = []
    for attention in (comfy_rdna2.full_attention, comfy_rdna2.sliced_attention):
        attention(q, k, v)
        torch.cuda.synchronize()
        started = time.time()
        results.append(attention(q, k, v))
        torch.cuda.synchronize()
        print(tokens, attention.__name__, f"{(time.time() - started) * 1000:.0f} ms", flush=True)
    print("écart max", (results[0] - results[1]).abs().max().item(), flush=True)
