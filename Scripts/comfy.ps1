# Démarre le serveur local de génération d'assets s'il ne tourne pas déjà ; -Stop l'arrête et libère la mémoire vidéo.
param([string]$Root = 'D:\UnrealProjects\Tools\ComfyUI', [int]$Port = 8199, [switch]$Stop)
$server = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Stop) { if ($server) { Stop-Process -Id $server.OwningProcess -Force }; return }
if ($server) { return }
# ROCm ne voit pas la mémoire vidéo prise par le bureau et les autres applications : sans cette réserve, Windows pagine et tout ralentit 20 fois.
$used = ((Get-Counter '\GPU Adapter Memory(*)\Dedicated Usage').CounterSamples | Measure-Object CookedValue -Maximum).Maximum / 1GB
$reserve = [math]::Ceiling($used + 1)
# Mesuré sur RX 6900 XT : 3 s par pas au lieu de 14 quand les noyaux sont lancés un par un.
$env:HIP_LAUNCH_BLOCKING = '1'
# Redirection par cmd et non par Start-Process : le serveur hériterait sinon des flux du script et bloquerait l'appelant.
Start-Process cmd "/c .venv\Scripts\python.exe main.py --listen 127.0.0.1 --port $Port --disable-auto-launch --disable-api-nodes --use-pytorch-cross-attention --reserve-vram $reserve > ..\comfy.log 2>&1" -WorkingDirectory $Root -WindowStyle Hidden
foreach ($i in 1..120) {
	if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) { return }
	Start-Sleep 1
}
throw "ComfyUI n'a pas démarré, voir $Root\..\comfy.log"
