"""
Ana sayfadaki iki slayt: otel fotoğrafları (yumuşak geçişle değişir) ve misafir yorumları
(sağdan sola kayar). Zamanlama Tkinter'in after() metoduyla yapılır; sayfa gizlenince
durdurulur, gösterilince yeniden başlar. Bu dosyada iş kuralı yoktur, sadece gösterim vardır.
"""

import tkinter as tk

from PIL import Image, ImageTk

import config
from backend import utils
from gui.resimler import build_kirpilmis
from gui.theme import RENK, FONT, BOSLUK


class SayfaNoktalari(tk.Canvas):
    """Slaytın kaçıncı sayfada olduğunu gösteren noktalar. Noktaya tıklanınca o sayfaya geçilir."""

    CAP = 8           # nokta çapı (piksel)
    ARALIK = 14       # iki noktanın merkezleri arası

    def __init__(self, parent, adet: int, on_secim, zemin: str):
        super().__init__(parent, width=adet * self.ARALIK, height=self.CAP + 4, bg=zemin,
                         highlightthickness=0, cursor="hand2")
        self.adet = adet
        self.on_secim = on_secim
        self.bind("<Button-1>", self._on_tiklama)

    def set_aktif(self, sira: int):
        """Aktif noktayı mercan, diğerlerini kum rengiyle çizer."""
        self.delete("all")
        for i in range(self.adet):
            x = i * self.ARALIK + 2
            renk = RENK["mercan"] if i == sira else RENK["kum"]
            self.create_oval(x, 2, x + self.CAP, 2 + self.CAP, fill=renk, outline="")

    def _on_tiklama(self, olay):
        sira = olay.x // self.ARALIK          # tıklanan x konumundan nokta sırası bulunur
        if 0 <= sira < self.adet:
            self.on_secim(sira)


class Zamanlayici:
    """
    after() ile tekrar eden iş. Slaytlar bunu kullanır; baslat() ve durdur() iki slaytta
    aynı olduğu için kod tekrar edilmez.
    """

    def __init__(self, widget, sure_ms: int, is_fonksiyonu):
        self.widget = widget
        self.sure_ms = sure_ms
        self.is_fonksiyonu = is_fonksiyonu
        self.kimlik = None               # after() dönüş değeri; iptal için gerekir

    def baslat(self):
        """Süreyi baştan saymaya başlar (zaten sayıyorsa yeniden başlatır)."""
        self.durdur()
        self.kimlik = self.widget.after(self.sure_ms, self._calis)

    def durdur(self):
        if self.kimlik is not None:
            self.widget.after_cancel(self.kimlik)
            self.kimlik = None

    def _calis(self):
        self.kimlik = None
        self.is_fonksiyonu()
        self.baslat()                    # bir sonraki tur için yeniden kurulur


# ================================================================ fotoğraf slaytı

