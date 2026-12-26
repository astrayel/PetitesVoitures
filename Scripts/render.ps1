# Contrôle du rendu : tour du circuit sans fenêtre, planche dans Saved/tour.jpg. -Drive : suit la voiture au lieu du tour ; -Menu : écrans de l'accueil.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Circuit = 'apartment', [int]$Bots = 3, [int]$Shots = 9, [int]$Period = 6, [switch]$Drive, [switch]$Menu, [string]$Options = '', [string]$ExtraArgs = '')
$root = (Resolve-Path "$PSScriptRoot\..").Path
$frames = "$root\Saved\Screenshots"
Remove-Item $frames -Recurse -ErrorAction SilentlyContinue
$view = if ($Drive) { "-PVAutoDrive" } else { "-PVTour" }
$map = if ($Menu) { "" } else { "/Engine/Maps/Entry?listen?Circuit=${Circuit}?Bots=$Bots$Options" }
# -Options : suite d'URL, par exemple ?Mode=2?Laps=1. Le module FSR exige une vraie fenêtre.
$game = Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" ("`"$root\PetitesVoitures.uproject`" $map -game -RenderOffscreen -DisablePlugins=FSR " +
	"-windowed -ResX=1920 -ResY=1080 -nosound -unattended -PVProbe $view -PVShot=$Period $ExtraArgs `"-abslog=$root\Saved\render.log`"") -PassThru
try {
	$limit = (Get-Date).AddSeconds(240 + $Shots * $Period)
	while (@(Get-ChildItem $frames -Recurse -File -ErrorAction SilentlyContinue).Count -le $Shots -and (Get-Date) -lt $limit -and -not $game.HasExited) { Start-Sleep 1 }
}
finally { if (-not $game.HasExited) { Stop-Process -Id $game.Id -Force } }
# La première image est prise avant la stabilisation de l'éclairage.
$list = "$root\Saved\tour.txt"
Remove-Item "$root\Saved\tour.jpg" -ErrorAction SilentlyContinue
Get-ChildItem $frames -Recurse -File | Sort-Object Name | Select-Object -Skip 1 -First $Shots | ForEach-Object { "file '$($_.FullName -replace '\\', '/')'" } | Set-Content $list -Encoding ascii
$rows = [math]::Ceiling($Shots / 3)
ffmpeg -y -loglevel error -f concat -safe 0 -i $list -vf "scale=960:-1,tile=3x$rows" -frames:v 1 -update 1 -q:v 3 "$root\Saved\tour.jpg"
Select-String "$root\Saved\render.log" -Pattern "Objet absent|Fatal error|Ensure condition" | ForEach-Object { $_.Line -replace "^\[.*?\]\[.*?\]", "" } | Sort-Object -Unique
