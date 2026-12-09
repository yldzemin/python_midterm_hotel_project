"""
Uygulamaya özel hata (exception) sınıfları.
Hem utils.py hem services.py kullandığı için ayrı dosyadadır (döngüsel import olmasın diye).
GUI bu hataları yakalar ve mesajlarını messagebox ile gösterir.
"""


class OtelHatasi(Exception):
    """Bütün uygulama hatalarının temel sınıfı. GUI sadece bunu yakalasa yeter."""


class DogrulamaHatasi(OtelHatasi):
    """Kullanıcının girdiği değer kurallara uymuyor (boş alan, yanlış tarih, harf yerine sayı...)."""


class CakismaHatasi(OtelHatasi):
    """Seçilen oda istenen tarihlerde başka bir aktif rezervasyonla çakışıyor."""


class BulunamadiHatasi(OtelHatasi):
    """Aranan oda ya da rezervasyon kayıtlarda yok."""


class YetkiHatasi(OtelHatasi):
    """Yönetici girişi başarısız."""


class DepoHatasi(OtelHatasi):
    """JSON dosyası okunamadı ya da bozuk."""
