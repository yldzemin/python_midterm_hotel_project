@echo off
REM Kucukyali Otel - kurulum (Windows)
REM Python ve Tkinter'i kontrol eder, .venv sanal ortamini olusturur, paketleri kurar
REM ve sonunda kontrol.py ile her seyin hazir oldugunu dogrular. Ayrintilar: calistirma\calistirma_rehberi.md
chcp 65001 >nul
REM Betik calistirma klasorunde; isler proje kokunde yapilir
cd /d "%~dp0.."

where python >nul 2>nul
if errorlevel 1 (
    echo Python bulunamadi. python.org adresinden Python 3.9 veya ustunu kurun
    echo ve kurulumda "Add python.exe to PATH" secenegini isaretleyin.
    pause
    exit /b 1
)
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"
if errorlevel 1 (
    echo Python 3.9 veya ustu gerekir. python.org adresinden yeni surumu kurun.
    pause
    exit /b 1
)
python -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo Tkinter bulunamadi. Python kurulumunu "Modify" ile acip
    echo "tcl/tk and IDLE" secenegini isaretleyin.
    pause
    exit /b 1
)

python -m venv .venv
if errorlevel 1 (
    echo Sanal ortam olusturulamadi.
    pause
    exit /b 1
)
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Paketler kurulamadi. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)
echo.
.venv\Scripts\python calistirma\kontrol.py
pause
