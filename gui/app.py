"""
OtelApp: uygulamanın tek Tk penceresi. Sayfalar bir kez oluşturulur ve üst üste durur;
show_page() istenen sayfayı tkraise() ile en üste çıkarır. Yönetici oturumu burada tutulur.
"""

import tkinter as tk
import traceback
from tkinter import messagebox

import config
from gui.theme import RENK, apply_theme
from gui.widgets import close_takvimler
from gui.home import HomePage
from gui.customer import CustomerPage
from gui.gallery import GalleryPage
from gui.admin_login import AdminLoginPage
from gui.admin import AdminPage


class OtelApp(tk.Tk):
    """Ana pencere ve sayfa yöneticisi."""

    def __init__(self, otel):
        super().__init__()
        # Linux'ta Tk her yazı kutusu için klavye giriş servisiyle (XIM / ibus) haberleşir;
        # servis yavaşsa açılış ve kart açma saniyelerce donar. Türkçe harfler klavye
        # düzeninden doğrudan geldiği için bu servise gerek yok, kapatılır.
        # (Windows ve macOS'ta bu ayarın etkisi yoktur.)
        self.tk.call("tk", "useinputmethods", False)
        self.otel = otel
        self.admin_girisli = False          # yönetici oturumu açık mı?
        self.title(config.OTEL_ADI + " Otel · Rezervasyon Sistemi")
        self.geometry(config.PENCERE_BOYUTU)
        self.minsize(config.PENCERE_MIN_GENISLIK, config.PENCERE_MIN_YUKSEKLIK)
        apply_theme(self)

        kap = tk.Frame(self, bg=RENK["zemin"])
        kap.pack(fill="both", expand=True)
        kap.rowconfigure(0, weight=1)
        kap.columnconfigure(0, weight=1)

        # Bütün sayfalar aynı hücreye (0,0) yerleşir; görünen, en üstte olandır
        self.sayfalar = {}
        self.aktif_sayfa = None          # öndeki sayfanın adı
        sayfa_siniflari = {"home": HomePage, "customer": CustomerPage,
                           "gallery": GalleryPage, "admin_login": AdminLoginPage,
                           "admin": AdminPage}
        for isim in sayfa_siniflari:
            sayfa = sayfa_siniflari[isim](kap, self)
            sayfa.grid(row=0, column=0, sticky="nsew")
            self.sayfalar[isim] = sayfa
        self.show_page("home")
        # Pencerenin herhangi bir yerine tıklanınca açık kalan takvimler kapanır
        self.bind_all("<Button-1>", self._on_tiklama, add="+")

    def _on_tiklama(self, olay):
        close_takvimler(olay.widget)

    def show_page(self, isim: str):
        """Sayfayı yeniler ve öne getirir. Oturum yoksa yönetici paneli yerine giriş açılır."""
        if isim == "admin" and not self.admin_girisli:
            isim = "admin_login"
        close_takvimler()
        if self.aktif_sayfa is not None and self.aktif_sayfa != isim:
            self.sayfalar[self.aktif_sayfa].on_hide()
        self.aktif_sayfa = isim
        sayfa = self.sayfalar[isim]
        sayfa.on_show()
        sayfa.tkraise()

    def login_admin(self):
        """Başarılı girişten sonra oturumu açar."""
        self.admin_girisli = True
        self.show_page("admin")

    def logout_admin(self):
        """Oturumu kapatır ve ana sayfaya döner."""
        self.admin_girisli = False
        self.show_page("home")

    def report_callback_exception(self, tur, hata, iz):
        """
        Bir buton/olay içinde beklenmeyen hata olursa Tk bunu çağırır.
        Program kapanmaz; kullanıcıya mesaj gösterilir, ayrıntı konsola yazılır.
        """
        traceback.print_exception(tur, hata, iz)
        messagebox.showerror("Beklenmeyen hata",
                             "İşlem tamamlanamadı: " + str(hata) + "\n\n"
                             "Veriler kaydedildiği son hâliyle duruyor.", parent=self)
