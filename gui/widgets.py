"""
Tekrar kullanılan arayüz parçaları. Bütün tablolar, kartlar, form alanları ve menüler
buradaki sınıflardan üretilir; böylece her ekran aynı görünür ve kod tekrar edilmez.
Bu dosyada iş kuralı yoktur, sadece gösterim vardır.
"""

import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk

from tkcalendar import DateEntry

import config
from backend import utils
from gui.resimler import build_foto, build_ikon
from gui.theme import RENK, FONT, BOSLUK, get_takvim_ayarlari


# ================================================================ açılır takvimler

# Oluşturulan bütün takvim kutuları. Açık kalan takvimleri kapatmak için tutulur.
TAKVIMLER = []


class TarihKutusu(DateEntry):
    """
    tkcalendar'ın DateEntry kutusu; Linux'ta donmaya yol açan iki davranışı sadeleştirildi.
    1) Takvim odağı kaybedince DateEntry odağı focus_force() ile zorla geri alıyordu.
       Pencere yöneticisi de odağı geri verince ikisi sonsuz döngüde odak kapışıyor,
       hızlı tıklamalarda bütün ekran kilitlenebiliyordu. Burada odak asla zorla alınmaz.
    2) Açılır okun adını bulmak için 10 ms'de bir yerleşimi baştan hesaplatan bir döngü
       vardı. clam temasında bu ad hep "downarrow" olduğu için doğrudan yazılır.
    Dışarı tıklanınca takvimi kapatma işini zaten close_takvimler() yapar.
    """

    OK_PARCASI = "downarrow"          # clam temasında açılır ok parçasının adı

    def _determine_downarrow_name(self, event=None):
        self._downarrow_name = self.OK_PARCASI

    def drop_down(self):
        """
        Oka tıklanınca: takvim açıksa kapatır, kapalıysa kutunun altında açar.
        Sağda yer yoksa (yönetici ekranının sağ üstündeki kutular gibi) takvim kutunun
        sağ kenarına hizalanır ve sola doğru açılır; böylece pencereden taşmaz.
        """
        if self._calendar.winfo_ismapped():
            self._top_cal.withdraw()
            return
        self._validate_date()                 # elle yazılmış hatalı tarih düzeltilir
        x, y = self._get_takvim_konumu()
        self._top_cal.geometry("+" + str(x) + "+" + str(y))
        self._top_cal.deiconify()
        self._calendar.focus_set()
        self._calendar.selection_set(self.parse_date(self.get()))

    def _get_takvim_konumu(self) -> tuple:
        """Takvimin ekrandaki sol üst köşesi: kutunun altı, gerekirse sola kaydırılmış."""
        self._top_cal.update_idletasks()      # takvimin genişliği hesaplansın
        genislik = self._top_cal.winfo_reqwidth()
        pencere = self.winfo_toplevel()
        sag_sinir = pencere.winfo_rootx() + pencere.winfo_width()
        x = self.winfo_rootx()
        if x + genislik > sag_sinir:
            x = self.winfo_rootx() + self.winfo_width() - genislik   # sağ kenarlar hizalı
        y = self.winfo_rooty() + self.winfo_height()
        return max(x, 0), y

    def _on_focus_out_cal(self, event):
        """Takvim odağı kaybedince kapanır; tek istisna, farenin kutunun okunda olması."""
        if self._is_fare_okta():
            return                    # oka tıklanıyor; aç/kapa işini drop_down() yapar
        self._top_cal.withdraw()
        self.state(["!pressed"])

    def _is_fare_okta(self) -> bool:
        fare_x, fare_y = self.winfo_pointerxy()
        x = fare_x - self.winfo_rootx()
        y = fare_y - self.winfo_rooty()
        if x < 0 or y < 0 or x >= self.winfo_width() or y >= self.winfo_height():
            return False
        return self.identify(x, y) == self.OK_PARCASI


def close_takvimler(tiklanan=None):
    """
    Açık kalan takvimleri kapatır. tkcalendar'ın açılır takvimi ayrı bir penceredir ve
    sadece odak kaybolunca kapanır; sekme yazıları gibi odak almayan yerlere tıklanınca
    açık kalıyordu. tiklanan: tıklanan widget; kendi takvimine tıklandıysa o kapatılmaz.
    """
    tiklanan_yol = str(tiklanan) if tiklanan is not None else ""
    for kutu in list(TAKVIMLER):
        if not kutu.winfo_exists():
            TAKVIMLER.remove(kutu)          # kapanan pencerelerdeki takvimler
            continue
        acilir = kutu._top_cal              # tkcalendar'ın açılır takvim penceresi
        if tiklanan_yol == str(kutu) or tiklanan_yol.startswith(str(acilir)):
            continue                        # kutunun kendisine ya da takvimine tıklandı
        if acilir.winfo_ismapped():
            acilir.withdraw()
            kutu.state(["!pressed"])


# ================================================================ form alanı

class FormField(tk.Frame):
    """
    Üstte KÜÇÜK BÜYÜK HARF etiket, altında giriş kutusu.
    tur: "entry", "combo" (seçmeli), "spin" (sayı) ya da "date" (takvim).
    """

    def __init__(self, parent, etiket: str, tur: str = "entry", degerler=None,
                 genislik: int = 16, bg: str = None, gizli: bool = False):
        bg = bg or parent["bg"]
        super().__init__(parent, bg=bg)
        self.tur = tur
        tk.Label(self, text=utils.tr_upper(etiket), font=FONT["etiket"], fg=RENK["soluk"],
                 bg=bg).pack(anchor="w", pady=(0, 4))
        self.girdi = self._build_girdi(tur, degerler, genislik, gizli)
        self.girdi.pack(anchor="w", fill="x")

    def _build_girdi(self, tur: str, degerler, genislik: int, gizli: bool):
        """Türe göre uygun ttk girdi kutusunu oluşturur."""
        if tur == "combo":
            kutu = ttk.Combobox(self, values=degerler or [], width=genislik,
                                state="readonly", font=FONT["metin"])
            if degerler:
                kutu.current(0)
            return kutu
        if tur == "spin":
            return ttk.Spinbox(self, from_=1, to=config.MAX_KISI, width=genislik,
                               font=FONT["rakam"])
        if tur == "date":
            kutu = TarihKutusu(self, width=genislik, **get_takvim_ayarlari())
            kutu.configure(font=FONT["rakam"])
            TAKVIMLER.append(kutu)
            return kutu
        if gizli:
            return ttk.Entry(self, width=genislik, show="•", font=FONT["metin"])
        return ttk.Entry(self, width=genislik, font=FONT["metin"])

    def get(self) -> str:
        """Kutudaki metni döndürür (doğrulama servis katmanında yapılır)."""
        return self.girdi.get()

    def set(self, deger):
        """Kutuya değer yazar. Takvimde date nesnesi, diğerlerinde metin kullanılır."""
        if self.tur == "date":
            self.girdi.set_date(deger)
            return
        eski_durum = str(self.girdi.cget("state"))
        self.girdi.configure(state="normal")
        self.girdi.delete(0, "end")
        self.girdi.insert(0, str(deger))
        self.girdi.configure(state=eski_durum)

    def clear(self):
        """Kutuyu boşaltır. Seçmeli kutuda ilk seçenek, takvimde bugün seçilir."""
        if self.tur == "date":
            self.girdi.set_date(utils.get_bugun())
        elif self.tur == "combo":
            if len(self.girdi["values"]) > 0:
                self.girdi.current(0)
        else:
            self.set("")

    def set_kilitli(self, kilitli: bool):
        """Alanı düzenlemeye kapatır ya da açar (oda güncellemede oda no kilitlenir)."""
        if kilitli:
            self.girdi.configure(state="disabled")
        elif self.tur == "combo":
            self.girdi.configure(state="readonly")
        else:
            self.girdi.configure(state="normal")

    def bind_enter(self, komut):
        """Enter tuşuna basılınca komutu çalıştırır."""
        self.girdi.bind("<Return>", lambda olay: komut())


