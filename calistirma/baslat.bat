@echo off
REM Kucukyali Otel - baslatma (Windows). Once kur.bat calistirilmali.
REM Betik calistirma klasorunde; program proje kokunden acilir
cd /d "%~dp0.."
if not exist ".venv\Scripts\pythonw.exe" (
    echo Sanal ortam bulunamadi. Once calistirma\kur.bat dosyasini calistirin.
    pause
    exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" main.py
