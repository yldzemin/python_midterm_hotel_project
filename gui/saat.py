"""
Müşteri panelinin başlığındaki dijital saat. Büyük saat:dakika, yanında mercan renkli
küçük saniye, altında gün ve tarih. Her saniye after() ile yenilenir; panel gizlenince durur.
Bu dosyada iş kuralı yoktur, sadece gösterim vardır.
"""

import tkinter as tk
from datetime import datetime

from backend import utils
from gui.theme import RENK, FONT


class DijitalSaat(tk.Frame):
    """Dijital saat: '14:35' + ':07', altında 'ÇARŞAMBA · 9 ARALIK 2026'."""

    def __init__(self, parent):
        super().__init__(parent, bg=parent["bg"])
        self.kimlik = None               # after() kimliği; durdurmak için
        ust = tk.Frame(self, bg=self["bg"])
        ust.pack()
        self.saat_dakika = tk.Label(ust, text="", font=(FONT["rakam"][0], 22, "bold"),
                                    fg=RENK["yazi"], bg=self["bg"], pady=0, bd=0)
        self.saat_dakika.pack(side="left")
        self.saniye = tk.Label(ust, text="", font=(FONT["rakam"][0], 13, "bold"),
                               fg=RENK["mercan"], bg=self["bg"], pady=0, bd=0)
        self.saniye.pack(side="left", anchor="s", pady=(0, 3))
        self.tarih = tk.Label(self, text="", font=FONT["etiket"], fg=RENK["soluk"],
                              bg=self["bg"], pady=0, bd=0)
        self.tarih.pack()
        self._show_zaman()

    def baslat(self):
        if self.kimlik is None:
            self._tik()

    def durdur(self):
        if self.kimlik is not None:
            self.after_cancel(self.kimlik)
            self.kimlik = None

    def _tik(self):
        """Saati yazar ve bir sonraki saniyenin başına yeni bir tur kurar."""
        simdi = self._show_zaman()
        # Saniyenin tam başında güncellensin diye kalan milisaniye kadar beklenir
        kalan_ms = 1000 - simdi.microsecond // 1000
        self.kimlik = self.after(kalan_ms, self._tik)

    def _show_zaman(self) -> datetime:
        simdi = datetime.now()
        self.saat_dakika.configure(text=simdi.strftime("%H:%M"))
        self.saniye.configure(text=simdi.strftime(":%S"))
        self.tarih.configure(text=utils.tr_upper(utils.format_uzun_tarih(simdi.date())))
        return simdi
