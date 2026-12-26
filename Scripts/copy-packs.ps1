# Copie dans Content les packs Fab dont Tools\assets\packs.json tire des objets. Ils viennent d'un autre projet du poste, seulement lu.
param([string]$From = 'D:\UnrealProjects\LyraStarterGame\Content')
$root = (Resolve-Path "$PSScriptRoot\..").Path
$packs = (Get-Content -Raw "$root\Tools\assets\packs.json" | ConvertFrom-Json).PSObject.Properties.Value | ForEach-Object { ($_ -split '/')[0] } | Sort-Object -Unique
foreach ($pack in $packs) {
	robocopy "$From\$pack" "$root\Content\$pack" /E /XF *.umap *_BuiltData.uasset /NJH /NJS /NDL /NFL /NP | Out-Null
	"$pack : $((Get-ChildItem "$root\Content\$pack" -Recurse -File | Measure-Object Length -Sum).Sum / 1MB -as [int]) Mo"
}
