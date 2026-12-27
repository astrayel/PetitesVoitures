# Produit un jeu autonome dans -Output, à copier sur chaque PC du LAN.
# Les circuits private_* (quartier, école) sont exclus sauf avec -Private. -Server ajoute le serveur dédié : exige un moteur compilé depuis les sources.
# -Jobs borne les cœurs pris par la compilation et les shaders.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Output = 'D:\UnrealProjects\Packages', [string]$Config = 'Shipping', [int]$Jobs = 8, [switch]$Private, [switch]$Server)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..").Path
$target = Join-Path $Output $(if ($Private) { 'Private' } else { 'Public' })
$rules = "$root\Config\DefaultPakFileRules.ini"
$log = "$root\Saved\package.log"
if (-not $Private) { "[PrivateCircuits]`r`nbExcludeFromPaks=true`r`n+Files=`".../private_*`"" | Set-Content $rules -Encoding ASCII }
try {
	$options = @('BuildCookRun', "-project=$root\PetitesVoitures.uproject", '-noP4', '-utf8output', '-unattended', '-platform=Win64', "-clientconfig=$Config",
		'-map=/Engine/Maps/Entry', '-build', '-cook', '-stage', '-pak', '-compressed', '-prereqs', '-archive', "-archivedirectory=$target",
		"-ubtargs=-MaxParallelActions=$Jobs", "-AdditionalCookerOptions=-ini:Engine:[DevOptions.Shaders]:NumUnusedShaderCompilingThreads=$([Environment]::ProcessorCount - $Jobs)")
	if ($Server) { $options += '-server', '-serverplatform=Win64', "-serverconfig=$Config" }
	& "$Engine\Engine\Build\BatchFiles\RunUAT.bat" @options *> $log
	if ($LASTEXITCODE) { throw "Empaquetage échoué : voir $log" }
} finally {
	Remove-Item $rules -ErrorAction SilentlyContinue
}

Copy-Item "$PSScriptRoot\Serveur.cmd" (Get-ChildItem $target -Directory -Filter Windows*).FullName

# La règle d'exclusion est relue sur le résultat, et non supposée.
$containers = Get-ChildItem $target -Recurse -Include *.pak, *.utoc
$leaks = foreach ($file in $containers) { & "$Engine\Engine\Binaries\Win64\UnrealPak.exe" $file.FullName -List 2>&1 | Select-String 'private_' }
if (-not $containers) { throw 'Aucun conteneur produit' }
if (-not $Private -and $leaks) { throw "Circuits privés présents dans le paquet : $($leaks.Count) fichiers" }
"$target : {0:N1} Go, $(@($leaks).Count) fichiers private_" -f ((Get-ChildItem $target -Recurse -File | Measure-Object Length -Sum).Sum / 1GB)
