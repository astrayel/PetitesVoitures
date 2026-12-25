"""Extension ComfyUI, copiée dans custom_nodes par setup-assets.ps1.

Les RDNA2 (gfx103x) n'ont pas de noyau rocBLAS pour torch._int_mm : le produit INT8 échoue avec HIPBLAS_STATUS_INVALID_VALUE.
On déclare l'INT8 non supporté ; ComfyUI garde alors les poids quantifiés en mémoire et calcule en virgule flottante.
PyTorch n'a pas d'attention économe en mémoire sur ces cartes : sa version de repli alloue la matrice N x N entière.
On la calcule par tranches de requêtes, à mémoire bornée.
MIOpen (exposé sous le nom cudnn) plante sur les convolutions du VAE ; PyTorch a ses propres noyaux.
"""
import comfy.model_management
import torch

NODE_CLASS_MAPPINGS = {}
SLICE_BYTES = 512 * 1024 ** 2

full_attention = torch.nn.functional.scaled_dot_product_attention


def sliced_attention(query, key, value, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None, **options):
    tokens, sources = query.shape[-2], key.shape[-2]
    batch = query.shape[:-2].numel()
    rows = max(1, SLICE_BYTES // (batch * sources * query.element_size()))
    if attn_mask is not None or dropout_p or is_causal or query.dim() < 3 or key.shape[:-2] != query.shape[:-2] or not query.is_cuda:
        return full_attention(query, key, value, attn_mask=attn_mask, dropout_p=dropout_p, is_causal=is_causal, scale=scale, **options)
    # L'échelle est répartie sur les deux facteurs pour que le produit reste dans la plage du float16.
    root = (scale if scale is not None else query.shape[-1] ** -0.5) ** 0.5
    q = (query * root).reshape(batch, tokens, -1)
    k = (key * root).reshape(batch, sources, -1).transpose(1, 2)
    v = value.reshape(batch, sources, -1)
    out = torch.empty(batch, tokens, v.shape[-1], dtype=v.dtype, device=v.device)
    for start in range(0, tokens, rows):
        out[:, start:start + rows] = torch.bmm(torch.bmm(q[:, start:start + rows], k).softmax(-1), v)
    return out.view(*query.shape[:-1], v.shape[-1])

if torch.cuda.is_available() and torch.cuda.get_device_properties(0).gcnArchName.startswith("gfx103"):
    comfy.model_management.supports_int8_compute = lambda device=None: False
    torch.backends.cudnn.enabled = False
    torch.nn.functional.scaled_dot_product_attention = sliced_attention
