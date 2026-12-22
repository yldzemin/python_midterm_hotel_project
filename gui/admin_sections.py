"""
7.12.2026
Yönetici panelinin bölümleri: Genel Bakış, Odalar, Rezervasyonlar, Müşteriler, Doluluk ve
İstatistik. Her bölüm AdminSection'dan türer; on_show() her gösterimde veriyi servisten yeniler.
Rezervasyon detay ve düzenleme pencereleri de bu dosyadadır.
"""

import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

import config
from backend import utils
from backend.hatalar import OtelHatasi
from gui.base import BasePage, show_hata
from gui.widgets import (DataTable, FormField, StatCard, OccupancyBoard, RezervasyonKarti,
                         ModalPencere, check_modal_acik)
from gui.theme import RENK, FONT, BOSLUK


def get_durum_tag(satir: list):
    """Tablo satırının son sütunu durumdur (Aktif / İptal / Dolu / Boş); rengi o belirler."""
    return satir[-1]


class AdminSection(BasePage):
    """Bütün yönetici bölümlerinin ortak sınıfı: kum zemin, kenar boşluğu ve başlık satırı."""

    def __init__(self, parent, app, baslik: str):
        super().__init__(parent, app, bg=RENK["admin_zemin"])
        self.configure(padx=BOSLUK["xl"], pady=BOSLUK["l"])
        self.ust = tk.Frame(self, bg=RENK["admin_zemin"])
        self.ust.pack(fill="x", pady=(0, BOSLUK["m"]))
        tk.Label(self.ust, text=baslik, font=FONT["baslik"], fg=RENK["yazi"],
                 bg=RENK["admin_zemin"]).pack(side="left")

    def build_tablo(self, parent, sutunlar: list, yukseklik: int = 10, **ayarlar):
        """Yönetici tarafı zebra rengiyle tablo."""
        return DataTable(parent, sutunlar, yukseklik=yukseklik, zebra=RENK["admin_zebra"],
                         **ayarlar)

    def build_tarih_secici(self, komut) -> FormField:
        """Başlık satırının sağına tarih seçici koyar; tarih değişince komut çalışır."""
        alan = FormField(self.ust, "Tarih", "date", genislik=11)
        alan.pack(side="right")
        alan.girdi.bind("<<DateEntrySelected>>", lambda olay: komut())
        alan.bind_enter(komut)
        return alan

    def build_alt_baslik(self, parent, metin: str) -> tk.Label:
        """Serif küçük başlık ("Oda doluluk tahtası" gibi)."""
        return tk.Label(parent, text=metin, font=FONT["alt_baslik"], fg=RENK["yazi"],
                        bg=parent["bg"])


# ================================================================ Genel Bakış

