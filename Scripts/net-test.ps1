# Serveur dédié + N clients automatiques sans rendu, avec latence et perte simulées de chaque côté.
# -ViaLan : les clients trouvent le serveur par diffusion LAN au lieu de recevoir son adresse.
# -Options : circuit et bots, par exemple "?Circuit=apartment?Bots=4".
# LagMs est appliqué à l'envoi par chaque processus : l'aller-retour ajouté vaut 2 x LagMs.
param(
	[string]$Engine = 'D:\Unreal Engine\UE_5.8',
	[int]$Clients = 4, [int]$LagMs = 50, [int]$LossPct = 2, [int]$Seconds = 90, [int]$Port = 7787,
	[string]$Options = "?Circuit=arena", [string]$ExtraArgs = '', [switch]$ViaLan
)
$root = (Resolve-Path "$PSScriptRoot\..").Path
$exe = "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$logs = "$root\Saved\NetTest"
New-Item -ItemType Directory -Force $logs | Out-Null
Remove-Item "$logs\*.log" -ErrorAction SilentlyContinue

function Start-Game([string]$Name, [string]$Mode) {
	$arguments = "`"$root\PetitesVoitures.uproject`" $Mode -nullrhi -DisablePlugins=FSR -nosound -unattended -nopause -nosplash -PVProbe " +
		"-PktLag=$LagMs -PktLoss=$LossPct $ExtraArgs `"-abslog=$logs\$Name.log`""
	Start-Process $exe $arguments -PassThru -WindowStyle Hidden
}

$processes = @(Start-Game 'server' "/Engine/Maps/Entry$Options -server -port=$Port")
try {
	Start-Sleep 25
	$target = if ($ViaLan) { '/Engine/Maps/Entry -PVLanJoin' } else { "127.0.0.1:$Port" }
	1..$Clients | ForEach-Object { $processes += Start-Game "client$_" "$target -game -PVAutoDrive `"-ExecCmds=t.MaxFPS 60`"" }
	Start-Sleep $Seconds
}
finally { $processes | Where-Object { -not $_.HasExited } | Stop-Process -Force }
Get-ChildItem "$logs\*.log" | ForEach-Object { "== $($_.BaseName)"; Select-String $_ -Pattern 'PVNET|PVPROP|PVLAN|Fatal error|Ensure condition' | ForEach-Object { $_.Line } }