# ================================================================ tablo

class DataTable(tk.Frame):
    """
    Treeview + dikey kaydırma çubuğu. sutunlar: [(başlık, genişlik, hizalama), ...]
    set_rows() ile satırlar verilir; zebra ve durum renkleri tag'lerle boyanır.
    """

    def __init__(self, parent, sutunlar: list, yukseklik: int = 10, zebra: str = None,
                 on_select=None, on_double=None):
        super().__init__(parent, bg=RENK["cizgi"], padx=1, pady=1)  # 1px kum çerçeve
        self.satirlar = []
        self.on_select = on_select
        anahtarlar = []
        for sira in range(len(sutunlar)):
            anahtarlar.append("s" + str(sira))
        self.tablo = ttk.Treeview(self, columns=anahtarlar, show="headings",
                                  height=yukseklik, selectmode="browse")
        for anahtar, sutun in zip(anahtarlar, sutunlar):
            baslik, genislik, hiza = sutun
            self.tablo.heading(anahtar, text=utils.tr_upper(baslik), anchor="w")
            self.tablo.column(anahtar, width=genislik, minwidth=40, anchor=hiza, stretch=True)
        kaydirma = ttk.Scrollbar(self, orient="vertical", command=self.tablo.yview)
        self.tablo.configure(yscrollcommand=kaydirma.set)
        self.tablo.pack(side="left", fill="both", expand=True)
        kaydirma.pack(side="right", fill="y")
        self._build_taglar(zebra or RENK["zebra"])
        self.tablo.bind("<<TreeviewSelect>>", self._on_secim)
        if on_double is not None:
            self.tablo.bind("<Double-1>", lambda olay: on_double())

    def _build_taglar(self, zebra: str):
        """Zebra satır arka planı ve durum yazı renkleri."""
        self.tablo.tag_configure("tek", background=RENK["yuzey"])
        self.tablo.tag_configure("cift", background=zebra)
        self.tablo.tag_configure(config.DURUM_AKTIF, foreground=RENK["ok"])
        self.tablo.tag_configure(config.DURUM_IPTAL, foreground=RENK["hata"])
        self.tablo.tag_configure("Dolu", foreground=RENK["mercan_koyu"])
        self.tablo.tag_configure("Boş", foreground=RENK["ok"])

    def set_rows(self, satirlar: list, tag_func=None):
        """
        Tabloyu verilen satırlarla yeniden doldurur.
        satirlar: her biri bir liste; ilk değer satırın anahtarıdır (oda no, rez no...).
        tag_func(satir): satırın durum tag'ini döndürür (örn. "Aktif"), yoksa None.
        """
        self.tablo.delete(*self.tablo.get_children())
        self.satirlar = list(satirlar)
        for sira, satir in enumerate(self.satirlar):
            taglar = ["cift" if sira % 2 else "tek"]
            if tag_func is not None:
                durum_tag = tag_func(satir)
                if durum_tag:
                    taglar.append(durum_tag)
            # iid olarak sıra numarası verilir; get_selected orijinal satırı listeden alır
            self.tablo.insert("", "end", iid=str(sira), values=satir, tags=taglar)

    def get_selected(self):
        """Seçili satırı (set_rows'a verilen liste) döndürür, seçim yoksa None."""
        secim = self.tablo.selection()
        if not secim:
            return None
        return self.satirlar[int(secim[0])]

    def clear_selection(self):
        """Seçimi kaldırır."""
        self.tablo.selection_remove(*self.tablo.selection())

    def _on_secim(self, olay):
        if self.on_select is not None and self.get_selected() is not None:
            self.on_select(self.get_selected())


# ================================================================ sayı kartı

class StatCard(tk.Frame):
    """Üstte ince renk şeridi, KÜÇÜK BÜYÜK HARF etiket, büyük rakam ve küçük açıklama."""

    def __init__(self, parent, etiket: str, vurgulu: bool = False):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"])
        serit_renk = RENK["mercan"] if vurgulu else RENK["yuzey"]
        tk.Frame(self, bg=serit_renk, height=3).pack(fill="x")
        ic = tk.Frame(self, bg=RENK["yuzey"], padx=BOSLUK["m"], pady=BOSLUK["s"])
        ic.pack(fill="both", expand=True)
        tk.Label(ic, text=utils.tr_upper(etiket), font=FONT["etiket"], fg=RENK["yazi"],
                 bg=RENK["yuzey"]).pack(anchor="w")
        self.deger_yazisi = tk.Label(ic, text="-", font=FONT["rakam_buyuk"], fg=RENK["yazi"],
                                     bg=RENK["yuzey"])
        self.deger_yazisi.pack(anchor="w", pady=(4, 0))
        self.alt_yazi = tk.Label(ic, text="", font=FONT["kucuk"], fg=RENK["soluk"],
                                 bg=RENK["yuzey"])
        self.alt_yazi.pack(anchor="w")

    def set_value(self, deger, alt: str = ""):
        """Kartın büyük değerini ve alt açıklamasını değiştirir."""
        self.deger_yazisi.configure(text=str(deger))
        self.alt_yazi.configure(text=alt)


# ================================================================ fiş

