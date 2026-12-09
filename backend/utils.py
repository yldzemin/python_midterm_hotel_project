"""
Yardımcı fonksiyonlar: tarih okuma/biçimlendirme, para biçimi, Türkçe küçük harf
ve girdi doğrulayıcıları. Doğrulayıcılar hata durumunda DogrulamaHatasi fırlatır,
başarılıysa temizlenmiş değeri döndürür.
"""

from datetime import date, datetime

import config
from backend.hatalar import DogrulamaHatasi


# ---------------------------------------------------------------- tarih

def get_bugun() -> date:
    """Bugünün tarihini döndürür (tek yerden alınsın diye)."""
    return date.today()


def parse_tarih(metin: str, alan_adi: str = "Tarih") -> date:
    """'GG.AA.YYYY' metnini date nesnesine çevirir. 30.02 gibi gerçek olmayan tarihleri reddeder."""
    metin = str(metin).strip()
    if metin == "":
        raise DogrulamaHatasi(alan_adi + " boş bırakılamaz.")
    try:
        return datetime.strptime(metin, config.TARIH_BICIMI_GUI).date()
    except ValueError:
        raise DogrulamaHatasi(
            alan_adi + " geçerli bir tarih değil (" + metin + "). Biçim GG.AA.YYYY olmalı."
        )


def get_tarih(deger, alan_adi: str = "Tarih") -> date:
    """Değer zaten date ise aynen döndürür, metinse parse_tarih ile çevirir."""
    if isinstance(deger, date):
        return deger
    return parse_tarih(deger, alan_adi)


def parse_iso_tarih(metin: str) -> date:
    """JSON'daki 'YYYY-AA-GG' metnini date nesnesine çevirir."""
    return datetime.strptime(metin, config.TARIH_BICIMI_JSON).date()


def format_iso_tarih(tarih: date) -> str:
    """date nesnesini JSON için 'YYYY-AA-GG' metnine çevirir."""
    return tarih.strftime(config.TARIH_BICIMI_JSON)


def format_tarih(tarih: date) -> str:
    """date nesnesini arayüz için 'GG.AA.YYYY' metnine çevirir."""
    return tarih.strftime(config.TARIH_BICIMI_GUI)


def format_ay(ay_anahtari: str) -> str:
    """'2026-10' → 'Eki 2026' (grafik etiketleri için)."""
    yil, ay = ay_anahtari.split("-")
    return config.AY_ADLARI[int(ay) - 1] + " " + yil


def format_uzun_tarih(tarih: date) -> str:
    """date(2026, 12, 9) → 'Çarşamba · 9 Aralık 2026' (dijital saatin altında)."""
    return (config.GUN_ADLARI[tarih.weekday()] + " · " + str(tarih.day) + " "
            + config.AY_ADLARI_UZUN[tarih.month - 1] + " " + str(tarih.year))


def validate_tarih_araligi(giris: date, cikis: date, gecmise_izin: bool = False) -> int:
    """
    Giriş-çıkış aralığını kontrol eder ve gece sayısını döndürür.
    gecmise_izin=False ise (müşteri tarafı) giriş bugünden önce olamaz.
    """
    if not gecmise_izin and giris < get_bugun():
        raise DogrulamaHatasi("Giriş tarihi bugünden önce olamaz.")
    if cikis == giris:
        raise DogrulamaHatasi("Çıkış tarihi girişle aynı gün olamaz. En az 1 gece seçilmeli.")
    if cikis < giris:
        raise DogrulamaHatasi("Çıkış tarihi giriş tarihinden sonra olmalı.")
    gece = (cikis - giris).days
    if gece > config.MAX_GECE:
        raise DogrulamaHatasi(
            "En fazla " + str(config.MAX_GECE) + " gece rezervasyon yapılabilir (seçilen: "
            + str(gece) + " gece)."
        )
    return gece


# ---------------------------------------------------------------- metin

