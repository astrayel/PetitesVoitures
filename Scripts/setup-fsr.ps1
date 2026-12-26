# Installe le module FSR d'AMD (licence MIT) pour la version du moteur du projet.
param([string]$Version = '580', [string]$Url = 'https://gpuopen.com/download-ue-fsr-plugin/')
$ProgressPreference = 'SilentlyContinue'
$target = "$((Resolve-Path "$PSScriptRoot\..").Path)\Plugins\FSR"
if (Test-Path "$target\FSR.uplugin") { return }
$work = Join-Path $env:TEMP 'pv-fsr'
New-Item -ItemType Directory -Force $work, (Split-Path $target) | Out-Null
Invoke-WebRequest $Url -OutFile "$work\fsr.zip" -UseBasicParsing -UserAgent 'Mozilla/5.0'
tar -xf "$work\fsr.zip" -C $work
$source = Get-ChildItem $work -Recurse -Directory -Filter "FSR-$Version" | Select-Object -First 1
Copy-Item "$($source.FullName)\FSR" $target -Recurse
Copy-Item "$($source.FullName)\LICENSE.txt" $target
Remove-Item $work -Recurse -Force