class FotoSlayt(tk.Frame):
    """
    Otel fotoğrafları. config.FOTO_SLAYT_SURESI_MS'de bir sonraki fotoğrafa geçer.
    Geçişte eski ve yeni resim Image.blend ile karıştırılır (yavaşça kararıp açılma efekti).
    Sağ ve sol oklarla ya da alttaki noktalarla fotoğraflar elle hızlıca gezilebilir.
    Oklar ve noktalar fotoğrafın üzerine çizilir; fotoğrafın altında ayrı bir satır yoktur.
    """

    OK_YARICAP = 17                  # ok dairelerinin yarıçapı
    OK_KENAR = 14                    # dairenin fotoğraf kenarına uzaklığı
    NOKTA_YARICAP = 4                # sayfa noktalarının yarıçapı
    NOKTA_ARALIK = 16                # iki noktanın merkezleri arası
    NOKTA_ALT_BOSLUK = 16            # noktaların fotoğrafın alt kenarına uzaklığı

    def __init__(self, parent, fotolar: list):
        super().__init__(parent, bg=RENK["zemin"])
        self.fotolar = fotolar
        self.sira = 0
        self.foto = None                 # gösterilen PhotoImage; referans tutulmalı
        self.gosterilen = None           # ekrandaki resim (PIL); yeni geçiş buradan başlar
        self.gecis = None                # geçiş sürerken (eski, yeni, adım) üçlüsü
        self.gecis_kimlik = None         # geçişin bir sonraki karesinin after() kimliği
        self.tuval = tk.Canvas(self, height=80, bg=RENK["kum"], highlightthickness=0)
        self.tuval.pack(fill="both", expand=True)
        self.tuval.bind("<Configure>", lambda olay: self._redraw())
        self.tuval.tag_bind("ok_sol", "<Button-1>", lambda olay: self.show_onceki())
        self.tuval.tag_bind("ok_sag", "<Button-1>", lambda olay: self.show_sonraki())
        for sira in range(len(fotolar)):                  # her nokta kendi fotoğrafını açar
            self.tuval.tag_bind("nokta_" + str(sira), "<Button-1>",
                                lambda olay, s=sira: self.show_foto(s))
        # "dugme" etiketli parçaların (oklar, noktalar) üzerinde imleç el işareti olur
        self.tuval.tag_bind("dugme", "<Enter>", lambda olay: self.tuval.configure(cursor="hand2"))
        self.tuval.tag_bind("dugme", "<Leave>", lambda olay: self.tuval.configure(cursor=""))
        self.zamanlayici = Zamanlayici(self, config.FOTO_SLAYT_SURESI_MS, self.show_sonraki)

    def baslat(self):
        self.zamanlayici.baslat()

    def durdur(self):
        self.zamanlayici.durdur()

    def show_sonraki(self):
        """Sıradaki fotoğrafa geçer; sondaysa başa döner."""
        self.show_foto((self.sira + 1) % len(self.fotolar))

    def show_onceki(self):
        """Önceki fotoğrafa geçer; baştaysa sona döner."""
        self.show_foto((self.sira - 1) % len(self.fotolar))

    def show_foto(self, yeni_sira: int):
        """
        Verilen sıradaki fotoğrafa yumuşak geçişle geçer. Geçiş sürerken oka yeniden
        basılırsa yarım kalan geçiş bırakılır, yenisi ekranda o an görünen resimden başlar.
        """
        if yeni_sira == self.sira or self.gosterilen is None:
            return
        if self.gecis_kimlik is not None:
            self.after_cancel(self.gecis_kimlik)
            self.gecis_kimlik = None
        genislik, yukseklik = self.gosterilen.size
        eski = self.gosterilen
        yeni = build_kirpilmis(self._get_dosya(yeni_sira), genislik, yukseklik,
                               config.OTEL_FOTO_DIR)
        self.sira = yeni_sira
        self.gecis = (eski, yeni, 0)
        self.zamanlayici.baslat()        # elle seçilen fotoğraf da tam süre ekranda kalır
        self._step_gecis()

    def _step_gecis(self):
        """Geçişin bir karesi: karışım oranı her adımda biraz artar."""
        eski, yeni, adim = self.gecis
        adim = adim + 1
        oran = adim / config.SLAYT_GECIS_ADIMI          # 0'dan 1'e
        self._show_resim(Image.blend(eski, yeni, oran))
        if adim < config.SLAYT_GECIS_ADIMI:
            self.gecis = (eski, yeni, adim)
            self.gecis_kimlik = self.after(config.SLAYT_GECIS_ARALIGI_MS, self._step_gecis)
        else:
            self.gecis = None
            self.gecis_kimlik = None
            self._redraw()                  # geçiş sırasında pencere boyutu değiştiyse

    def _redraw(self):
        """Tuvalin boyutu değişince fotoğraf yeni boyuta göre kırpılıp çizilir."""
        genislik, yukseklik = self.tuval.winfo_width(), self.tuval.winfo_height()
        if self.gecis is not None or genislik < 2 or yukseklik < 2:
            return
        self._show_resim(build_kirpilmis(self._get_dosya(self.sira), genislik, yukseklik,
                                         config.OTEL_FOTO_DIR))

    def _show_resim(self, resim):
        self.gosterilen = resim
        self.foto = ImageTk.PhotoImage(resim)
        self.tuval.delete("all")
        self.tuval.create_image(0, 0, image=self.foto, anchor="nw")
        self._draw_oklar()
        self._draw_noktalar()

    def _draw_oklar(self):
        """Fotoğrafın sol ve sağ ortasına beyaz daire içinde ok çizer."""
        genislik, yukseklik = self.tuval.winfo_width(), self.tuval.winfo_height()
        r = self.OK_YARICAP
        y = yukseklik / 2
        sol_x = self.OK_KENAR + r
        sag_x = genislik - self.OK_KENAR - r
        for x, yon, etiket in ((sol_x, -1, "ok_sol"), (sag_x, 1, "ok_sag")):
            etiketler = ("dugme", etiket)
            self.tuval.create_oval(x - r, y - r, x + r, y + r, fill=RENK["yuzey"],
                                   outline="", tags=etiketler)
            # yon = -1 sola, 1 sağa bakan "‹" / "›" biçiminde iki çizgi
            self.tuval.create_line(x - 3 * yon, y - 7, x + 4 * yon, y, x - 3 * yon, y + 7,
                                   fill=RENK["petrol"], width=3, tags=etiketler)

    def _draw_noktalar(self):
        """
        Fotoğrafın alt ortasına sayfa noktaları: gösterilen fotoğrafınki mercan ve biraz
        büyük, diğerleri beyaz. İnce koyu kenar, açık renkli fotoğrafta da görünsünler diye.
        """
        genislik, yukseklik = self.tuval.winfo_width(), self.tuval.winfo_height()
        adet = len(self.fotolar)
        ilk_x = genislik / 2 - (adet - 1) * self.NOKTA_ARALIK / 2   # noktalar ortalanır
        y = yukseklik - self.NOKTA_ALT_BOSLUK
        for sira in range(adet):
            x = ilk_x + sira * self.NOKTA_ARALIK
            r = self.NOKTA_YARICAP
            renk = RENK["yuzey"]
            if sira == self.sira:
                r = r + 1
                renk = RENK["mercan"]
            self.tuval.create_oval(x - r, y - r, x + r, y + r, fill=renk, outline=RENK["yazi"],
                                   tags=("dugme", "nokta_" + str(sira)))

    def _get_dosya(self, sira: int) -> str:
        return self.fotolar[sira]


