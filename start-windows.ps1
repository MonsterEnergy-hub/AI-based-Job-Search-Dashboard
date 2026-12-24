param(
    [switch]$SmokeTest
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
$env:NEXT_TELEMETRY_DISABLED = "1"

function Stop-CareerOSProcess($Process) {
    if ($null -ne $Process) {
        try {
            if (-not $Process.HasExited) { Stop-Process -Id $Process.Id -Force -ErrorAction SilentlyContinue }
        } catch {}
    }
}

$BackendProcess = $null
$FrontendProcess = $null
try {
    Write-Host "CareerOS – lokale Installation" -ForegroundColor Cyan
    $PythonCommand = $null
    $PythonPrefix = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($Version in @("3.12", "3.11", "3")) {
            try {
                & py "-$Version" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)' 2>$null
                if ($LASTEXITCODE -eq 0) { $PythonCommand = "py"; $PythonPrefix = @("-$Version"); break }
            } catch {}
        }
    }
    if (-not $PythonCommand -and (Get-Command python -ErrorAction SilentlyContinue)) {
        & python -c 'import sys; raise SystemExit(0 if sys.version_info >= (3,11) else 1)' 2>$null
        if ($LASTEXITCODE -eq 0) { $PythonCommand = "python" }
    }
    if (-not $PythonCommand) { throw "Python 3.11 oder neuer fehlt. Installation: https://www.python.org/downloads/" }

    $NodeCommand = (Get-Command node -ErrorAction SilentlyContinue).Source
    if (-not $NodeCommand) { throw "Node.js 20 oder neuer fehlt. Installation: https://nodejs.org/" }
    $NodeVersion = (& $NodeCommand -p "process.versions.node").Trim()
    if ([int]($NodeVersion.Split('.')[0]) -lt 20) { throw "Node.js $NodeVersion gefunden. Benötigt wird Version 20 oder neuer." }
    Write-Host "Python und Node.js gefunden."

    $VenvPython = Join-Path $Root "backend\.venv\Scripts\python.exe"
    if (-not (Test-Path $VenvPython)) {
        & $PythonCommand @PythonPrefix -m venv (Join-Path $Root "backend\.venv")
        if ($LASTEXITCODE -ne 0) { throw "Die Python-Umgebung konnte nicht erstellt werden." }
    }
    Write-Host "Prüfe Python-Abhängigkeiten …"
    & $VenvPython -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "pip konnte nicht aktualisiert werden." }
    & $VenvPython -m pip install --require-hashes -r (Join-Path $Root "backend\requirements.lock")
    if ($LASTEXITCODE -ne 0) { throw "Python-Abhängigkeiten konnten nicht installiert werden." }

    $WebDir = Join-Path $Root "web"
    $LockStamp = Join-Path $WebDir "node_modules\.careeros-lock-hash"
    # .NET statt Get-FileHash: Der Befehl fehlt, wenn Windows PowerShell aus PowerShell 7 gestartet wird.
    $Sha256 = [System.Security.Cryptography.SHA256]::Create()
    $LockHash = [System.BitConverter]::ToString($Sha256.ComputeHash([System.IO.File]::ReadAllBytes((Join-Path $WebDir "package-lock.json")))).Replace("-", "")
    $SavedLockHash = if (Test-Path $LockStamp) { (Get-Content $LockStamp -Raw).Trim() } else { "" }
    if (-not (Test-Path (Join-Path $WebDir "node_modules\next")) -or $SavedLockHash -ne $LockHash) {
        Write-Host "Installiere Frontend-Abhängigkeiten …"
        Push-Location $WebDir
        try {
            npm.cmd ci --no-audit --no-fund
            if ($LASTEXITCODE -ne 0) { throw "Node.js-Abhängigkeiten konnten nicht installiert werden." }
            Set-Content -Path $LockStamp -Value $LockHash -NoNewline
        }
        finally { Pop-Location }
    }

    Write-Host "Baue die CareerOS-Oberfläche …"
    Push-Location (Join-Path $Root "web")
    try { npm.cmd run build; if ($LASTEXITCODE -ne 0) { throw "Der Frontend-Build ist fehlgeschlagen." } }
    finally { Pop-Location }

    $BackendLog = Join-Path $Root "backend-start.log"
    $BackendError = Join-Path $Root "backend-error.log"
    $FrontendLog = Join-Path $Root "frontend-start.log"
    $FrontendError = Join-Path $Root "frontend-error.log"
    @($BackendLog, $BackendError, $FrontendLog, $FrontendError) | ForEach-Object { if (Test-Path $_) { Remove-Item $_ -Force } }
    $BackendProcess = Start-Process -FilePath $VenvPython -ArgumentList @("-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8000") -WorkingDirectory (Join-Path $Root "backend") -PassThru -WindowStyle Hidden -RedirectStandardOutput $BackendLog -RedirectStandardError $BackendError

    $ApiReady = $false
    for ($i=0; $i -lt 30; $i++) {
        if ($BackendProcess.HasExited) { throw "Das Backend wurde beendet. Details: $BackendError" }
        try { Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8000/api/health" -TimeoutSec 2 | Out-Null; $ApiReady = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ApiReady) { throw "Die lokale API wurde nicht rechtzeitig erreichbar. Details: $BackendError" }

    $FrontendProcess = Start-Process -FilePath $NodeCommand -ArgumentList @("node_modules/next/dist/bin/next","start","--hostname","127.0.0.1") -WorkingDirectory (Join-Path $Root "web") -PassThru -WindowStyle Hidden -RedirectStandardOutput $FrontendLog -RedirectStandardError $FrontendError
    $UiReady = $false
    for ($i=0; $i -lt 60; $i++) {
        if ($FrontendProcess.HasExited) { throw "Das Frontend wurde beendet. Details: $FrontendError" }
        try { Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:3000" -TimeoutSec 2 | Out-Null; $UiReady = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $UiReady) { throw "Das Dashboard wurde nicht rechtzeitig erreichbar. Details: $FrontendError" }

    if (-not $SmokeTest) { Start-Process "http://127.0.0.1:3000" }
    Write-Host ""
    Write-Host "CareerOS läuft unter http://127.0.0.1:3000" -ForegroundColor Green
    if ($SmokeTest) { Write-Host "Smoke-Test erfolgreich."; exit 0 }
    Write-Host "Dieses Fenster geöffnet lassen. Mit Ctrl+C beenden."
    while (-not $BackendProcess.HasExited -and -not $FrontendProcess.HasExited) { Start-Sleep -Seconds 2 }
    if ($BackendProcess.HasExited) { throw "Das Backend wurde unerwartet beendet. Details: $BackendError" }
    if ($FrontendProcess.HasExited) { throw "Das Frontend wurde unerwartet beendet. Details: $FrontendError" }
}
catch {
    Write-Host ""
    Write-Host "CareerOS konnte nicht gestartet werden: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Die Startprotokolle liegen im CareerOS-Ordner (backend-start.log / backend-error.log / frontend-start.log / frontend-error.log)."
    exit 1
}
finally {
    Stop-CareerOSProcess $FrontendProcess
    Stop-CareerOSProcess $BackendProcess
}