class ReceiptView(tk.Frame):
    """Rezervasyon özeti fişi: monospace satırlar, kesikli çizgi ve mercan renkli TOPLAM."""

    def __init__(self, parent):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"], padx=BOSLUK["l"],
                         pady=BOSLUK["m"])
        tk.Label(self, text="REZERVASYON ÖZETİ", font=FONT["etiket"], fg=RENK["yazi"],
                 bg=RENK["yuzey"]).pack(anchor="w", pady=(0, BOSLUK["xs"]))
        self.govde = tk.Frame(self, bg=RENK["yuzey"])
        self.govde.pack(fill="both", expand=True)
        self.clear()

    def clear(self):
        """Fişi boşaltıp yönlendirme metni gösterir."""
        self._clear_govde()
        tk.Label(self.govde, text="Bir oda seçtiğinizde ücret dökümü burada görünür.",
                 font=FONT["kucuk"], fg=RENK["soluk"], bg=RENK["yuzey"],
                 wraplength=380, justify="left").pack(anchor="w", pady=BOSLUK["s"])

    def show(self, detay: dict):
        """OtelYonetimi.get_rezervasyon_onizleme() sözlüğünü fiş satırlarına çevirir."""
        self._clear_govde()
        tarih_metni = (detay["giris"].strftime("%d.%m") + " → "
                       + utils.format_tarih(detay["cikis"]))
        self._add_satir("Oda", detay["oda_no"] + " · " + detay["oda_tipi"])
        self._add_satir("Giriş → Çıkış", tarih_metni)
        self._add_satir("Gece sayısı", str(detay["gece"]))
        self._add_satir("Gecelik fiyat", utils.format_para(detay["gecelik"]))
        self._add_satir("Ara toplam", utils.format_para(detay["ara_toplam"]))
        if detay["hafta_sonu_farki"] > 0:
            self._add_satir("Hafta sonu farkı (" + str(detay["hafta_sonu_gece"]) + " gece)",
                            "+ " + utils.format_para(detay["hafta_sonu_farki"]))
        if detay["indirim"] > 0:
            self._add_satir("Uzun konaklama indirimi",
                            "- " + utils.format_para(detay["indirim"]))
        self._add_kesikli_cizgi()
        self._add_satir("TOPLAM", utils.format_para(detay["toplam"]), toplam=True)

    def _add_satir(self, etiket: str, deger: str, toplam: bool = False):
        """Solda etiket, sağda değer olan tek bir fiş satırı."""
        satir = tk.Frame(self.govde, bg=RENK["yuzey"])
        satir.pack(fill="x", pady=1)
        yazi_fontu = FONT["rakam_kalin"] if toplam else FONT["rakam"]
        deger_rengi = RENK["mercan"] if toplam else RENK["yazi"]
        etiket_rengi = RENK["yazi"] if toplam else RENK["soluk"]
        tk.Label(satir, text=etiket, font=yazi_fontu, fg=etiket_rengi,
                 bg=RENK["yuzey"]).pack(side="left")
        tk.Label(satir, text=deger, font=yazi_fontu, fg=deger_rengi,
                 bg=RENK["yuzey"]).pack(side="right")

    def _add_kesikli_cizgi(self):
        """Canvas üzerine kesikli ayırıcı çizgi çizer."""
        cizgi = tk.Canvas(self.govde, height=12, bg=RENK["yuzey"], highlightthickness=0)
        cizgi.pack(fill="x", pady=(6, 2))
        # Genişlik pencere çizildikten sonra belli olur, bu yüzden <Configure> ile çizilir
        cizgi.bind("<Configure>", lambda olay: self._draw_cizgi(cizgi, olay.width))

    def _draw_cizgi(self, cizgi: tk.Canvas, genislik: int):
        cizgi.delete("all")
        cizgi.create_line(0, 6, genislik, 6, fill=RENK["yazi"], dash=(4, 3))

    def _clear_govde(self):
        for parca in self.govde.winfo_children():
            parca.destroy()


# ================================================================ rezervasyon kartı

class RezervasyonKarti(tk.Frame):
    """Bir rezervasyonun tüm bilgilerini etiket/değer satırları olarak gösteren kart."""

    def __init__(self, parent):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"], padx=BOSLUK["l"],
                         pady=BOSLUK["m"])

    def show(self, rez):
        """Rezervasyon nesnesinin bilgilerini kartta gösterir."""
        for parca in self.winfo_children():
            parca.destroy()
        ust = tk.Frame(self, bg=RENK["yuzey"])
        ust.pack(fill="x", pady=(0, BOSLUK["s"]))
        tk.Label(ust, text=rez.rez_no, font=FONT["rakam_buyuk"], fg=RENK["yazi"],
                 bg=RENK["yuzey"]).pack(side="left")
        durum_rengi = RENK["ok"] if rez.is_aktif() else RENK["hata"]
        tk.Label(ust, text=utils.tr_upper(rez.durum), font=FONT["etiket"], fg=RENK["yuzey"],
                 bg=durum_rengi, padx=10, pady=3).pack(side="right")

        satirlar = [
            ("MÜŞTERİ", rez.musteri.get_tam_ad()),
            ("TELEFON", rez.musteri.telefon),
            ("ODA", rez.oda_no + " · " + rez.oda_tipi),
            ("KİŞİ", str(rez.kisi_sayisi)),
            ("GİRİŞ", utils.format_tarih(rez.giris)),
            ("ÇIKIŞ", utils.format_tarih(rez.cikis)),
            ("GECE", str(rez.get_gece_sayisi())),
            ("GECELİK", utils.format_para(rez.gecelik_fiyat)),
            ("TOPLAM ÜCRET", utils.format_para(rez.toplam_ucret)),
            ("OLUŞTURULMA", utils.format_tarih(rez.olusturma_tarihi)),
        ]
        izgara = tk.Frame(self, bg=RENK["yuzey"])
        izgara.pack(fill="x")
        for sira, satir in enumerate(satirlar):
            etiket, deger = satir
            satir_no = sira // 2
            sutun_no = (sira % 2) * 2
            tk.Label(izgara, text=etiket, font=FONT["etiket"], fg=RENK["soluk"],
                     bg=RENK["yuzey"]).grid(row=satir_no, column=sutun_no, sticky="w",
                                            padx=(0, BOSLUK["s"]), pady=3)
            tk.Label(izgara, text=deger, font=FONT["rakam"], fg=RENK["yazi"],
                     bg=RENK["yuzey"]).grid(row=satir_no, column=sutun_no + 1, sticky="w",
                                            padx=(0, BOSLUK["xl"]), pady=3)


# ================================================================ doluluk tahtası

