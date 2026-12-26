# Prépare les sources d'objets dans Blender puis importe matériaux et objets manquants dans /Game.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
$root = (Resolve-Path "$PSScriptRoot\..").Path
& $Blender -b -P "$root\Tools\assets\prepare.py" 2>&1 | Select-String 'PRET|Error' | ForEach-Object { $_.Line }
# Éditeur complet et non commandlet : les outils de maillage n'existent que dans l'éditeur.
$log = "$root\Saved\import.log"
& "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\PetitesVoitures.uproject" "-ExecutePythonScript=$root\Tools\assets\import_unreal.py" -nullrhi -unattended -nopause -nosplash -nosound "-abslog=$log" | Out-Null
Select-String $log -Pattern 'PV (objet|son|sans|surface|materiau)|LogPython: Error|Python script' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' }
