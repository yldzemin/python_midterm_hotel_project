"""
Örnek veri üretici: 18 oda, 35 rezervasyon ve yönetici hesabı.
Rezervasyon tarihleri BUGÜNE GÖRE hesaplanır; demo hangi gün yapılırsa yapılsın bugün
13 oda doludur (%72,2). Sunumdan önce sıfırlamak için (proje kökünden):
python -m backend.ornek_veri   ya da   calistirma/veri_sifirla.bat (.sh)
"""

from datetime import date, timedelta

import config
from backend.models import Oda, Musteri, Rezervasyon
from backend.utils import calc_ucret_detay, get_bugun

# (oda_no, tip, kapasite, gecelik_fiyat) — 3 kat x 6 oda
ODA_LISTESI = [
    ("101", "Tek Kişilik", 1, 1350), ("102", "Tek Kişilik", 1, 1350),
    ("103", "Tek Kişilik", 1, 1350), ("104", "Çift Kişilik", 2, 1950),
    ("105", "Çift Kişilik", 2, 1950), ("106", "Aile Odası", 4, 2750),
    ("201", "Tek Kişilik", 1, 1350), ("202", "Tek Kişilik", 1, 1350),
    ("203", "Çift Kişilik", 2, 1950), ("204", "Çift Kişilik", 2, 1950),
    ("205", "Aile Odası", 4, 2750), ("206", "Suit", 3, 4450),
    ("301", "Çift Kişilik", 2, 1950), ("302", "Çift Kişilik", 2, 1950),
    ("303", "Çift Kişilik", 2, 1950), ("304", "Aile Odası", 4, 2750),
    ("305", "Aile Odası", 4, 2750), ("306", "Suit", 3, 4450),
]

# 24 farklı müşteri (telefonlar sahtedir)
MUSTERI_LISTESI = [
    ("Defne", "Aksoy", "05324417820"), ("Kerem", "Yıldırım", "05051236694"),
    ("Nehir", "Çelik", "05427781203"), ("Ozan", "Kurt", "05366120457"),
    ("Ilgaz", "Şahin", "05458830911"), ("Zehra", "Öztürk", "05312298746"),
    ("Baran", "Aydın", "05074409358"), ("İpek", "Koç", "05389917262"),
    ("Tuna", "Arslan", "05436652180"), ("Selin", "Doğan", "05551873045"),
    ("Emir", "Güneş", "05302264519"), ("Lâl", "Erdem", "05417738625"),
    ("Arda", "Kılıç", "05069345172"), ("Ece", "Polat", "05346628031"),
    ("Umut", "Karaca", "05558104927"), ("Duru", "Ateş", "05327713658"),
    ("Mert", "Uçar", "05403398214"), ("Su", "Bayram", "05352650789"),
    ("Kaan", "Tekin", "05065529430"), ("Asya", "Yalçın", "05445017366"),
    ("Onur", "Sarı", "05371186402"), ("Ilgın", "Özer", "05318842075"),
    ("Cem", "Avcı", "05427360518"), ("Nil", "Bozkurt", "05059927143"),
]

