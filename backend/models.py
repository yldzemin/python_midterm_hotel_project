"""
Veri modelleri: Oda, Musteri ve Rezervasyon.
Her sınıf JSON'a yazılabilmek için to_dict() içerir; JSON'dan okumak için dosya sonundaki
parse_oda / parse_musteri / parse_rezervasyon fonksiyonları (from_dict karşılığı) kullanılır.
Bu sınıflarda iş kuralı yoktur; kurallar services.py içindedir.
"""

from datetime import date

import config
from backend.utils import parse_iso_tarih, format_iso_tarih


class Oda:
    """Otelin bir odası: numara, tip, kaç kişi aldığı ve gecelik fiyatı."""

    def __init__(self, oda_no: str, tip: str, kapasite: int, gecelik_fiyat: int):
        self.oda_no = oda_no
        self.tip = tip
        self.kapasite = kapasite
        self.gecelik_fiyat = gecelik_fiyat

    def to_dict(self) -> dict:
        """Odayı JSON'a yazılacak sözlüğe çevirir."""
        return {
            "oda_no": self.oda_no,
            "tip": self.tip,
            "kapasite": self.kapasite,
            "gecelik_fiyat": self.gecelik_fiyat,
        }



class Musteri:
    """Rezervasyonu yapan kişi. Ayrı bir müşteri dosyası yok; rezervasyonun içinde saklanır."""

    def __init__(self, ad: str, soyad: str, telefon: str):
        self.ad = ad
        self.soyad = soyad
        self.telefon = telefon

    def get_tam_ad(self) -> str:
        """'Ad Soyad' biçiminde tam adı döndürür."""
        return self.ad + " " + self.soyad

    def to_dict(self) -> dict:
        """Müşteriyi JSON'a yazılacak sözlüğe çevirir."""
        return {"ad": self.ad, "soyad": self.soyad, "telefon": self.telefon}



class Rezervasyon:
    """
    Bir odanın belirli tarihler için ayrılması.
    oda_tipi ve gecelik_fiyat rezervasyon anındaki değerlerin kopyasıdır: oda sonradan
    değişse ya da silinse bile eski rezervasyonun bilgisi ve ücreti bozulmaz.
    """

    def __init__(self, rez_no: str, musteri: Musteri, oda_no: str, oda_tipi: str,
                 giris: date, cikis: date, kisi_sayisi: int, gecelik_fiyat: int,
                 toplam_ucret: float, durum: str, olusturma_tarihi: date):
        self.rez_no = rez_no
        self.musteri = musteri
        self.oda_no = oda_no
        self.oda_tipi = oda_tipi
        self.giris = giris
        self.cikis = cikis
        self.kisi_sayisi = kisi_sayisi
        self.gecelik_fiyat = gecelik_fiyat
        self.toplam_ucret = toplam_ucret
        self.durum = durum
        self.olusturma_tarihi = olusturma_tarihi

    def get_gece_sayisi(self) -> int:
        """Konaklanan gece sayısı: çıkış ile giriş arasındaki gün farkı."""
        return (self.cikis - self.giris).days

    def is_aktif(self) -> bool:
        """Rezervasyon iptal edilmemişse True."""
        return self.durum == config.DURUM_AKTIF

    def check_tarihte_konakliyor(self, tarih: date) -> bool:
        """Misafir o gece otelde mi? Çıkış günü sayılmaz: giris <= tarih < cikis."""
        return self.giris <= tarih < self.cikis

    def to_dict(self) -> dict:
        """Rezervasyonu JSON'a yazılacak sözlüğe çevirir. Tarihler ISO biçiminde yazılır."""
        return {
            "rez_no": self.rez_no,
            "musteri": self.musteri.to_dict(),
            "oda_no": self.oda_no,
            "oda_tipi": self.oda_tipi,
            "giris": format_iso_tarih(self.giris),
            "cikis": format_iso_tarih(self.cikis),
            "kisi_sayisi": self.kisi_sayisi,
            "gecelik_fiyat": self.gecelik_fiyat,
            "toplam_ucret": self.toplam_ucret,
            "durum": self.durum,
            "olusturma_tarihi": format_iso_tarih(self.olusturma_tarihi),
        }


# ---------------------------------------------------------------- JSON'dan okuma

def parse_oda(veri: dict) -> Oda:
    """JSON'dan okunan sözlükten Oda nesnesi oluşturur."""
    return Oda(
        str(veri["oda_no"]),
        veri["tip"],
        int(veri["kapasite"]),
        int(veri["gecelik_fiyat"]),
    )


def parse_musteri(veri: dict) -> Musteri:
    """JSON sözlüğünden Musteri nesnesi oluşturur."""
    return Musteri(veri["ad"], veri["soyad"], veri["telefon"])


def parse_rezervasyon(veri: dict) -> Rezervasyon:
    """JSON sözlüğünden Rezervasyon nesnesi oluşturur. ISO tarihler date nesnesine çevrilir."""
    return Rezervasyon(
        veri["rez_no"],
        parse_musteri(veri["musteri"]),
        str(veri["oda_no"]),
        veri["oda_tipi"],
        parse_iso_tarih(veri["giris"]),
        parse_iso_tarih(veri["cikis"]),
        int(veri["kisi_sayisi"]),
        int(veri["gecelik_fiyat"]),
        float(veri["toplam_ucret"]),
        veri["durum"],
        parse_iso_tarih(veri["olusturma_tarihi"]),
    )
