"""
OtelYonetimi iş kurallarının testleri (raporun "Testler" bölümüyle eşleşir).
Her test geçici bir data klasörü kullanır; gerçek data/ dosyalarına dokunulmaz.
Çalıştırma: python -m unittest discover -s tests -v
"""

import json
import shutil
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

# Proje kökünü import yoluna ekle (tests/ klasöründen çalıştırılabilsin diye)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from backend import utils  # noqa: E402
from backend.services import (OtelYonetimi, DogrulamaHatasi, CakismaHatasi,  # noqa: E402
                      BulunamadiHatasi, YetkiHatasi, DepoHatasi)
from backend.storage import JsonDepo  # noqa: E402

# Bugünden uzak, sabit bir yıl: "geçmiş tarih" kuralına takılmasın
YIL = date.today().year + 2


def gun(ay: int, gun_no: int) -> date:
    """Testlerde kısa tarih yazmak için: gun(11, 10) -> YIL-11-10."""
    return date(YIL, ay, gun_no)


class TemelTest(unittest.TestCase):
    """Her testten önce boş bir otel (3 oda) kurar."""

    def setUp(self):
        self.klasor = Path(tempfile.mkdtemp())
        depo = JsonDepo(self.klasor)
        depo.save_odalar([])
        depo.save_rezervasyonlar([])
        depo.save_adminler([{"kullanici_adi": "admine", "sifre": "admine"}])
        self.otel = OtelYonetimi(depo)
        self.otel.add_oda("101", "Tek Kişilik", "1", "1000")
        self.otel.add_oda("201", "Çift Kişilik", "2", "1500")
        self.otel.add_oda("301", "Aile Odası", "4", "2500")

    def tearDown(self):
        shutil.rmtree(self.klasor)

    def rezerve_et(self, oda_no="201", giris=None, cikis=None, kisi=2):
        """Kısa yoldan geçerli bir rezervasyon oluşturur."""
        if giris is None:
            giris = gun(11, 10)
        if cikis is None:
            cikis = gun(11, 15)
        return self.otel.create_rezervasyon("Defne", "Aksoy", "0532 441 78 20",
                                            oda_no, giris, cikis, kisi)


class CakismaTesti(TemelTest):
    """Spesifikasyondaki zorunlu çakışma örnekleri: 10-15 Kasım dolu."""

    def setUp(self):
        super().setUp()
        self.rez = self.rezerve_et()

    def test_kismen_ortusme_cakisir(self):
        self.assertTrue(self.otel.check_cakisma("201", gun(11, 12), gun(11, 17)))

    def test_cikis_gunu_giris_yapilabilir(self):
        self.assertFalse(self.otel.check_cakisma("201", gun(11, 15), gun(11, 18)))

    def test_onceki_aralik_bitisik(self):
        self.assertFalse(self.otel.check_cakisma("201", gun(11, 5), gun(11, 10)))

    def test_kapsayan_aralik_cakisir(self):
        self.assertTrue(self.otel.check_cakisma("201", gun(11, 8), gun(11, 20)))

    def test_icerideki_aralik_cakisir(self):
        self.assertTrue(self.otel.check_cakisma("201", gun(11, 11), gun(11, 13)))

    def test_iptal_edilen_yer_tutmaz(self):
        self.otel.cancel_rezervasyon(self.rez.rez_no)
        self.assertFalse(self.otel.check_cakisma("201", gun(11, 12), gun(11, 17)))

    def test_baska_oda_etkilenmez(self):
        self.assertFalse(self.otel.check_cakisma("301", gun(11, 12), gun(11, 17)))

    def test_cakisan_rezervasyon_reddedilir(self):
        with self.assertRaises(CakismaHatasi):
            self.rezerve_et(giris=gun(11, 12), cikis=gun(11, 17))


