@echo off
REM Kucukyali Otel - ornek veriyi sifirlama (Windows). Sunumdan once calistirin.
REM data klasorundeki odalar, rezervasyonlar ve yonetici hesabi ornek veriyle degistirilir.
chcp 65001 >nul
REM Betik calistirma klasorunde; isler proje kokunde yapilir
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo Sanal ortam bulunamadi. Once calistirma\kur.bat dosyasini calistirin.
    pause
    exit /b 1
)
set /p cevap="Butun rezervasyonlar silinip ornek veri yazilacak. Devam edilsin mi? (e/h) "
if /i not "%cevap%"=="e" (
    echo Vazgecildi.
    pause
    exit /b 0
)
.venv\Scripts\python -m backend.ornek_veri
pause
