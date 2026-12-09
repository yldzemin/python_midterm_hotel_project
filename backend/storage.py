"""
JSON dosya işlemleri (veri kalıcılığı). JsonDepo odaları, rezervasyonları ve
yöneticileri data/ klasöründeki JSON dosyalarından okur ve yazar.
Dosya yoksa örnek veri oluşturulur; bozuksa ÜZERİNE YAZILMAZ, anlaşılır hata verilir.
"""

import json
import os
from pathlib import Path

import config
from backend import ornek_veri
from backend.hatalar import DepoHatasi
from backend.models import parse_oda, parse_rezervasyon
from backend.utils import get_bugun


class JsonDepo:
    """data/ klasöründeki üç JSON dosyasını yöneten sınıf."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.odalar_yolu = self.data_dir / config.ODALAR_DOSYA_ADI
        self.rezervasyonlar_yolu = self.data_dir / config.REZERVASYONLAR_DOSYA_ADI
        self.adminler_yolu = self.data_dir / config.ADMINLER_DOSYA_ADI

    # ------------------------------------------------------------ ilk kurulum

    def check_dosyalar(self):
        """Eksik dosya varsa örnek veriyle oluşturur. Var olan dosyaya dokunmaz."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.odalar_yolu.exists():
            self.save_odalar(ornek_veri.build_odalar())
        if not self.rezervasyonlar_yolu.exists():
            self.save_rezervasyonlar(ornek_veri.build_rezervasyonlar(get_bugun()))
        if not self.adminler_yolu.exists():
            self.save_adminler(ornek_veri.build_adminler())

    # ------------------------------------------------------------ okuma

    def load_odalar(self) -> list:
        """rooms.json dosyasını okuyup Oda listesi döndürür."""
        odalar = []
        for veri in self._read_json(self.odalar_yolu):
            try:
                odalar.append(parse_oda(veri))
            except (KeyError, ValueError, TypeError):
                raise DepoHatasi(self.get_kayit_hatasi(self.odalar_yolu, veri))
        return odalar

    def load_rezervasyonlar(self) -> list:
        """reservations.json dosyasını okuyup Rezervasyon listesi döndürür."""
        rezervasyonlar = []
        for veri in self._read_json(self.rezervasyonlar_yolu):
            try:
                rezervasyonlar.append(parse_rezervasyon(veri))
            except (KeyError, ValueError, TypeError):
                raise DepoHatasi(self.get_kayit_hatasi(self.rezervasyonlar_yolu, veri))
        return rezervasyonlar

    def load_adminler(self) -> list:
        """admins.json dosyasını okur, sözlük listesi döndürür."""
        return self._read_json(self.adminler_yolu)

    # ------------------------------------------------------------ yazma

    def save_odalar(self, odalar: list):
        """Oda listesini rooms.json dosyasına yazar."""
        veri = []
        for oda in odalar:
            veri.append(oda.to_dict())
        self._write_json(self.odalar_yolu, veri)

    def save_rezervasyonlar(self, rezervasyonlar: list):
        """Rezervasyon listesini reservations.json dosyasına yazar."""
        veri = []
        for rez in rezervasyonlar:
            veri.append(rez.to_dict())
        self._write_json(self.rezervasyonlar_yolu, veri)

    def save_adminler(self, adminler: list):
        """Yönetici listesini admins.json dosyasına yazar."""
        self._write_json(self.adminler_yolu, adminler)

    # ------------------------------------------------------------ yardımcılar

    def get_kayit_hatasi(self, yol: Path, veri) -> str:
        """Eksik ya da yanlış alanlı bir kayıt için anlaşılır hata mesajı üretir."""
        return (yol.name + " dosyasında hatalı bir kayıt var: " + str(veri)[:120]
                + " ... Dosyanın üzerine yazılmadı.")

    def _read_json(self, yol: Path) -> list:
        """JSON dosyasını okur. Bozuksa ya da beklenen yapıda değilse DepoHatasi fırlatır."""
        try:
            with open(yol, "r", encoding="utf-8") as dosya:
                veri = json.load(dosya)
        except FileNotFoundError:
            raise DepoHatasi(yol.name + " dosyası bulunamadı (" + str(yol) + ").")
        except json.JSONDecodeError as hata:
            raise DepoHatasi(
                yol.name + " dosyası bozuk (satır " + str(hata.lineno) + "). "
                "Dosyanın üzerine yazılmadı. Dosyayı düzeltin ya da "
                "calistirma/veri_sifirla betiğiyle örnek veriyi yeniden oluşturun."
            )
        if not isinstance(veri, list):
            raise DepoHatasi(yol.name + " dosyası bir liste içermeli.")
        return veri

    def _write_json(self, yol: Path, veri: list):
        """
        Güvenli yazma: önce .tmp dosyasına yazılır, sonra os.replace ile asıl dosyanın
        yerine konur. Yazma yarıda kesilirse asıl dosya bozulmaz.
        """
        self.data_dir.mkdir(parents=True, exist_ok=True)
        gecici_yol = yol.with_suffix(".tmp")
        with open(gecici_yol, "w", encoding="utf-8") as dosya:
            json.dump(veri, dosya, ensure_ascii=False, indent=2)
        os.replace(gecici_yol, yol)