class OccupancyBoard(tk.Canvas):
    """
    Satırlar odalar, sütunlar günler. Aktif rezervasyonlar oda tipine göre renkli çubuklarla
    çizilir; bugün kırmızı dikey çizgiyle gösterilir. Oda çoksa satırlar küçülür, yine
    sığmazsa fare tekerleğiyle dikey kaydırılır.
    """

    SOL_BOSLUK = 56        # oda numaraları için
    UST_BOSLUK = 26        # gün numaraları için
    ALT_BOSLUK = 44        # 'bugün' yazısı ve lejant için
    MIN_SATIR = 15
    MAX_SATIR = 26

    def __init__(self, parent, **ayarlar):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"], **ayarlar)
        self.son_cizim = None
        self.bind("<Configure>", lambda olay: self._redraw())
        self.bind("<MouseWheel>", self._on_tekerlek)          # Windows / macOS
        self.bind("<Button-4>", lambda olay: self.yview_scroll(-1, "units"))   # Linux
        self.bind("<Button-5>", lambda olay: self.yview_scroll(1, "units"))

    def draw(self, baslangic_tarihi: date, gun_sayisi: int, odalar: list, rezervasyonlar: list):
        """Tahtayı verilen başlangıç tarihinden itibaren gun_sayisi gün için çizer."""
        self.son_cizim = (baslangic_tarihi, gun_sayisi, odalar, rezervasyonlar)
        self._redraw()

    def _redraw(self):
        """Son verilerle tahtayı baştan çizer (pencere boyutu değişince de çağrılır)."""
        self.delete("all")
        if self.son_cizim is None:
            return
        baslangic, gun_sayisi, odalar, rezervasyonlar = self.son_cizim
        genislik = max(self.winfo_width(), 300)
        yukseklik = max(self.winfo_height(), 150)
        gun_genislik = (genislik - self.SOL_BOSLUK - BOSLUK["m"]) / gun_sayisi
        satir = self._calc_satir_yuksekligi(yukseklik, len(odalar))
        olcu = {"gun": gun_genislik, "satir": satir, "baslangic": baslangic,
                "gun_sayisi": gun_sayisi}

        self._draw_gunler(olcu, len(odalar))
        satir_sirasi = {}
        for sira, oda in enumerate(odalar):
            satir_sirasi[oda.oda_no] = sira
            self._draw_oda_satiri(olcu, sira, oda.oda_no, genislik)
        for rez in rezervasyonlar:
            if rez.is_aktif() and rez.oda_no in satir_sirasi:
                self._draw_cubuk(olcu, satir_sirasi[rez.oda_no], rez)
        alt = self.UST_BOSLUK + satir * len(odalar)
        self._draw_bugun(olcu, alt)
        self._draw_lejant(alt + 22)
        self.configure(scrollregion=(0, 0, genislik, alt + self.ALT_BOSLUK))

    def _calc_satir_yuksekligi(self, yukseklik: int, oda_sayisi: int) -> float:
        """Odalar sığacak şekilde satır yüksekliği: MIN_SATIR ile MAX_SATIR arasında."""
        if oda_sayisi == 0:
            return self.MAX_SATIR
        kullanilabilir = yukseklik - self.UST_BOSLUK - self.ALT_BOSLUK
        return max(self.MIN_SATIR, min(self.MAX_SATIR, kullanilabilir / oda_sayisi))

    def _get_x(self, olcu: dict, tarih: date) -> float:
        """Bir tarihin tahtadaki yatay konumu."""
        fark = (tarih - olcu["baslangic"]).days
        return self.SOL_BOSLUK + fark * olcu["gun"]

    def _draw_gunler(self, olcu: dict, oda_sayisi: int):
        """Üstte gün numaraları ve zebra sütunlar."""
        alt = self.UST_BOSLUK + olcu["satir"] * oda_sayisi
        for i in range(olcu["gun_sayisi"]):
            gun = olcu["baslangic"] + timedelta(days=i)
            x = self._get_x(olcu, gun)
            if i % 2 == 1:
                self.create_rectangle(x, self.UST_BOSLUK, x + olcu["gun"], alt,
                                      fill=RENK["admin_zebra"], outline="")
            self.create_text(x + olcu["gun"] / 2, self.UST_BOSLUK / 2,
                             text=gun.strftime("%d"), font=FONT["kucuk"], fill=RENK["soluk"])

    def _draw_oda_satiri(self, olcu: dict, sira: int, oda_no: str, genislik: int):
        """Solda oda numarası ve satırın alt çizgisi."""
        ust = self.UST_BOSLUK + sira * olcu["satir"]
        self.create_text(BOSLUK["s"], ust + olcu["satir"] / 2, text=oda_no, anchor="w",
                         font=FONT["rakam_kalin"] if olcu["satir"] > 18 else FONT["rakam"],
                         fill=RENK["yazi"])
        self.create_line(self.SOL_BOSLUK, ust + olcu["satir"], genislik - BOSLUK["m"],
                         ust + olcu["satir"], fill=RENK["cizgi"])

    def _draw_cubuk(self, olcu: dict, sira: int, rez):
        """Rezervasyonu görünen aralığa kırpılmış dikdörtgen çubuk olarak çizer."""
        bitis = olcu["baslangic"] + timedelta(days=olcu["gun_sayisi"])
        if rez.cikis <= olcu["baslangic"] or rez.giris >= bitis:
            return                                  # görünen aralığın dışında
        x1 = self._get_x(olcu, max(rez.giris, olcu["baslangic"]))
        x2 = self._get_x(olcu, min(rez.cikis, bitis))
        ust = self.UST_BOSLUK + sira * olcu["satir"]
        bosluk = max(2, olcu["satir"] * 0.18)
        self.create_rectangle(x1 + 2, ust + bosluk, x2 - 2, ust + olcu["satir"] - bosluk,
                              fill=self._get_tip_rengi(rez.oda_tipi), outline="")

    def _draw_bugun(self, olcu: dict, alt: float):
        """Bugün görünen aralıktaysa kırmızı dikey çizgi."""
        bugun = utils.get_bugun()
        fark = (bugun - olcu["baslangic"]).days
        if fark < 0 or fark >= olcu["gun_sayisi"]:
            return
        x = self._get_x(olcu, bugun) + olcu["gun"] / 2
        self.create_line(x, self.UST_BOSLUK - 4, x, alt, fill=RENK["hata"], width=2)
        self.create_text(x, alt + 10, text="bugün", font=FONT["kucuk"], fill=RENK["hata"])

    def _draw_lejant(self, y: float):
        """Oda tipi renklerinin açıklaması."""
        x = self.SOL_BOSLUK + 60
        for sira, tip in enumerate(config.ODA_TIPLERI):
            self.create_rectangle(x, y + 4, x + 14, y + 14, fill=RENK["tahta"][sira], outline="")
            self.create_text(x + 20, y + 9, text=tip, anchor="w", font=FONT["kucuk"],
                             fill=RENK["soluk"])
            x += 130

    def _get_tip_rengi(self, tip: str) -> str:
        if tip in config.ODA_TIPLERI:
            return RENK["tahta"][config.ODA_TIPLERI.index(tip)]
        return RENK["soluk"]

    def _on_tekerlek(self, olay):
        self.yview_scroll(int(-olay.delta / 120), "units")


