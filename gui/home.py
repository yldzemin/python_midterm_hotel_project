"""
Ana sayfa. Solda otelin adı, kısa tanıtımı, fotoğraf ve yorum slaytları; sağda müşteri paneli
ve fotoğraf galerisi kartları; sağ alt köşede ise küçük yönetici girişi ikonu yer alır.
Müşteri panelinden yönetici paneline doğrudan geçiş yoktur.
"""

import tkinter as tk

from PIL import Image, ImageDraw, ImageTk

import config
from backend import utils
from gui.base import BasePage
from gui.slaytlar import FotoSlayt, YorumSlayt
from gui.theme import RENK, FONT, BOSLUK
from gui.widgets import Ipucu


class HomePage(BasePage):
    """Uygulama açıldığında görünen giriş ekranı."""

    ADMIN_IKON_BOYU = 36             # sağ alttaki yönetici giriş butonunun çapı (piksel)

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.columnconfigure(0, weight=5, uniform="yarim")
        self.columnconfigure(1, weight=6, uniform="yarim")
        self.rowconfigure(0, weight=1)
        self._build_sol()
        self._build_sag()
        self._build_admin_butonu()

    def _build_sol(self):
        """Otel adı, tanıtım cümlesi ve kısa bilgi satırı."""
        sol = tk.Frame(self, bg=RENK["zemin"], padx=56, pady=BOSLUK["xl"])
        sol.grid(row=0, column=0, sticky="nsew")
        tk.Label(sol, text=config.OTEL_ALT_YAZI, font=FONT["italik"], fg=RENK["soluk"],
                 bg=RENK["zemin"]).pack(anchor="w")
        tk.Label(sol, text=utils.tr_upper(config.OTEL_ADI), font=(FONT["logo"][0], 44, "bold"),
                 fg=RENK["yazi"], bg=RENK["zemin"]).pack(anchor="w", pady=(4, BOSLUK["m"]))
        tk.Frame(sol, bg=RENK["mercan"], height=3, width=64).pack(anchor="w")
        tk.Label(sol, text=config.OTEL_TANITIM, font=FONT["alt_baslik"], fg=RENK["yazi"],
                 bg=RENK["zemin"], wraplength=380, justify="left").pack(anchor="w",
                                                                         pady=(BOSLUK["l"], 0))
        self.bilgi_yazisi = tk.Label(sol, text="", font=FONT["metin"], fg=RENK["soluk"],
                                     bg=RENK["zemin"], justify="left", wraplength=420)
        self.bilgi_yazisi.pack(side="bottom", anchor="w")
        tk.Frame(sol, bg=RENK["cizgi"], height=1).pack(side="bottom", fill="x",
                                                       pady=(0, BOSLUK["s"]))
        self._build_slaytlar(sol)

    def _build_slaytlar(self, sol):
        """Tanıtımın altında fotoğraf slaytı, onun altında yorum slaytı."""
        # Yorumlar sabit yükseklikte alttan yerleşir; fotoğraf kalan bütün yeri doldurur
        self.yorum_slayt = YorumSlayt(sol, config.YORUMLAR)
        self.yorum_slayt.pack(side="bottom", fill="x", pady=(0, BOSLUK["m"]))
        tk.Label(sol, text="MİSAFİRLERİMİZ NE DİYOR", font=FONT["etiket"], fg=RENK["soluk"],
                 bg=RENK["zemin"]).pack(side="bottom", anchor="w", pady=(0, BOSLUK["xs"]))
        self.foto_slayt = FotoSlayt(sol, config.OTEL_FOTOLARI)
        self.foto_slayt.pack(fill="both", expand=True, pady=(BOSLUK["m"], BOSLUK["m"]))

    def _build_sag(self):
        """İki büyük seçim alanı: müşteri paneli (açık) ve fotoğraf galerisi (petrol)."""
        sag = tk.Frame(self, bg=RENK["zemin"], padx=BOSLUK["xl"], pady=56)
        sag.grid(row=0, column=1, sticky="nsew")
        sag.columnconfigure(0, weight=1)
        sag.rowconfigure(0, weight=3)
        sag.rowconfigure(1, weight=2)
        self._build_secim(
            sag, 0, "MİSAFİRLER İÇİN", "Müşteri paneli",
            "Odalarımızı inceleyin, tarihlerinize uygun odayı bulun,\n"
            "rezervasyon yapın ya da mevcut rezervasyonunuzu sorgulayın.",
            "Odaları gör ve rezervasyon yap  ›", "customer", acik=True)
        self._build_secim(
            sag, 1, "OTELİMİZDEN KARELER", "Fotoğraf galerisi",
            "Otelimizin dış görünümünü, iç mekânlarını ve odalarımızı yakından inceleyin.",
            "Fotoğrafları görüntüle  ›", "gallery", acik=False)

    def _build_admin_butonu(self):
        """Sağ alt köşede küçük yuvarlak kilit ikonlu yönetici girişi butonu."""
        self.admin_ikon_normal = self._draw_admin_ikonu(RENK["petrol"], vurgu=False)
        self.admin_ikon_aktif = self._draw_admin_ikonu(RENK["petrol_aktif"], vurgu=True)
        buton = tk.Label(self, image=self.admin_ikon_normal, bg=RENK["zemin"], bd=0,
                         cursor="hand2")
        # Sağdaki kartların altındaki 56px boşluğun sağ alt köşesine yerleşir (kartla çakışmaz)
        buton.place(relx=1.0, rely=1.0, x=-BOSLUK["xl"], y=-10, anchor="se")
        buton.bind("<Button-1>", lambda olay: self.app.show_page("admin_login"))
        buton.bind("<Enter>", lambda olay: buton.configure(image=self.admin_ikon_aktif))
        buton.bind("<Leave>", lambda olay: buton.configure(image=self.admin_ikon_normal))
        Ipucu(buton, "Yönetici girişi")

    def _draw_admin_ikonu(self, daire_rengi: str, vurgu: bool) -> ImageTk.PhotoImage:
        """Kenarları pürüzsüz olsun diye 4 kat büyük çizip küçülterek kilit ikonu üretir."""
        olcek = 4
        boy = self.ADMIN_IKON_BOYU * olcek
        resim = Image.new("RGB", (boy, boy), RENK["zemin"])
        cizim = ImageDraw.Draw(resim)
        kenar = RENK["mercan"] if vurgu else daire_rengi
        cizim.ellipse([4, 4, boy - 5, boy - 5], fill=daire_rengi, outline=kenar, width=7)
        # Kilit halkası ve gövdesi (144x144 tuval koordinatları)
        cizim.rounded_rectangle([50, 34, 94, 86], radius=22, outline=RENK["yuzey"], width=10)
        cizim.rounded_rectangle([40, 66, 104, 110], radius=10, fill=RENK["yuzey"])
        # Anahtar deliği
        cizim.ellipse([66, 78, 78, 90], fill=daire_rengi)
        cizim.rectangle([69, 86, 75, 100], fill=daire_rengi)
        return ImageTk.PhotoImage(resim.resize((self.ADMIN_IKON_BOYU, self.ADMIN_IKON_BOYU),
                                               Image.LANCZOS))

    def _build_secim(self, parent, satir: int, ust: str, baslik: str, aciklama: str,
                     eylem: str, sayfa: str, acik: bool):
        """Tıklanabilir büyük seçim alanı. acik=True: beyaz kart, False: petrol kart."""
        if acik:
            zemin, hover, yazi, soluk, vurgu = (RENK["yuzey"], RENK["zebra"], RENK["yazi"],
                                                RENK["soluk"], RENK["mercan"])
        else:
            zemin, hover, yazi, soluk, vurgu = (RENK["petrol"], RENK["petrol_aktif"],
                                                RENK["yuzey"], RENK["menu_yazi"],
                                                RENK["mercan"])
        kart = tk.Frame(parent, bg=zemin, padx=40, pady=BOSLUK["xl"], cursor="hand2",
                        highlightthickness=1, highlightbackground=RENK["cizgi"])
        kart.grid(row=satir, column=0, sticky="nsew", pady=(0, BOSLUK["l"] if satir == 0 else 0))
        parcalar = [kart]
        parcalar.append(self._add_yazi(kart, ust, FONT["etiket"], vurgu, zemin))
        parcalar.append(self._add_yazi(kart, baslik, (FONT["baslik"][0], 28), yazi, zemin))
        parcalar.append(self._add_yazi(kart, aciklama, FONT["metin"], soluk, zemin))
        eylem_yazisi = self._add_yazi(kart, eylem, FONT["metin_kalin"], vurgu, zemin)
        eylem_yazisi.pack_configure(side="bottom")
        parcalar.append(eylem_yazisi)

        for parca in parcalar:
            parca.bind("<Button-1>", lambda olay: self.app.show_page(sayfa))
            parca.bind("<Enter>", lambda olay: self._set_renk(parcalar, hover))
            parca.bind("<Leave>", lambda olay: self._set_renk(parcalar, zemin))

    def _add_yazi(self, kart, metin: str, yazi_tipi, renk: str, zemin: str) -> tk.Label:
        yazi = tk.Label(kart, text=metin, font=yazi_tipi, fg=renk, bg=zemin, justify="left",
                        cursor="hand2")
        yazi.pack(anchor="w", pady=(0, BOSLUK["xs"]))
        return yazi

    def _set_renk(self, parcalar: list, renk: str):
        for parca in parcalar:
            parca.configure(bg=renk)

    def on_hide(self):
        """Sayfa gizlenince slaytlar durur; arka planda boşuna çalışmazlar."""
        self.foto_slayt.durdur()
        self.yorum_slayt.durdur()

    def on_show(self):
        """Alt bilgi satırını güncel verilerle yazar ve slaytları başlatır."""
        self.foto_slayt.baslat()
        self.yorum_slayt.baslat()
        bilgi = self.otel.get_otel_bilgisi()
        self.bilgi_yazisi.configure(
            text=str(bilgi["oda_sayisi"]) + " oda · " + str(bilgi["tip_sayisi"])
            + " oda tipi · gecelik " + utils.format_para(bilgi["en_dusuk_fiyat"])
            + "'den başlayan fiyatlar")