class OverviewSection(AdminSection):
    """Seçili tarihin özeti: 6 kart, günün hareketleri, doluluk tahtası, son rezervasyonlar."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Genel Bakış")
        self.tarih = self.build_tarih_secici(self.refresh)
        self._build_kartlar()
        self.hareket_yazisi = tk.Label(self, text="", font=FONT["metin"], fg=RENK["soluk"],
                                       bg=RENK["admin_zemin"])
        self.hareket_yazisi.pack(anchor="w", pady=(BOSLUK["s"], 0))
        self._build_alt_kisim()

    def _build_kartlar(self):
        satir = tk.Frame(self, bg=RENK["admin_zemin"])
        satir.pack(fill="x")
        basliklar = ["Toplam oda", "Dolu / Boş", "Doluluk", "Aktif rezervasyon",
                     "Toplam müşteri", "Toplam gelir"]
        self.kartlar = {}
        for sira, baslik in enumerate(basliklar):
            kart = StatCard(satir, baslik, vurgulu=(baslik == "Doluluk"))
            kart.grid(row=0, column=sira, sticky="nsew",
                      padx=(0, BOSLUK["s"] if sira < len(basliklar) - 1 else 0))
            satir.columnconfigure(sira, weight=1)
            self.kartlar[baslik] = kart

    def _build_alt_kisim(self):
        """Solda doluluk tahtası, sağda son rezervasyonlar; ikisi de pencereyle esner."""
        alt = tk.Frame(self, bg=RENK["admin_zemin"])
        alt.pack(fill="both", expand=True, pady=(BOSLUK["m"], 0))
        alt.columnconfigure(0, weight=3)
        alt.columnconfigure(1, weight=2)
        alt.rowconfigure(1, weight=1)
        self.build_alt_baslik(alt, "Oda doluluk tahtası").grid(row=0, column=0, sticky="w",
                                                                pady=(0, 6))
        self.build_alt_baslik(alt, "Son rezervasyonlar").grid(row=0, column=1, sticky="w",
                                                               padx=(BOSLUK["l"], 0),
                                                               pady=(0, 6))
        self.tahta = OccupancyBoard(alt, height=300, width=560)
        self.tahta.grid(row=1, column=0, sticky="nsew")
        self.son_tablo = self.build_tablo(alt, [
            ("No", 70, "w"), ("Müşteri", 130, "w"), ("Oda", 45, "w"), ("Giriş", 90, "w"),
            ("Durum", 60, "w")], yukseklik=8)
        self.son_tablo.grid(row=1, column=1, sticky="nsew", padx=(BOSLUK["l"], 0))

    def refresh(self):
        """Seçili tarihe göre kartları, tahtayı ve tabloyu yeniler."""
        ozet = self.run_islem(self.otel.get_ozet, self.tarih.get())
        if ozet is None:
            return
        tarih = utils.get_tarih(self.tarih.get())
        self.kartlar["Toplam oda"].set_value(ozet["toplam_oda"], str(ozet["tip_sayisi"]) + " tip")
        self.kartlar["Dolu / Boş"].set_value(str(ozet["dolu"]) + " / " + str(ozet["bos"]),
                                             "seçili gece")
        self.kartlar["Doluluk"].set_value(utils.format_yuzde(ozet["oran"]),
                                          str(ozet["dolu"]) + " ÷ " + str(ozet["toplam_oda"]))
        self.kartlar["Aktif rezervasyon"].set_value(ozet["aktif_rez"], "iptaller hariç")
        self.kartlar["Toplam müşteri"].set_value(ozet["musteri"], "farklı telefon")
        self.kartlar["Toplam gelir"].set_value(utils.format_para(ozet["gelir"]),
                                               "iptaller hariç")
        self.hareket_yazisi.configure(
            text="Günün hareketleri (" + utils.format_tarih(tarih) + "):  "
            + str(ozet["giris_sayisi"]) + " giriş, " + str(ozet["cikis_sayisi"]) + " çıkış")
        baslangic = tarih - timedelta(days=config.DOLULUK_TAHTASI_GERI_GUN)
        self.tahta.draw(baslangic, config.DOLULUK_TAHTASI_GUN, self.otel.get_odalar(),
                        list(self.otel.rezervasyonlar.values()))
        satirlar = []
        for rez in self.otel.get_son_rezervasyonlar():
            satirlar.append([rez.rez_no, rez.musteri.get_tam_ad(), rez.oda_no,
                             utils.format_tarih(rez.giris), rez.durum])
        self.son_tablo.set_rows(satirlar, get_durum_tag)

    def on_show(self):
        self.refresh()


# ================================================================ Odalar

class RoomsSection(AdminSection):
    """Oda listesi ve ekle / güncelle / sil formu."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Odalar")
        self.secili_oda = None
        govde = tk.Frame(self, bg=RENK["admin_zemin"])
        govde.pack(fill="both", expand=True)
        self.tablo = self.build_tablo(govde, [
            ("Oda", 70, "w"), ("Tip", 150, "w"), ("Kapasite", 90, "w"),
            ("Gecelik", 110, "w"), ("Bekleyen rez.", 110, "w")], yukseklik=18,
            on_select=self.fill_form)
        self.tablo.pack(side="left", fill="both", expand=True)
        self._build_form(govde).pack(side="left", fill="y", padx=(BOSLUK["l"], 0))

    def _build_form(self, parent) -> tk.Frame:
        kart = tk.Frame(parent, bg=RENK["yuzey"], highlightthickness=1,
                        highlightbackground=RENK["cizgi"], padx=BOSLUK["l"], pady=BOSLUK["m"])
        self.build_alt_baslik(kart, "Oda bilgileri").pack(anchor="w")
        self.mod_yazisi = tk.Label(kart, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                   bg=RENK["yuzey"], wraplength=230, justify="left")
        self.mod_yazisi.pack(anchor="w", pady=(2, BOSLUK["m"]))
        self.oda_no = FormField(kart, "Oda no", genislik=26)
        self.tip = FormField(kart, "Tip", "combo", config.ODA_TIPLERI, genislik=24)
        self.kapasite = FormField(kart, "Kapasite (kişi)", genislik=26)
        self.fiyat = FormField(kart, "Gecelik fiyat (TL)", genislik=26)
        for alan in (self.oda_no, self.tip, self.kapasite, self.fiyat):
            alan.pack(anchor="w", fill="x", pady=(0, BOSLUK["s"]))
        butonlar = tk.Frame(kart, bg=RENK["yuzey"])
        butonlar.pack(fill="x", pady=(BOSLUK["xs"], 0))
        butonlar.columnconfigure((0, 1), weight=1)
        ttk.Button(butonlar, text="Ekle", style="Accent.TButton",
                   command=self.add_oda).grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=4)
        ttk.Button(butonlar, text="Güncelle", style="Ghost.TButton",
                   command=self.update_oda).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Button(butonlar, text="Sil", style="Danger.TButton",
                   command=self.delete_oda).grid(row=1, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(butonlar, text="Temizle", style="Ghost.TButton",
                   command=self.clear_form).grid(row=1, column=1, sticky="ew")
        return kart

    def fill_form(self, satir: list):
        """Tabloda seçilen odanın bilgilerini forma yazar; oda no kilitlenir."""
        oda = self.otel.get_oda(satir[0])
        self.secili_oda = oda.oda_no
        self.oda_no.set_kilitli(False)
        self.oda_no.set(oda.oda_no)
        self.oda_no.set_kilitli(True)
        self.tip.girdi.set(oda.tip)
        self.kapasite.set(oda.kapasite)
        self.fiyat.set(oda.gecelik_fiyat)
        self.mod_yazisi.configure(text=oda.oda_no + " düzenleniyor. Oda numarası "
                                  "değiştirilemez; yeni fiyat sadece yeni rezervasyonlara "
                                  "uygulanır.")

    def clear_form(self):
        """Formu boşaltır ve yeni oda ekleme moduna döner."""
        self.secili_oda = None
        self.tablo.clear_selection()
        self.oda_no.set_kilitli(False)
        for alan in (self.oda_no, self.tip, self.kapasite, self.fiyat):
            alan.clear()
        self.mod_yazisi.configure(text="Yeni oda eklemek için alanları doldurun ya da "
                                  "düzenlemek için tablodan bir oda seçin.")

    def add_oda(self):
        if self.secili_oda is not None:
            self.show_uyari("Düzenleme modundasınız", "Seçili oda düzenleniyor. Yeni oda "
                            "eklemek için önce 'Temizle' butonuna basın.")
            return
        oda = self.run_islem(self.otel.add_oda, self.oda_no.get(), self.tip.get(),
                             self.kapasite.get(), self.fiyat.get())
        if oda is not None:
            self.show_bilgi("Oda eklendi", oda.oda_no + " numaralı " + oda.tip + " eklendi.")
            self.on_show()

    def update_oda(self):
        if self.secili_oda is None:
            self.show_uyari("Oda seçilmedi", "Güncellemek için tablodan bir oda seçin.")
            return
        oda = self.run_islem(self.otel.update_oda, self.secili_oda, self.tip.get(),
                             self.kapasite.get(), self.fiyat.get())
        if oda is not None:
            self.show_bilgi("Oda güncellendi", oda.oda_no + " numaralı oda kaydedildi.")
            self.on_show()

    def delete_oda(self):
        if self.secili_oda is None:
            self.show_uyari("Oda seçilmedi", "Silmek için tablodan bir oda seçin.")
            return
        if not self.ask_onay("Odayı sil", self.secili_oda + " numaralı oda silinecek. "
                             "Geçmiş rezervasyon kayıtları korunur.\n\nDevam edilsin mi?"):
            return
        oda = self.run_islem(self.otel.delete_oda, self.secili_oda)
        if oda is not None:
            self.show_bilgi("Oda silindi", oda.oda_no + " numaralı oda silindi.")
            self.on_show()

    def on_show(self):
        satirlar = []
        for oda in self.otel.get_odalar():
            bekleyen = len(self.otel.get_aktif_gelecek_rezervasyonlar(oda.oda_no))
            satirlar.append([oda.oda_no, oda.tip, str(oda.kapasite) + " kişi",
                             utils.format_para(oda.gecelik_fiyat), str(bekleyen)])
        self.tablo.set_rows(satirlar)
        self.clear_form()


# ================================================================ Rezervasyonlar

class ReservationsSection(AdminSection):
    """Canlı arama, durum filtresi, rezervasyon tablosu ve detay / düzenle / iptal."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Rezervasyonlar")
        arac = tk.Frame(self, bg=RENK["admin_zemin"])
        arac.pack(fill="x", pady=(0, BOSLUK["s"]))
        self.arama = FormField(arac, "Ara: no, ad soyad, telefon, oda", genislik=34)
        self.arama.pack(side="left", padx=(0, BOSLUK["s"]))
        self.arama.girdi.bind("<KeyRelease>", lambda olay: self.refresh())
        self.durum = FormField(arac, "Durum", "combo", config.DURUMLAR, genislik=10)
        self.durum.pack(side="left")
        self.durum.girdi.bind("<<ComboboxSelected>>", lambda olay: self.refresh())
        for metin, stil, komut in [("İptal Et", "Danger.TButton", self.cancel_rezervasyon),
                                   ("Düzenle", "Ghost.TButton", self.show_duzenle),
                                   ("Detay", "Ghost.TButton", self.show_detay)]:
            ttk.Button(arac, text=metin, style=stil, command=komut).pack(
                side="right", anchor="s", padx=(BOSLUK["xs"], 0))
        self.sayi_yazisi = tk.Label(self, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                    bg=RENK["admin_zemin"])
        self.sayi_yazisi.pack(anchor="w", pady=(0, 4))
        self.tablo = self.build_tablo(self, [
            ("No", 80, "w"), ("Müşteri", 170, "w"), ("Oda", 60, "w"), ("Giriş", 100, "w"),
            ("Çıkış", 100, "w"), ("Kişi", 50, "w"), ("Ücret", 110, "w"), ("Durum", 80, "w")],
            yukseklik=18, on_double=self.show_detay)
        self.tablo.pack(fill="both", expand=True)

    def refresh(self):
        """Arama metni ve durum filtresine göre tabloyu yeniler."""
        sonuc = self.otel.search_rezervasyonlar(self.arama.get(), self.durum.get())
        satirlar = []
        for rez in sonuc:
            satirlar.append([rez.rez_no, rez.musteri.get_tam_ad(), rez.oda_no,
                             utils.format_tarih(rez.giris), utils.format_tarih(rez.cikis),
                             str(rez.kisi_sayisi), utils.format_para(rez.toplam_ucret),
                             rez.durum])
        self.tablo.set_rows(satirlar, get_durum_tag)
        self.sayi_yazisi.configure(text=str(len(sonuc)) + " rezervasyon listeleniyor. "
                                   "Detay için satıra çift tıklayın.")

    def get_secili_rez(self):
        """Seçili satırın rezervasyonu; seçim yoksa uyarı verip None döndürür."""
        satir = self.tablo.get_selected()
        if satir is None:
            self.show_uyari("Rezervasyon seçilmedi", "Önce tablodan bir rezervasyon seçin.")
            return None
        return self.run_islem(self.otel.get_rezervasyon, satir[0])

    def show_detay(self):
        if check_modal_acik():
            return
        rez = self.get_secili_rez()
        if rez is not None:
            DetayPenceresi(self, rez)

    def show_duzenle(self):
        if check_modal_acik():
            return
        rez = self.get_secili_rez()
        if rez is None:
            return
        if not rez.is_aktif():
            self.show_uyari("Düzenlenemez", "İptal edilmiş rezervasyon düzenlenemez.")
            return
        DuzenlePenceresi(self, rez, self.refresh)

    def cancel_rezervasyon(self):
        if check_modal_acik():
            return
        rez = self.get_secili_rez()
        if rez is None:
            return
        if not self.ask_onay("Rezervasyonu iptal et", rez.rez_no + " (" + rez.musteri.get_tam_ad()
                             + ") iptal edilecek.\n\nDevam edilsin mi?"):
            return
        if self.run_islem(self.otel.cancel_rezervasyon, rez.rez_no) is not None:
            self.show_bilgi("Rezervasyon iptal edildi", rez.rez_no + " iptal edildi.")
            self.refresh()

    def on_show(self):
        self.refresh()


class DetayPenceresi(ModalPencere):
    """Rezervasyonun bütün bilgilerini gösteren salt okunur pencere."""

    def __init__(self, parent, rez):
        super().__init__(parent, "Rezervasyon " + rez.rez_no)
        kart = RezervasyonKarti(self)
        kart.show(rez)
        kart.pack(fill="x")
        ttk.Button(self, text="Kapat", style="Ghost.TButton", command=self.destroy).pack(
            anchor="e", pady=(BOSLUK["m"], 0))
        self.show_modal()


class DuzenlePenceresi(ModalPencere):
    """Yönetici rezervasyon düzenleme formu. Kaydet'te çakışma yeniden kontrol edilir."""

    def __init__(self, parent, rez, on_kayit):
        super().__init__(parent, "Rezervasyonu düzenle · " + rez.rez_no)
        self.otel = parent.otel
        self.rez = rez
        self.on_kayit = on_kayit
        tk.Label(self, text=rez.rez_no + " düzenleniyor", font=FONT["alt_baslik"],
                 fg=RENK["yazi"], bg=RENK["zemin"]).grid(row=0, column=0, columnspan=2,
                                                         sticky="w", pady=(0, BOSLUK["m"]))
        oda_listesi = []
        for oda in self.otel.get_odalar():
            oda_listesi.append(oda.oda_no)
        self.alanlar = {
            "ad": FormField(self, "Ad", genislik=20),
            "soyad": FormField(self, "Soyad", genislik=20),
            "telefon": FormField(self, "Telefon", genislik=20),
            "oda": FormField(self, "Oda", "combo", oda_listesi, genislik=18),
            "giris": FormField(self, "Giriş", "date", genislik=18),
            "cikis": FormField(self, "Çıkış", "date", genislik=18),
            "kisi": FormField(self, "Kişi", "spin", genislik=18),
        }
        self._fill_alanlar()
        self._build_butonlar()
        self.show_modal()

    def _fill_alanlar(self):
        """Alanları ızgaraya yerleştirir ve mevcut değerlerle doldurur."""
        sira = 0
        for anahtar in self.alanlar:
            self.alanlar[anahtar].grid(row=1 + sira // 2, column=sira % 2, sticky="w",
                                       padx=(0, BOSLUK["m"]), pady=(0, BOSLUK["s"]))
            sira += 1
        self.alanlar["ad"].set(self.rez.musteri.ad)
        self.alanlar["soyad"].set(self.rez.musteri.soyad)
        self.alanlar["telefon"].set(self.rez.musteri.telefon)
        self.alanlar["oda"].girdi.set(self.rez.oda_no)
        self.alanlar["giris"].set(self.rez.giris)
        self.alanlar["cikis"].set(self.rez.cikis)
        self.alanlar["kisi"].set(self.rez.kisi_sayisi)

    def _build_butonlar(self):
        tk.Label(self, text="Oda, tarih ya da kişi değişirse ücret güncel oda fiyatıyla "
                 "yeniden hesaplanır.", font=FONT["kucuk"], fg=RENK["soluk"],
                 bg=RENK["zemin"]).grid(row=5, column=0, columnspan=2, sticky="w")
        satir = tk.Frame(self, bg=RENK["zemin"])
        satir.grid(row=6, column=0, columnspan=2, sticky="e", pady=(BOSLUK["m"], 0))
        ttk.Button(satir, text="Vazgeç", style="Ghost.TButton", command=self.destroy).pack(
            side="left", padx=(0, BOSLUK["xs"]))
        ttk.Button(satir, text="Kaydet", style="Accent.TButton", command=self.save).pack(
            side="left")

    def save(self):
        """Değişiklikleri servise gönderir; hata olursa pencere açık kalır."""
        a = self.alanlar
        try:
            rez = self.otel.update_rezervasyon(
                self.rez.rez_no, a["ad"].get(), a["soyad"].get(), a["telefon"].get(),
                a["oda"].get(), a["giris"].get(), a["cikis"].get(), a["kisi"].get())
        except OtelHatasi as hata:
            show_hata(hata, self)
            return
        ana = self.master
        self.destroy()
        self.on_kayit()
        ana.show_bilgi("Rezervasyon güncellendi", rez.rez_no + " kaydedildi. Toplam ücret: "
                       + utils.format_para(rez.toplam_ucret))


# ================================================================ Müşteriler

class CustomersSection(AdminSection):
    """Müşteri listesi: her rezervasyon bir satır, canlı arama."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Müşteriler")
        self.arama = FormField(self, "Ara: ad soyad, telefon, rez no, oda", genislik=34)
        self.arama.pack(anchor="w", pady=(0, BOSLUK["s"]))
        self.arama.girdi.bind("<KeyRelease>", lambda olay: self.on_show())
        self.sayi_yazisi = tk.Label(self, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                    bg=RENK["admin_zemin"])
        self.sayi_yazisi.pack(anchor="w", pady=(0, 4))
        self.tablo = self.build_tablo(self, [
            ("Ad", 110, "w"), ("Soyad", 110, "w"), ("Telefon", 120, "w"),
            ("Rez. no", 80, "w"), ("Oda", 60, "w"), ("Giriş", 100, "w"), ("Çıkış", 100, "w"),
            ("Durum", 80, "w")], yukseklik=18)
        self.tablo.pack(fill="both", expand=True)

    def on_show(self):
        satirlar = []
        for veri in self.otel.get_musteri_listesi(self.arama.get()):
            satirlar.append([veri["ad"], veri["soyad"], veri["telefon"], veri["rez_no"],
                             veri["oda_no"], utils.format_tarih(veri["giris"]),
                             utils.format_tarih(veri["cikis"]), veri["durum"]])
        self.tablo.set_rows(satirlar, get_durum_tag)
        self.sayi_yazisi.configure(text=str(len(satirlar)) + " kayıt")


# ================================================================ Doluluk

class OccupancySection(AdminSection):
    """Seçili gecenin doluluk oranı, oda durumları ve oteldeki misafirler."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Doluluk")
        self.tarih = self.build_tarih_secici(self.on_show)
        self.oran_yazisi = tk.Label(self, text="", font=FONT["rakam_dev"], fg=RENK["yazi"],
                                    bg=RENK["admin_zemin"])
        self.oran_yazisi.pack(anchor="w")
        self.hareket_yazisi = tk.Label(self, text="", font=FONT["metin"], fg=RENK["soluk"],
                                       bg=RENK["admin_zemin"])
        self.hareket_yazisi.pack(anchor="w", pady=(0, BOSLUK["m"]))
        govde = tk.Frame(self, bg=RENK["admin_zemin"])
        govde.pack(fill="both", expand=True)
        govde.columnconfigure(0, weight=5)
        govde.columnconfigure(1, weight=6)
        govde.rowconfigure(1, weight=1)
        self.build_alt_baslik(govde, "Oda durumları").grid(row=0, column=0, sticky="w")
        self.build_alt_baslik(govde, "O gece oteldekiler").grid(row=0, column=1, sticky="w",
                                                                padx=(BOSLUK["l"], 0))
        self.oda_tablosu = self.build_tablo(govde, [
            ("Oda", 55, "w"), ("Tip", 110, "w"), ("Misafir", 140, "w"), ("Durum", 60, "w")],
            yukseklik=14)
        self.oda_tablosu.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.misafir_tablosu = self.build_tablo(govde, [
            ("Misafir", 140, "w"), ("Telefon", 110, "w"), ("Oda", 50, "w"),
            ("Giriş", 90, "w"), ("Çıkış", 90, "w"), ("Kişi", 45, "w")], yukseklik=14)
        self.misafir_tablosu.grid(row=1, column=1, sticky="nsew", padx=(BOSLUK["l"], 0),
                                  pady=(6, 0))

    def on_show(self):
        doluluk = self.run_islem(self.otel.get_doluluk, self.tarih.get())
        if doluluk is None:
            return
        self.oran_yazisi.configure(text=utils.format_yuzde(doluluk["oran"]) + " · "
                                   + str(doluluk["dolu"]) + " dolu / " + str(doluluk["bos"])
                                   + " boş")
        self.hareket_yazisi.configure(
            text=utils.format_tarih(doluluk["tarih"]) + " gecesi · "
            + str(len(doluluk["girisler"])) + " giriş, " + str(len(doluluk["cikislar"]))
            + " çıkış · " + str(len(doluluk["misafirler"])) + " rezervasyon konaklıyor")
        oda_satirlari = []
        for durum in doluluk["oda_durumlari"]:
            oda, rez = durum["oda"], durum["rez"]
            if rez is None:
                oda_satirlari.append([oda.oda_no, oda.tip, "—", "Boş"])
            else:
                oda_satirlari.append([oda.oda_no, oda.tip, rez.musteri.get_tam_ad(), "Dolu"])
        self.oda_tablosu.set_rows(oda_satirlari, get_durum_tag)
        misafir_satirlari = []
        for rez in doluluk["misafirler"]:
            misafir_satirlari.append([rez.musteri.get_tam_ad(), rez.musteri.telefon,
                                      rez.oda_no, utils.format_tarih(rez.giris),
                                      utils.format_tarih(rez.cikis), str(rez.kisi_sayisi)])
        self.misafir_tablosu.set_rows(misafir_satirlari)


