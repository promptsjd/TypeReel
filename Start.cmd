@echo off
setlocal
cd /d "%~dp0"
title TypeReel v1.0.0
echo TypeReel v1.0.0 - Windows x64
echo Leave this window open until you quit the editor.
if not exist "app\setup_local.py" (
 echo Right-click the ZIP and use Extract All before opening Start.cmd.
 goto failed
)
if not "%PROCESSOR_ARCHITECTURE%"=="AMD64" if not "%PROCESSOR_ARCHITEW6432%"=="AMD64" (
 echo This package uses Windows x64. The processor architecture does not match.
 goto failed
)
if not exist "%SystemRoot%\System32\msvcp140.dll" goto runtime
if not exist "%SystemRoot%\System32\msvcp140_1.dll" goto runtime
if exist "runtime\python.exe" if exist "runtime\python312._pth" goto launch
echo Preparing a private copy of Python in the runtime folder...
if not exist "runtime" mkdir runtime
if errorlevel 1 goto failed
curl.exe --fail --location --retry 3 --output "runtime\py.zip" "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"
if errorlevel 1 goto failed
powershell.exe -NoProfile -NonInteractive -Command "if((Get-FileHash -LiteralPath 'runtime\py.zip' -Algorithm SHA256).Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'){exit 1}"
if errorlevel 1 goto failed
tar.exe -xf "runtime\py.zip" -C runtime
if errorlevel 1 goto failed
del "runtime\py.zip"
:launch
if not exist "runtime\packages" mkdir "runtime\packages"
if not exist "runtime\packages" goto failed
>runtime\python312._pth echo python312.zip
>>runtime\python312._pth echo .
>>runtime\python312._pth echo ..\app
>>runtime\python312._pth echo packages
"runtime\python.exe" -X utf8 app\setup_local.py
if errorlevel 1 goto failed
"runtime\python.exe" -X utf8 app\studio.py
if errorlevel 1 goto failed
exit /b 0
:runtime
echo Microsoft Visual C++ x64 runtime is missing. Install from Microsoft, then start again.
echo https://aka.ms/vs/17/release/vc_redist.x64.exe
pause
exit /b 1
:failed
echo TypeReel stopped. No estimated timings were substituted.
echo If setup was interrupted, run Start.cmd again. See docs\Windows.txt for help.
pause
exit /b 1
