# Builds the editor target (close the editor first). Unreal Header Tool sometimes crashes for no reason of ours, so that is retried once.
$project = 'M:\GameDev\Brinefall\Brinefall\Brinefall.uproject'
$log = 'M:\GameDev\Brinefall\Brinefall\Saved\build.log'
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
foreach ($try in 1, 2) {
    & 'M:\UnrealEngine\UE_5.8\Engine\Build\BatchFiles\Build.bat' BrinefallEditor Win64 Development "-Project=$project" -WaitMutex *> $log
    $code = $LASTEXITCODE
    if ($code -eq 0 -or (Get-Content $log -Raw) -notmatch 'aggregate exceptions') { break }
}
"Build exit code: $code"
Select-String -Path $log -Pattern 'error|warning C' | Select-Object -First 40 | ForEach-Object { $_.Line.Trim() }
exit $code
