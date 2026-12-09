#!/usr/bin/env bash
# Küçükyalı Otel - başlatma (Linux / macOS). Önce calistirma/kur.sh çalıştırılmalı.
cd "$(dirname "$0")/.."          # betik calistirma/ içinde; program proje kökünden açılır
if [ ! -x .venv/bin/python ]; then
    echo "Sanal ortam bulunamadı. Önce calistirma/kur.sh dosyasını çalıştırın."
    exit 1
fi
.venv/bin/python main.py