class RezervasyonTesti(TemelTest):

    def test_basarili_rezervasyon(self):
        rez = self.rezerve_et()
        self.assertEqual(rez.rez_no, "KO-1001")
        self.assertEqual(rez.get_gece_sayisi(), 5)
        self.assertEqual(rez.musteri.telefon, "05324417820")
        self.assertEqual(rez.durum, config.DURUM_AKTIF)
        # Dosyaya yazıldı mı? Yeni bir servis aynı klasörden okuyunca görmeli
        yeni = OtelYonetimi(JsonDepo(self.klasor))
        self.assertIn("KO-1001", yeni.rezervasyonlar)

    def test_rez_no_artar(self):
        self.rezerve_et()
        ikinci = self.rezerve_et(giris=gun(12, 1), cikis=gun(12, 3))
        self.assertEqual(ikinci.rez_no, "KO-1002")

    def test_kapasite_asimi(self):
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(oda_no="101", kisi=2)

    def test_olmayan_oda(self):
        with self.assertRaises(BulunamadiHatasi):
            self.rezerve_et(oda_no="999")

    def test_cikis_giristen_once(self):
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(giris=gun(11, 15), cikis=gun(11, 10))

    def test_ayni_gun_giris_cikis(self):
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(giris=gun(11, 15), cikis=gun(11, 15))

    def test_gecmis_tarih_reddedilir(self):
        dun = date.today() - timedelta(days=1)
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(giris=dun, cikis=dun + timedelta(days=2))

    def test_otuz_geceden_fazla(self):
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(giris=gun(1, 1), cikis=gun(2, 5))

    def test_hatali_tarih_metni(self):
        with self.assertRaises(DogrulamaHatasi):
            self.rezerve_et(giris="30.02." + str(YIL), cikis="03.03." + str(YIL))

    def test_hatali_musteri_bilgisi(self):
        with self.assertRaises(DogrulamaHatasi):
            self.otel.create_rezervasyon("D", "Aksoy", "05324417820", "201",
                                         gun(11, 10), gun(11, 12), 1)
        with self.assertRaises(DogrulamaHatasi):
            self.otel.create_rezervasyon("Defne", "Aksoy", "12345", "201",
                                         gun(11, 10), gun(11, 12), 1)

    def test_turkce_isim_kabul(self):
        rez = self.otel.create_rezervasyon("İlkşen Çağla", "Öğüt", "05324417820", "201",
                                           gun(11, 10), gun(11, 12), 1)
        self.assertEqual(rez.musteri.get_tam_ad(), "İlkşen Çağla Öğüt")


class IptalTesti(TemelTest):

    def test_iptal(self):
        rez = self.rezerve_et()
        self.otel.cancel_rezervasyon(rez.rez_no)
        self.assertEqual(self.otel.get_rezervasyon(rez.rez_no).durum, config.DURUM_IPTAL)
        # İptalden sonra aynı tarihler tekrar alınabilir
        yeni = self.rezerve_et()
        self.assertEqual(yeni.durum, config.DURUM_AKTIF)

    def test_iki_kez_iptal(self):
        rez = self.rezerve_et()
        self.otel.cancel_rezervasyon(rez.rez_no)
        with self.assertRaises(DogrulamaHatasi):
            self.otel.cancel_rezervasyon(rez.rez_no)

    def test_olmayan_rezervasyon(self):
        with self.assertRaises(BulunamadiHatasi):
            self.otel.cancel_rezervasyon("KO-9999")

    def test_numara_kisa_yazim(self):
        rez = self.rezerve_et()
        for yazim in ["KO-1001", "KO1001", "ko1001", " ko-1001 ", "KO 1001", "1001"]:
            self.assertIs(self.otel.get_rezervasyon(yazim), rez)
        with self.assertRaises(BulunamadiHatasi):
            self.otel.get_rezervasyon("X1001")

    def test_telefonla_sorgulama(self):
        ilk = self.rezerve_et()
        ikinci = self.rezerve_et(giris=gun(12, 1), cikis=gun(12, 4))
        # Boşluklu ve bitişik yazım aynı telefonun tüm rezervasyonlarını (en yeni üstte) getirir
        for yazim in ["05324417820", "0532 441 78 20", " 0532 441 7820 "]:
            bulunan = self.otel.get_telefon_rezervasyonlari(yazim)
            self.assertEqual(bulunan, [ikinci, ilk])

    def test_telefonla_sorgulama_hatalar(self):
        self.rezerve_et()
        with self.assertRaises(BulunamadiHatasi):
            self.otel.get_telefon_rezervasyonlari("05329999999")
        for gecersiz in ["", "12345", "KO-1001", "03121234567"]:
            with self.assertRaises(DogrulamaHatasi):
                self.otel.get_telefon_rezervasyonlari(gecersiz)


