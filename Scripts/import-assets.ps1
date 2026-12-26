# Écrit les circuits et leurs surfaces, prépare les objets dans Blender, puis importe dans /Game ce qui manque ou a changé.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
	[string]$Python = 'D:\UnrealProjects\Tools\ComfyUI\.venv\Scripts\python.exe')
$root = (Resolve-Path "$PSScriptRoot\..").Path
& $Python "$root\Tools\circuits\build.py" | Select-String 'gêne|Error' | ForEach-Object { $_.Line }
& $Blender -b -P "$root\Tools\assets\prepare.py" 2>&1 | Select-String 'PRET|Error' | ForEach-Object { $_.Line }
# Éditeur complet et non commandlet : les outils de maillage n'existent que dans l'éditeur.
$log = "$root\Saved\import.log"
& "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\PetitesVoitures.uproject" "-ExecutePythonScript=$root\Tools\assets\import_unreal.py" -nullrhi -unattended -nopause -nosplash -nosound "-abslog=$log" | Out-Null
Select-String $log -Pattern 'PV (objet|son|sans|surface|materiau)|LogPython: Error|Python script' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' }
