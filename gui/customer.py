"""
Müşteri paneli. Başlığın ortasında dijital saat (gui/saat.py). Üç sekme: Odalarımız (oda tipi kartları, gui/room_types.py),
Oda Ara & Rezervasyon (filtreli arama + fiş + onay) ve Rezervasyon Sorgula (detay + iptal). Her sekme ayrı bir sınıftır; CustomerPage onları
üst üste koyar ve sekme çubuğuyla değiştirir.
"""

import tkinter as tk
from datetime import timedelta
from tkinter import ttk

import config
from backend import utils
from gui.base import BasePage
from gui.booking import RezervasyonAkisi
from gui.room_types import RoomTypesTab
from gui.saat import DijitalSaat
from gui.widgets import (DataTable, FormField, RezervasyonKarti, TabBar, check_modal_acik,
                         close_takvimler)
from gui.theme import RENK, FONT, BOSLUK

SEKME_ODALAR = "Odalarımız"
SEKME_ARA = "Oda Ara & Rezervasyon"
SEKME_SORGULA = "Rezervasyon Sorgula"


class CustomerPage(BasePage):
    """Müşteri paneli: üst bilgi (ortada dijital saat), sekme çubuğu ve sekmeler."""

    LOGO_BOYU = 36                   # otel adının punto boyutu (diğer sayfalarda 30)

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build_ust()
        self.icerik = tk.Frame(self, bg=RENK["zemin"])
        self.icerik.pack(fill="both", expand=True, padx=BOSLUK["xl"], pady=(0, BOSLUK["l"]))
        self.icerik.rowconfigure(0, weight=1)
        self.icerik.columnconfigure(0, weight=1)

        self.sekmeler = {
            SEKME_ODALAR: RoomTypesTab(self.icerik, app),
            SEKME_ARA: SearchTab(self.icerik, app),
            SEKME_SORGULA: QueryTab(self.icerik, app),
        }
        for sekme in self.sekmeler.values():
            sekme.grid(row=0, column=0, sticky="nsew")
        self.aktif_sekme = SEKME_ODALAR

    def _build_ust(self):
        """
        Üç sütunlu başlık: solda otel adı, ortada saat, sağda ana sayfa bağlantısı.
        Yan sütunlar eşit genişlikte (uniform) olduğu için saat tam ortada durur.
        """
        self.ust = tk.Frame(self, bg=RENK["zemin"])
        self.ust.pack(fill="x", padx=BOSLUK["xl"])
        self.ust.columnconfigure(0, weight=1, uniform="yan")
        self.ust.columnconfigure(2, weight=1, uniform="yan")
        sol = tk.Frame(self.ust, bg=RENK["zemin"])
        sol.grid(row=0, column=0, sticky="w")
        logo = tk.Label(sol, text=utils.tr_upper(config.OTEL_ADI),
                        font=(FONT["logo"][0], self.LOGO_BOYU, "bold"), fg=RENK["yazi"],
                        bg=RENK["zemin"])
        logo.pack(side="left")
        tk.Label(sol, text=config.OTEL_ALT_YAZI, font=(FONT["italik"][0], 14, "italic"),
                 fg=RENK["soluk"], bg=RENK["zemin"]).pack(side="left", anchor="s",
                                                           padx=(BOSLUK["s"], 0), pady=(0, 8))
        self.saat = DijitalSaat(self.ust)
        self.saat.grid(row=0, column=1, padx=BOSLUK["l"])
        ana_sayfa = self.build_link(self.ust, "‹ Ana Sayfa", lambda: self.app.show_page("home"))
        ana_sayfa.configure(font=(FONT["metin"][0], 13))
        ana_sayfa.grid(row=0, column=2, sticky="e")
        self._set_cizgi_konumu(logo)
        tk.Frame(self, bg=RENK["cizgi"], height=1).pack(fill="x", padx=BOSLUK["xl"],
                                                        pady=(BOSLUK["s"], 0))
        self.sekme_cubugu = TabBar(self, [SEKME_ODALAR, SEKME_ARA, SEKME_SORGULA],
                                   self.show_sekme)
        self.sekme_cubugu.pack(fill="x", padx=BOSLUK["xl"], pady=(BOSLUK["xs"], BOSLUK["m"]))

    def _set_cizgi_konumu(self, logo):
        """
        Başlığın altındaki çizgi, sayfalar arasında aynı yerde dursun: normal boy (30 punto)
        logonun yüksekliği + 24 piksel üst boşluk. Büyük logonun fazladan yüksekliği
        üst boşluktan düşülür; böylece yazılar büyür ama çizgi yerinden oynamaz.
        """
        olcu = tk.Label(self, text=logo["text"], font=FONT["logo"])
        normal_yukseklik = olcu.winfo_reqheight()
        olcu.destroy()
        self.ust.update_idletasks()      # başlığın istediği yükseklik hesaplansın
        fazla = self.ust.winfo_reqheight() - normal_yukseklik
        self.ust.pack_configure(pady=(max(BOSLUK["l"] - fazla, 0), 0))

    def show_sekme(self, isim: str):
        """Sekmeyi yeniler ve öne getirir."""
        close_takvimler()
        self.aktif_sekme = isim
        self.sekme_cubugu.set_active(isim)
        self.sekmeler[isim].on_show()
        self.sekmeler[isim].tkraise()

    def on_show(self):
        self.show_sekme(self.aktif_sekme)
        self.saat.baslat()

    def on_hide(self):
        """
        Ana sayfaya dönülünce panel sıfırlanır: bir sonraki misafir ilk sekmeyi boş formlarla
        görür, öncekinin adı, telefonu ya da sorguladığı rezervasyon ekranda kalmaz.
        """
        self.saat.durdur()               # sayfa görünmezken saat boşuna çizilmesin
        for sekme in self.sekmeler.values():
            sekme.reset()
        self.aktif_sekme = SEKME_ODALAR


