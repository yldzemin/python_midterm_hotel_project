"""
Uygulamanın tüm sabitleri bu dosyada durur: otel adı, dosya yolları,
fiyat kuralları ve girdi limitleri. Kodun geri kalanında "sihirli sayı" yoktur.
"""

import sys
from pathlib import Path

# --- Çalışma ortamı (main.py ve kontrol.py kullanır) ---
MIN_PYTHON = (3, 9)
# import adı -> pip ile kurulan paket adı (Pillow, "PIL" adıyla import edilir)
GEREKLI_PAKETLER = {"tkcalendar": "tkcalendar", "matplotlib": "matplotlib", "PIL": "pillow"}

# --- Otel bilgisi ---
OTEL_ADI = "Küçükyalı"
OTEL_ALT_YAZI = "otel · 1987"
OTEL_TANITIM = "Deniz kıyısında, on sekiz odalı küçük bir aile oteli."

# --- Yollar ---
# PyInstaller ile paketlenmiş (frozen) hâlde .exe'nin yanındaki klasör kullanılır,
# böylece data/ klasörü yazılabilir kalır.
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
ODALAR_DOSYA_ADI = "rooms.json"
REZERVASYONLAR_DOSYA_ADI = "reservations.json"
ADMINLER_DOSYA_ADI = "admins.json"

# Oda tipi resimleri. Dosya adı aynı kaldığı sürece resimler değiştirilebilir;
# .png, .jpg, .jpeg ve .webp uzantıları kabul edilir. Önerilen boyut: 1200 x 800.
RESIM_DIR = BASE_DIR / "assets" / "odalar"
RESIM_UZANTILARI = [".png", ".jpg", ".jpeg", ".webp"]

# --- Ana sayfa slaytları ---
# Otel fotoğrafları assets/otel klasöründe; aynı adla kendi fotoğraflarınızı koyabilirsiniz.
OTEL_FOTO_DIR = BASE_DIR / "assets" / "otel"
OTEL_FOTOLARI = ["otel_1", "otel_2", "otel_3", "otel_4", "otel_5"]   # gösterilme sırası
FOTO_SLAYT_SURESI_MS = 10000       # fotoğraf 10 saniyede bir değişir
YORUM_SLAYT_SURESI_MS = 15000      # yorum 15 saniyede bir kayar
SLAYT_GECIS_ADIMI = 16             # geçiş animasyonu kaç karede tamamlanır
SLAYT_GECIS_ARALIGI_MS = 30        # iki kare arası süre

# Ana sayfadaki misafir yorumları (örnek metinler)
YORUMLAR = [
    {"ad": "Mehmet Emin Yıldız", "sehir": "İstanbul", "puan": 5,
     "metin": "Rezervasyon sistemini yazan kişi olarak tarafsız değilim: 5 yıldız. "
              "Tek şikâyetim, kahvaltıda simitlerin benden hızlı bitmesi."},
    # Çince: "Bu yazıyı çevirmeye uğraşacak kadar meraklı olduğun için tebrik ederim."
    {"ad": "Wang Fang", "sehir": "Şanghay", "puan": 5,
     "metin": "恭喜你！你竟然好奇到愿意费心翻译这段文字。"},
    {"ad": "Basri Arın", "sehir": "Ankara", "puan": 4,
     "metin": "Deniz manzaralı oda istedim, deniz gerçekten oradaydı. Bir yıldızı martı "
              "götürdü: sabah altıda balkonda bana nutuk attı."},
    # Bulgarca (Kiril alfabesi): aynı cümle
    {"ad": "Elena Petrova", "sehir": "Sofya", "puan": 4,
     "metin": "Поздравявам те, че си толкова любопитен, че да се опиташ "
              "да преведеш този текст."},
    {"ad": "Sabri Yılmaz", "sehir": "Bursa", "puan": 5,
     "metin": "Çıkış günü ücretlendirilmiyor diye her gün çıkış yapmayı denedim. "
              "Sistem izin vermedi ama resepsiyon çok güldü."},
    {"ad": "Zeynep Tunalı", "sehir": "Eskişehir", "puan": 5,
     "metin": "Rezervasyon çok kolaydı, giriş beş dakika sürdü. Odadan bakınca kendinizi "
              "bir tablonun içinde hissediyorsunuz."},
]

# --- Oda ve rezervasyon sabitleri ---
ODA_TIPLERI = ["Tek Kişilik", "Çift Kişilik", "Aile Odası", "Suit"]

