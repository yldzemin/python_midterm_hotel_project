#!/usr/bin/env bash
# Küçükyalı Otel - örnek veriyi sıfırlama (Linux / macOS). Sunumdan önce çalıştırın.
# data/ klasöründeki odalar, rezervasyonlar ve yönetici hesabı örnek veriyle değiştirilir.
cd "$(dirname "$0")/.."          # betik calistirma/ içinde; işler proje kökünde yapılır
if [ ! -x .venv/bin/python ]; then
    echo "Sanal ortam bulunamadı. Önce calistirma/kur.sh dosyasını çalıştırın."
    exit 1
fi
read -r -p "Bütün rezervasyonlar silinip örnek veri yazılacak. Devam edilsin mi? (e/h) " cevap
if [ "$cevap" != "e" ]; then
    echo "Vazgeçildi."
    exit 0
fi
.venv/bin/python -m backend.ornek_veri
