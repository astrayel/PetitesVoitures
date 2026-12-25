# Exécute les tests automatisés du projet, sans rendu.
param([string]$Engine = 'D:\Unreal Engine\UE_5.8', [string]$Filter = 'PetitesVoitures')
$root = (Resolve-Path "$PSScriptRoot\..").Path
$log = "$root\Saved\unit-test.log"
& "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\PetitesVoitures.uproject" "-ExecCmds=Automation RunTests $Filter; Quit" -nullrhi -unattended -nopause -nosplash -nosound "-abslog=$log" | Out-Null
Select-String $log -Pattern 'Test Completed|LogAutomationController: Error|Fatal error|No automation tests' | ForEach-Object { $_.Line }
exit $LASTEXITCODE
