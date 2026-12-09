"""
Müşteri panelinin 'Odalarımız' sekmesi: her oda tipi için bir kart.
Karta tıklanınca resmi büyüyerek açılır. Açılan kartta tarih ve kişi seçilir,
o tipteki müsait odalardan biri seçilir ve rezervasyon aynı ekranda tamamlanır.
"""

import tkinter as tk
from datetime import timedelta
from tkinter import ttk

import config
from backend import utils
from backend.hatalar import OtelHatasi
from gui.base import BasePage
from gui.booking import RezervasyonAkisi
from gui.widgets import (FormField, ResimAlani, TipKarti, OdaSecici, BuyumeEfekti, get_kutu,
                         close_takvimler, OzellikIkonlari)
from gui.theme import RENK, FONT, BOSLUK


class RoomTypesTab(BasePage):
    """Kart galerisi ile açılmış kart (OdaTipiDetay) üst üste durur; animasyonla geçilir."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.animasyon_suruyor = False
        self.detay_acik = False
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.galeri = self._build_galeri()
        self.galeri.grid(row=0, column=0, sticky="nsew")
        self.detay = OdaTipiDetay(self, app, self.close_kart)
        self.detay.grid(row=0, column=0, sticky="nsew")
        self.galeri.tkraise()

    def _build_galeri(self) -> tk.Frame:
        galeri = tk.Frame(self, bg=RENK["zemin"])
        self.build_baslik(galeri, "Odalarımız", "Size uygun oda tipini seçin; tarihlerinizi "
                          "girip müsait odalardan birini hemen ayırtın.").pack(
            anchor="w", pady=(0, BOSLUK["m"]))
        satir = tk.Frame(galeri, bg=RENK["zemin"])
        satir.pack(fill="x")
        self.kartlar = {}
        for sira, tip in enumerate(config.ODA_TIPLERI):
            kart = TipKarti(satir, tip, self.open_kart)
            son_mu = sira == len(config.ODA_TIPLERI) - 1
            kart.grid(row=0, column=sira, sticky="nsew", padx=(0, 0 if son_mu else BOSLUK["m"]))
            satir.columnconfigure(sira, weight=1, uniform="kart")
            self.kartlar[tip] = kart
        self._build_kurallar(galeri).pack(fill="x", pady=(BOSLUK["l"], 0))
        return galeri

    def _build_kurallar(self, parent) -> tk.Frame:
        """Kartların altında fiyat kuralları (değerler config'ten okunur)."""
        kutu = tk.Frame(parent, bg=RENK["zemin"])
        self.build_etiket(kutu, "Fiyatlandırma").grid(row=0, column=0, columnspan=2,
                                                       sticky="w", pady=(0, 4))
        kurallar = [
            "Ücret, gece sayısı ile gecelik fiyatın çarpımıdır. Çıkış günü ücretlendirilmez.",
            "Cuma ve Cumartesi gecelerine gecelik fiyatın %"
            + str(int(config.HAFTA_SONU_ZAM_ORANI * 100)) + "'si kadar fark eklenir.",
            str(config.UZUN_KONAKLAMA_GECE) + " gece ve üzeri konaklamalarda toplamdan %"
            + str(int(config.UZUN_KONAKLAMA_INDIRIM * 100)) + " indirim yapılır.",
            "Tek rezervasyonla en fazla " + str(config.MAX_GECE) + " gece kalınabilir.",
        ]
        for sira, kural in enumerate(kurallar):
            tk.Label(kutu, text="—  " + kural, font=FONT["kucuk"], fg=RENK["soluk"],
                     bg=RENK["zemin"]).grid(row=1 + sira // 2, column=sira % 2, sticky="w",
                                            padx=(0, BOSLUK["xl"]), pady=1)
        return kutu

    def on_show(self):
        """Kart bilgilerini (oda sayısı, fiyat) güncel veriyle yazar."""
        for ozet in self.otel.get_tip_ozetleri():
            self.kartlar[ozet["tip"]].set_bilgi(ozet)
        if self.detay_acik:
            self.detay.show_tip(self.detay.tip)

    def reset(self):
        """Açık kart varsa animasyonsuz kapatır; galeri ilk hâline döner."""
        self.galeri.tkraise()
        self.detay_acik = False
        self.detay.reset()

    # ------------------------------------------------------------ kart aç / kapat

    def open_kart(self, tip: str):
        """Kartın resmini galerideki yerinden açılmış karttaki yerine büyüterek taşır."""
        if self.animasyon_suruyor:
            return
        self.animasyon_suruyor = True
        close_takvimler()
        self.detay.show_tip(tip)            # açılmış kart arkada hazırlanır
        self.update_idletasks()             # konumlar hesaplansın
        baslangic = get_kutu(self.kartlar[tip].resim, self)
        bitis = get_kutu(self.detay.resim, self)
        BuyumeEfekti(self, config.ODA_TIPI_BILGI[tip]["resim"], baslangic, bitis,
                     self._on_acildi)

    def _on_acildi(self):
        if self.detay.tip is None:          # animasyon sürerken panelden çıkıldı
            self.animasyon_suruyor = False
            return
        self.detay.tkraise()
        self.detay_acik = True
        self.animasyon_suruyor = False

    def close_kart(self):
        """Açılmış kartı resmi küçülterek galerideki yerine geri gönderir."""
        if self.animasyon_suruyor:
            return
        self.animasyon_suruyor = True
        close_takvimler()
        tip = self.detay.tip
        baslangic = get_kutu(self.detay.resim, self)
        self.galeri.tkraise()
        self.update_idletasks()
        bitis = get_kutu(self.kartlar[tip].resim, self)
        self.detay_acik = False
        BuyumeEfekti(self, config.ODA_TIPI_BILGI[tip]["resim"], baslangic, bitis,
                     self._on_kapandi)

    def _on_kapandi(self):
        self.animasyon_suruyor = False


class OdaTipiDetay(BasePage):
    """
    Açılmış oda tipi kartı. Solda büyük resim ve ücret fişi; sağda tip bilgileri ve
    üç adım: 1) tarih ve kişi, 2) oda seçimi, 3) misafir bilgileri.
    """

    RESIM_GENISLIGI = 420
    RESIM_YUKSEKLIGI = 190
    MIN_RESIM_YUKSEKLIGI = 110
    RESIM_DISI_YUKSEKLIK = 410      # sol sütunda resim dışındakilerin (fiş, buton) payı
    IKON_BOYUTU = 24                # özellik ikonlarının boyutu (piksel)

    def __init__(self, parent, app, on_kapat):
        super().__init__(parent, app)
        self.tip = None
        self.arama = None           # müsaitliği gösterilen (giris, cikis, kisi)
        self._build_ust(on_kapat)
        kart = tk.Frame(self, bg=RENK["yuzey"], highlightthickness=1,
                        highlightbackground=RENK["cizgi"])
        kart.pack(fill="both", expand=True, pady=(BOSLUK["s"], 0))
        kart.columnconfigure(1, weight=1)
        kart.rowconfigure(0, weight=1)
        sol = tk.Frame(kart, bg=RENK["yuzey"])
        sol.grid(row=0, column=0, sticky="nsew", padx=BOSLUK["l"], pady=BOSLUK["l"])
        self.resim = ResimAlani(sol, self.RESIM_YUKSEKLIGI)
        self.resim.configure(width=self.RESIM_GENISLIGI)
        self.resim.pack(fill="x", pady=(0, BOSLUK["m"]))
        sag = tk.Frame(kart, bg=RENK["yuzey"])
        sag.grid(row=0, column=1, sticky="nsew", padx=(0, BOSLUK["l"]), pady=BOSLUK["l"])
        self._build_bilgi(sag)
        self._build_adimlar(sag)
        self.sag = sag
        sag.bind("<Configure>", self._on_sag_boyut)
        self.bind("<Configure>", lambda olay: self._uyarla(olay.height))
        # 3. adımın alanları sağda, fiş ve onay butonu solda resmin altında
        self.akis = RezervasyonAkisi(self, self.misafir_alani, sol, self._on_rezervasyon)

    def _uyarla(self, yukseklik: int):
        """Alçak pencerede kart sığsın diye soldaki resim kısalır (en az MIN_RESIM_YUKSEKLIGI)."""
        resim_boyu = max(self.MIN_RESIM_YUKSEKLIGI,
                         min(self.RESIM_YUKSEKLIGI, yukseklik - self.RESIM_DISI_YUKSEKLIK))
        if int(self.resim.cget("height")) != resim_boyu:
            self.resim.configure(height=resim_boyu)

    def _on_sag_boyut(self, olay):
        """Sağ sütunun boyutu değişince açıklama yeniden satırlara bölünür, ikonlar denetlenir."""
        self.aciklama.configure(wraplength=max(olay.width - 8, 200))
        self.after_idle(self._check_ek_bilgi)     # yeni satır sayısı hesaplandıktan sonra

    def _check_ek_bilgi(self):
        """
        Özellik ikonları sağ sütuna sığacak en ayrıntılı biçimde gösterilir:
        1) ikon + adı, 2) sadece ikon (ad üzerine gelince balonda), 3) hiç (gizli).
        Böylece alçak pencerede 3. adımın (misafir bilgileri) alanları kesilmez.
        Ölçüm her seferinde en ayrıntılı biçimden başlar; aynı boyutta hep aynı karar çıkar.
        """
        if self.ek_bilgi.winfo_manager() == "":
            self.ek_bilgi.pack(fill="x", after=self.aciklama)
        for etiketli in (True, False):
            self.ozellikler.set_etiketli(etiketli)
            self.update_idletasks()               # bekleyen yerleşim hesapları bitsin
            if self.sag.winfo_reqheight() <= self.sag.winfo_height():
                return
        self.ek_bilgi.pack_forget()

    def _build_ust(self, on_kapat):
        """Geri dönüş bağlantısı ve diğer oda tiplerine geçiş bağlantıları."""
        ust = tk.Frame(self, bg=RENK["zemin"])
        ust.pack(fill="x")
        self.build_link(ust, "‹ Tüm oda tipleri", on_kapat).pack(side="left")
        self.diger_tipler = tk.Frame(ust, bg=RENK["zemin"])
        self.diger_tipler.pack(side="right")

    def _build_bilgi(self, sag):
        """Tip adı, kısa bilgi satırı, açıklama ve özellik ikonları."""
        self.ust_yazi = tk.Label(sag, text="", font=FONT["etiket"], fg=RENK["mercan"],
                                 bg=RENK["yuzey"])
        self.ust_yazi.pack(anchor="w")
        self.baslik = tk.Label(sag, text="", font=(FONT["baslik"][0], 24), fg=RENK["yazi"],
                               bg=RENK["yuzey"])
        self.baslik.pack(anchor="w")
        self.aciklama = tk.Label(sag, text="", font=FONT["metin"], fg=RENK["soluk"],
                                 bg=RENK["yuzey"], justify="left", wraplength=640)
        self.aciklama.pack(anchor="w", pady=(2, BOSLUK["xs"]))
        # Özellik ikonları ve ayırıcı çizgi birlikte durur; alçak pencerede birlikte gizlenir
        self.ek_bilgi = tk.Frame(sag, bg=RENK["yuzey"])
        self.ek_bilgi.pack(fill="x")
        self.ozellikler = OzellikIkonlari(self.ek_bilgi, self.IKON_BOYUTU, etiketli=True)
        self.ozellikler.pack(anchor="w", fill="x", pady=(2, 0))
        tk.Frame(self.ek_bilgi, bg=RENK["cizgi"], height=1).pack(fill="x", pady=BOSLUK["xs"])

    def _build_adimlar(self, sag):
        """1) tarih ve kişi, 2) oda seçimi, 3) misafir bilgileri."""
        self._build_adim_basligi(sag, "1", "Tarih ve kişi sayısı")
        satir = tk.Frame(sag, bg=RENK["yuzey"])
        satir.pack(anchor="w", pady=(0, BOSLUK["s"]))
        self.giris = FormField(satir, "Giriş", "date", genislik=11)
        self.cikis = FormField(satir, "Çıkış", "date", genislik=11)
        self.kisi = FormField(satir, "Kişi", "spin", genislik=4)
        for alan in (self.giris, self.cikis, self.kisi):
            alan.pack(side="left", padx=(0, BOSLUK["s"]))
        ttk.Button(satir, text="Müsait odaları göster", style="Ghost.TButton",
                   command=self.refresh_musaitlik).pack(side="left", anchor="s")
        self._set_tarihler()

        self._build_adim_basligi(sag, "2", "Oda seçin")
        self.musait_yazisi = tk.Label(sag, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                      bg=RENK["yuzey"])
        self.musait_yazisi.pack(anchor="w", pady=(0, 4))
        self.secici = OdaSecici(sag, self.select_oda)
        self.secici.pack(anchor="w", pady=(0, BOSLUK["xs"]))

        self._build_adim_basligi(sag, "3", "Misafir bilgileri")
        self.misafir_alani = tk.Frame(sag, bg=RENK["yuzey"])
        self.misafir_alani.pack(anchor="w", fill="x")

    def _build_adim_basligi(self, parent, numara: str, metin: str):
        satir = tk.Frame(parent, bg=RENK["yuzey"])
        satir.pack(anchor="w", pady=(0, 4))
        tk.Label(satir, text=numara, font=FONT["etiket"], fg=RENK["yuzey"], bg=RENK["petrol"],
                 width=2).pack(side="left", padx=(0, BOSLUK["xs"]))
        tk.Label(satir, text=utils.tr_upper(metin), font=FONT["etiket"], fg=RENK["yazi"],
                 bg=RENK["yuzey"]).pack(side="left")

    def _set_tarihler(self):
        self.giris.set(utils.get_bugun())
        self.cikis.set(utils.get_bugun() + timedelta(days=1))

    def reset(self):
        """Tarihleri bugüne alır, oda seçimini, fişi ve misafir alanlarını boşaltır."""
        self.tip = None                     # bir sonraki açılışta kişi sayısı yeniden ayarlanır
        self.arama = None
        self._set_tarihler()
        self.secici.set_odalar([])
        self.musait_yazisi.configure(text="")
        self.akis.reset()

    # ------------------------------------------------------------ içerik

    def show_tip(self, tip: str):
        """Kartı verilen oda tipiyle doldurur. Seçili tarihler korunur."""
        tip_degisti = tip != self.tip
        self.tip = tip
        bilgi = config.ODA_TIPI_BILGI[tip]
        ozet = None
        for aday in self.otel.get_tip_ozetleri():
            if aday["tip"] == tip:
                ozet = aday
        self.baslik.configure(text=tip)
        self.aciklama.configure(text=bilgi["aciklama"])
        self.ust_yazi.configure(text=self._get_ust_yazi(ozet))
        self.resim.set_resim(bilgi["resim"])
        self.ozellikler.set_ozellikler(bilgi["ozellikler"])
        self._fill_diger_tipler()
        if tip_degisti:
            # Kişi sayısı odanın kapasitesini aşmasın (Tek Kişilik için 1)
            self.kisi.set(str(min(2, max(ozet["kapasite"], 1))))
        self.akis.clear_secim()
        self.refresh_musaitlik(sessiz=True)

    def _get_ust_yazi(self, ozet: dict) -> str:
        if ozet["oda_sayisi"] == 0:
            return "ŞU AN BU TİPTE ODA YOK"
        return (str(ozet["kapasite"]) + " KİŞİLİK · " + str(ozet["oda_sayisi"]) + " ODA · "
                + "GECELİK " + utils.format_para(ozet["en_dusuk_fiyat"]) + "'DEN")

    def _fill_diger_tipler(self):
        """Sağ üstte diğer oda tiplerine animasyonsuz geçiş bağlantıları."""
        for parca in self.diger_tipler.winfo_children():
            parca.destroy()
        tk.Label(self.diger_tipler, text="Diğer tipler:", font=FONT["kucuk"],
                 fg=RENK["soluk"], bg=RENK["zemin"]).pack(side="left", padx=(0, 4))
        for tip in config.ODA_TIPLERI:
            if tip != self.tip:
                self.build_link(self.diger_tipler, tip, lambda ad=tip: self.show_tip(ad)).pack(
                    side="left", padx=(BOSLUK["xs"], 0))

    # ------------------------------------------------------------ müsaitlik ve seçim

    def refresh_musaitlik(self, sessiz: bool = False):
        """
        Seçili tarih ve kişi için bu tipteki odaların durumunu servise sorar.
        sessiz=True: kart açılırken hata mesaj kutusu yerine kartın içinde yazılır.
        """
        giris, cikis, kisi = self.giris.get(), self.cikis.get(), self.kisi.get()
        if sessiz:
            try:
                sonuc = self.otel.get_tip_musaitlik(self.tip, giris, cikis, kisi)
            except OtelHatasi as hata:
                self.secici.set_odalar([])
                self.musait_yazisi.configure(text=str(hata), fg=RENK["hata"])
                return
        else:
            sonuc = self.run_islem(self.otel.get_tip_musaitlik, self.tip, giris, cikis, kisi)
            if sonuc is None:
                return
        self.arama = (giris, cikis, kisi)
        self.akis.clear_secim()
        self._fill_odalar(sonuc)

    def _fill_odalar(self, sonuc: dict):
        """Oda kutucuklarını ve üstteki bilgi satırını doldurur."""
        cipler = []
        for satir in sonuc["odalar"]:
            cipler.append({"oda_no": satir["oda"].oda_no,
                           "fiyat": utils.format_para(satir["oda"].gecelik_fiyat),
                           "durum": satir["durum"], "secilebilir": satir["musait"]})
        self.secici.set_odalar(cipler)
        # Açıklama ve kutucuk satırları değişince sağ sütunun yüksekliği de değişir
        self.after_idle(self._check_ek_bilgi)
        aralik = (utils.format_tarih(sonuc["giris"]) + " → " + utils.format_tarih(sonuc["cikis"])
                  + " · " + str(sonuc["gece"]) + " gece · " + str(sonuc["kisi"]) + " kişi")
        if sonuc["musait_sayisi"] == 0:
            self.musait_yazisi.configure(text=aralik + " · Bu tarihlerde bu tipte müsait oda "
                                         "yok. Başka tarih ya da oda tipi deneyin.",
                                         fg=RENK["hata"])
        else:
            self.musait_yazisi.configure(text=aralik + " · " + str(sonuc["musait_sayisi"])
                                         + " müsait oda. Bir oda seçin.", fg=RENK["soluk"])

    def select_oda(self, oda_no: str):
        """Müsait kutucuğa tıklanınca fişi doldurur ve kutucuğu seçili gösterir."""
        giris, cikis, kisi = self.arama
        if self.akis.set_secim(oda_no, giris, cikis, kisi):
            self.secici.set_selected(oda_no)

    def _on_rezervasyon(self, rez):
        """Rezervasyon oluşunca kutucuklar yenilenir; alınan oda artık 'Dolu' görünür."""
        self.refresh_musaitlik(sessiz=True)
