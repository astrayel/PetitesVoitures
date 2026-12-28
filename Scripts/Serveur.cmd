@echo off
rem Serveur de courses pour le LAN : sans image ni son, il apparait dans "Rejoindre" sur les autres PC.
rem Serveur.cmd [circuits separes par des virgules][?Bots=5?Laps=3?Mode=0]   Sans argument : tous les circuits, 4 bots.
setlocal
set "COURSE=%*"
if not defined COURSE set "COURSE=?Bots=4"
echo Serveur en marche. Fermer cette fenetre ou appuyer sur Entree pour l'arreter.
powershell -NoProfile -Command "$s = Start-Process '%~dp0PetitesVoitures\Binaries\Win64\PetitesVoitures-Win64-Shipping.exe' '-PVServer','-PVCircuit=%COURSE%','-nullrhi','-DisablePlugins=FSR','-nosound','-unattended' -PassThru; try { Read-Host | Out-Null } finally { Stop-Process $s }"