def tr_lower(metin: str) -> str:
    """
    Türkçe kurallara uygun küçük harf. Python'da "İ".lower() 'i̇' (noktalı iki karakter)
    üretir; bu yüzden önce I→ı ve İ→i dönüşümü elle yapılır, sonra lower() çağrılır.
    """
    metin = metin.replace("I", "ı").replace("İ", "i")
    return metin.lower()


def get_bas_harfler(ad_soyad: str) -> str:
    """
    İlk ismin ve soyadın baş harfleri: "Selin Karaca" → "SK",
    "Mehmet Emin Yıldız" → "MY" (ortadaki isim atlanır).
    """
    kelimeler = ad_soyad.split()
    if len(kelimeler) == 0:
        return ""
    if len(kelimeler) == 1:
        return tr_upper(kelimeler[0][0])
    return tr_upper(kelimeler[0][0] + kelimeler[-1][0])


def tr_upper(metin: str) -> str:
    """
    Türkçe kurallara uygun büyük harf. Python'da "i".upper() 'I' verir ("Giriş" → "GIRIŞ");
    bu yüzden önce i→İ ve ı→I dönüşümü elle yapılır, sonra upper() çağrılır.
    """
    metin = metin.replace("i", "İ").replace("ı", "I")
    return metin.upper()


def format_para(tutar) -> str:
    """1850 → '1.850 TL', 1234.5 → '1.234,50 TL'. Binlik ayırıcı nokta, ondalık virgül."""
    tutar = round(float(tutar), 2)
    if tutar == int(tutar):
        metin = "{:,}".format(int(tutar))
    else:
        metin = "{:,.2f}".format(tutar)
    # İngilizce biçimdeki , ve . karakterlerini Türkçe biçime çevir
    metin = metin.replace(",", "#").replace(".", ",").replace("#", ".")
    return metin + " TL"


def format_yuzde(oran: float) -> str:
    """72.22 → '%72,2'. Tam sayıysa ondalık yazılmaz."""
    oran = round(oran, 1)
    if oran == int(oran):
        return "%" + str(int(oran))
    return "%" + str(oran).replace(".", ",")


# ---------------------------------------------------------------- doğrulayıcılar

def validate_isim(metin: str, alan_adi: str) -> str:
    """Ad/soyad: en az 2 harf, sadece harf ve boşluk (Türkçe harfler dahil)."""
    metin = " ".join(str(metin).split())  # baştaki/sondaki ve çift boşlukları temizle
    if metin == "":
        raise DogrulamaHatasi(alan_adi + " boş bırakılamaz.")
    harf_sayisi = 0
    for karakter in metin:
        if karakter.isalpha():
            harf_sayisi += 1
        elif karakter != " ":
            raise DogrulamaHatasi(alan_adi + " sadece harflerden oluşmalı.")
    if harf_sayisi < config.MIN_ISIM_HARF:
        raise DogrulamaHatasi(
            alan_adi + " en az " + str(config.MIN_ISIM_HARF) + " harf olmalı."
        )
    return metin


def validate_telefon(metin: str) -> str:
    """Boşluklar temizlenir; 05 ile başlayan 11 haneli numara olmalı."""
    temiz = str(metin).replace(" ", "")
    if temiz == "":
        raise DogrulamaHatasi("Telefon boş bırakılamaz.")
    if not temiz.isdigit():
        raise DogrulamaHatasi("Telefon sadece rakamlardan oluşmalı.")
    if len(temiz) != config.TELEFON_HANE or not temiz.startswith(config.TELEFON_BASI):
        raise DogrulamaHatasi(
            "Telefon 05 ile başlayan 11 haneli bir numara olmalı (örnek: 0532 123 45 67)."
        )
    return temiz


