@echo off
REM Kucukyali Otel - Windows icin .exe paketi olusturur (sadece Windows'ta calistirin).
REM --onedir: JSON dosyalari yazilabilir kalsin ve program hizli acilsin diye tek dosya yerine klasor.
REM Cikti: dist\KucukyaliOtel\KucukyaliOtel.exe  (data\ klasoru ilk calistirmada olusur)
REM Betik calistirma klasorunde; paket proje kokunde olusturulur
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo Once calistirma\kur.bat dosyasini calistirin.
    pause
    exit /b 1
)
.venv\Scripts\python -m pip install pyinstaller
.venv\Scripts\pyinstaller --noconsole --onedir --name KucukyaliOtel --hidden-import babel.numbers --collect-data babel main.py
REM Oda resimleri exe'nin yanina kopyalanir (sonradan degistirilebilsin diye)
xcopy /E /I /Y assets dist\KucukyaliOtel\assets
echo.
echo Paket hazir: dist\KucukyaliOtel\KucukyaliOtel.exe
pause
