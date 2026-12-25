# Démarre le serveur local de génération d'assets s'il ne tourne pas déjà ; -Stop l'arrête et libère la mémoire vidéo.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [int]$Port = 8199, [switch]$Stop)
$server = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Stop) { if ($server) { Stop-Process -Id $server.OwningProcess -Force }; return }
if ($server) { return }
# Par WMI : le serveur n'hérite pas des flux du script, qui sinon ne rendrait jamais la main à un appelant redirigé.
$command = "cmd /c `".venv\Scripts\python.exe main.py --listen 127.0.0.1 --port $Port --disable-auto-launch --disable-api-nodes > ..\comfy.log 2>&1`""
$startup = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0 }
Invoke-CimMethod Win32_Process Create @{ CommandLine = $command; CurrentDirectory = $Root; ProcessStartupInformation = $startup } | Out-Null
while (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) { Start-Sleep 1 }
