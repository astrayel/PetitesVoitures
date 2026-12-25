# Installe ComfyUI et TRELLIS.2 (nœuds natifs, licence MIT) pour GPU AMD RDNA2 sous Windows. Relançable sans refaire l'existant.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [string]$Python = 'C:\Python313\python.exe', [string]$Tag = '')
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
$venv = "$Root\.venv\Scripts\python.exe"
if (-not (Test-Path $venv)) { Invoke-Tool $Python @('-m', 'venv', "$Root\.venv") }
# Index AMD seul pour torch : pip ne doit pas lui préférer la version CPU de PyPI.
Invoke-Tool $venv @('-m', 'pip', 'install', '--index-url', 'https://repo.amd.com/rocm/whl/gfx103X-all/', 'torch', 'torchvision', 'torchaudio')
Invoke-Tool $venv @('-m', 'pip', 'install', '-r', "$Root\requirements.txt")

$models = @(
	@('TRELLIS.2', 'diffusion_models/trellis_2_int8_convrot.safetensors'),
	@('Pixal3D', 'diffusion_models/pixal3d_int8_convrot.safetensors'),
	@('TRELLIS.2', 'vae/trellis_2_shape_vae_bf16.safetensors'),
	@('TRELLIS.2', 'vae/trellis_2_texture_vae_bf16.safetensors'),
	@('Pixal3D', 'clip_vision/dino_v3_L_naf_fp32.safetensors'),
	@('BiRefNet', 'background_removal/birefnet.safetensors')
)
foreach ($model in $models) {
	$file = "$Root\models\$($model[1])"
	if (Test-Path $file) { continue }
	New-Item -ItemType Directory -Force (Split-Path $file) | Out-Null
	Invoke-Tool curl.exe @('-sSfL', '--retry', '5', '-C', '-', '-o', "$file.part", "https://huggingface.co/Comfy-Org/$($model[0])/resolve/main/$($model[1])")
	Move-Item "$file.part" $file
}
Invoke-Tool $venv @('-c', 'import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))')
'TERMINE'
