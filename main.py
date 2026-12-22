"""
Uygulamanın başlangıç noktası. Önce gerekli paketlerin (tkcalendar, matplotlib, pillow) kurulu
olduğunu kontrol eder, sonra veriyi yükleyip ana pencereyi açar.
Çalıştırma: python main.py  (ya da calistirma/baslat.bat / calistirma/baslat.sh)
"""

import os
import sys
from pathlib import Path

import config

# Windows'ta Python 3.13 sanal ortamında (venv) Tcl/Tk yolu bazen bulunamaz (init.tcl hatası).
if sys.platform == "win32":
    _tcl_klasor = Path(sys.base_prefix) / "tcl"
    for _env_adi, _alt_klasor in (("TCL_LIBRARY", "tcl8.6"), ("TK_LIBRARY", "tk8.6")):
        _aday = _tcl_klasor / _alt_klasor
        if _env_adi not in os.environ and _aday.is_dir():
            os.environ[_env_adi] = str(_aday)

# Tkinter yoksa mesaj kutusu da açılamaz; bu yüzden uyarı konsola yazılır.
try:
    import tkinter as tk
    from tkinter import messagebox
except ImportError:
    print("Tkinter bulunamadı. Linux'ta: sudo apt install python3-tk  "
          "(ayrıntılar: calistirma/calistirma_rehberi.md). Eksikleri görmek için: "
          "python calistirma/kontrol.py")
    sys.exit(1)


def check_paketler() -> list:
    """Kurulu olmayan paketlerin adlarını döndürür."""
    eksikler = []
    for modul in config.GEREKLI_PAKETLER:
        try:
            __import__(modul)
        except ImportError:
            eksikler.append(config.GEREKLI_PAKETLER[modul])
    return eksikler


def show_baslangic_hatasi(baslik: str, mesaj: str):
    """Ana pencere açılmadan önceki hatalar için geçici, görünmez bir Tk penceresi kullanır."""
    kok = tk.Tk()
    kok.withdraw()
    messagebox.showerror(baslik, mesaj, parent=kok)
    kok.destroy()


def main():
    if sys.version_info < config.MIN_PYTHON:
        show_baslangic_hatasi("Python sürümü eski",
                              "Bu program Python 3.9 veya üstünü gerektirir. Kurulu sürüm: "
                              + sys.version.split()[0] + ".")
        sys.exit(1)
    eksikler = check_paketler()
    if eksikler:
        show_baslangic_hatasi(
            "Eksik paket",
            "Eksik paket: " + ", ".join(eksikler) + ".\n\nLütfen calistirma klasöründeki kur.bat "
            "(Linux/macOS: kur.sh) dosyasını çalıştırın, ardından programı aynı klasördeki "
            "baslat.bat (baslat.sh) ile açın.")
        sys.exit(1)

    # Paketler kesin kurulu olduğu için GUI modülleri burada içe aktarılır
    from backend.hatalar import OtelHatasi
    from backend.services import OtelYonetimi
    from backend.storage import JsonDepo
    from gui.app import OtelApp

    try:
        otel = OtelYonetimi(JsonDepo(config.DATA_DIR))
    except OtelHatasi as hata:
        show_baslangic_hatasi("Veri dosyası okunamadı", str(hata))
        sys.exit(1)
    except OSError as hata:
        show_baslangic_hatasi("Veri klasörüne erişilemedi",
                              str(config.DATA_DIR) + " klasörü okunamadı ya da yazılamadı.\n\n"
                              + str(hata))
        sys.exit(1)

    uygulama = OtelApp(otel)
    uygulama.mainloop()


if __name__ == "__main__":
    main()
