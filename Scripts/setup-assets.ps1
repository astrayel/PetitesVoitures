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

$models = Get-Content -Raw -Encoding UTF8 "$PSScriptRoot\..\Tools\assets\models.json" | ConvertFrom-Json
foreach ($model in $models.meshes + $models.images + $models.sounds) {
	$repo, $path = $model -split '/', 2
	$file = "$Root\models\$($path -replace '^split_files/')"
	if (Test-Path $file) { continue }
	New-Item -ItemType Directory -Force (Split-Path $file) | Out-Null
	Invoke-Tool curl.exe @('-sSfL', '--retry', '5', '-C', '-', '-o', "$file.part", "https://huggingface.co/Comfy-Org/$repo/resolve/main/$path")
	Move-Item "$file.part" $file
}
Invoke-Tool $venv @('-c', 'import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))')
'TERMINE'
