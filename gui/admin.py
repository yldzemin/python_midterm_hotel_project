"""
Yönetici paneli. Solda petrol yan menü (SideNav), sağda seçili bölüm.
Bölümler bir kez oluşturulur ve tkraise() ile değiştirilir; her gösterimde veri yenilenir.
"""

import tkinter as tk

from gui.base import BasePage
from gui.widgets import SideNav, close_takvimler
from gui.admin_sections import (OverviewSection, RoomsSection, ReservationsSection,
                                CustomersSection, OccupancySection, StatsSection)
from gui.theme import RENK

# Menüdeki sıra ve her öğenin bölüm sınıfı
BOLUMLER = {
    "Genel Bakış": OverviewSection,
    "Odalar": RoomsSection,
    "Rezervasyonlar": ReservationsSection,
    "Müşteriler": CustomersSection,
    "Doluluk": OccupancySection,
    "İstatistik": StatsSection,
}
ILK_BOLUM = "Genel Bakış"


class AdminPage(BasePage):
    """Yan menü + bölüm alanı."""

    def __init__(self, parent, app):
        super().__init__(parent, app, bg=RENK["admin_zemin"])
        self.aktif_bolum = ILK_BOLUM
        self.menu = SideNav(self, list(BOLUMLER.keys()), self.show_section, self.logout)
        self.menu.pack(side="left", fill="y")

        alan = tk.Frame(self, bg=RENK["admin_zemin"])
        alan.pack(side="left", fill="both", expand=True)
        alan.rowconfigure(0, weight=1)
        alan.columnconfigure(0, weight=1)
        self.bolumler = {}
        for isim in BOLUMLER:
            bolum = BOLUMLER[isim](alan, app)
            bolum.grid(row=0, column=0, sticky="nsew")
            self.bolumler[isim] = bolum

    def show_section(self, isim: str):
        """Menüde öğeyi işaretler, bölümün verisini yeniler ve öne getirir."""
        close_takvimler()
        self.aktif_bolum = isim
        self.menu.set_active(isim)
        self.bolumler[isim].on_show()
        self.bolumler[isim].tkraise()

    def logout(self):
        """Oturumu kapatır; bir sonraki girişte Genel Bakış açılır."""
        self.aktif_bolum = ILK_BOLUM
        self.app.logout_admin()

    def on_show(self):
        self.show_section(self.aktif_bolum)