class GuncellemeTesti(TemelTest):

    def test_kendisiyle_cakismaz(self):
        rez = self.rezerve_et()
        # Aynı odada tarihleri 1 gün uzatmak: kendi eski hâliyle çakışmamalı
        self.otel.update_rezervasyon(rez.rez_no, "Defne", "Aksoy", "05324417820",
                                     "201", gun(11, 10), gun(11, 16), 2)
        self.assertEqual(rez.get_gece_sayisi(), 6)
        self.assertEqual(rez.toplam_ucret, utils.calc_ucret_detay(1500, gun(11, 10),
                                                                   gun(11, 16))["toplam"])

    def test_baskasiyla_cakisir(self):
        self.rezerve_et()
        ikinci = self.rezerve_et(giris=gun(11, 20), cikis=gun(11, 22))
        with self.assertRaises(CakismaHatasi):
            self.otel.update_rezervasyon(ikinci.rez_no, "Defne", "Aksoy", "05324417820",
                                         "201", gun(11, 14), gun(11, 22), 2)

    def test_sadece_isim_degisirse_ucret_ayni(self):
        rez = self.rezerve_et()
        eski_ucret = rez.toplam_ucret
        self.otel.update_oda("201", "Çift Kişilik", "2", "9999")   # fiyat değişti
        self.otel.update_rezervasyon(rez.rez_no, "Kerem", "Aksoy", "05324417820",
                                     "201", rez.giris, rez.cikis, 2)
        self.assertEqual(rez.toplam_ucret, eski_ucret)
        self.assertEqual(rez.musteri.ad, "Kerem")

    def test_iptal_edilen_duzenlenemez(self):
        rez = self.rezerve_et()
        self.otel.cancel_rezervasyon(rez.rez_no)
        with self.assertRaises(DogrulamaHatasi):
            self.otel.update_rezervasyon(rez.rez_no, "Defne", "Aksoy", "05324417820",
                                         "201", rez.giris, rez.cikis, 2)


class OdaYonetimiTesti(TemelTest):

    def test_oda_ekleme(self):
        oda = self.otel.add_oda("102", "Suit", "3", "4000")
        self.assertEqual(oda.gecelik_fiyat, 4000)
        yeni = OtelYonetimi(JsonDepo(self.klasor))
        self.assertIn("102", yeni.odalar)

    def test_ayni_numara_eklenemez(self):
        with self.assertRaises(DogrulamaHatasi):
            self.otel.add_oda("101", "Suit", "3", "4000")

    def test_hatali_oda_girdileri(self):
        hatali_girdiler = [
            ("abc", "Suit", "3", "4000"),     # oda no harf
            ("12345", "Suit", "3", "4000"),   # 5 hane
            ("102", "Villa", "3", "4000"),    # olmayan tip
            ("102", "Suit", "üç", "4000"),    # kapasite metin
            ("102", "Suit", "-2", "4000"),    # negatif
            ("102", "Suit", "3", "0"),        # sıfır fiyat
            ("102", "Suit", "3", "12.5"),     # ondalık
        ]
        for girdi in hatali_girdiler:
            with self.assertRaises(DogrulamaHatasi):
                self.otel.add_oda(*girdi)

    def test_oda_guncelleme_eski_ucreti_bozmaz(self):
        rez = self.rezerve_et()
        self.otel.update_oda("201", "Çift Kişilik", "3", "2000")
        self.assertEqual(self.otel.get_oda("201").gecelik_fiyat, 2000)
        self.assertEqual(rez.gecelik_fiyat, 1500)

    def test_kapasite_aktif_rezervasyonun_altina_dusemez(self):
        self.rezerve_et(kisi=2)
        with self.assertRaises(DogrulamaHatasi):
            self.otel.update_oda("201", "Çift Kişilik", "1", "1500")

    def test_rezervasyonlu_oda_silinemez(self):
        self.rezerve_et()
        with self.assertRaises(DogrulamaHatasi):
            self.otel.delete_oda("201")

    def test_bos_oda_silinir(self):
        self.otel.delete_oda("301")
        self.assertNotIn("301", self.otel.odalar)


