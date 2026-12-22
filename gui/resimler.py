"""
Oda ve otel resimlerini yükler ve istenen boyuta getirir. Pillow kütüphanesi kullanır.
Resim, alanı tamamen dolduracak şekilde ortadan kırpılır; bu yüzden her en/boy oranı olur.
Dosya yoksa ya da açılamıyorsa program çökmez, yerine düz renkli yedek bir görsel çizilir.
"""

from PIL import Image, ImageDraw, ImageOps, ImageTk

import config
from gui.theme import RENK

KAYNAK_MAX = 1400           # büyük fotoğraflar bellekte bu boyuta küçültülür
YEDEK_BOYUT = (1200, 800)

# Dosyadan bir kez okunan resimler: (klasör, dosya adı) -> PIL Image
_kaynaklar = {}


def find_resim_yolu(dosya_adi: str, klasor=None):
    """Klasörde bu adla kayıtlı .png / .jpg / .jpeg / .webp dosyasını bulur."""
    klasor = klasor or config.RESIM_DIR
    for uzanti in config.RESIM_UZANTILARI:
        yol = klasor / (dosya_adi + uzanti)
        if yol.exists():
            return yol
    return None


def list_otel_fotolari() -> list:
    """
    assets/otel klasöründeki bütün fotoğrafların dosya yollarını (Path) döndürür.
    Önce config.OTEL_FOTOLARI sırasındakiler alınır, ardından klasöre sonradan eklenen
    diğer desteklenen görseller (.png, .jpg, .jpeg, .webp) alfabetik sırayla eklenir.
    """
    klasor = config.OTEL_FOTO_DIR
    yollar = []
    eklenenler = set()
    for ad in config.OTEL_FOTOLARI:
        yol = find_resim_yolu(ad, klasor)
        if yol is not None and yol.resolve() not in eklenenler:
            yollar.append(yol)
            eklenenler.add(yol.resolve())
    if klasor.is_dir():
        uzantilar = set(u.lower() for u in config.RESIM_UZANTILARI)
        for aday in sorted(klasor.iterdir()):
            if (aday.is_file() and aday.suffix.lower() in uzantilar
                    and aday.resolve() not in eklenenler):
                yollar.append(aday)
                eklenenler.add(aday.resolve())
    return yollar


def load_dosya_resmi(yol) -> Image.Image:
    """Tam yolu verilen resim dosyasını bir kez okuyup önbelleğe alır."""
    anahtar = ("dosya", str(yol))
    if anahtar in _kaynaklar:
        return _kaynaklar[anahtar]
    resim = None
    try:
        resim = Image.open(yol).convert("RGB")
        resim.thumbnail((KAYNAK_MAX, KAYNAK_MAX), Image.LANCZOS)
    except OSError:
        resim = create_yedek_resim( str(yol.name) )
    _kaynaklar[anahtar] = resim
    return resim


def load_kaynak(dosya_adi: str, klasor=None) -> Image.Image:
    """Resmi dosyadan okur (bir kez). Bulunamaz ya da bozuksa yedek görsel döndürür."""
    klasor = klasor or config.RESIM_DIR
    anahtar = (str(klasor), dosya_adi)
    if anahtar in _kaynaklar:
        return _kaynaklar[anahtar]
    yol = find_resim_yolu(dosya_adi, klasor)
    resim = None
    if yol is not None:
        try:
            resim = Image.open(yol).convert("RGB")
            resim.thumbnail((KAYNAK_MAX, KAYNAK_MAX))
        except OSError:
            resim = None                # bozuk ya da desteklenmeyen dosya
    if resim is None:
        resim = create_yedek_resim(klasor.name + "/" + dosya_adi)
    _kaynaklar[anahtar] = resim
    return resim


def create_yedek_resim(dosya_adi: str) -> Image.Image:
    """Resim yokken gösterilen kum renkli görsel; hangi dosyanın beklendiğini yazar."""
    resim = Image.new("RGB", YEDEK_BOYUT, RENK["kum"])
    cizim = ImageDraw.Draw(resim)
    cizim.text((40, YEDEK_BOYUT[1] - 60), "Resim bulunamadı: assets/" + dosya_adi + ".png",
               fill=RENK["soluk"])
    return resim


def build_kirpilmis(dosya_adi: str, genislik: int, yukseklik: int, klasor=None) -> Image.Image:
    """Resmi verilen alanı dolduracak şekilde ortadan kırpar (PIL Image döndürür)."""
    kaynak = load_kaynak(dosya_adi, klasor)
    return ImageOps.fit(kaynak, (max(genislik, 1), max(yukseklik, 1)), Image.BILINEAR)


def build_ikon(ad: str, boyut: int) -> ImageTk.PhotoImage:
    """
    Özellik ikonunu (assets/ikonlar) kare boyuta küçültür. Resimlerden farklı olarak
    saydamlık (RGBA) korunur ve kırpma yapılmaz. Dosya yoksa boş bir daire çizilir.
    """
    anahtar = (str(config.IKON_DIR), ad)
    if anahtar not in _kaynaklar:
        yol = find_resim_yolu(ad, config.IKON_DIR)
        ikon = None
        if yol is not None:
            try:
                ikon = Image.open(yol).convert("RGBA")
            except OSError:
                ikon = None
        if ikon is None:
            ikon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            ImageDraw.Draw(ikon).ellipse([8, 8, 56, 56], outline=RENK["soluk"], width=4)
        _kaynaklar[anahtar] = ikon
    kucuk = _kaynaklar[anahtar].resize((boyut, boyut), Image.LANCZOS)
    return ImageTk.PhotoImage(kucuk)


def build_foto(dosya_adi: str, genislik: int, yukseklik: int,
               klasor=None) -> ImageTk.PhotoImage:
    """Kırpılmış resmi Tkinter'in gösterebileceği PhotoImage nesnesine çevirir."""
    return ImageTk.PhotoImage(build_kirpilmis(dosya_adi, genislik, yukseklik, klasor))