# ================================================================ yan menü

class SideNav(tk.Frame):
    """Yönetici panelinin koyu petrol yan menüsü. Aktif öğede 3px mercan sol şerit."""

    def __init__(self, parent, ogeler: list, command, on_cikis):
        super().__init__(parent, bg=RENK["petrol"], width=200)
        self.pack_propagate(False)
        self.command = command
        self.ogeler = {}
        self.aktif = None
        self._build_logo()
        for isim in ogeler:
            self.ogeler[isim] = self._build_oge(isim)
        cikis = tk.Label(self, text="Çıkış yap", font=FONT["metin"], fg=RENK["menu_yazi"],
                         bg=RENK["petrol"], anchor="w", padx=BOSLUK["l"], pady=BOSLUK["s"],
                         cursor="hand2")
        cikis.pack(side="bottom", fill="x", pady=(0, BOSLUK["m"]))
        cikis.bind("<Button-1>", lambda olay: on_cikis())
        cikis.bind("<Enter>", lambda olay: cikis.configure(fg=RENK["yuzey"]))
        cikis.bind("<Leave>", lambda olay: cikis.configure(fg=RENK["menu_yazi"]))

    def _build_logo(self):
        logo = tk.Frame(self, bg=RENK["petrol"], padx=BOSLUK["l"], pady=BOSLUK["l"])
        logo.pack(fill="x")
        tk.Label(logo, text=utils.tr_upper(config.OTEL_ADI), font=FONT["logo_kucuk"],
                 fg=RENK["yuzey"], bg=RENK["petrol"]).pack(anchor="w")
        tk.Label(logo, text="yönetim", font=FONT["kucuk"], fg=RENK["mercan"],
                 bg=RENK["petrol"]).pack(anchor="w")

    def _build_oge(self, isim: str) -> dict:
        """Tek menü öğesi: solda şerit + yazı. Tıklanınca command(isim) çağrılır."""
        satir = tk.Frame(self, bg=RENK["petrol"], cursor="hand2")
        satir.pack(fill="x")
        serit = tk.Frame(satir, bg=RENK["petrol"], width=3)
        serit.pack(side="left", fill="y")
        yazi = tk.Label(satir, text=isim, font=FONT["metin"], fg=RENK["menu_yazi"],
                        bg=RENK["petrol"], anchor="w", padx=BOSLUK["l"] - 3, pady=11)
        yazi.pack(side="left", fill="x", expand=True)
        for parca in (satir, yazi):
            parca.bind("<Button-1>", lambda olay: self.command(isim))
            parca.bind("<Enter>", lambda olay: self._set_hover(isim, True))
            parca.bind("<Leave>", lambda olay: self._set_hover(isim, False))
        return {"satir": satir, "serit": serit, "yazi": yazi}

    def set_active(self, isim: str):
        """Seçili öğeyi vurgular, öncekinin vurgusunu kaldırır."""
        self.aktif = isim
        for oge_adi in self.ogeler:
            self._paint(oge_adi, oge_adi == isim, False)

    def _set_hover(self, isim: str, ustunde: bool):
        self._paint(isim, isim == self.aktif, ustunde)

    def _paint(self, isim: str, aktif: bool, ustunde: bool):
        oge = self.ogeler[isim]
        if aktif:
            zemin, yazi_rengi, serit = RENK["petrol_aktif"], RENK["yuzey"], RENK["mercan"]
        elif ustunde:
            zemin, yazi_rengi, serit = RENK["petrol_aktif"], RENK["menu_yazi"], RENK["petrol_aktif"]
        else:
            zemin, yazi_rengi, serit = RENK["petrol"], RENK["menu_yazi"], RENK["petrol"]
        oge["satir"].configure(bg=zemin)
        oge["yazi"].configure(bg=zemin, fg=yazi_rengi,
                              font=FONT["metin_kalin"] if aktif else FONT["metin"])
        oge["serit"].configure(bg=serit)


# ================================================================ sekme çubuğu

class TabBar(tk.Frame):
    """Müşteri panelindeki sekmeler: yazı + seçili sekmenin altında mercan çizgi."""

    def __init__(self, parent, sekmeler: list, command):
        super().__init__(parent, bg=parent["bg"])
        self.command = command
        self.sekmeler = {}
        for isim in sekmeler:
            kutu = tk.Frame(self, bg=self["bg"], cursor="hand2")
            kutu.pack(side="left", padx=(0, BOSLUK["l"]))
            yazi = tk.Label(kutu, text=isim, font=FONT["metin"], fg=RENK["soluk"],
                            bg=self["bg"], pady=6)
            yazi.pack()
            cizgi = tk.Frame(kutu, bg=self["bg"], height=3)
            cizgi.pack(fill="x")
            for parca in (kutu, yazi):
                parca.bind("<Button-1>", lambda olay, ad=isim: self.command(ad))
            self.sekmeler[isim] = (yazi, cizgi)

    def set_active(self, isim: str):
        """Seçili sekmeyi koyu yazı ve mercan alt çizgiyle gösterir."""
        for ad in self.sekmeler:
            yazi, cizgi = self.sekmeler[ad]
            if ad == isim:
                yazi.configure(fg=RENK["yazi"], font=FONT["metin_kalin"])
                cizgi.configure(bg=RENK["mercan"])
            else:
                yazi.configure(fg=RENK["soluk"], font=FONT["metin"])
                cizgi.configure(bg=self["bg"])


# ================================================================ modal pencere

