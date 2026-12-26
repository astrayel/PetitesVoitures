# Parties de bots sans rendu, par lots : une par mode, ou une par circuit avec -Circuits ('*' : tous). Affiche l'état final et les remises en piste.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [int[]]$Modes = 0..6, [string[]]$Circuits = @(), [int]$Bots = 6, [int]$Laps = 3, [int]$Seconds = 110, [int]$Batch = 7, [string]$Track = 'apartment', [string]$Arena = 'arena')
$root = (Resolve-Path "$PSScriptRoot\..").Path
$logs = "$root\Saved\BotTest"
New-Item -ItemType Directory -Force $logs | Out-Null
$all = Get-ChildItem "$root\Content\Circuits\*.json" | Where-Object BaseName -notmatch '^_'
$arenas = ($all | Where-Object { (Get-Content -Raw $_.FullName).Contains('"arena":true') }).BaseName
if ($Circuits -contains '*') { $Circuits = $all.BaseName }
$runs = if ($Circuits) { $Circuits | ForEach-Object { @{ Name = $_; Circuit = $_; Mode = if ($_ -in $arenas) { 5 } else { 0 } } } }
else { $Modes | ForEach-Object { @{ Name = "$_"; Circuit = if ($_ -ge 5) { $Arena } else { $Track }; Mode = $_ } } }
for ($first = 0; $first -lt @($runs).Count; $first += $Batch) {
	$group = @($runs)[$first..([math]::Min($first + $Batch, @($runs).Count) - 1)]
	$port = 7800
	$processes = $group | ForEach-Object {
		Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" ("`"$root\PetitesVoitures.uproject`" /Engine/Maps/Entry?Circuit=$($_.Circuit)?Mode=$($_.Mode)?Bots=${Bots}?Laps=$Laps -server -port=$($port++) " +
			"-nullrhi -DisablePlugins=FSR -nosound -unattended -PVProbe `"-abslog=$logs\$($_.Name).log`"") -PassThru -WindowStyle Hidden
	}
	Start-Sleep $Seconds
	$processes | Where-Object { -not $_.HasExited } | Stop-Process -Force
	foreach ($run in $group) {
		$lines = Get-Content "$logs\$($run.Name).log"
		$lines -match 'Fatal error|Assertion|Ensure condition' | Select-Object -First 3 | ForEach-Object { "$($run.Name) : $_" }
		$lines -match 'PVRACE' | Select-Object -Last 1 | ForEach-Object { "$($run.Name) : " + ($_ -replace '^.*PVRACE ', '') }
		# Remises en piste regroupées par tronçon de 3 m : un endroit qui revient est un défaut du circuit.
		$spots = $lines -match 'PVSAUVE' | ForEach-Object { if ($_ -match 'ici=(-?\d+)') { [math]::Floor([int]$Matches[1] / 300) * 3 } } | Group-Object | Sort-Object Count -Descending
		if ($spots) { "   remises en piste : " + (($spots | Select-Object -First 5 | ForEach-Object { "$($_.Name) m x$($_.Count)" }) -join ', ') }
	}
}
