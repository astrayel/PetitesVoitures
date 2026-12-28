# Diffuse la partie en cours sur le LAN à une adresse web : un spectateur sans fenêtre suit la course, tous les navigateurs partagent son image.
# -Server : adresse d'un serveur au lieu de la première partie trouvée. -Game : exécutable du paquet au lieu de l'éditeur. Entrée arrête la diffusion ; -Seconds l'arrête seule.
param(
	[string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Root = 'D:\UnrealProjects\Tools\PixelStreaming', [string]$Release = 'UE5.8-0.1.0',
	[string]$Server = '', [string]$Game = '', [int]$Port = 8080, [int]$StreamerPort = 8888, [int]$Height = 1080, [int]$Fps = 60, [int]$Seconds = 0, [string]$ExtraArgs = ''
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..").Path
$infra = "$Root\PixelStreamingInfrastructure-$Release"
$signalling = "$infra\SignallingWebServer"

# Serveur de signalisation d'Epic (licence MIT), téléchargé et compilé une seule fois.
if (-not (Test-Path "$signalling\www\player.html")) {
	$ProgressPreference = 'SilentlyContinue'
	New-Item -ItemType Directory -Force $Root | Out-Null
	Invoke-WebRequest "https://github.com/EpicGamesExt/PixelStreamingInfrastructure/releases/download/$Release/$Release.zip" -OutFile "$Root\infra.zip" -UseBasicParsing
	Expand-Archive "$Root\infra.zip" $Root -Force
	cmd /c "cd /d `"$infra`" && (npm ci --no-audit --no-fund && npm run build:all:cjs) > `"$Root\npm.log`" 2>&1"
	if ($LASTEXITCODE) { throw "Compilation du serveur de signalisation : voir $Root\npm.log" }
}

$logs = "$project\Saved\Broadcast"
New-Item -ItemType Directory -Force $logs | Out-Null
$map = if ($Server) { "$Server`?SpectatorOnly=1" } else { '' }
$processes = @()
try {
	$processes += Start-Process node ("dist\index.js --no_config --serve --http_root `"$signalling\www`" --player_port $Port --streamer_port $StreamerPort " +
		"--log_folder `"$logs`" --https_redirect false") -WorkingDirectory $signalling -WindowStyle Hidden -PassThru
	# Le module FSR exige une vraie fenêtre ; la console reste hors de portée des navigateurs.
	$program, $target = if ($Game) { $Game, $map } else { "$Engine\Engine\Binaries\Win64\UnrealEditor.exe", "`"$project\PetitesVoitures.uproject`" $map -game" }
	$processes += Start-Process $program ("$target -PVBroadcast -RenderOffscreen -DisablePlugins=FSR " +
		"-windowed -ForceRes -ResX=$([int]($Height * 16 / 9)) -ResY=$Height -unattended -AudioMixer -PixelStreamingConnectionURL=ws://127.0.0.1:$StreamerPort " +
		"-PixelStreamingKeyFilter=Tilde,F1,F2,F3,F4,F5,F11 `"-ExecCmds=t.MaxFPS $Fps`" $ExtraArgs `"-abslog=$logs\game.log`"") -PassThru
	Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.PrefixOrigin -in 'Dhcp', 'Manual' } |
		ForEach-Object { "http://$($_.IPAddress):$Port/?AutoConnect=true&AutoPlayVideo=true&StartVideoMuted=true&HoveringMouse=true" }
	if ($Seconds) { Start-Sleep $Seconds } else { Read-Host 'Entrée pour arrêter la diffusion' | Out-Null }
}
finally { $processes | Where-Object { -not $_.HasExited } | Stop-Process -Force }
