# Écrit les circuits et leurs surfaces, prépare les objets dans Blender, puis importe dans /Game ce qui manque ou a changé.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
	[string]$Python = 'D:\UnrealProjects\Tools\ComfyUI\.venv\Scripts\python.exe', [switch]$Extract)
$root = (Resolve-Path "$PSScriptRoot\..").Path
# Éditeur complet et non commandlet : les outils de maillage n'existent que dans l'éditeur.
function Edit([string]$Script, [string]$Log) {
	& "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\PetitesVoitures.uproject" "-ExecutePythonScript=$root\Tools\$Script" -nullrhi -unattended -nopause -nosplash -nosound "-abslog=$Log" | Out-Null
	Select-String $Log -Pattern 'PV (base|objet|voiture|son|sans|surface|materiau|matiere)|LogPython: Error|Python script' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' }
}
# -Extract : reprend d'abord dans les packs Fab les modèles des voitures de cars.BASES.
if ($Extract) { Edit 'cars\extract.py' "$root\Saved\extract.log" }
& $Python "$root\Tools\circuits\build.py" | Select-String 'gêne|Error' | ForEach-Object { $_.Line }
foreach ($script in 'assets\prepare.py', 'cars\wheels.py', 'cars\bases.py', 'cars\shells.py', 'cars\thumbs.py') {
	& $Blender -b -P "$root\Tools\$script" 2>&1 | Select-String 'PRET|SANS|Error' | ForEach-Object { $_.Line }
}
Edit 'assets\import_unreal.py' "$root\Saved\import.log"