class AramaTesti(TemelTest):

    def test_bos_odalar_kapasite_ve_cakisma(self):
        self.rezerve_et(oda_no="201")
        bos = self.otel.get_bos_odalar(gun(11, 12), gun(11, 14), 2)
        self.assertEqual([oda.oda_no for oda in bos], ["301"])

    def test_bos_odalar_filtre(self):
        bos = self.otel.get_bos_odalar(gun(11, 12), gun(11, 14), 1, tip="Tümü",
                                       min_fiyat="1200", max_fiyat="")
        self.assertEqual([oda.oda_no for oda in bos], ["201", "301"])

    def test_hatali_kisi(self):
        for kisi in ["", "0", "iki", "11", "-1"]:
            with self.assertRaises(DogrulamaHatasi):
                self.otel.get_bos_odalar(gun(11, 12), gun(11, 14), kisi)

    def test_turkce_buyuk_harf_arama(self):
        self.otel.create_rezervasyon("Işıl", "İnce", "05324417820", "201",
                                     gun(11, 10), gun(11, 12), 1)
        self.assertEqual(len(self.otel.search_rezervasyonlar("IŞIL")), 1)
        self.assertEqual(len(self.otel.search_rezervasyonlar("ince")), 1)
        self.assertEqual(len(self.otel.search_rezervasyonlar("4417")), 1)


class OdaTipiTesti(TemelTest):

    def test_tip_ozetleri(self):
        self.otel.add_oda("202", "Çift Kişilik", "2", "1400")
        ozetler = {}
        for ozet in self.otel.get_tip_ozetleri():
            ozetler[ozet["tip"]] = ozet
        self.assertEqual(len(ozetler), 4)
        self.assertEqual(ozetler["Çift Kişilik"]["oda_sayisi"], 2)
        self.assertEqual(ozetler["Çift Kişilik"]["en_dusuk_fiyat"], 1400)
        self.assertEqual(ozetler["Suit"]["oda_sayisi"], 0)

    def test_tip_musaitlik(self):
        self.otel.add_oda("202", "Çift Kişilik", "1", "1400")
        self.rezerve_et(oda_no="201")
        sonuc = self.otel.get_tip_musaitlik("Çift Kişilik", gun(11, 12), gun(11, 14), 2)
        durumlar = {}
        for satir in sonuc["odalar"]:
            durumlar[satir["oda"].oda_no] = satir["durum"]
        self.assertEqual(durumlar, {"201": "Dolu", "202": "Kapasite yetersiz"})
        self.assertEqual(sonuc["gece"], 2)
        self.assertEqual(sonuc["musait_sayisi"], 0)

    def test_tip_musaitlik_hatali_tarih(self):
        with self.assertRaises(DogrulamaHatasi):
            self.otel.get_tip_musaitlik("Suit", gun(11, 14), gun(11, 12), 2)


class UcretTesti(unittest.TestCase):

    def test_hafta_ici_temel_formul(self):
        # Pazartesi'den Perşembe'ye: hafta sonu gecesi yok
        pazartesi = date(2027, 1, 11)
        detay = utils.calc_ucret_detay(1000, pazartesi, pazartesi + timedelta(days=3))
        self.assertEqual(detay["toplam"], 3000)
        self.assertEqual(detay["hafta_sonu_gece"], 0)

    def test_hafta_sonu_farki(self):
        cuma = date(2027, 1, 15)
        detay = utils.calc_ucret_detay(1000, cuma, cuma + timedelta(days=2))
        self.assertEqual(detay["hafta_sonu_gece"], 2)
        self.assertEqual(detay["toplam"], 2400)

    def test_uzun_konaklama_indirimi(self):
        pazartesi = date(2027, 1, 11)
        detay = utils.calc_ucret_detay(1000, pazartesi, pazartesi + timedelta(days=7))
        # 7000 + 2 hafta sonu gecesi * 200 = 7400, %10 indirim -> 6660
        self.assertEqual(detay["indirim"], 740)
        self.assertEqual(detay["toplam"], 6660)


