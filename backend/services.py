"""
İş kuralları katmanı. OtelYonetimi sınıfı odaları ve rezervasyonları bellekte tutar,
tüm kontrolleri (çakışma, kapasite, doğrulama) yapar ve her değişiklikten sonra kaydeder.
GUI sadece bu sınıfın metotlarını çağırır; hesaplama GUI'de yapılmaz.
"""

from datetime import date

import config
from backend import utils
from backend.hatalar import (OtelHatasi, DogrulamaHatasi, CakismaHatasi,  # noqa: F401 (GUI buradan alır)
                     BulunamadiHatasi, YetkiHatasi, DepoHatasi)
from backend.models import Oda, Musteri, Rezervasyon
from backend.storage import JsonDepo


class OtelYonetimi:
    """
    Otelin tüm verisini ve kurallarını yöneten servis sınıfı.
    odalar: {oda_no: Oda}, rezervasyonlar: {rez_no: Rezervasyon}.
    Sözlük kullanılır çünkü numarayla arama tek adımda yapılır (listede tek tek gezmek gerekirdi).
    """

    def __init__(self, depo: JsonDepo):
        self.depo = depo
        self.depo.check_dosyalar()
        self.odalar = {}
        for oda in self.depo.load_odalar():
            self.odalar[oda.oda_no] = oda
        self.rezervasyonlar = {}
        for rez in self.depo.load_rezervasyonlar():
            self.rezervasyonlar[rez.rez_no] = rez
        self.adminler = self.depo.load_adminler()

    # ============================================================ kayıt

    def save_odalar(self):
        """Bellekteki odaları dosyaya yazar."""
        self.depo.save_odalar(self.get_odalar())

    def save_rezervasyonlar(self):
        """Bellekteki rezervasyonları dosyaya yazar."""
        self.depo.save_rezervasyonlar(list(self.rezervasyonlar.values()))

    # ============================================================ yönetici

    def check_admin(self, kullanici: str, sifre: str) -> bool:
        """Yönetici bilgisini admins.json'daki kayıtlarla karşılaştırır."""
        kullanici = kullanici.strip()
        if kullanici == "" or sifre == "":
            raise DogrulamaHatasi("Kullanıcı adı ve şifre boş bırakılamaz.")
        for admin in self.adminler:
            if admin.get("kullanici_adi") == kullanici and admin.get("sifre") == sifre:
                return True
        # Güvenlik için hangisinin yanlış olduğu söylenmez
        raise YetkiHatasi("Kullanıcı adı veya şifre hatalı.")

    # ============================================================ odalar

    def get_odalar(self) -> list:
        """Tüm odaları oda numarasına göre sıralı döndürür."""
        return sorted(self.odalar.values(), key=get_oda_sira)

    def get_otel_bilgisi(self) -> dict:
        """Ana sayfadaki kısa bilgi: oda sayısı, tip sayısı ve en düşük gecelik fiyat."""
        tipler = set()
        en_dusuk = 0
        for oda in self.odalar.values():
            tipler.add(oda.tip)
            if en_dusuk == 0 or oda.gecelik_fiyat < en_dusuk:
                en_dusuk = oda.gecelik_fiyat
        return {"oda_sayisi": len(self.odalar), "tip_sayisi": len(tipler),
                "en_dusuk_fiyat": en_dusuk}

    def get_oda(self, oda_no: str) -> Oda:
        """Numarası verilen odayı döndürür, yoksa BulunamadiHatasi."""
        oda_no = str(oda_no).strip()
        if oda_no not in self.odalar:
            raise BulunamadiHatasi(oda_no + " numaralı oda bulunamadı.")
        return self.odalar[oda_no]

    def add_oda(self, oda_no: str, tip: str, kapasite, fiyat) -> Oda:
        """Formdan gelen değerleri doğrular, yeni oda ekler ve kaydeder."""
        oda_no = utils.validate_oda_no(oda_no)
        if oda_no in self.odalar:
            raise DogrulamaHatasi("Bu oda numarası zaten var (" + oda_no + ").")
        tip = utils.validate_oda_tipi(tip)
        kapasite = utils.validate_pozitif_tam_sayi(kapasite, "Kapasite")
        fiyat = utils.validate_pozitif_tam_sayi(fiyat, "Gecelik fiyat")
        oda = Oda(oda_no, tip, kapasite, fiyat)
        self.odalar[oda_no] = oda
        self.save_odalar()
        return oda

    def update_oda(self, oda_no: str, tip: str, kapasite, fiyat) -> Oda:
        """Odanın tipini, kapasitesini ve fiyatını günceller. Oda numarası değişmez."""
        oda = self.get_oda(oda_no)
        tip = utils.validate_oda_tipi(tip)
        kapasite = utils.validate_pozitif_tam_sayi(kapasite, "Kapasite")
        fiyat = utils.validate_pozitif_tam_sayi(fiyat, "Gecelik fiyat")

        # Gelecekteki misafirler sığmayacaksa kapasite düşürülemez
        en_kalabalik = 0
        for rez in self.get_aktif_gelecek_rezervasyonlar(oda.oda_no):
            en_kalabalik = max(en_kalabalik, rez.kisi_sayisi)
        if kapasite < en_kalabalik:
            raise DogrulamaHatasi(
                "Kapasite " + str(en_kalabalik) + " kişiden az olamaz: bu odada "
                + str(en_kalabalik) + " kişilik aktif bir rezervasyon var."
            )
        oda.tip = tip
        oda.kapasite = kapasite
        oda.gecelik_fiyat = fiyat  # eski rezervasyonların ücreti değişmez (kendi kopyaları var)
        self.save_odalar()
        return oda

    def delete_oda(self, oda_no: str) -> Oda:
        """Odayı siler ve silinen odayı döndürür. Şu an ya da gelecekte aktif rezervasyonu varsa silinmez."""
        oda = self.get_oda(oda_no)
        bekleyenler = self.get_aktif_gelecek_rezervasyonlar(oda.oda_no)
        if len(bekleyenler) > 0:
            raise DogrulamaHatasi(
                "Bu odanın " + str(len(bekleyenler)) + " aktif rezervasyonu var. "
                "Önce bu rezervasyonları iptal edin ya da başka odaya taşıyın."
            )
        del self.odalar[oda.oda_no]
        self.save_odalar()
        return oda

    def get_aktif_gelecek_rezervasyonlar(self, oda_no: str) -> list:
        """Odanın çıkışı henüz gelmemiş (cikis > bugün) aktif rezervasyonları."""
        bugun = utils.get_bugun()
        sonuc = []
        for rez in self.rezervasyonlar.values():
            if rez.oda_no == oda_no and rez.is_aktif() and rez.cikis > bugun:
                sonuc.append(rez)
        return sonuc

    # ============================================================ çakışma ve arama

    def check_cakisma(self, oda_no: str, giris: date, cikis: date, haric_rez_no=None) -> bool:
        """
        Oda bu tarihlerde dolu mu? Aralıklar yarı açıktır: [giris, cikis).
        Çıkış günü boş sayılır, o gün başka misafir giriş yapabilir.
        haric_rez_no: güncellenen rezervasyonun kendisiyle çakışmaması için atlanır.
        """
        for rez in self.rezervasyonlar.values():
            if rez.oda_no != oda_no:
                continue                      # başka oda
            if not rez.is_aktif():
                continue                      # iptal edilen yer tutmaz
            if rez.rez_no == haric_rez_no:
                continue                      # kendisi
            # İki aralık, biri diğeri bitmeden başlıyorsa kesişir
            if giris < rez.cikis and rez.giris < cikis:
                return True
        return False

    def get_bos_odalar(self, giris, cikis, kisi, tip=None, min_fiyat=None,
                       max_fiyat=None) -> list:
        """Kapasitesi yeten, tarihleri boş ve filtrelere uyan odaları numara sırasıyla döndürür."""
        giris = utils.get_tarih(giris, "Giriş tarihi")
        cikis = utils.get_tarih(cikis, "Çıkış tarihi")
        utils.validate_tarih_araligi(giris, cikis)
        kisi = utils.validate_kisi_sayisi(kisi)
        min_fiyat = utils.validate_opsiyonel_fiyat(min_fiyat, "En düşük fiyat")
        max_fiyat = utils.validate_opsiyonel_fiyat(max_fiyat, "En yüksek fiyat")
        if min_fiyat is not None and max_fiyat is not None and min_fiyat > max_fiyat:
            raise DogrulamaHatasi("En düşük fiyat en yüksek fiyattan büyük olamaz.")
        if tip == config.DURUM_TUMU or tip == "":
            tip = None

        sonuc = []
        for oda in self.get_odalar():
            if oda.kapasite < kisi:
                continue
            if tip is not None and oda.tip != tip:
                continue
            if min_fiyat is not None and oda.gecelik_fiyat < min_fiyat:
                continue
            if max_fiyat is not None and oda.gecelik_fiyat > max_fiyat:
                continue
            if self.check_cakisma(oda.oda_no, giris, cikis):
                continue
            sonuc.append(oda)
        return sonuc

    def get_tip_ozetleri(self) -> list:
        """Her oda tipi için kart bilgisi: oda sayısı, en büyük kapasite, en düşük fiyat."""
        ozetler = []
        for tip in config.ODA_TIPLERI:
            odalar = []
            for oda in self.get_odalar():
                if oda.tip == tip:
                    odalar.append(oda)
            kapasite = 0
            en_dusuk = 0
            for oda in odalar:
                kapasite = max(kapasite, oda.kapasite)
                if en_dusuk == 0 or oda.gecelik_fiyat < en_dusuk:
                    en_dusuk = oda.gecelik_fiyat
            ozetler.append({"tip": tip, "oda_sayisi": len(odalar), "kapasite": kapasite,
                            "en_dusuk_fiyat": en_dusuk, "odalar": odalar})
        return ozetler

    def get_tip_musaitlik(self, tip: str, giris, cikis, kisi) -> dict:
        """
        Bir tipteki BÜTÜN odaları müsaitlik bilgisiyle döndürür (kartın oda seçim alanı için).
        Her oda için durum: "Müsait", "Dolu" ya da "Kapasite yetersiz".
        """
        bos_odalar = self.get_bos_odalar(giris, cikis, kisi, tip=tip)   # girdiler burada doğrulanır
        bos_numaralar = set()
        for oda in bos_odalar:
            bos_numaralar.add(oda.oda_no)
        kisi = utils.validate_kisi_sayisi(kisi)
        giris = utils.get_tarih(giris, "Giriş tarihi")
        cikis = utils.get_tarih(cikis, "Çıkış tarihi")
        odalar = []
        for oda in self.get_odalar():
            if oda.tip != tip:
                continue
            if oda.oda_no in bos_numaralar:
                durum = "Müsait"
            elif oda.kapasite < kisi:
                durum = "Kapasite yetersiz"
            else:
                durum = "Dolu"
            odalar.append({"oda": oda, "durum": durum, "musait": durum == "Müsait"})
        return {"giris": giris, "cikis": cikis, "gece": (cikis - giris).days, "kisi": kisi,
                "odalar": odalar, "musait_sayisi": len(bos_odalar)}

    # ============================================================ rezervasyon

    def calc_ucret_detay(self, gecelik: int, giris: date, cikis: date) -> dict:
        """Ücret kalemlerini hesaplar (asıl hesap utils.calc_ucret_detay içinde)."""
        return utils.calc_ucret_detay(gecelik, giris, cikis)

    def get_rezervasyon_onizleme(self, oda_no: str, giris, cikis) -> dict:
        """Müşteri onaylamadan önce fişte gösterilecek bilgiler: oda + tarihler + ücret kalemleri."""
        oda = self.get_oda(oda_no)
        giris = utils.get_tarih(giris, "Giriş tarihi")
        cikis = utils.get_tarih(cikis, "Çıkış tarihi")
        detay = self.calc_ucret_detay(oda.gecelik_fiyat, giris, cikis)
        detay["oda_no"] = oda.oda_no
        detay["oda_tipi"] = oda.tip
        detay["giris"] = giris
        detay["cikis"] = cikis
        return detay

    def create_rezervasyon(self, ad, soyad, telefon, oda_no, giris, cikis, kisi) -> Rezervasyon:
        """Tüm alanları doğrular, çakışma yoksa yeni rezervasyonu oluşturup kaydeder."""
        musteri = self.validate_musteri(ad, soyad, telefon)
        oda = self.get_oda(oda_no)
        giris = utils.get_tarih(giris, "Giriş tarihi")
        cikis = utils.get_tarih(cikis, "Çıkış tarihi")
        utils.validate_tarih_araligi(giris, cikis)
        kisi = utils.validate_kisi_sayisi(kisi)
        self.check_uygunluk(oda, giris, cikis, kisi, None)

        detay = self.calc_ucret_detay(oda.gecelik_fiyat, giris, cikis)
        rez = Rezervasyon(
            self.create_rez_no(), musteri, oda.oda_no, oda.tip, giris, cikis, kisi,
            oda.gecelik_fiyat, detay["toplam"], config.DURUM_AKTIF, utils.get_bugun(),
        )
        self.rezervasyonlar[rez.rez_no] = rez
        self.save_rezervasyonlar()
        return rez

    def validate_musteri(self, ad, soyad, telefon) -> Musteri:
        """Müşteri alanlarını doğrular ve Musteri nesnesi döndürür."""
        ad = utils.validate_isim(ad, "Ad")
        soyad = utils.validate_isim(soyad, "Soyad")
        telefon = utils.validate_telefon(telefon)
        return Musteri(ad, soyad, telefon)

    def check_uygunluk(self, oda: Oda, giris: date, cikis: date, kisi: int, haric_rez_no):
        """Kapasite ve tarih çakışmasını kontrol eder; sorun varsa hata fırlatır."""
        if kisi > oda.kapasite:
            raise DogrulamaHatasi(
                oda.oda_no + " numaralı oda en fazla " + str(oda.kapasite)
                + " kişiliktir (istenen: " + str(kisi) + " kişi)."
            )
        if self.check_cakisma(oda.oda_no, giris, cikis, haric_rez_no):
            raise CakismaHatasi(
                oda.oda_no + " numaralı oda " + utils.format_tarih(giris) + " - "
                + utils.format_tarih(cikis) + " arasında dolu. Başka tarih ya da oda seçin."
            )

    def create_rez_no(self) -> str:
        """Yeni rezervasyon numarası: en büyük numara + 1. Kayıtlar silinmediği için benzersizdir."""
        en_buyuk = config.ILK_REZ_NO - 1
        for rez_no in self.rezervasyonlar:
            sayi_kismi = rez_no[len(config.REZ_ON_EK):]
            if sayi_kismi.isdigit():
                en_buyuk = max(en_buyuk, int(sayi_kismi))
        return config.REZ_ON_EK + str(en_buyuk + 1)

    def get_rezervasyon(self, rez_no: str) -> Rezervasyon:
        """
        Numarası verilen rezervasyonu döndürür. Numara farklı biçimlerde yazılabilir:
        'KO-1037', 'KO1037', 'ko-1037', 'KO 1037' ve '1037' aynı rezervasyonu bulur.
        """
        metin = str(rez_no).strip().upper()
        if metin == "":
            raise DogrulamaHatasi("Rezervasyon numarası boş bırakılamaz.")
        # Boşluk ve tireyi at, baştaki ön eki (KO) ayır: geriye sadece sayı kalmalı
        on_ek = config.REZ_ON_EK.replace("-", "").replace(" ", "").upper()
        sayi_kismi = metin.replace(" ", "").replace("-", "")
        if sayi_kismi.startswith(on_ek):
            sayi_kismi = sayi_kismi[len(on_ek):]
        if sayi_kismi.isdigit():
            metin = config.REZ_ON_EK + sayi_kismi      # standart biçim: KO-1037
        if metin not in self.rezervasyonlar:
            raise BulunamadiHatasi(metin + " numaralı rezervasyon bulunamadı.")
        return self.rezervasyonlar[metin]

    def get_telefon_rezervasyonlari(self, telefon: str) -> list:
        """
        Verilen telefon numarasına ait rezervasyonları döndürür (en yeni numara en üstte).
        Telefon doğrulanır ('0532 123 45 67' ve '05321234567' aynı kayıtları bulur);
        eşleşen kayıt yoksa BulunamadiHatasi fırlatır.
        """
        temiz = utils.validate_telefon(telefon)
        sonuc = []
        for rez in self.get_rezervasyon_listesi():
            if rez.musteri.telefon == temiz:
                sonuc.append(rez)
        if len(sonuc) == 0:
            raise BulunamadiHatasi(temiz + " telefon numarasına ait rezervasyon bulunamadı.")
        return sonuc

    def check_iptal_edilebilir(self, rez: Rezervasyon) -> bool:
        """Aktif ve konaklaması bitmemiş (çıkış > bugün) rezervasyon iptal edilebilir."""
        return rez.is_aktif() and rez.cikis > utils.get_bugun()

    def cancel_rezervasyon(self, rez_no: str) -> Rezervasyon:
        """Rezervasyonu iptal eder (silmez). Oda o tarihlerde yeniden kiralanabilir olur."""
        rez = self.get_rezervasyon(rez_no)
        if not rez.is_aktif():
            raise DogrulamaHatasi(rez.rez_no + " zaten iptal edilmiş.")
        if rez.cikis <= utils.get_bugun():
            raise DogrulamaHatasi(
                rez.rez_no + " numaralı konaklama tamamlanmış, iptal edilemez."
            )
        rez.durum = config.DURUM_IPTAL
        self.save_rezervasyonlar()
        return rez

    def update_rezervasyon(self, rez_no, ad, soyad, telefon, oda_no, giris, cikis,
                           kisi) -> Rezervasyon:
        """
        Yönetici düzenlemesi. Oda, tarih ya da kişi değiştiyse kapasite ve çakışma yeniden
        kontrol edilir (rezervasyon kendisiyle çakışmaz) ve ücret güncel fiyatla hesaplanır.
        """
        rez = self.get_rezervasyon(rez_no)
        if not rez.is_aktif():
            raise DogrulamaHatasi("İptal edilmiş rezervasyon düzenlenemez.")
        musteri = self.validate_musteri(ad, soyad, telefon)
        oda = self.get_oda(oda_no)
        giris = utils.get_tarih(giris, "Giriş tarihi")
        cikis = utils.get_tarih(cikis, "Çıkış tarihi")
        utils.validate_tarih_araligi(giris, cikis, gecmise_izin=True)
        kisi = utils.validate_kisi_sayisi(kisi)

        degisti = (oda.oda_no != rez.oda_no or giris != rez.giris
                   or cikis != rez.cikis or kisi != rez.kisi_sayisi)
        if degisti:
            self.check_uygunluk(oda, giris, cikis, kisi, rez.rez_no)
            rez.oda_no = oda.oda_no
            rez.oda_tipi = oda.tip
            rez.giris = giris
            rez.cikis = cikis
            rez.kisi_sayisi = kisi
            rez.gecelik_fiyat = oda.gecelik_fiyat
            rez.toplam_ucret = self.calc_ucret_detay(oda.gecelik_fiyat, giris, cikis)["toplam"]
        rez.musteri = musteri
        self.save_rezervasyonlar()
        return rez

    # ============================================================ listeler ve arama

    def get_rezervasyon_listesi(self) -> list:
        """Tüm rezervasyonlar, en yeni numara en üstte."""
        return sorted(self.rezervasyonlar.values(), key=get_rez_sira, reverse=True)

    def search_rezervasyonlar(self, metin: str = "", durum: str = config.DURUM_TUMU) -> list:
        """Rez no, ad soyad, telefon ve oda no içinde büyük/küçük harf duyarsız arar."""
        aranan = utils.tr_lower(metin.strip())
        sonuc = []
        for rez in self.get_rezervasyon_listesi():
            if durum != config.DURUM_TUMU and rez.durum != durum:
                continue
            alanlar = [rez.rez_no, rez.musteri.get_tam_ad(), rez.musteri.telefon, rez.oda_no]
            birlesik = utils.tr_lower(" | ".join(alanlar))
            if aranan in birlesik:
                sonuc.append(rez)
        return sonuc

    def get_musteri_listesi(self, metin: str = "") -> list:
        """Her rezervasyon bir satır: müşteri bilgisi + rezervasyon özeti."""
        satirlar = []
        for rez in self.search_rezervasyonlar(metin):
            satirlar.append({
                "ad": rez.musteri.ad, "soyad": rez.musteri.soyad,
                "telefon": rez.musteri.telefon, "rez_no": rez.rez_no,
                "oda_no": rez.oda_no, "giris": rez.giris, "cikis": rez.cikis,
                "durum": rez.durum,
            })
        return satirlar

    def get_son_rezervasyonlar(self, adet: int = config.SON_REZERVASYON_SAYISI) -> list:
        """En son oluşturulan rezervasyonlar."""
        return self.get_rezervasyon_listesi()[:adet]

    # ============================================================ raporlar

    def get_doluluk(self, tarih: date) -> dict:
        """Verilen gecedeki doluluk: dolu/boş odalar, oran, misafirler, giriş ve çıkışlar."""
        tarih = utils.get_tarih(tarih, "Tarih")
        misafirler = []
        girisler = []
        cikislar = []
        dolu_odalar = {}                    # oda_no -> o gece kalan rezervasyon
        for rez in self.rezervasyonlar.values():
            if not rez.is_aktif():
                continue
            if rez.check_tarihte_konakliyor(tarih):
                misafirler.append(rez)
                dolu_odalar[rez.oda_no] = rez
            if rez.giris == tarih:
                girisler.append(rez)
            if rez.cikis == tarih:
                cikislar.append(rez)

        oda_durumlari = []
        for oda in self.get_odalar():
            oda_durumlari.append({"oda": oda, "rez": dolu_odalar.get(oda.oda_no)})
        toplam = len(self.odalar)
        dolu = 0
        for oda_no in dolu_odalar:
            if oda_no in self.odalar:       # silinmiş odanın eski kaydı sayılmaz
                dolu += 1
        oran = 0.0
        if toplam > 0:
            oran = dolu / toplam * 100
        return {"tarih": tarih, "toplam": toplam, "dolu": dolu, "bos": toplam - dolu,
                "oran": oran, "oda_durumlari": oda_durumlari,
                "misafirler": sorted(misafirler, key=get_rez_oda_sira),
                "girisler": girisler, "cikislar": cikislar}

    def get_ozet(self, tarih: date) -> dict:
        """Genel bakış kartlarının değerleri (hepsi kayıtlardan hesaplanır)."""
        doluluk = self.get_doluluk(tarih)
        aktif = 0
        gelir = 0.0
        telefonlar = set()
        for rez in self.rezervasyonlar.values():
            telefonlar.add(rez.musteri.telefon)
            if rez.is_aktif():
                aktif += 1
                gelir += rez.toplam_ucret
        tipler = set()
        for oda in self.odalar.values():
            tipler.add(oda.tip)
        return {"toplam_oda": doluluk["toplam"], "dolu": doluluk["dolu"],
                "bos": doluluk["bos"], "oran": doluluk["oran"], "aktif_rez": aktif,
                "musteri": len(telefonlar), "gelir": round(gelir, 2),
                "tip_sayisi": len(tipler), "giris_sayisi": len(doluluk["girisler"]),
                "cikis_sayisi": len(doluluk["cikislar"])}

    def get_istatistikler(self) -> dict:
        """İstatistik sayfası: sayılar, en çok tercih edilenler, tipe ve aya göre gelir."""
        tip_sayilari = {}
        oda_sayilari = {}
        tip_gelir = {}
        aylik_gelir = {}
        aktif = 0
        gelir = 0.0
        for rez in self.rezervasyonlar.values():
            tip_sayilari[rez.oda_tipi] = tip_sayilari.get(rez.oda_tipi, 0) + 1
            oda_sayilari[rez.oda_no] = oda_sayilari.get(rez.oda_no, 0) + 1
            if not rez.is_aktif():
                continue                    # iptaller gelire dahil edilmez
            aktif += 1
            gelir += rez.toplam_ucret
            ay = rez.giris.strftime("%Y-%m")
            aylik_gelir[ay] = aylik_gelir.get(ay, 0) + rez.toplam_ucret
            tip_gelir[rez.oda_tipi] = tip_gelir.get(rez.oda_tipi, 0) + rez.toplam_ucret
        toplam = len(self.rezervasyonlar)
        return {"toplam": toplam, "aktif": aktif, "iptal": toplam - aktif,
                "gelir": round(gelir, 2),
                "en_cok_tip": get_en_buyuk_anahtar(tip_sayilari),
                "en_cok_oda": get_en_buyuk_anahtar(oda_sayilari),
                "tip_sayilari": tip_sayilari, "oda_sayilari": oda_sayilari,
                "tip_gelir": tip_gelir,
                "aylik_gelir": dict(sorted(aylik_gelir.items()))}


# ================================================================ sıralama yardımcıları

def get_oda_sira(oda: Oda) -> int:
    """Odaları numaraya göre sayısal sıralamak için anahtar ('99' < '101')."""
    return int(oda.oda_no)


def get_rez_sira(rez: Rezervasyon) -> int:
    """Rezervasyonları numaraya göre sıralamak için anahtar."""
    sayi_kismi = rez.rez_no[len(config.REZ_ON_EK):]
    if sayi_kismi.isdigit():
        return int(sayi_kismi)
    return 0


def get_rez_oda_sira(rez: Rezervasyon) -> int:
    """Rezervasyonları oda numarasına göre sıralamak için anahtar."""
    return int(rez.oda_no)


def get_en_buyuk_anahtar(sayilar: dict):
    """Sözlükte değeri en büyük olan anahtarı döndürür, sözlük boşsa '-'."""
    en_iyi = "-"
    en_buyuk = 0
    for anahtar in sayilar:
        if sayilar[anahtar] > en_buyuk:
            en_iyi = anahtar
            en_buyuk = sayilar[anahtar]
    return en_iyi