# ================================================================ 2. sekme
# (1. sekme "Odalarımız" kart galerisidir: gui/room_types.py)

class SearchTab(BasePage):
    """Bütün oda tiplerinde tarih, kişi ve fiyata göre arama; fiş ve rezervasyon onayı."""

    BASLANGIC_YAZISI = "Arama yapmak için tarihleri seçip 'Odaları Göster' butonuna basın."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.arama = None           # son başarılı aramanın (giris, cikis, kisi) değerleri
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, minsize=440)     # fiş satırları sığsın diye sabit genişlik
        self.rowconfigure(2, weight=1)
        self.build_baslik(self, "Uygun oda ara", "Tarihleri ve kişi sayısını girin, "
                          "müsait odaları listeleyelim.").grid(row=0, column=0, columnspan=2,
                                                               sticky="w")
        self._build_filtreler().grid(row=1, column=0, columnspan=2, sticky="w",
                                     pady=(BOSLUK["m"], BOSLUK["m"]))
        self._build_sonuclar().grid(row=2, column=0, sticky="nsew")
        sag = tk.Frame(self, bg=RENK["zemin"])
        sag.grid(row=2, column=1, sticky="new", padx=(BOSLUK["l"], 0))
        self.akis = RezervasyonAkisi(self, sag, sag, self._on_rezervasyon)

    def _build_filtreler(self) -> tk.Frame:
        """Giriş, çıkış, kişi, tip ve fiyat filtreleri + arama butonu."""
        satir = tk.Frame(self, bg=RENK["zemin"])
        self.giris = FormField(satir, "Giriş", "date", genislik=11)
        self.cikis = FormField(satir, "Çıkış", "date", genislik=11)
        self.kisi = FormField(satir, "Kişi", "spin", genislik=4)
        self.tip = FormField(satir, "Oda tipi", "combo",
                             [config.DURUM_TUMU] + config.ODA_TIPLERI, genislik=13)
        self.min_fiyat = FormField(satir, "En az (TL)", genislik=8)
        self.maks_fiyat = FormField(satir, "En çok (TL)", genislik=8)
        for alan in (self.giris, self.cikis, self.kisi, self.tip, self.min_fiyat,
                     self.maks_fiyat):
            alan.pack(side="left", padx=(0, BOSLUK["s"]))
        ttk.Button(satir, text="Odaları Göster", style="Accent.TButton",
                   command=self.search_odalar).pack(side="left", anchor="s",
                                                    padx=(BOSLUK["xs"], 0))
        self._set_varsayilanlar()
        return satir

    def _set_varsayilanlar(self):
        """Filtrelerin ilk değerleri: bugün → yarın, 2 kişi, bütün tipler, fiyat sınırı yok."""
        self.giris.set(utils.get_bugun())
        self.cikis.set(utils.get_bugun() + timedelta(days=1))
        self.kisi.set("2")
        self.tip.set(config.DURUM_TUMU)
        self.min_fiyat.clear()
        self.maks_fiyat.clear()

    def reset(self):
        """Sekmeyi ilk açıldığı hâline getirir: filtreler, sonuç tablosu, fiş ve misafir alanları."""
        self._set_varsayilanlar()
        self.arama = None
        self.tablo.set_rows([])
        self.sonuc_yazisi.configure(text=self.BASLANGIC_YAZISI, fg=RENK["soluk"])
        self.akis.reset()

    def _build_sonuclar(self) -> tk.Frame:
        """Uygun odalar tablosu ve sonuç sayısı yazısı."""
        kutu = tk.Frame(self, bg=RENK["zemin"])
        self.sonuc_yazisi = tk.Label(kutu, text=self.BASLANGIC_YAZISI, font=FONT["kucuk"],
                                     fg=RENK["soluk"], bg=RENK["zemin"])
        self.sonuc_yazisi.pack(anchor="w", pady=(0, BOSLUK["xs"]))
        self.tablo = DataTable(kutu, [("Oda", 70, "w"), ("Tip", 150, "w"),
                                      ("Kapasite", 90, "w"), ("Gecelik", 110, "w")],
                               yukseklik=8, on_select=self.show_onizleme)
        self.tablo.pack(fill="both", expand=True)
        return kutu

    def search_odalar(self):
        """Filtreleri servise gönderir ve uygun odaları tabloya yazar."""
        giris, cikis, kisi = self.giris.get(), self.cikis.get(), self.kisi.get()
        odalar = self.run_islem(self.otel.get_bos_odalar, giris, cikis, kisi, self.tip.get(),
                                self.min_fiyat.get(), self.maks_fiyat.get())
        if odalar is None:
            return
        self.arama = (giris, cikis, kisi)
        self.akis.clear_secim()
        satirlar = []
        for oda in odalar:
            satirlar.append([oda.oda_no, oda.tip, str(oda.kapasite) + " kişi",
                             utils.format_para(oda.gecelik_fiyat)])
        self.tablo.set_rows(satirlar)
        if len(odalar) == 0:
            self.sonuc_yazisi.configure(text="Bu tarihlerde uygun oda bulunamadı. Farklı "
                                        "tarih, kişi sayısı ya da filtre deneyin.",
                                        fg=RENK["hata"])
        else:
            self.sonuc_yazisi.configure(text=giris + " → " + cikis + " için " + str(len(odalar))
                                        + " uygun oda. Fiyat dökümü için bir oda seçin.",
                                        fg=RENK["soluk"])

    def show_onizleme(self, satir: list):
        """Tabloda oda seçilince ücret fişini doldurur."""
        giris, cikis, kisi = self.arama
        self.akis.set_secim(satir[0], giris, cikis, kisi)

    def _on_rezervasyon(self, rez):
        self.search_odalar()             # alınan oda listeden düşsün