# ================================================================ yorum slaytı

class YorumKarti(tk.Frame):
    """Tek yorum: solda baş harfli yuvarlak logo, isim, şehir ve puan; sağda yorum metni."""

    SOL_GENISLIK = 156
    LOGO_CAPI = 40

    def __init__(self, parent, yorum: dict, renk: str):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"])
        self._build_kimlik(yorum, renk)
        self.metin = tk.Label(self, text="“" + yorum["metin"] + "”", font=FONT["metin"],
                              fg=RENK["yazi"], bg=RENK["yuzey"], justify="left", anchor="nw")
        self.metin.pack(side="left", fill="both", expand=True, padx=BOSLUK["s"],
                        pady=BOSLUK["s"])
        # Kart genişledikçe metin de yeni genişliğe göre satırlara bölünür
        self.metin.bind("<Configure>",
                        lambda olay: self.metin.configure(wraplength=max(olay.width - 4, 80)))

    def _build_kimlik(self, yorum: dict, renk: str):
        """Sol taraftaki isim kartı."""
        sol = tk.Frame(self, bg=RENK["zebra"], width=self.SOL_GENISLIK, padx=BOSLUK["s"],
                       pady=BOSLUK["s"])
        sol.pack(side="left", fill="y")
        sol.pack_propagate(False)                # genişlik isim uzunluğundan bağımsız sabit
        cap = self.LOGO_CAPI
        logo = tk.Canvas(sol, width=cap, height=cap, bg=RENK["zebra"], highlightthickness=0)
        logo.pack(anchor="w")
        logo.create_oval(1, 1, cap - 1, cap - 1, fill=renk, outline="")
        logo.create_text(cap / 2, cap / 2, text=utils.get_bas_harfler(yorum["ad"]),
                         fill=RENK["yuzey"], font=FONT["metin_kalin"])
        tk.Label(sol, text=yorum["ad"], font=FONT["metin_kalin"], fg=RENK["yazi"],
                 bg=RENK["zebra"]).pack(anchor="w", pady=(4, 0))
        # Şehir ve puan aynı satırda: kart alçak kalsın diye
        satir = tk.Frame(sol, bg=RENK["zebra"])
        satir.pack(anchor="w")
        tk.Label(satir, text=yorum["sehir"], font=FONT["kucuk"], fg=RENK["soluk"],
                 bg=RENK["zebra"]).pack(side="left", padx=(0, 4))
        tk.Label(satir, text="★" * yorum["puan"], font=FONT["kucuk"], fg=RENK["mercan"],
                 bg=RENK["zebra"]).pack(side="left")
        tk.Label(satir, text="★" * (5 - yorum["puan"]), font=FONT["kucuk"], fg=RENK["kum"],
                 bg=RENK["zebra"]).pack(side="left")


