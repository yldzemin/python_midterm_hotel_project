"""
Kurulum kontrolü: programın çalışması için gerekenleri tek tek dener ve sonucu yazar.
Python sürümü, Tkinter, gerekli paketler ve data/ klasörüne yazma izni kontrol edilir.
Proje kökünden çalıştırılır: .venv/bin/python calistirma/kontrol.py
(Windows: .venv\\Scripts\\python calistirma\\kontrol.py)
"""

import os
import sys
from importlib import metadata
from pathlib import Path

# Bu dosya calistirma/ klasöründe; config.py ise bir üst klasörde (proje kökünde).
# Python'un config'i bulabilmesi için proje kökü arama yoluna eklenir.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402  (yol eklendikten sonra içe aktarılmalı)


def check_python() -> tuple:
    """Python sürümü en az config.MIN_PYTHON mu?"""
    surum = sys.version.split()[0]
    if sys.version_info >= config.MIN_PYTHON:
        return True, "Python " + surum
    return False, ("Python " + surum + " eski. Python 3.9 veya üstü gerekir "
                   "(python.org/downloads).")


def check_tkinter() -> tuple:
    """Tkinter içe aktarılabiliyor mu? (Linux'ta ayrı bir sistem paketiyle gelir.)"""
    try:
        import tkinter
    except ImportError:
        return False, ("Tkinter yok. Linux: sudo apt install python3-tk | macOS (Homebrew): "
                       "brew install python-tk | Windows: Python kurulumunda 'tcl/tk' seçin.")
    return True, "Tkinter (Tk " + str(tkinter.TkVersion) + ")"


def check_paket(modul: str, paket: str) -> tuple:
    """Bir pip paketi içe aktarılabiliyor mu?"""
    try:
        __import__(modul)
    except ImportError:
        return False, (paket + " kurulu değil. Çözüm: calistirma/kur.bat (ya da kur.sh) "
                       "veya pip install -r requirements.txt")
    # Sürüm pip'in kayıtlarından okunur (bazı paketlerin kendi yazdığı numara yanlış)
    try:
        surum = metadata.version(paket)
    except metadata.PackageNotFoundError:
        surum = ""
    return True, (paket + " " + surum).strip()


def check_veri_klasoru() -> tuple:
    """data/ klasörü oluşturulabiliyor ve içine yazılabiliyor mu?"""
    try:
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        deneme = config.DATA_DIR / "yazma_denemesi.tmp"
        deneme.write_text("deneme", encoding="utf-8")
        os.remove(deneme)
    except OSError as hata:
        return False, "data klasörüne yazılamıyor: " + str(hata)
    return True, "data klasörü yazılabilir (" + str(config.DATA_DIR) + ")"


def main():
    sonuclar = [check_python(), check_tkinter()]
    for modul in config.GEREKLI_PAKETLER:
        sonuclar.append(check_paket(modul, config.GEREKLI_PAKETLER[modul]))
    sonuclar.append(check_veri_klasoru())

    print("Küçükyalı Otel - kurulum kontrolü (" + sys.executable + ")")
    eksik_sayisi = 0
    for tamam, mesaj in sonuclar:
        if tamam:
            print("  [TAMAM] " + mesaj)
        else:
            print("  [EKSİK] " + mesaj)
            eksik_sayisi = eksik_sayisi + 1
    if eksik_sayisi == 0:
        print("Her şey hazır. Programı calistirma/baslat.bat (ya da baslat.sh) ile açın.")
        sys.exit(0)
    print(str(eksik_sayisi) + " eksik var. Yukarıdaki çözümleri uygulayıp tekrar deneyin.")
    sys.exit(1)


if __name__ == "__main__":
    main()
