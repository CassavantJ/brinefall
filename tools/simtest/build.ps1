# Compiles the simulation without Unreal to build\simtest\simtest.exe. Run that with no arguments for the
# checks, or with "matches 192" to play that many four-player matches.
$root = Split-Path (Split-Path $PSScriptRoot); $out = Join-Path $root 'build\simtest'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$sim = Join-Path $root 'Brinefall\Source\Brinefall\Sim'
$files = @(Get-ChildItem $sim -Filter *.cpp) + @(Get-ChildItem $PSScriptRoot -Filter *.cpp) | ForEach-Object { '"' + $_.FullName + '"' }
$vc = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat'
$rsp = Join-Path $out 'cl.rsp'
@('/nologo', '/std:c++20', '/O2', '/W4', '/EHsc', '/MP', "/I`"$sim`"", "/Fo$out\", "/Fe$out\simtest.exe") + $files | Set-Content $rsp -Encoding ascii
cmd /c "`"$vc`" >nul && cl @`"$rsp`""
exit $LASTEXITCODE
