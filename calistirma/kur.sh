#!/usr/bin/env bash
# Küçükyalı Otel - kurulum (Linux / macOS)
# Python ve Tkinter'i kontrol eder, .venv sanal ortamını oluşturur, gerekli paketleri kurar
# ve sonunda kontrol.py ile her şeyin hazır olduğunu doğrular.
# Ayrıntılar: calistirma/calistirma_rehberi.md
set -e
cd "$(dirname "$0")/.."          # betik calistirma/ içinde; işler proje kökünde yapılır

if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 bulunamadı."
    echo "  Linux: sudo apt install python3 python3-venv python3-tk"
    echo "  macOS: python.org/downloads adresinden Python 3 kurun"
    exit 1
fi
if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"; then
    echo "Python 3.9 veya üstü gerekir. Kurulu sürüm: $(python3 --version)"
    exit 1
fi
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Tkinter bulunamadı."
    echo "  Linux (Ubuntu/Debian): sudo apt install python3-tk"
    echo "  Linux (Fedora):        sudo dnf install python3-tkinter"
    echo "  macOS (Homebrew):      brew install python-tk"
    exit 1
fi
if ! python3 -m venv .venv; then
    echo "Sanal ortam oluşturulamadı. Linux'ta: sudo apt install python3-venv"
    exit 1
fi
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
echo
.venv/bin/python calistirma/kontrol.py