class YorumSlayt(tk.Frame):
    """
    Misafir yorumları. Kartlar bir Canvas'ın içine create_window ile konur; geçişte eski kart
    sola, yeni kart sağdan içeri kayar. Canvas, dışına taşan kısmı göstermez.
    """

    YUKSEKLIK = 124

    def __init__(self, parent, yorumlar: list):
        super().__init__(parent, bg=RENK["zemin"])
        self.sira = 0
        self.kayiyor = False
        self.tuval = tk.Canvas(self, height=self.YUKSEKLIK, bg=RENK["zemin"],
                               highlightthickness=0)
        self.tuval.pack(fill="x")
        self.kartlar = []
        for i, yorum in enumerate(yorumlar):
            renk = RENK["tahta"][i % len(RENK["tahta"])]       # logolar sırayla renklenir
            self.kartlar.append(YorumKarti(self.tuval, yorum, renk))
        self.pencere = self.tuval.create_window(0, 0, window=self.kartlar[0], anchor="nw")
        self.tuval.bind("<Configure>", lambda olay: self._set_boyut(self.pencere))
        self.noktalar = SayfaNoktalari(self, len(yorumlar), self.show_yorum, RENK["zemin"])
        self.noktalar.pack(anchor="e", pady=(BOSLUK["xs"], 0))
        self.noktalar.set_aktif(0)
        self.zamanlayici = Zamanlayici(self, config.YORUM_SLAYT_SURESI_MS, self.show_sonraki)

    def baslat(self):
        self.zamanlayici.baslat()

    def durdur(self):
        self.zamanlayici.durdur()

    def show_sonraki(self):
        self.show_yorum((self.sira + 1) % len(self.kartlar))

    def show_yorum(self, yeni_sira: int):
        """Yeni kartı tuvalin sağına koyar ve iki kartı birlikte sola kaydırmaya başlar."""
        if yeni_sira == self.sira or self.kayiyor:
            return
        genislik = self.tuval.winfo_width()
        yeni = self.tuval.create_window(genislik, 0, window=self.kartlar[yeni_sira],
                                        anchor="nw")
        self._set_boyut(yeni)
        self.sira = yeni_sira
        self.noktalar.set_aktif(yeni_sira)
        self.kayiyor = True
        self.zamanlayici.baslat()
        self._step_kayma(self.pencere, yeni, 0)

    def _step_kayma(self, eski: int, yeni: int, adim: int):
        """Kaymanın bir karesi. Yeni kartın x konumu genişlikten 0'a iner (sona doğru yavaşlar)."""
        adim = adim + 1
        t = adim / config.SLAYT_GECIS_ADIMI
        oran = 1 - (1 - t) ** 3                         # ease-out: sona doğru yavaşlar
        genislik = self.tuval.winfo_width()
        x = round(genislik * (1 - oran))
        self.tuval.coords(yeni, x, 0)
        self.tuval.coords(eski, x - genislik, 0)
        if adim < config.SLAYT_GECIS_ADIMI:
            self.after(config.SLAYT_GECIS_ARALIGI_MS, self._step_kayma, eski, yeni, adim)
        else:
            self.tuval.delete(eski)                     # kart silinmez, sadece tuvalden çıkar
            self.pencere = yeni
            self.kayiyor = False

    def _set_boyut(self, pencere: int):
        """Kartı tuvalin genişliğine ve yüksekliğine yayar."""
        self.tuval.itemconfigure(pencere, width=self.tuval.winfo_width(),
                                 height=self.tuval.winfo_height())
