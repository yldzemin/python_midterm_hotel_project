"""
7.12.2026
Yönetici giriş ekranı. Solda panel ve otel adı, sağda kullanıcı adı ve şifre formu bulunuyor.
Kontrol servis katmanında (check_admin) yapılır; bu sayfa sadece sonucu gösterir.
"""

import tkinter as tk
from tkinter import ttk

import config
from backend import utils
from gui.base import BasePage
from gui.widgets import FormField
from gui.theme import RENK, FONT, BOSLUK


class AdminLoginPage(BasePage):
    """Bölünmüş ekran yönetici girişi."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.columnconfigure(0, weight=2, uniform="bolum")
        self.columnconfigure(1, weight=3, uniform="bolum")
        self.rowconfigure(0, weight=1)
        self._build_panel()
        self._build_form()

    def _build_panel(self):
        """Sol petrol panel."""
        panel = tk.Frame(self, bg=RENK["petrol"], padx=48, pady=56)
        panel.grid(row=0, column=0, sticky="nsew")
        tk.Label(panel, text=utils.tr_upper(config.OTEL_ADI), font=FONT["logo"], fg=RENK["yuzey"],
                 bg=RENK["petrol"]).pack(anchor="w")
        tk.Label(panel, text="yönetim", font=FONT["metin"], fg=RENK["mercan"],
                 bg=RENK["petrol"]).pack(anchor="w")
        tk.Label(panel, text="Bu bölüm yalnızca otel personeli içindir.",
                 font=FONT["metin"], fg=RENK["menu_yazi"], bg=RENK["petrol"]).pack(
            side="bottom", anchor="w")

    def _build_form(self):
        """Sağdaki giriş formu."""
        sag = tk.Frame(self, bg=RENK["zemin"], padx=72, pady=BOSLUK["xl"])
        sag.grid(row=0, column=1, sticky="nsew")
        self.build_link(sag, "‹ Ana Sayfa", self._go_home).pack(anchor="e")

        form = tk.Frame(sag, bg=RENK["zemin"])
        form.pack(anchor="w", pady=(90, 0))
        self.build_baslik(form, "Yönetici girişi",
                          "Devam etmek için kullanıcı adınızı ve şifrenizi girin.").pack(
            anchor="w", pady=(0, BOSLUK["l"]))
        self.kullanici = FormField(form, "Kullanıcı adı", genislik=32)
        self.kullanici.pack(anchor="w", fill="x", pady=(0, BOSLUK["m"]))
        self.sifre = FormField(form, "Şifre", genislik=32, gizli=True)
        self.sifre.pack(anchor="w", fill="x", pady=(0, BOSLUK["l"]))
        ttk.Button(form, text="Giriş yap", style="Accent.TButton",
                   command=self.check_giris).pack(anchor="w")

        # Enter tuşu iki alanda da giriş yapar
        self.kullanici.bind_enter(self.check_giris)
        self.sifre.bind_enter(self.check_giris)

    def check_giris(self):
        """Bilgileri servise gönderir; doğruysa yönetici paneline geçer."""
        basarili = self.run_islem(self.otel.check_admin, self.kullanici.get(), self.sifre.get())
        if basarili:
            self.sifre.clear()
            self.app.login_admin()
        else:
            self.sifre.clear()
            self.sifre.girdi.focus_set()

    def _go_home(self):
        self.sifre.clear()
        self.app.show_page("home")

    def on_show(self):
        """Her açılışta formu temizler ve imleci kullanıcı adına koyar."""
        self.kullanici.clear()
        self.sifre.clear()
        self.kullanici.girdi.focus_set()
