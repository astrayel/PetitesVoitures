# Démarre le serveur local de génération d'assets s'il ne tourne pas déjà ; -Stop l'arrête et libère la mémoire vidéo.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [int]$Port = 8199, [switch]$Stop)
$server = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Stop) { if ($server) { Stop-Process -Id $server.OwningProcess -Force }; return }
if ($server) { return }
Start-Process "$Root\.venv\Scripts\python.exe" "main.py --listen 127.0.0.1 --port $Port --disable-auto-launch --disable-api-nodes" -WorkingDirectory $Root -WindowStyle Hidden -RedirectStandardOutput "$Root\..\comfy.log" -RedirectStandardError "$Root\..\comfy.err"
while (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) { Start-Sleep 1 }
