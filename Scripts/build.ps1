# Compile l'éditeur (cible par défaut). Exemple : .\Scripts\build.ps1 -Target PetitesVoitures
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Target = 'PetitesVoituresEditor', [string]$Config = 'Development', [int]$Jobs = 8)
$project = (Resolve-Path "$PSScriptRoot\..\PetitesVoitures.uproject").Path
& "$Engine\Engine\Build\BatchFiles\Build.bat" $Target Win64 $Config "-Project=$project" -WaitMutex "-MaxParallelActions=$Jobs"
exit $LASTEXITCODE
