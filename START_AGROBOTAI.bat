@echo off
setlocal enabledelayedexpansion
REM =====================================================================
REM  AGROBOTAI - ONE CLICK: server + AI models + website + phone app
REM  Double-click. The server runs in its own window (close it to stop).
REM =====================================================================
cd /d "%~dp0"
chcp 65001 >nul 2>&1
title AGROBOTAI - starting everything
set "PATH=%LOCALAPPDATA%\Programs\Ollama;C:\Program Files\Ollama;%LOCALAPPDATA%\Android\Sdk\platform-tools;%PATH%"

echo =====================================================================
echo   AGROBOTAI - starting everything
echo =====================================================================

REM ---- 1. Server (start.bat: packages, checks, Ollama, USB link, server) in its own window
powershell -NoProfile -Command "try { Invoke-WebRequest -Uri 'http://localhost:8000/health' -TimeoutSec 2 -UseBasicParsing | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo [1/4] Starting the AI server window ...
    start "AGROBOTAI AI Server" cmd /c ""%~dp0start.bat""
) else (
    echo [1/4] AI server already running.
)

REM ---- 2. Wait until the disease and pest models are loaded (up to 4 minutes)
echo [2/4] Waiting for the AI models to load ...
powershell -NoProfile -Command ^
  "$t = (Get-Date).AddMinutes(4); while ((Get-Date) -lt $t) { try { $h = Invoke-RestMethod -Uri 'http://localhost:8000/health' -TimeoutSec 3; if ($h.models.disease.ready -and $h.models.pest.ready) { exit 0 } } catch {}; Start-Sleep 3 }; exit 1" >nul 2>&1
if errorlevel 1 (
    echo       [WARN] The server is not ready yet. Look at the "AGROBOTAI AI Server" window for errors.
) else (
    echo       Disease and pest models ready.
)

REM ---- 3. Load the local AI (Ollama gemma3:4b: Tamil advice, chat, soil-card / bill / label reader) into memory
where ollama >nul 2>&1
if errorlevel 1 (
    echo [3/4] [Note] Ollama is not installed - advice uses the built-in rule book; photo readers are off.
) else (
    echo [3/4] Loading the local AI model gemma3:4b ...
    powershell -NoProfile -Command ^
      "try { Invoke-RestMethod -Method Post -Uri 'http://localhost:11434/api/generate' -Body '{\"model\":\"gemma3:4b\",\"keep_alive\":\"24h\"}' -ContentType 'application/json' -TimeoutSec 180 | Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
    if errorlevel 1 (echo       [WARN] gemma3:4b did not load - run:  ollama pull gemma3:4b) else (echo       gemma3:4b ready.)
)

REM ---- 4. Phone (USB) and website
echo [4/4] Phone and website ...
set "PHONE="
for /f "skip=1 tokens=1,2" %%a in ('adb devices 2^>nul') do if "%%b"=="device" set "PHONE=%%a"
if defined PHONE (
    adb reverse tcp:8000 tcp:8000 >nul 2>&1
    adb shell monkey -p com.example.agrobot_flutter_app -c android.intent.category.LAUNCHER 1 >nul 2>&1
    echo       Phone found on USB - AGROBOTAI opened on the phone. In the app use server http://127.0.0.1:8000
) else (
    echo       No phone on USB. Either:
    echo         - plug the phone in with USB ^(USB debugging on^) and double-click this file again, or
    echo         - keep the phone on the same Wi-Fi and in the app tap Login - Change server - Find server on Wi-Fi.
)
start "" "http://localhost:8000"
start "" "http://localhost:8000/#farm"

echo.
echo =====================================================================
echo   READY
echo     Website (diagnosis)   : http://localhost:8000
echo     Farmer page           : http://localhost:8000/#farm
echo     Admin page            : http://localhost:8000/#admin
echo     Disease guide/posters : http://localhost:8000/#library
echo   To stop: close the "AGROBOTAI AI Server" window.
echo =====================================================================
pause