# Oda özellikleri: ikon dosyasının adı (assets/ikonlar/<ad>.png) -> ekranda görünen ad.
# Oda tiplerinin "ozellikler" listeleri bu anahtarları kullanır.
IKON_DIR = BASE_DIR / "assets" / "ikonlar"
OZELLIK_ADLARI = {
    "telefon": "Telefon",
    "minibar": "Mini bar",
    "kasa": "Emanet kasası",
    "klima": "Klima",
    "buro": "Çalışma masası",
    "isitma": "Isıtma",
    "banyo_malzemeleri": "Ücretsiz banyo malzemeleri",
    "tuvalet": "Tuvalet",
    "banyo": "Banyo",
    "dus": "Duş",
    "uyandirma": "Uyandırma servisi",
    "sac_kurutma": "Saç kurutma makinesi",
    "muzik": "Müzik için USB ve Bluetooth",
    "wifi": "Ücretsiz Wi-Fi",
}
GALERI_IKON_SAYISI = 6             # oda kartında en fazla bu kadar ikon, gerisi "+N"

# Müşteri panelindeki oda tipi kartlarının içeriği (resim: RESIM_DIR içindeki dosya adı)
ODA_TIPI_BILGI = {
    "Tek Kişilik": {
        "resim": "otel_1",
        "aciklama": "Kısa kaçamaklar ve iş seyahatleri için kompakt, aydınlık bir oda. "
                    "Çalışma masası ve rahat bir yatakla ihtiyacınız olan her şey elinizin altında.",
        "ozellikler": ["wifi", "klima", "buro", "telefon", "dus", "sac_kurutma"],
    },
    "Çift Kişilik": {
        "resim": "otel_2",
        "aciklama": "Geniş çift kişilik yatağı ve denize bakan penceresiyle otelimizin en "
                    "çok tercih edilen odası. Çiftler ve arkadaşlar için ideal.",
        "ozellikler": ["wifi", "klima", "minibar", "kasa", "telefon", "dus",
                       "sac_kurutma"],
    },
    "Aile Odası": {
        "resim": "otel_3",
        "aciklama": "Bir çift kişilik ve iki tek kişilik yatağıyla dört kişiye kadar aileler "
                    "için ferah bir oda. Geniş oturma alanında herkese yer var.",
        "ozellikler": ["wifi", "klima", "isitma", "kasa", "banyo", "sac_kurutma",
                       "uyandirma"],
    },
    "Suit": {
        "resim": "otel_4",
        "aciklama": "Ayrı oturma bölümü ve deniz manzaralı balkonuyla özel günler için "
                    "tasarlanmış en geniş odamız.",
        "ozellikler": ["wifi", "klima", "minibar", "kasa", "muzik", "banyo",
                       "banyo_malzemeleri", "uyandirma"],
    },
}

DURUM_AKTIF = "Aktif"
DURUM_IPTAL = "İptal"
DURUM_TUMU = "Tümü"
DURUMLAR = [DURUM_TUMU, DURUM_AKTIF, DURUM_IPTAL]

REZ_ON_EK = "KO-"
ILK_REZ_NO = 1001

# --- Girdi limitleri ---
MAX_GECE = 30
MAX_KISI = 10
MIN_ISIM_HARF = 2
TELEFON_HANE = 11
TELEFON_BASI = "05"
ODA_NO_MAX_HANE = 4

# --- Fiyat kuralları ---
HAFTA_SONU_GUNLERI = (4, 5)        # Cuma ve Cumartesi geceleri (weekday)
HAFTA_SONU_ZAM_ORANI = 0.20        # hafta sonu gecelerine %20 fark
UZUN_KONAKLAMA_GECE = 7            # bu kadar gece ve üstü indirimli
UZUN_KONAKLAMA_INDIRIM = 0.10      # %10 indirim

# --- Tarih biçimleri ---
TARIH_BICIMI_GUI = "%d.%m.%Y"      # arayüzde GG.AA.YYYY
TARIH_BICIMI_JSON = "%Y-%m-%d"     # dosyada ISO

# --- Arayüz ---
PENCERE_BOYUTU = "1280x760"
PENCERE_MIN_GENISLIK = 1100
PENCERE_MIN_YUKSEKLIK = 680
DOLULUK_TAHTASI_GUN = 14           # genel bakıştaki tahta kaç gün gösterir
DOLULUK_TAHTASI_GERI_GUN = 3       # tahta seçili tarihten kaç gün önce başlar (bağlam için)
AY_ADLARI = ["Oca", "Şub", "Mar", "Nis", "May", "Haz",
             "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
AY_ADLARI_UZUN = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
                  "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUN_ADLARI = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
SON_REZERVASYON_SAYISI = 12        # genel bakıştaki "son rezervasyonlar" satırı