# ================================================================ 3. sekme

class QueryTab(BasePage):
    """Telefon numarasıyla rezervasyon sorgulama ve iptal. İçerik sayfanın ortasında sabit bir sütunda."""

    SUTUN_GENISLIGI = 600

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.rezervasyonlar = []    # sorgulanan telefona ait rezervasyon listesi
        self.rez = None             # kartta gösterilen seçili rezervasyon
        # Ortadaki sütun sabit genişlikte; iki yandaki boş sütunlar kalan yeri eşit paylaşır
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, minsize=self.SUTUN_GENISLIGI)
        self.columnconfigure(2, weight=1)
        orta = tk.Frame(self, bg=RENK["zemin"])
        orta.grid(row=0, column=1, sticky="new", pady=(BOSLUK["m"], 0))
        self._build_arama(orta)
        self._build_sonuc(orta)

    def _build_arama(self, orta):
        """Ortalanmış başlık, açıklama ve telefon arama satırı."""
        tk.Label(orta, text="REZERVASYON SORGULA", font=FONT["etiket"], fg=RENK["mercan"],
                 bg=RENK["zemin"]).pack()
        tk.Label(orta, text="Rezervasyonunuzu bulun", font=FONT["baslik"], fg=RENK["yazi"],
                 bg=RENK["zemin"]).pack(pady=(4, 4))
        tk.Label(orta, text="Rezervasyon yaparken kullandığınız telefon numarasını girin.",
                 font=FONT["metin"], fg=RENK["soluk"], bg=RENK["zemin"]).pack()
        arama = tk.Frame(orta, bg=RENK["zemin"])
        arama.pack(pady=(BOSLUK["m"], BOSLUK["xs"]))
        self.telefon = FormField(arama, "Telefon numarası", genislik=26)
        self.telefon.pack(side="left", padx=(0, BOSLUK["s"]))
        self.telefon.bind_enter(self.search_rezervasyon)
        ttk.Button(arama, text="Sorgula", style="Accent.TButton",
                   command=self.search_rezervasyon).pack(side="left", anchor="s")
        tk.Label(orta, text="Örnek: 0532 123 45 67 · Boşluk bırakarak ya da bitişik yazabilirsiniz.",
                 font=FONT["kucuk"], fg=RENK["soluk"], bg=RENK["zemin"]).pack(
            pady=(0, BOSLUK["m"]))

    def _build_sonuc(self, orta):
        """Sorgu sonucu: birden fazla kayıt varsa seçici, rezervasyon kartı ve iptal butonu."""
        self.sonuc = tk.Frame(orta, bg=RENK["zemin"])
        self.secim_satiri = tk.Frame(self.sonuc, bg=RENK["zemin"])
        self.secim_yazisi = tk.Label(self.secim_satiri, text="", font=FONT["kucuk"],
                                     fg=RENK["soluk"], bg=RENK["zemin"])
        self.secim_yazisi.pack(side="left")
        self.rez_secici = ttk.Combobox(self.secim_satiri, state="readonly",
                                       font=FONT["metin"])
        self.rez_secici.pack(side="left", fill="x", expand=True, padx=(BOSLUK["s"], 0))
        self.rez_secici.bind("<<ComboboxSelected>>", self._on_rez_secim)

        self.kart = RezervasyonKarti(self.sonuc)
        self.kart.pack(fill="x")
        alt = tk.Frame(self.sonuc, bg=RENK["zemin"])
        alt.pack(fill="x", pady=(BOSLUK["s"], 0))
        self.iptal_notu = tk.Label(alt, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                   bg=RENK["zemin"])
        self.iptal_notu.pack(side="left")
        self.iptal_butonu = ttk.Button(alt, text="Rezervasyonu İptal Et",
                                       style="Danger.TButton", command=self.cancel_rezervasyon)
        self.iptal_butonu.pack(side="right")

    def _format_secenek(self, rez) -> str:
        """Açılır listedeki tek rezervasyon satırı."""
        return (rez.rez_no + " · Oda " + rez.oda_no + " · "
                + utils.format_tarih(rez.giris) + " → " + utils.format_tarih(rez.cikis)
                + " (" + rez.durum + ")")

    def _guncelle_secici(self, secili_sira: int):
        """Aynı telefona ait birden fazla kayıt varsa açılır seçiciyi gösterir, tekse gizler."""
        if len(self.rezervasyonlar) <= 1:
            self.secim_satiri.pack_forget()
            return
        secenekler = []
        for rez in self.rezervasyonlar:
            secenekler.append(self._format_secenek(rez))
        self.secim_yazisi.configure(
            text=str(len(self.rezervasyonlar)) + " rezervasyon bulundu:")
        self.rez_secici.configure(values=secenekler)
        self.rez_secici.current(secili_sira)
        if self.secim_satiri.winfo_manager() == "":
            self.secim_satiri.pack(fill="x", pady=(0, BOSLUK["xs"]), before=self.kart)

    def _on_rez_secim(self, olay=None):
        """Açılır listeden farklı bir rezervasyon seçilince kartı yeniler."""
        sira = self.rez_secici.current()
        if 0 <= sira < len(self.rezervasyonlar):
            self.show_rezervasyon(self.rezervasyonlar[sira])

    def search_rezervasyon(self):
        """Telefon numarasını servise sorar; bulunan rezervasyonları gösterir."""
        liste = self.run_islem(self.otel.get_telefon_rezervasyonlari, self.telefon.get())
        if liste is None:
            self.rezervasyonlar = []
            self.rez = None
            self.sonuc.pack_forget()
            return
        self.rezervasyonlar = liste
        # Varsa önce iptal edilebilir (aktif ve tamamlanmamış) rezervasyonu seç
        baslangic = 0
        for sira, aday in enumerate(liste):
            if self.otel.check_iptal_edilebilir(aday):
                baslangic = sira
                break
        self._guncelle_secici(baslangic)
        self.show_rezervasyon(liste[baslangic])

    def show_rezervasyon(self, rez):
        """Kartı doldurur; iptal edilemeyecek rezervasyonda buton pasif olur."""
        self.rez = rez
        self.kart.show(rez)
        if self.otel.check_iptal_edilebilir(rez):
            self.iptal_butonu.state(["!disabled"])
            self.iptal_notu.configure(text="")
        else:
            self.iptal_butonu.state(["disabled"])
            if rez.is_aktif():
                self.iptal_notu.configure(text="Konaklaması tamamlanan rezervasyon iptal "
                                          "edilemez.")
            else:
                self.iptal_notu.configure(text="Bu rezervasyon iptal edilmiş.")
        self.sonuc.pack(fill="x")

    def cancel_rezervasyon(self):
        """Onay alındıktan sonra seçili rezervasyonu iptal eder."""
        if self.rez is None or check_modal_acik():
            return
        soru = (self.rez.rez_no + " numaralı rezervasyon iptal edilecek. Bu işlem geri "
                "alınamaz.\n\nDevam edilsin mi?")
        if not self.ask_onay("Rezervasyonu iptal et", soru):
            return
        rez = self.run_islem(self.otel.cancel_rezervasyon, self.rez.rez_no)
        if rez is not None:
            self.show_bilgi("Rezervasyon iptal edildi", rez.rez_no + " iptal edildi. Oda bu "
                            "tarihler için yeniden rezerve edilebilir.")
            if rez in self.rezervasyonlar:
                self._guncelle_secici(self.rezervasyonlar.index(rez))
            self.show_rezervasyon(rez)

    def reset(self):
        """Telefon kutusunu boşaltır ve sonuç kartını gizler."""
        self.rezervasyonlar = []
        self.rez = None
        self.telefon.clear()
        self.secim_satiri.pack_forget()
        self.sonuc.pack_forget()

    def on_show(self):
        """Sekmeye her dönüşte gösterilen kayıtlar güncel durumla yenilenir."""
        if self.rez is not None and self.sonuc.winfo_ismapped():
            if self.rez in self.rezervasyonlar:
                self._guncelle_secici(self.rezervasyonlar.index(self.rez))
            self.show_rezervasyon(self.rez)
