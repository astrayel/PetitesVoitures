"""Extension ComfyUI, copiée dans custom_nodes par setup-assets.ps1.

Les RDNA2 (gfx103x) n'ont pas de noyau rocBLAS pour torch._int_mm : le produit INT8 échoue avec HIPBLAS_STATUS_INVALID_VALUE.
On déclare l'INT8 non supporté ; ComfyUI garde alors les poids quantifiés en mémoire et calcule en virgule flottante.
MIOpen (exposé sous le nom cudnn) plante sur les convolutions du VAE ; PyTorch a ses propres noyaux.
"""
import comfy.model_management
import torch

NODE_CLASS_MAPPINGS = {}

if torch.cuda.is_available() and torch.cuda.get_device_properties(0).gcnArchName.startswith("gfx103"):
    comfy.model_management.supports_int8_compute = lambda device=None: False
    torch.backends.cudnn.enabled = False