# (oda_no, giriş günü bugüne göre, gece, kişi, müşteri sırası, durum)
# Aynı odadaki aktif rezervasyonlar birbiriyle çakışmayacak şekilde seçildi.
REZERVASYON_PLANI = [
    # --- Geçmiş (9): çıkışı bugün ya da daha önce
    ("106", -40, 5, 3, 0, "Aktif"),
    ("302", -30, 8, 2, 1, "Aktif"),
    ("204", -25, 2, 2, 2, "Aktif"),
    ("206", -20, 3, 3, 3, "Aktif"),
    ("305", -15, 6, 4, 4, "Aktif"),
    ("104", -12, 4, 2, 5, "Aktif"),
    ("101", -10, 5, 1, 6, "Aktif"),
    ("303", -4, 4, 2, 7, "Aktif"),      # bugün çıkış yapıyor
    ("103", -3, 3, 1, 8, "Aktif"),      # bugün çıkış yapıyor
    # --- Bugün otelde olanlar (13)
    ("301", -6, 7, 2, 9, "Aktif"),      # 7 gece: uzun konaklama indirimi
    ("205", -5, 6, 3, 10, "Aktif"),
    ("106", -4, 9, 4, 11, "Aktif"),     # 9 gece: indirim + hafta sonu
    ("104", -3, 5, 2, 12, "Aktif"),
    ("304", -3, 4, 4, 13, "Aktif"),
    ("101", -2, 4, 1, 14, "Aktif"),
    ("203", -2, 3, 2, 15, "Aktif"),
    ("302", -2, 5, 2, 1, "Aktif"),      # Kerem Yıldırım tekrar geldi
    ("102", -1, 3, 1, 16, "Aktif"),
    ("201", -1, 2, 1, 17, "Aktif"),
    ("206", -1, 4, 2, 18, "Aktif"),
    ("105", 0, 2, 2, 19, "Aktif"),      # bugün giriş
    ("204", 0, 3, 2, 20, "Aktif"),      # bugün giriş
    # --- Gelecek (9)
    ("303", 1, 3, 2, 21, "Aktif"),
    ("306", 2, 4, 3, 22, "Aktif"),
    ("101", 3, 3, 1, 6, "Aktif"),
    ("105", 4, 2, 2, 23, "Aktif"),
    ("305", 5, 7, 4, 4, "Aktif"),       # 7 gece
    ("204", 6, 3, 2, 9, "Aktif"),
    ("202", 8, 2, 1, 16, "Aktif"),
    ("206", 10, 5, 2, 3, "Aktif"),
    ("104", 14, 4, 2, 0, "Aktif"),
    # --- İptal (4): oda bu tarihlerde yeniden kiralanabilir
    ("202", -8, 2, 1, 2, "İptal"),
    ("306", 0, 2, 3, 13, "İptal"),
    ("105", 1, 3, 2, 10, "İptal"),
    ("304", 7, 4, 4, 5, "İptal"),
]

ADMIN_LISTESI = [{"kullanici_adi": "admine", "sifre": "admine"}]

# Rezervasyonun giriş tarihinden kaç gün önce yapılmış sayılacağı
REZ_ON_GUN = 9


def get_plan_gunu(satir: tuple) -> int:
    """Sıralama anahtarı: plan satırının giriş günü (bugüne göre)."""
    return satir[1]


def build_odalar() -> list:
    """Örnek oda listesini Oda nesneleri olarak döndürür."""
    odalar = []
    for oda_no, tip, kapasite, fiyat in ODA_LISTESI:
        odalar.append(Oda(oda_no, tip, kapasite, fiyat))
    return odalar


def build_rezervasyonlar(bugun: date) -> list:
    """Planı bugüne göre gerçek tarihlere çevirir; rez_no giriş tarihine göre sıralı verilir."""
    fiyatlar = {}
    tipler = {}
    for oda_no, tip, kapasite, fiyat in ODA_LISTESI:
        fiyatlar[oda_no] = fiyat
        tipler[oda_no] = tip

    # Giriş tarihine göre sırala ki numaralar kronolojik olsun
    plan = sorted(REZERVASYON_PLANI, key=get_plan_gunu)
    rezervasyonlar = []
    for sira, satir in enumerate(plan):
        oda_no, gun, gece, kisi, musteri_sira, durum = satir
        giris = bugun + timedelta(days=gun)
        cikis = giris + timedelta(days=gece)
        ad, soyad, telefon = MUSTERI_LISTESI[musteri_sira]
        ucret = calc_ucret_detay(fiyatlar[oda_no], giris, cikis)["toplam"]
        olusturma = min(giris - timedelta(days=REZ_ON_GUN), bugun)
        rezervasyonlar.append(Rezervasyon(
            config.REZ_ON_EK + str(config.ILK_REZ_NO + sira),
            Musteri(ad, soyad, telefon), oda_no, tipler[oda_no],
            giris, cikis, kisi, fiyatlar[oda_no], ucret, durum, olusturma,
        ))
    return rezervasyonlar


def build_adminler() -> list:
    """Yönetici hesaplarını döndürür (düz metin, bilinçli tercih)."""
    return list(ADMIN_LISTESI)


if __name__ == "__main__":
    # "python -m backend.ornek_veri" ile çalıştırılınca data/ klasöründeki tüm dosyalar
    # örnek veriyle değiştirilir. (-m: paket içindeki dosya, proje kökünden modül olarak çalışır)
    from backend.storage import JsonDepo
    depo = JsonDepo(config.DATA_DIR)
    depo.save_odalar(build_odalar())
    depo.save_rezervasyonlar(build_rezervasyonlar(get_bugun()))
    depo.save_adminler(build_adminler())
    print("Örnek veri yazıldı: " + str(config.DATA_DIR))
