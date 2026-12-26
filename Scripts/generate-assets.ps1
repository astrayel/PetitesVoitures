# Génère sons, images et objets 3D manquants, un par un. Reprenable. Le serveur est relancé dès qu'il garde trop de mémoire.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [string[]]$Steps = @('sounds', 'images', 'meshes'), [int]$LimitGB = 28)
$assets = "$PSScriptRoot\..\Tools\assets"
foreach ($step in $Steps) {
	$files = switch ($step) { 'sounds' { 'sounds.json' } 'images' { 'materials.json', 'props.json', 'cars.json' } default { 'cars.json', 'props.json' } }
	foreach ($file in $files) {
		foreach ($name in (Get-Content -Raw -Encoding UTF8 "$assets\$file" | ConvertFrom-Json).PSObject.Properties.Name) {
			$server = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -match 'main\.py .*--port 8199'
			if (($server | Measure-Object PrivatePageCount -Maximum).Maximum / 1GB -gt $LimitGB) { & "$PSScriptRoot\comfy.ps1" -Root $Root -Stop; Start-Sleep 5 }
			& "$PSScriptRoot\comfy.ps1" -Root $Root
			& "$Root\.venv\Scripts\python.exe" "$assets\fetch.py" $step $name 2>&1 | Select-Object -Last 1
		}
	}
}
