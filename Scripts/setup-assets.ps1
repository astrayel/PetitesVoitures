# Installe ComfyUI, TRELLIS.2/Pixal3D (image -> 3D, MIT) et Z-Image-Turbo (texte -> image, Apache 2.0) pour GPU AMD RDNA2 sous Windows. Relançable sans refaire l'existant.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [string]$Tag = '')
$ErrorActionPreference = 'Stop'
# Windows PowerShell transforme stderr en erreur fatale : on ne juge les programmes que sur leur code de sortie.
function Invoke-Tool([string]$Exe, [string[]]$Arguments) {
	$ErrorActionPreference = 'Continue'
	& $Exe @Arguments 2>&1 | ForEach-Object { "$_" }
	if ($LASTEXITCODE) { throw "$Exe $($Arguments -join ' ') : code $LASTEXITCODE" }
}

if (-not (Test-Path "$Root\main.py")) {
	if (-not $Tag) { $Tag = (Invoke-RestMethod 'https://api.github.com/repos/Comfy-Org/ComfyUI/releases/latest').tag_name }
	Invoke-Tool git @('clone', '--depth', '1', '--branch', $Tag, 'https://github.com/Comfy-Org/ComfyUI.git', $Root)
}
# uv fournit son propre Python 3.13 : rien n'est installé dans le système.
$uv = "$Root\..\uv\uv.exe"
if (-not (Test-Path $uv)) {
	$zip = "$env:TEMP\uv.zip"
	Invoke-Tool curl.exe @('-sSfL', '-o', $zip, 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip')
	Expand-Archive $zip (Split-Path $uv) -Force
}
$env:UV_PYTHON_INSTALL_DIR = "$Root\..\uv\python"
$env:UV_CACHE_DIR = "$Root\..\uv\cache"
$env:UV_HTTP_TIMEOUT = '600'
$venv = "$Root\.venv\Scripts\python.exe"
if (-not (Test-Path $venv)) { Invoke-Tool $uv @('venv', '--seed', '--python', '3.13', "$Root\.venv") }
# pip et non uv : uv rejette le point d'entrée « amdclang++ » du paquet AMD.
# Index AMD seul pour torch : pip ne doit pas lui préférer la version CPU de PyPI.
Invoke-Tool $venv @('-m', 'pip', 'install', '--index-url', 'https://repo.amd.com/rocm/whl/gfx103X-all/', 'torch', 'torchvision', 'torchaudio')
Invoke-Tool $venv @('-m', 'pip', 'install', '-r', "$Root\requirements.txt")

Copy-Item "$PSScriptRoot\..\Tools\comfy_rdna2.py" "$Root\custom_nodes"

$models = @(
	@('TRELLIS.2', 'diffusion_models/trellis_2_int8_convrot.safetensors'),
	@('Pixal3D', 'diffusion_models/pixal3d_int8_convrot.safetensors'),
	@('TRELLIS.2', 'vae/trellis_2_shape_vae_bf16.safetensors'),
	@('TRELLIS.2', 'vae/trellis_2_texture_vae_bf16.safetensors'),
	@('Pixal3D', 'clip_vision/dino_v3_L_naf_fp32.safetensors'),
	@('BiRefNet', 'background_removal/birefnet.safetensors'),
	@('z_image_turbo', 'split_files/diffusion_models/z_image_turbo_int8_convrot.safetensors'),
	@('z_image_turbo', 'split_files/text_encoders/qwen_3_4b_fp8_mixed.safetensors'),
	@('z_image_turbo', 'split_files/vae/ae.safetensors'),
	@('stable-audio-3', 'text_encoders/t5gemma_b_b_ul2.safetensors'),
	@('stable-audio-3', 'checkpoints/stable_audio_3_small_sfx.safetensors'),
	@('stable-audio-3', 'checkpoints/stable_audio_3_medium.safetensors')
)
foreach ($model in $models) {
	$file = "$Root\models\$($model[1] -replace '^split_files/')"
	if (Test-Path $file) { continue }
	New-Item -ItemType Directory -Force (Split-Path $file) | Out-Null
	Invoke-Tool curl.exe @('-sSfL', '--retry', '5', '-C', '-', '-o', "$file.part", "https://huggingface.co/Comfy-Org/$($model[0])/resolve/main/$($model[1])")
	Move-Item "$file.part" $file
}
Invoke-Tool $venv @('-c', 'import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))')
'TERMINE'
