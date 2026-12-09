"""
Ana sayfa. Solda otelin adı, kısa tanıtımı, fotoğraf ve yorum slaytları; sağda iki büyük
seçim alanı: müşteri paneli ve yönetici girişi. Müşteri panelinden yönetici paneline doğrudan geçiş yoktur.
"""

import tkinter as tk

import config
from backend import utils
from gui.base import BasePage
from gui.slaytlar import FotoSlayt, YorumSlayt
from gui.theme import RENK, FONT, BOSLUK


class HomePage(BasePage):
    """Uygulama açıldığında görünen giriş ekranı."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.columnconfigure(0, weight=5, uniform="yarim")
        self.columnconfigure(1, weight=6, uniform="yarim")
        self.rowconfigure(0, weight=1)
        self._build_sol()
        self._build_sag()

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
        """İki seçim alanı: müşteri (açık) ve yönetici (petrol)."""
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
            sag, 1, "OTEL PERSONELİ İÇİN", "Yönetici girişi",
            "Odalar, rezervasyonlar, doluluk ve gelir raporları.",
            "Kullanıcı adı ve şifreyle giriş  ›", "admin_login", acik=False)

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