# ================================================================ İstatistik

def format_eksen_para(deger, konum) -> str:
    """Grafik eksenindeki tutarları '120.000' biçiminde yazar (matplotlib çağırır)."""
    return utils.format_para(deger).replace(" TL", "")


class StatsSection(AdminSection):
    """Sayı kartları, iki matplotlib grafiği ve tipe göre gelir tablosu."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "İstatistik")
        kartlar = tk.Frame(self, bg=RENK["admin_zemin"])
        kartlar.pack(fill="x")
        basliklar = ["Toplam rezervasyon", "Toplam gelir", "En çok tercih edilen tip",
                     "En çok rezerve edilen oda"]
        self.kartlar = {}
        for sira, baslik in enumerate(basliklar):
            kart = StatCard(kartlar, baslik, vurgulu=(baslik == "Toplam gelir"))
            kart.grid(row=0, column=sira, sticky="nsew",
                      padx=(0, BOSLUK["s"] if sira < len(basliklar) - 1 else 0))
            kartlar.columnconfigure(sira, weight=1)
            self.kartlar[baslik] = kart
        self.grafik_alani = tk.Frame(self, bg=RENK["admin_zemin"])
        self.grafik_alani.pack(fill="both", expand=True, pady=(BOSLUK["m"], 0))
        self.grafik_alani.columnconfigure((0, 1), weight=1, uniform="grafik")
        self.grafik_alani.rowconfigure(0, weight=1)
        self.build_alt_baslik(self, "Oda tipine göre gelir").pack(anchor="w",
                                                                   pady=(BOSLUK["m"], 6))
        self.gelir_tablosu = self.build_tablo(self, [
            ("Tip", 160, "w"), ("Rezervasyon", 110, "w"), ("Gelir", 140, "w"),
            ("Pay", 80, "w")], yukseklik=4)
        self.gelir_tablosu.pack(fill="x")

    def on_show(self):
        ist = self.otel.get_istatistikler()
        self.kartlar["Toplam rezervasyon"].set_value(
            ist["toplam"], str(ist["aktif"]) + " aktif · " + str(ist["iptal"]) + " iptal")
        self.kartlar["Toplam gelir"].set_value(utils.format_para(ist["gelir"]),
                                               "iptaller hariç")
        self.kartlar["En çok tercih edilen tip"].set_value(
            ist["en_cok_tip"], str(ist["tip_sayilari"].get(ist["en_cok_tip"], 0))
            + " rezervasyon")
        self.kartlar["En çok rezerve edilen oda"].set_value(
            ist["en_cok_oda"], str(ist["oda_sayilari"].get(ist["en_cok_oda"], 0))
            + " rezervasyon")
        self._draw_grafikler(ist)
        self._fill_gelir_tablosu(ist)

    def _fill_gelir_tablosu(self, ist: dict):
        satirlar = []
        for tip in config.ODA_TIPLERI:
            gelir = ist["tip_gelir"].get(tip, 0)
            pay = 0.0
            if ist["gelir"] > 0:
                pay = gelir / ist["gelir"] * 100
            satirlar.append([tip, str(ist["tip_sayilari"].get(tip, 0)),
                             utils.format_para(gelir), utils.format_yuzde(pay)])
        self.gelir_tablosu.set_rows(satirlar)

    def _draw_grafikler(self, ist: dict):
        """Eski grafikleri yok eder ve güncel verilerle yeniden çizer."""
        for parca in self.grafik_alani.winfo_children():
            parca.destroy()
        aylar = []
        for ay in ist["aylik_gelir"]:
            aylar.append(utils.format_ay(ay))
        self._add_grafik(0, "Aylık gelir (giriş ayına göre, TL)", aylar,
                         list(ist["aylik_gelir"].values()), [RENK["petrol"]], para=True)
        tip_sayilari = []
        for tip in config.ODA_TIPLERI:
            tip_sayilari.append(ist["tip_sayilari"].get(tip, 0))
        self._add_grafik(1, "Oda tipine göre rezervasyon sayısı", config.ODA_TIPLERI,
                         tip_sayilari, RENK["tahta"], para=False)

    def _add_grafik(self, sutun: int, baslik: str, etiketler: list, degerler: list,
                    renkler: list, para: bool):
        """Tek bir çubuk grafik çizer (pyplot kullanılmaz; ayrı pencere açmasın diye)."""
        sekil = Figure(figsize=(5, 2.8), dpi=100, facecolor=RENK["yuzey"])
        eksen = sekil.add_subplot(111)
        eksen.set_facecolor(RENK["yuzey"])
        cubuklar = eksen.bar(etiketler, degerler, color=renkler, width=0.55)
        eksen.set_title(baslik, loc="left", fontsize=10, color=RENK["yazi"], pad=10)
        for kenar in ("top", "right", "left"):
            eksen.spines[kenar].set_visible(False)
        eksen.spines["bottom"].set_color(RENK["cizgi"])
        eksen.tick_params(colors=RENK["soluk"], labelsize=8, length=0)
        eksen.grid(axis="y", color=RENK["admin_zebra"], linewidth=1)
        eksen.set_axisbelow(True)
        if para:
            eksen.yaxis.set_major_formatter(FuncFormatter(format_eksen_para))
            yazilar = []
            for deger in degerler:
                yazilar.append(utils.format_para(deger))
        else:
            yazilar = []
            for deger in degerler:
                yazilar.append(str(deger))
        eksen.bar_label(cubuklar, labels=yazilar, fontsize=8, color=RENK["yazi"], padding=2)
        eksen.margins(y=0.18)
        sekil.tight_layout()
        tuval = FigureCanvasTkAgg(sekil, master=self.grafik_alani)
        tuval.draw()
        tuval.get_tk_widget().grid(row=0, column=sutun, sticky="nsew",
                                   padx=(0, BOSLUK["s"] if sutun == 0 else 0))
