# Démarre le serveur local de génération d'assets s'il ne tourne pas déjà ; -Stop l'arrête et libère la mémoire vidéo.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [int]$Port = 8199, [switch]$Stop)
$server = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Stop) { if ($server) { Stop-Process -Id $server.OwningProcess -Force }; return }
if ($server) { return }
# Redirection par cmd et non par Start-Process : le serveur hériterait sinon des flux du script et bloquerait l'appelant.
Start-Process cmd "/c .venv\Scripts\python.exe main.py --listen 127.0.0.1 --port $Port --disable-auto-launch --disable-api-nodes --use-pytorch-cross-attention > ..\comfy.log 2>&1" -WorkingDirectory $Root -WindowStyle Hidden
foreach ($i in 1..120) {
	if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { return }
	Start-Sleep 1
}
throw "ComfyUI n'a pas démarré, voir $Root\..\comfy.log"