def validate_pozitif_tam_sayi(deger, alan_adi: str) -> int:
    """Metin ya da sayıyı pozitif tam sayıya çevirir. Harf, ondalık, sıfır ve negatif reddedilir."""
    metin = str(deger).strip()
    if metin == "":
        raise DogrulamaHatasi(alan_adi + " boş bırakılamaz.")
    # isdigit() eksi işaretini ve noktayı kabul etmez, bu yüzden ayrı kontrol ediyoruz
    if metin.startswith("-") and metin[1:].isdigit():
        raise DogrulamaHatasi(alan_adi + " negatif olamaz.")
    if not metin.isdigit():
        raise DogrulamaHatasi(alan_adi + " tam sayı olmalı (girilen: " + metin + ").")
    sayi = int(metin)
    if sayi <= 0:
        raise DogrulamaHatasi(alan_adi + " sıfırdan büyük olmalı.")
    return sayi


def validate_kisi_sayisi(deger) -> int:
    """Kişi sayısı 1 ile MAX_KISI arasında tam sayı olmalı."""
    kisi = validate_pozitif_tam_sayi(deger, "Kişi sayısı")
    if kisi > config.MAX_KISI:
        raise DogrulamaHatasi("Kişi sayısı en fazla " + str(config.MAX_KISI) + " olabilir.")
    return kisi


def validate_opsiyonel_fiyat(deger, alan_adi: str):
    """Boşsa None döner (filtre uygulanmaz), doluysa pozitif tam sayı olmalı."""
    if deger is None or str(deger).strip() == "":
        return None
    return validate_pozitif_tam_sayi(deger, alan_adi)


def validate_oda_no(metin: str) -> str:
    """Oda numarası 1-4 haneli rakam olmalı."""
    metin = str(metin).strip()
    if metin == "":
        raise DogrulamaHatasi("Oda numarası boş bırakılamaz.")
    if not metin.isdigit() or len(metin) > config.ODA_NO_MAX_HANE:
        raise DogrulamaHatasi(
            "Oda numarası 1-" + str(config.ODA_NO_MAX_HANE) + " haneli bir sayı olmalı."
        )
    return metin


def validate_oda_tipi(tip: str) -> str:
    """Oda tipi config.ODA_TIPLERI listesinden biri olmalı."""
    if tip not in config.ODA_TIPLERI:
        raise DogrulamaHatasi("Lütfen listeden bir oda tipi seçin.")
    return tip


# ---------------------------------------------------------------- ücret

def calc_ucret_detay(gecelik: int, giris: date, cikis: date) -> dict:
    """
    Konaklama ücretini kalem kalem hesaplar (fişte satır satır gösterilir).
      ara_toplam       = gece * gecelik
      hafta_sonu_farki = Cuma/Cumartesi gecesi sayısı * gecelik * %20
      indirim          = (ara_toplam + hafta_sonu_farki) * %10   (7 gece ve üstü)
      toplam           = ara_toplam + hafta_sonu_farki - indirim
    """
    gece = (cikis - giris).days
    ara_toplam = gece * gecelik

    # Her geceyi tek tek dolaşıp Cuma (4) ve Cumartesi (5) gecelerini say
    hafta_sonu_gece = 0
    for i in range(gece):
        gecenin_tarihi = date.fromordinal(giris.toordinal() + i)
        if gecenin_tarihi.weekday() in config.HAFTA_SONU_GUNLERI:
            hafta_sonu_gece += 1
    hafta_sonu_farki = hafta_sonu_gece * gecelik * config.HAFTA_SONU_ZAM_ORANI

    indirim = 0.0
    if gece >= config.UZUN_KONAKLAMA_GECE:
        indirim = (ara_toplam + hafta_sonu_farki) * config.UZUN_KONAKLAMA_INDIRIM

    toplam = round(ara_toplam + hafta_sonu_farki - indirim, 2)
    return {
        "gece": gece,
        "gecelik": gecelik,
        "ara_toplam": ara_toplam,
        "hafta_sonu_gece": hafta_sonu_gece,
        "hafta_sonu_farki": round(hafta_sonu_farki, 2),
        "indirim": round(indirim, 2),
        "toplam": toplam,
    }
