"""
Fotoğraf galerisi sayfası. assets/otel klasöründeki bütün fotoğrafları üstte büyük vitrin
alanında (kırpılmadan, bulanık arka plan üzerinde tam boy), altta ise tıklanabilir küçük
önizleme şeridinde gösterir. Sağ/sol ok butonları ve klavye yön tuşlarıyla gezilebilir.
"""

import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageTk

import config
from backend import utils
from gui.base import BasePage
from gui.resimler import list_otel_fotolari, load_dosya_resmi
from gui.saat import DijitalSaat
from gui.theme import RENK, FONT, BOSLUK


class GalleryPage(BasePage):
    """Otel fotoğraflarını tam boy ve küçük resim şeridiyle gösteren galeri paneli."""

    LOGO_BOYU = 36
    KUCUK_GENISLIK = 148
    KUCUK_YUKSEKLIK = 90
    OK_YARICAP = 20
    OK_KENAR = 18

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.fotolar = []           # [Path, ...]
        self.sira = 0
        self.vitrin_foto = None     # büyük PhotoImage referansı
        self.ok_normal_sol = None
        self.ok_normal_sag = None
        self.kucuk_fotolar = []     # küçük önizleme PhotoImage referansları
        self.kucuk_kartlar = []     # küçük önizleme çerçeveleri

        self._build_ust()
        self._build_govde()

        # Galeri açıkken klavyeden sol/sağ yön tuşlarıyla fotoğraf değiştirilebilir
        self.app.bind("<Left>", self._on_sol_tus, add="+")
        self.app.bind("<Right>", self._on_sag_tus, add="+")

    # ------------------------------------------------------------ üst başlık

    def _build_ust(self):
        """Müşteri paneliyle aynı üç sütunlu üst başlık: logo, dijital saat ve Ana Sayfa."""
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

        sag = tk.Frame(self.ust, bg=RENK["zemin"])
        sag.grid(row=0, column=2, sticky="e")
        ana_sayfa = self.build_link(sag, "‹ Ana Sayfa", lambda: self.app.show_page("home"))
        ana_sayfa.configure(font=(FONT["metin"][0], 13))
        ana_sayfa.pack(side="right")

        self._set_cizgi_konumu(logo)
        tk.Frame(self, bg=RENK["cizgi"], height=1).pack(fill="x", padx=BOSLUK["xl"],
                                                        pady=(BOSLUK["s"], BOSLUK["m"]))

    def _set_cizgi_konumu(self, logo):
        olcu = tk.Label(self, text=logo["text"], font=FONT["logo"])
        normal_yukseklik = olcu.winfo_reqheight()
        olcu.destroy()
        self.ust.update_idletasks()
        fazla = self.ust.winfo_reqheight() - normal_yukseklik
        self.ust.pack_configure(pady=(max(BOSLUK["l"] - fazla, 0), 0))

    # ------------------------------------------------------------ gövde

    def _build_govde(self):
        govde = tk.Frame(self, bg=RENK["zemin"])
        govde.pack(fill="both", expand=True, padx=BOSLUK["xl"], pady=(0, BOSLUK["l"]))
        govde.columnconfigure(0, weight=1)
        govde.rowconfigure(1, weight=1)

        # Başlık ve fotoğraf sayacı satırı
        baslik_satiri = tk.Frame(govde, bg=RENK["zemin"])
        baslik_satiri.grid(row=0, column=0, sticky="ew", pady=(0, BOSLUK["s"]))
        self.build_baslik(
            baslik_satiri, "Fotoğraf galerisi",
            "Otelimizden ve odalarımızdan kareler."
        ).pack(side="left")

        sayac_kutusu = tk.Frame(baslik_satiri, bg=RENK["zemin"])
        sayac_kutusu.pack(side="right", anchor="s")
        self.dosya_yazisi = tk.Label(sayac_kutusu, text="", font=FONT["kucuk"],
                                     fg=RENK["soluk"], bg=RENK["zemin"])
        self.dosya_yazisi.pack(side="left", padx=(0, BOSLUK["s"]))
        self.sayac_yazisi = tk.Label(sayac_kutusu, text="", font=FONT["rakam_kalin"],
                                     fg=RENK["yuzey"], bg=RENK["petrol"], padx=10, pady=3)
        self.sayac_yazisi.pack(side="left")

        # Büyük fotoğraf vitrini
        vitrin_cerceve = tk.Frame(govde, bg=RENK["cizgi"], padx=1, pady=1)
        vitrin_cerceve.grid(row=1, column=0, sticky="nsew")
        self.vitrin = tk.Canvas(vitrin_cerceve, bg=RENK["yuzey"], highlightthickness=0)
        self.vitrin.pack(fill="both", expand=True)
        self.vitrin.bind("<Configure>", lambda olay: self._redraw_vitrin())
        self.vitrin.tag_bind("ok_sol", "<Button-1>", lambda olay: self.show_onceki())
        self.vitrin.tag_bind("ok_sag", "<Button-1>", lambda olay: self.show_sonraki())
        self.vitrin.tag_bind("dugme", "<Enter>",
                             lambda olay: self.vitrin.configure(cursor="hand2"))
        self.vitrin.tag_bind("dugme", "<Leave>",
                             lambda olay: self.vitrin.configure(cursor=""))

        # Alt küçük resim şeridi (çok fotoğraf eklenirse yatay kaydırılabilir)
        alt_alan = tk.Frame(govde, bg=RENK["zemin"])
        alt_alan.grid(row=2, column=0, sticky="ew", pady=(BOSLUK["m"], 0))
        self.serit_tuval = tk.Canvas(alt_alan, height=self.KUCUK_YUKSEKLIK + 10,
                                     bg=RENK["zemin"], highlightthickness=0)
        self.serit_tuval.pack(fill="x", expand=True)
        self.serit_ic = tk.Frame(self.serit_tuval, bg=RENK["zemin"])
        self.serit_pencere = self.serit_tuval.create_window((0, 0), window=self.serit_ic,
                                                            anchor="nw")
        self.serit_ic.bind("<Configure>", self._on_serit_boyut)
        self.serit_tuval.bind("<Configure>", self._on_serit_boyut)
        self.serit_tuval.bind("<MouseWheel>", self._on_serit_tekerlek)

    def _on_serit_boyut(self, olay=None):
        """Küçük resimler azsa ortalar, çoksa yatay kaydırma bölgesini günceller."""
        self.serit_tuval.update_idletasks()
        ic_genislik = self.serit_ic.winfo_reqwidth()
        tuval_genislik = self.serit_tuval.winfo_width()
        x = max(0, (tuval_genislik - ic_genislik) // 2)
        self.serit_tuval.coords(self.serit_pencere, x, 0)
        self.serit_tuval.configure(
            scrollregion=(0, 0, max(ic_genislik, tuval_genislik), self.KUCUK_YUKSEKLIK + 10))

    def _on_serit_tekerlek(self, olay):
        self.serit_tuval.xview_scroll(int(-olay.delta / 120), "units")

    # ------------------------------------------------------------ veri ve gezinme

    def _load_fotolar(self):
        """assets/otel klasöründeki fotoğrafları tarar ve küçük resim şeridini kurar."""
        self.fotolar = list_otel_fotolari()
        for parca in self.serit_ic.winfo_children():
            parca.destroy()
        self.kucuk_fotolar = []
        self.kucuk_kartlar = []

        if len(self.fotolar) == 0:
            self.sira = 0
            self.sayac_yazisi.configure(text="0 / 0")
            self.dosya_yazisi.configure(text="")
            self._redraw_vitrin()
            return

        if self.sira >= len(self.fotolar):
            self.sira = 0

        for idx, yol in enumerate(self.fotolar):
            kaynak = load_dosya_resmi(yol)
            kirpilmis = ImageOps.fit(kaynak, (self.KUCUK_GENISLIK, self.KUCUK_YUKSEKLIK),
                                     Image.LANCZOS)
            foto = ImageTk.PhotoImage(kirpilmis)
            self.kucuk_fotolar.append(foto)

            cerceve = tk.Frame(self.serit_ic, bg=RENK["cizgi"], padx=3, pady=3, cursor="hand2")
            son_mu = idx == len(self.fotolar) - 1
            cerceve.pack(side="left", padx=(0, 0 if son_mu else BOSLUK["s"]))
            etiket = tk.Label(cerceve, image=foto, bd=0, bg=RENK["yuzey"], cursor="hand2")
            etiket.pack()
            for parca in (cerceve, etiket):
                parca.bind("<Button-1>", lambda olay, s=idx: self.show_foto(s))
                parca.bind("<Enter>", lambda olay, s=idx: self._on_kucuk_hover(s, True))
                parca.bind("<Leave>", lambda olay, s=idx: self._on_kucuk_hover(s, False))
            self.kucuk_kartlar.append(cerceve)

        self._on_serit_boyut()
        self.show_foto(self.sira)

    def _on_kucuk_hover(self, sira: int, ustunde: bool):
        if sira == self.sira or sira >= len(self.kucuk_kartlar):
            return
        renk = RENK["mercan_koyu"] if ustunde else RENK["cizgi"]
        self.kucuk_kartlar[sira].configure(bg=renk)

    def show_foto(self, yeni_sira: int):
        """Seçilen sıradaki fotoğrafı vitrinde gösterir ve küçük resmi vurgular."""
        if len(self.fotolar) == 0:
            return
        self.sira = yeni_sira % len(self.fotolar)
        for idx, kart in enumerate(self.kucuk_kartlar):
            kart.configure(bg=RENK["mercan"] if idx == self.sira else RENK["cizgi"])
        self.sayac_yazisi.configure(
            text=str(self.sira + 1) + " / " + str(len(self.fotolar)))
        self.dosya_yazisi.configure(text="Fotoğraf " + str(self.sira + 1))
        self._redraw_vitrin()

    def show_sonraki(self):
        if len(self.fotolar) > 1:
            self.show_foto((self.sira + 1) % len(self.fotolar))

    def show_onceki(self):
        if len(self.fotolar) > 1:
            self.show_foto((self.sira - 1) % len(self.fotolar))

    def _on_sol_tus(self, olay):
        if self.app.aktif_sayfa == "gallery":
            self.show_onceki()

    def _on_sag_tus(self, olay):
        if self.app.aktif_sayfa == "gallery":
            self.show_sonraki()

    # ------------------------------------------------------------ vitrin çizimi

    def _redraw_vitrin(self):
        """
        Seçili fotoğrafı en/boy oranını hiç bozmadan ve kırpmadan vitrinin ortasına çizer;
        yanlarda kalan boşlukları aynı fotoğrafın yumuşatılmış bulanık arka planıyla doldurur.
        """
        genislik = self.vitrin.winfo_width()
        yukseklik = self.vitrin.winfo_height()
        if genislik < 20 or yukseklik < 20:
            return
        self.vitrin.delete("all")

        if len(self.fotolar) == 0:
            self.vitrin.create_text(
                genislik // 2, yukseklik // 2,
                text="assets/otel klasöründe gösterilecek fotoğraf bulunamadı.",
                font=FONT["metin"], fill=RENK["soluk"])
            return

        kaynak = load_dosya_resmi(self.fotolar[self.sira])

        # 1) Arka plan: alanı dolduran yumuşak bulanık ve koyulaştırılmış doku
        arka = ImageOps.fit(kaynak, (genislik, yukseklik), Image.BILINEAR)
        arka = arka.filter(ImageFilter.GaussianBlur(radius=22))
        koyu = Image.new("RGB", (genislik, yukseklik), RENK["yazi"])
        arka = Image.blend(arka, koyu, 0.42)

        # 2) Ön plan: kırpılmamış tam fotoğraf (iç kenar boşluğuyla)
        ic_pay = 18
        hedef_g = max(genislik - 2 * (self.OK_KENAR + 2 * self.OK_YARICAP + ic_pay), 80)
        hedef_y = max(yukseklik - 2 * ic_pay, 80)
        tam = ImageOps.contain(kaynak, (hedef_g, hedef_y), Image.LANCZOS)

        # İnce beyaz çerçeveyle arka planın ortasına yerleştir
        x = (genislik - tam.width) // 2
        y = (yukseklik - tam.height) // 2
        cizim = ImageDraw.Draw(arka)
        cizim.rectangle([x - 2, y - 2, x + tam.width + 1, y + tam.height + 1],
                        outline=RENK["yuzey"], width=2)
        arka.paste(tam, (x, y))

        self.vitrin_foto = ImageTk.PhotoImage(arka)
        self.vitrin.create_image(0, 0, image=self.vitrin_foto, anchor="nw")
        if len(self.fotolar) > 1:
            self._draw_oklar(genislik, yukseklik)

    def _draw_oklar(self, genislik: int, yukseklik: int):
        """Vitrinin sol ve sağ kenarına pürüzsüz yuvarlak gezinme okları çizer."""
        if self.ok_normal_sol is None:
            self.ok_normal_sol = self._build_ok_ikonu(-1)
            self.ok_normal_sag = self._build_ok_ikonu(1)
        r = self.OK_YARICAP
        y = yukseklik // 2
        sol_x = self.OK_KENAR + r
        sag_x = genislik - self.OK_KENAR - r
        self.vitrin.create_image(sol_x, y, image=self.ok_normal_sol,
                                 tags=("dugme", "ok_sol"))
        self.vitrin.create_image(sag_x, y, image=self.ok_normal_sag,
                                 tags=("dugme", "ok_sag"))

    def _build_ok_ikonu(self, yon: int) -> ImageTk.PhotoImage:
        """4 kat büyük çizip küçülterek pürüzsüz daire içi ok üretir (yon: -1 sol, 1 sağ)."""
        olcek = 4
        boy = self.OK_YARICAP * 2 * olcek
        resim = Image.new("RGBA", (boy, boy), (0, 0, 0, 0))
        cizim = ImageDraw.Draw(resim)
        cizim.ellipse([4, 4, boy - 5, boy - 5], fill=RENK["yuzey"])
        merkez = boy // 2
        dx = 12 * yon
        cizim.line([(merkez - dx, merkez - 26), (merkez + dx, merkez),
                    (merkez - dx, merkez + 26)], fill=RENK["petrol"], width=11, joint="curve")
        return ImageTk.PhotoImage(resim.resize((self.OK_YARICAP * 2, self.OK_YARICAP * 2),
                                               Image.LANCZOS))

    # ------------------------------------------------------------ yaşam döngüsü

    def on_show(self):
        self.saat.baslat()
        self._load_fotolar()

    def on_hide(self):
        self.saat.durdur()