class ModalPencere(tk.Toplevel):
    """
    Detay / düzenleme / başarı pencerelerinin ortak sınıfı.
    transient + grab_set ile modaldır: açıkken arkadaki pencereye tıklanamaz.
    Aynı anda tek pencere açık olur (acik değişkeni).
    """

    acik = None

    def __init__(self, parent, baslik: str):
        super().__init__(parent, bg=RENK["zemin"], padx=BOSLUK["l"], pady=BOSLUK["l"])
        ModalPencere.acik = self
        self.title(baslik)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda olay: self.destroy())

    def show_modal(self):
        """İçerik kurulduktan sonra çağrılır: pencereyi ortalar ve odağı kilitler."""
        self.update_idletasks()
        ana = self.master.winfo_toplevel()
        x = ana.winfo_rootx() + (ana.winfo_width() - self.winfo_reqwidth()) // 2
        y = ana.winfo_rooty() + (ana.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry("+" + str(max(x, 0)) + "+" + str(max(y, 0)))
        self.wait_visibility()
        self.grab_set()
        self.focus_set()

    def destroy(self):
        """Pencere kapanınca 'açık pencere' kaydı temizlenir."""
        if ModalPencere.acik is self:
            ModalPencere.acik = None
        super().destroy()


def check_modal_acik() -> bool:
    """Zaten açık bir modal pencere varsa onu öne getirir ve True döndürür."""
    pencere = ModalPencere.acik
    if pencere is not None and pencere.winfo_exists():
        pencere.lift()
        pencere.focus_set()
        return True
    return False


# ================================================================ resim alanı

class ResimAlani(tk.Canvas):
    """
    Oda resmini gösteren tuval. Boyutu değiştikçe resmi yeniden kırpıp çizer;
    böylece pencere büyüyüp küçülünce resim hep alanı doldurur.
    """

    def __init__(self, parent, yukseklik: int):
        super().__init__(parent, height=yukseklik, bg=RENK["kum"], highlightthickness=0)
        self.dosya_adi = None
        self.foto = None            # referans tutulmazsa Python resmi bellekten siler
        self.bind("<Configure>", lambda olay: self._redraw())

    def set_resim(self, dosya_adi: str):
        """Gösterilecek resmi değiştirir (config.ODA_TIPI_BILGI içindeki dosya adı)."""
        self.dosya_adi = dosya_adi
        self._redraw()

    def _redraw(self):
        genislik, yukseklik = self.winfo_width(), self.winfo_height()
        if self.dosya_adi is None or genislik < 2 or yukseklik < 2:
            return
        self.foto = build_foto(self.dosya_adi, genislik, yukseklik)
        self.delete("all")
        self.create_image(0, 0, image=self.foto, anchor="nw")


# ================================================================ oda tipi kartı

class Ipucu:
    """
    Fare bir parçanın üzerinde biraz bekleyince altında küçük bir yazı balonu gösterir
    (ikonların ne anlama geldiğini söylemek için). Fare çıkınca balon kapanır.
    """

    BEKLEME_MS = 300

    def __init__(self, parca, metin: str):
        self.parca = parca
        self.metin = metin
        self.balon = None                # açık balon penceresi (Toplevel)
        self.kimlik = None               # bekleyen after() kimliği
        # add="+": parçanın başka Enter/Leave bağlantıları (kart vurgusu gibi) silinmesin
        parca.bind("<Enter>", lambda olay: self._planla(), add="+")
        parca.bind("<Leave>", lambda olay: self._kapat(), add="+")
        parca.bind("<Button-1>", lambda olay: self._kapat(), add="+")

    def _planla(self):
        self.kimlik = self.parca.after(self.BEKLEME_MS, self._goster)

    def _goster(self):
        self.kimlik = None
        self.balon = tk.Toplevel(self.parca)
        self.balon.overrideredirect(True)          # başlık çubuğu ve kenarlık olmasın
        tk.Label(self.balon, text=self.metin, font=FONT["kucuk"], fg=RENK["yuzey"],
                 bg=RENK["yazi"], padx=8, pady=3).pack()
        self.balon.update_idletasks()
        genislik = self.balon.winfo_reqwidth()
        yukseklik = self.balon.winfo_reqheight()
        ana = self.parca.winfo_toplevel()
        sag_sinir = ana.winfo_rootx() + ana.winfo_width() - 8
        alt_sinir = ana.winfo_rooty() + ana.winfo_height() - 8
        x = self.parca.winfo_rootx()
        if x + genislik > sag_sinir:
            x = self.parca.winfo_rootx() + self.parca.winfo_width() - genislik
        y = self.parca.winfo_rooty() + self.parca.winfo_height() + 4
        if y + yukseklik > alt_sinir:
            y = self.parca.winfo_rooty() - yukseklik - 6
        self.balon.geometry("+" + str(max(x, 0)) + "+" + str(max(y, 0)))

    def _kapat(self):
        if self.kimlik is not None:
            self.parca.after_cancel(self.kimlik)
            self.kimlik = None
        if self.balon is not None:
            self.balon.destroy()
            self.balon = None


class OzellikIkonlari(tk.Frame):
    """
    Oda özelliklerini ikonlarla gösterir (Wi-Fi, klima, mini bar...). İki biçimi var:
    - etiketsiz (galeri kartı): ikonlar yan yana, ad üzerine gelince balonla görünür;
      en_fazla verilirse fazlası "+N" olur.
    - etiketli (açılan kart): her ikonun altında adı yazar; sığmayanlar alt satıra geçer.
    set_etiketli() ile biçim sonradan değiştirilebilir (yer daralınca adlar kaldırılır).
    """

    HUCRE_GENISLIGI = 88             # etiketli biçimde bir ikon + adının kapladığı genişlik

    def __init__(self, parent, boyut: int, en_fazla: int = 0, etiketli: bool = False):
        super().__init__(parent, bg=parent["bg"])
        self.boyut = boyut
        self.aralik = boyut // 2         # ikonlar arası boşluk ikon boyuyla orantılı
        self.en_fazla = en_fazla
        self.etiketli = etiketli
        self.fotolar = []                # PhotoImage referansları (silinmesinler diye)
        self.liste = []                  # gösterilen özellik anahtarları
        self.hucreler = []               # etiketli biçimde ikon + ad çerçeveleri
        self.sutun_sayisi = 0
        self.bind("<Configure>", lambda olay: self._yerlestir(olay.width))

    def set_etiketli(self, etiketli: bool):
        """Adların ikonların altında yazılıp yazılmayacağını değiştirir ve yeniden çizer."""
        if etiketli != self.etiketli:
            self.etiketli = etiketli
            self.set_ozellikler(self.liste)

    def set_ozellikler(self, ozellikler: list):
        """Verilen özellik anahtarlarının ikonlarını çizer (config.OZELLIK_ADLARI)."""
        self.liste = ozellikler
        for parca in self.winfo_children():
            parca.destroy()
        self.fotolar = []
        self.hucreler = []
        if self.etiketli:
            for ozellik in ozellikler:
                self.hucreler.append(self._build_hucre(ozellik))
            self.sutun_sayisi = 0
            self._yerlestir(self.winfo_width())
            return
        gosterilen = ozellikler
        if self.en_fazla > 0 and len(ozellikler) > self.en_fazla:
            gosterilen = ozellikler[:self.en_fazla]
        for ozellik in gosterilen:
            ikon = tk.Label(self, image=self._get_foto(ozellik), bg=self["bg"], bd=0)
            ikon.pack(side="left", padx=(0, self.aralik))
            Ipucu(ikon, config.OZELLIK_ADLARI[ozellik])
        self._add_kalanlar(ozellikler[len(gosterilen):])

    def _get_foto(self, ozellik: str):
        foto = build_ikon(ozellik, self.boyut)
        self.fotolar.append(foto)
        return foto

    def _add_kalanlar(self, kalanlar: list):
        """Sığmayan özellikler için "+N" yazısı; üzerine gelince adları görünür."""
        if len(kalanlar) == 0:
            return
        arti = tk.Label(self, text="+" + str(len(kalanlar)), font=FONT["etiket"],
                        fg=RENK["soluk"], bg=self["bg"])
        arti.pack(side="left")
        adlar = []
        for ozellik in kalanlar:
            adlar.append(config.OZELLIK_ADLARI[ozellik])
        Ipucu(arti, ", ".join(adlar))

    def _build_hucre(self, ozellik: str) -> tk.Frame:
        """Etiketli biçim: ikon ve altında KÜÇÜK BÜYÜK HARFLE adı."""
        hucre = tk.Frame(self, bg=self["bg"])
        tk.Label(hucre, image=self._get_foto(ozellik), bg=self["bg"], bd=0).pack()
        tk.Label(hucre, text=utils.tr_upper(config.OZELLIK_ADLARI[ozellik]),
                 font=FONT["etiket"], fg=RENK["yazi"], bg=self["bg"], justify="center",
                 wraplength=self.HUCRE_GENISLIGI - 10).pack(pady=(3, 0))
        return hucre

    def _yerlestir(self, genislik: int):
        """Etiketli hücreleri genişliğe sığacak kadar sütuna dizer, kalanı alt satıra geçer."""
        sutun = max(1, genislik // self.HUCRE_GENISLIGI)
        if not self.etiketli or sutun == self.sutun_sayisi:
            return                       # sütun sayısı değişmedi, yeniden dizmeye gerek yok
        self.sutun_sayisi = sutun
        for i in range(len(self.hucreler)):
            ust_bosluk = 0
            if i >= sutun:
                ust_bosluk = BOSLUK["xs"]        # ikinci satırdan itibaren araya boşluk
            self.hucreler[i].grid(row=i // sutun, column=i % sutun, sticky="n",
                                  pady=(ust_bosluk, 0))
        for i in range(sutun):
            self.columnconfigure(i, minsize=self.HUCRE_GENISLIGI)


class TipKarti(tk.Frame):
    """Müşteri galerisindeki oda tipi kartı: resim, tip adı, özellik ikonları ve fiyat."""

    IKON_BOYUTU = 20

    RESIM_YUKSEKLIGI = 190

    def __init__(self, parent, tip: str, on_click):
        super().__init__(parent, bg=RENK["yuzey"], highlightthickness=1,
                         highlightbackground=RENK["cizgi"], cursor="hand2")
        bilgi = config.ODA_TIPI_BILGI[tip]
        self.resim = ResimAlani(self, self.RESIM_YUKSEKLIGI)
        self.resim.pack(fill="x")
        self.resim.set_resim(bilgi["resim"])
        ic = tk.Frame(self, bg=RENK["yuzey"], padx=BOSLUK["m"] + 4, pady=BOSLUK["m"])
        ic.pack(fill="both", expand=True)
        self.ust_yazi = tk.Label(ic, text="", font=FONT["etiket"], fg=RENK["mercan"],
                                 bg=RENK["yuzey"])
        self.ust_yazi.pack(anchor="w")
        tk.Label(ic, text=tip, font=(FONT["baslik"][0], 19), fg=RENK["yazi"],
                 bg=RENK["yuzey"]).pack(anchor="w", pady=(2, 4))
        ikonlar = OzellikIkonlari(ic, self.IKON_BOYUTU, config.GALERI_IKON_SAYISI)
        ikonlar.set_ozellikler(bilgi["ozellikler"])
        ikonlar.pack(anchor="w", pady=(4, 0))
        alt = tk.Frame(ic, bg=RENK["yuzey"])
        alt.pack(side="bottom", fill="x", pady=(BOSLUK["s"], 0))
        self.fiyat_yazisi = tk.Label(alt, text="", font=FONT["rakam_kalin"], fg=RENK["yazi"],
                                     bg=RENK["yuzey"])
        self.fiyat_yazisi.pack(side="left")
        self.eylem = tk.Label(alt, text="İncele ve ayırt  ›", font=FONT["metin_kalin"],
                              fg=RENK["mercan"], bg=RENK["yuzey"])
        self.eylem.pack(side="right")
        self._bind_hepsi(self, tip, on_click)

    def _bind_hepsi(self, parca, tip: str, on_click):
        """Kartın her parçası tıklanabilir olsun ve üzerine gelince kart vurgulansın."""
        # add="+": ikonların yazı balonu bağlantıları da korunur
        parca.bind("<Button-1>", lambda olay: on_click(tip), add="+")
        parca.bind("<Enter>", lambda olay: self.configure(highlightbackground=RENK["mercan"]),
                   add="+")
        parca.bind("<Leave>", lambda olay: self.configure(highlightbackground=RENK["cizgi"]),
                   add="+")
        for cocuk in parca.winfo_children():
            self._bind_hepsi(cocuk, tip, on_click)

    def set_bilgi(self, ozet: dict):
        """Servisten gelen tip özetiyle oda sayısı, kapasite ve fiyatı yazar."""
        if ozet["oda_sayisi"] == 0:
            self.ust_yazi.configure(text="ŞU AN BU TİPTE ODA YOK")
            self.fiyat_yazisi.configure(text="—")
            return
        self.ust_yazi.configure(text=str(ozet["kapasite"]) + " KİŞİLİK · "
                                + str(ozet["oda_sayisi"]) + " ODA")
        self.fiyat_yazisi.configure(text=utils.format_para(ozet["en_dusuk_fiyat"]) + "'den")


# ================================================================ oda seçici

class OdaSecici(tk.Frame):
    """
    Bir tipteki odaları kutucuklar hâlinde gösterir. Müsait kutucuklar tıklanabilir,
    dolu olanlar soluk ve pasiftir. on_select(oda_no) tıklanınca çağrılır.
    Bir satıra kaç kutucuk sığacağı alanın genişliğine göre hesaplanır.
    """

    CIP_GENISLIGI = 92          # en geniş hâli
    MIN_CIP = 68                # dar pencerede inebileceği en küçük genişlik
    CIP_ARASI = BOSLUK["xs"]
    DURUM_RENKLERI = {"Müsait": RENK["ok"], "Dolu": RENK["hata"]}
    # Kutucuğa sığsın diye kısa yazılan durumlar
    KISA_DURUMLAR = {"Kapasite yetersiz": "Sığmıyor"}

    def __init__(self, parent, on_select):
        super().__init__(parent, bg=parent["bg"])
        self.on_select = on_select
        self.cipler = {}
        self.sira = []              # kutucukların ekrandaki sırası (oda numaraları)
        self.secili = None
        self.sutun_sayisi = 0
        self.cip_genisligi = 0
        parent.bind("<Configure>", lambda olay: self._yerlestir(olay.width), add="+")

    def set_odalar(self, odalar: list):
        """odalar: [{"oda_no", "fiyat", "durum", "secilebilir"}, ...]"""
        for parca in self.winfo_children():
            parca.destroy()
        self.cipler = {}
        self.sira = []
        self.secili = None
        if len(odalar) == 0:
            tk.Label(self, text="Bu tipte oda bulunmuyor.", font=FONT["metin"],
                     fg=RENK["soluk"], bg=self["bg"]).grid(row=0, column=0, sticky="w")
            return
        for veri in odalar:
            self._build_cip(veri)
            self.sira.append(veri["oda_no"])
        self.sutun_sayisi = 0                       # yeniden yerleşsin
        self.cip_genisligi = 0
        self._yerlestir(self.master.winfo_width())

    def _yerlestir(self, genislik: int):
        """
        Kutucukları mümkünse tek satıra dizer: sığmazlarsa önce daralır (en az MIN_CIP),
        yine sığmazlarsa alt satıra geçer.
        """
        if len(self.sira) == 0 or genislik < 2:
            return
        pay = genislik // len(self.sira) - self.CIP_ARASI    # tek satırda kutucuk başına yer
        if pay >= self.MIN_CIP:
            sutun = len(self.sira)
            cip_genisligi = min(self.CIP_GENISLIGI, pay)
        else:
            sutun = max(1, genislik // (self.MIN_CIP + self.CIP_ARASI))
            cip_genisligi = self.MIN_CIP
        if (sutun, cip_genisligi) == (self.sutun_sayisi, self.cip_genisligi):
            return                                  # değişiklik yok, boşuna dizme
        self.sutun_sayisi = sutun
        self.cip_genisligi = cip_genisligi
        for sira, oda_no in enumerate(self.sira):
            cip = self.cipler[oda_no]["cip"]
            cip.configure(width=cip_genisligi)
            cip.grid(row=sira // sutun, column=sira % sutun, padx=(0, self.CIP_ARASI),
                     pady=(0, self.CIP_ARASI), sticky="w")

    def _build_cip(self, veri: dict):
        """Tek oda kutucuğu: oda no, gecelik fiyat ve durum."""
        zemin = RENK["yuzey"] if veri["secilebilir"] else RENK["zebra"]
        cip = tk.Frame(self, bg=zemin, highlightthickness=1, highlightbackground=RENK["kum"],
                       padx=6, pady=6, width=self.CIP_GENISLIGI, height=68)
        cip.pack_propagate(False)
        no_yazisi = tk.Label(cip, text=veri["oda_no"], font=FONT["rakam_kalin"],
                             fg=RENK["yazi"] if veri["secilebilir"] else RENK["soluk"], bg=zemin)
        fiyat_yazisi = tk.Label(cip, text=veri["fiyat"], font=FONT["kucuk"],
                                fg=RENK["soluk"], bg=zemin)
        durum = self.KISA_DURUMLAR.get(veri["durum"], veri["durum"])
        durum_yazisi = tk.Label(cip, text=utils.tr_upper(durum), font=FONT["etiket"],
                                fg=self.DURUM_RENKLERI.get(veri["durum"], RENK["soluk"]),
                                bg=zemin)
        for yazi in (no_yazisi, fiyat_yazisi, durum_yazisi):
            yazi.pack(anchor="w")
        self.cipler[veri["oda_no"]] = {"cip": cip, "yazilar": [no_yazisi, fiyat_yazisi,
                                                               durum_yazisi], "veri": veri}
        if veri["secilebilir"]:
            for parca in [cip, no_yazisi, fiyat_yazisi, durum_yazisi]:
                parca.configure(cursor="hand2")
                parca.bind("<Button-1>", lambda olay, no=veri["oda_no"]: self.on_select(no))
                parca.bind("<Enter>", lambda olay, c=cip: c.configure(
                    highlightbackground=RENK["mercan"]))
                parca.bind("<Leave>", lambda olay, c=cip: c.configure(
                    highlightbackground=RENK["kum"]))

    def set_selected(self, oda_no):
        """Seçili kutucuğu mercan renge boyar, öncekini eski hâline döndürür."""
        self.secili = oda_no
        for no in self.cipler:
            kayit = self.cipler[no]
            if not kayit["veri"]["secilebilir"]:
                continue
            secili = (no == oda_no)
            zemin = RENK["mercan"] if secili else RENK["yuzey"]
            kayit["cip"].configure(bg=zemin)
            renkler = [RENK["yuzey"], RENK["yuzey"], RENK["yuzey"]] if secili else [
                RENK["yazi"], RENK["soluk"], RENK["ok"]]
            for yazi, renk in zip(kayit["yazilar"], renkler):
                yazi.configure(bg=zemin, fg=renk)


# ================================================================ büyüme efekti

def get_kutu(parca, referans) -> tuple:
    """Bir widget'ın referans widget'a göre konumu ve boyutu: (x, y, genişlik, yükseklik)."""
    return (parca.winfo_rootx() - referans.winfo_rootx(),
            parca.winfo_rooty() - referans.winfo_rooty(),
            parca.winfo_width(), parca.winfo_height())


class BuyumeEfekti:
    """
    Kart resmini bir kutudan diğerine kayarak büyütür (ya da küçültür).
    Resim parent üzerine place() ile yerleştirilir; her adımda konumu ve boyutu
    biraz değişir. Bitince on_bitis() çağrılır ve geçici resim silinir.
    """

    ADIM_SAYISI = 12
    ARALIK_MS = 15

    def __init__(self, parent, dosya_adi: str, baslangic: tuple, bitis: tuple, on_bitis):
        self.baslangic = baslangic
        self.bitis = bitis
        self.on_bitis = on_bitis
        self.alan = ResimAlani(parent, 1)
        self.alan.set_resim(dosya_adi)
        self._adim(0)

    def _adim(self, sira: int):
        # Yumuşak yavaşlama (ease-out): başta hızlı, sona doğru yavaş
        t = sira / self.ADIM_SAYISI
        oran = 1 - (1 - t) ** 3
        kutu = []
        for bas, son in zip(self.baslangic, self.bitis):
            kutu.append(int(bas + (son - bas) * oran))
        self.alan.place(x=kutu[0], y=kutu[1], width=max(kutu[2], 2), height=max(kutu[3], 2))
        # Canvas'ın kendi lift() metodu çizimleri öne alır; widget'ı öne almak için
        # Misc.tkraise doğrudan çağrılır
        tk.Misc.tkraise(self.alan)
        if sira < self.ADIM_SAYISI:
            self.alan.after(self.ARALIK_MS, self._adim, sira + 1)
        else:
            self.alan.after(self.ARALIK_MS, self._bitir)

    def _bitir(self):
        self.on_bitis()
        self.alan.destroy()
