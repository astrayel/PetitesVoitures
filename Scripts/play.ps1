# Lance le jeu en fenêtre. Sans argument : héberge une partie LAN ; -Join : rejoint la première partie trouvée.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [switch]$Join, [string]$Circuit = 'apartment', [int]$Bots = 3, [string]$ExtraArgs = '')
$project = (Resolve-Path "$PSScriptRoot\..\PetitesVoitures.uproject").Path
$map = if ($Join) { '/Engine/Maps/Entry -PVLanJoin' } else { "/Engine/Maps/Entry?listen?Circuit=${Circuit}?Bots=$Bots" }
Start-Process "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" "`"$project`" $map -game -windowed -ResX=1920 -ResY=1080 $ExtraArgs"
