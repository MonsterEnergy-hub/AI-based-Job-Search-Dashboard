@echo off
setlocal
cd /d "%~dp0"

rem Parse the main script with the same Windows PowerShell used by this launcher.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0validate-windows.ps1" -TargetScript "%~dp0start-windows.ps1"
if errorlevel 1 (
  echo.
  echo CareerOS-Startskript hat die Syntaxpruefung nicht bestanden. Es wurde nichts gestartet.
  if /I not "%~1"=="-SmokeTest" pause
  exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-windows.ps1" %*
set "CAREEROS_EXIT=%ERRORLEVEL%"
if not "%CAREEROS_EXIT%"=="0" (
  echo.
  echo CareerOS konnte nicht gestartet werden. Siehe Startprotokolle im Projektordner.
  if /I not "%~1"=="-SmokeTest" pause
)
exit /b %CAREEROS_EXIT%
