# Une partie de bots par mode, sans rendu, toutes en parallèle : affiche l'état final de chacune.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [int[]]$Modes = 0..6, [int]$Bots = 6, [int]$Seconds = 110, [string]$Track = 'apartment', [string]$Arena = 'arena')
$root = (Resolve-Path "$PSScriptRoot\..").Path
$logs = "$root\Saved\ModeTest"
New-Item -ItemType Directory -Force $logs | Out-Null
$processes = $Modes | ForEach-Object {
	$circuit = if ($_ -ge 5) { $Arena } else { $Track }
	Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" ("`"$root\PetitesVoitures.uproject`" /Engine/Maps/Entry?Circuit=${circuit}?Mode=${_}?Bots=${Bots}?Laps=3 -server -port=$(7800 + $_) " +
		"-nullrhi -DisablePlugins=FSR -nosound -unattended -PVProbe `"-abslog=$logs\$_.log`"") -PassThru -WindowStyle Hidden
}
Start-Sleep $Seconds
$processes | Where-Object { -not $_.HasExited } | Stop-Process -Force
foreach ($mode in $Modes) {
	Select-String "$logs\$mode.log" -Pattern 'Fatal error|Assertion|Ensure condition' | Select-Object -First 3 | ForEach-Object { "$mode : $($_.Line)" }
	Select-String "$logs\$mode.log" -Pattern 'PVRACE' | Select-Object -Last 1 | ForEach-Object { "$mode : " + ($_.Line -replace '^.*PVRACE ', '') }
}