class AdminTesti(TemelTest):

    def test_dogru_giris(self):
        self.assertTrue(self.otel.check_admin("admine", "admine"))

    def test_yanlis_sifre(self):
        with self.assertRaises(YetkiHatasi):
            self.otel.check_admin("admine", "yanlis")

    def test_bos_alan(self):
        with self.assertRaises(DogrulamaHatasi):
            self.otel.check_admin("", "")


class RaporTesti(TemelTest):

    def test_doluluk_orani(self):
        self.rezerve_et(oda_no="201")
        doluluk = self.otel.get_doluluk(gun(11, 12))
        self.assertEqual(doluluk["dolu"], 1)
        self.assertEqual(doluluk["bos"], 2)
        self.assertAlmostEqual(doluluk["oran"], 100 / 3)
        # Çıkış günü oda boş sayılır
        self.assertEqual(self.otel.get_doluluk(gun(11, 15))["dolu"], 0)

    def test_gelir_iptalleri_saymaz(self):
        birinci = self.rezerve_et()
        self.rezerve_et(oda_no="301", kisi=3)
        self.otel.cancel_rezervasyon(birinci.rez_no)
        ist = self.otel.get_istatistikler()
        self.assertEqual(ist["iptal"], 1)
        self.assertEqual(ist["gelir"], self.otel.get_rezervasyon("KO-1002").toplam_ucret)


class TarihYazisiTesti(unittest.TestCase):
    """Dijital saatin altındaki uzun tarih yazısı."""

    def test_uzun_tarih(self):
        self.assertEqual(utils.format_uzun_tarih(date(2026, 12, 9)), "Çarşamba · 9 Aralık 2026")
        self.assertEqual(utils.format_uzun_tarih(date(2027, 1, 3)), "Pazar · 3 Ocak 2027")

    def test_bas_harfler(self):
        # Yorum kartlarındaki logo: ilk isim + soyad
        self.assertEqual(utils.get_bas_harfler("Selin Karaca"), "SK")
        self.assertEqual(utils.get_bas_harfler("Mehmet Emin Yıldız"), "MY")
        self.assertEqual(utils.get_bas_harfler("İpek"), "İ")

    def test_buyuk_harf(self):
        # Saatte büyük harfle gösterilir; Türkçe i/ı doğru dönüşmeli
        self.assertEqual(utils.tr_upper("Çarşamba · 9 Aralık"), "ÇARŞAMBA · 9 ARALIK")
        self.assertEqual(utils.tr_upper("Salı"), "SALI")


class DepoTesti(unittest.TestCase):

    def setUp(self):
        self.klasor = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.klasor)

    def test_dosya_yoksa_ornek_veri(self):
        otel = OtelYonetimi(JsonDepo(self.klasor))
        self.assertEqual(len(otel.odalar), 18)
        self.assertEqual(len(otel.rezervasyonlar), 35)
        doluluk = otel.get_doluluk(date.today())
        self.assertEqual(doluluk["dolu"], 13)
        self.assertTrue(otel.check_admin("admine", "admine"))

    def test_bozuk_json_uzerine_yazilmaz(self):
        JsonDepo(self.klasor).check_dosyalar()
        bozuk_yol = self.klasor / config.ODALAR_DOSYA_ADI
        bozuk_yol.write_text("[{ bozuk", encoding="utf-8")
        with self.assertRaises(DepoHatasi):
            OtelYonetimi(JsonDepo(self.klasor))
        self.assertEqual(bozuk_yol.read_text(encoding="utf-8"), "[{ bozuk")

    def test_turkce_karakter_korunur(self):
        depo = JsonDepo(self.klasor)
        depo.check_dosyalar()
        metin = (self.klasor / config.ODALAR_DOSYA_ADI).read_text(encoding="utf-8")
        self.assertIn("Çift Kişilik", metin)
        self.assertIsInstance(json.loads(metin), list)


if __name__ == "__main__":
    unittest.main()
