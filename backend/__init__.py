"""
Arka uç (iş mantığı) paketi. Arayüzden bağımsızdır; Tkinter'i hiç içe aktarmaz.

    hatalar.py     Özel hata sınıfları (OtelHatasi ve alt sınıfları)
    models.py      Veri sınıfları: Oda, Musteri, Rezervasyon
    utils.py       Tarih, para biçimi, doğrulayıcılar, ücret hesabı
    storage.py     JsonDepo: JSON dosyalarını okur ve güvenli yazar
    services.py    OtelYonetimi: bütün iş kuralları (rezervasyon, çakışma, raporlar)
    ornek_veri.py  Örnek veri üretici (python -m backend.ornek_veri ile sıfırlanır)

Bağımlılık yönü tek yönlüdür: gui -> services -> storage -> models/utils -> hatalar.
"""
