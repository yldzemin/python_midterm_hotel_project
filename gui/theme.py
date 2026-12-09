"""
Görsel kimlik ("Akdeniz"): renk paleti, font seçimi ve ttk stilleri.
Müşteri tarafı açık zemin + mercan vurgu, yönetici tarafı koyu petrol menü + kum zemin.
apply_theme(root) Tk penceresi oluşturulduktan sonra bir kez çağrılır.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

RENK = {
    # Müşteri tarafı
    "zemin": "#FBF8F3", "yuzey": "#FFFFFF", "kum": "#E8DCC8", "zebra": "#F6F0E6",
    "yazi": "#13363B", "soluk": "#6C7F80", "cizgi": "#E8DCC8",
    "mercan": "#E2725B", "mercan_koyu": "#C4553F",
    # Yönetici tarafı
    "petrol": "#0E4D55", "petrol_aktif": "#16626B", "menu_yazi": "#CFE3E2",
    "admin_zemin": "#F4EEE4", "admin_zebra": "#F8F3EA",
    # Durum renkleri
    "ok": "#2F7D6D", "hata": "#C4553F",
    # Oda tipi çubukları (config.ODA_TIPLERI sırasıyla)
    "tahta": ["#0E4D55", "#E2725B", "#C9A66B", "#6C9A8B"],
}

# Boşluk ölçeği (px)
BOSLUK = {"xs": 8, "s": 12, "m": 16, "l": 24, "xl": 32}

# Font aileleri: listedeki ilk yüklü font seçilir
BASLIK_ADAYLARI = ["Palatino Linotype", "Book Antiqua", "Georgia", "TeX Gyre Pagella", "serif"]
METIN_ADAYLARI = ["Calibri", "Segoe UI", "Carlito", "Helvetica"]
RAKAM_ADAYLARI = ["Consolas", "Menlo", "DejaVu Sans Mono", "Courier New"]

# apply_theme() çağrılınca doldurulur; diğer modüller FONT["metin"] gibi kullanır
FONT = {}


def pick_font(adaylar: list) -> str:
    """Bilgisayarda yüklü olan ilk fontu döndürür; hiçbiri yoksa son adayı."""
    yuklu = set(tkfont.families())
    for aday in adaylar:
        if aday in yuklu:
            return aday
    return adaylar[-1]


def apply_theme(root: tk.Tk):
    """Fontları seçer ve tüm ttk stillerini tanımlar."""
    _build_fontlar()
    root.configure(bg=RENK["zemin"])
    root.option_add("*Font", FONT["metin"])
    # Combobox'ın açılır listesi ttk değil, klasik Listbox'tır; renkleri böyle verilir
    root.option_add("*TCombobox*Listbox.background", RENK["yuzey"])
    root.option_add("*TCombobox*Listbox.foreground", RENK["yazi"])
    root.option_add("*TCombobox*Listbox.selectBackground", RENK["mercan"])
    root.option_add("*TCombobox*Listbox.selectForeground", RENK["yuzey"])
    root.option_add("*TCombobox*Listbox.font", FONT["metin"])

    stil = ttk.Style(root)
    # clam her platformda renkleri uygular (macOS'taki varsayılan tema arka planı yok sayar)
    stil.theme_use("clam")
    _build_buton_stilleri(stil)
    _build_girdi_stilleri(stil)
    _build_tablo_stilleri(stil)


def _build_fontlar():
    """Seçilen font ailelerinden boyutlu font tanımları üretir."""
    baslik = pick_font(BASLIK_ADAYLARI)
    metin = pick_font(METIN_ADAYLARI)
    rakam = pick_font(RAKAM_ADAYLARI)
    FONT["logo"] = (baslik, 30, "bold")
    FONT["logo_kucuk"] = (baslik, 17, "bold")
    FONT["baslik"] = (baslik, 22)
    FONT["alt_baslik"] = (baslik, 15)
    FONT["italik"] = (baslik, 12, "italic")
    FONT["metin"] = (metin, 11)
    FONT["metin_kalin"] = (metin, 11, "bold")
    FONT["kucuk"] = (metin, 10)
    FONT["etiket"] = (metin, 9, "bold")
    FONT["link"] = (metin, 11, "underline")
    FONT["rakam"] = (rakam, 11)
    FONT["rakam_kalin"] = (rakam, 12, "bold")
    FONT["rakam_buyuk"] = (rakam, 20, "bold")
    FONT["rakam_dev"] = (rakam, 30, "bold")


def _build_buton_stilleri(stil: ttk.Style):
    """Accent (mercan), Ghost (kum kenarlı) ve Danger (koyu mercan) butonları."""
    ortak = {"padding": (16, 7), "font": FONT["metin_kalin"], "borderwidth": 1,
             "focuscolor": RENK["mercan"], "relief": "flat"}
    stil.configure("Accent.TButton", background=RENK["mercan"], foreground=RENK["yuzey"],
                   bordercolor=RENK["mercan"], lightcolor=RENK["mercan"],
                   darkcolor=RENK["mercan"], **ortak)
    stil.map("Accent.TButton",
             background=[("disabled", RENK["kum"]), ("active", RENK["mercan_koyu"])],
             bordercolor=[("active", RENK["mercan_koyu"])],
             foreground=[("disabled", RENK["soluk"])])

    # Ghost: beyaz zemin üstünde de görünsün diye kenarlı (solid) çizilir
    ghost = dict(ortak)
    ghost["relief"] = "solid"
    stil.configure("Ghost.TButton", background=RENK["yuzey"], foreground=RENK["yazi"],
                   bordercolor=RENK["kum"], lightcolor=RENK["yuzey"],
                   darkcolor=RENK["yuzey"], **ghost)
    stil.map("Ghost.TButton", background=[("active", RENK["zebra"])],
             bordercolor=[("active", RENK["mercan"])],
             foreground=[("disabled", RENK["kum"])])

    stil.configure("Danger.TButton", background=RENK["mercan_koyu"], foreground=RENK["yuzey"],
                   bordercolor=RENK["mercan_koyu"], lightcolor=RENK["mercan_koyu"],
                   darkcolor=RENK["mercan_koyu"], **ortak)
    stil.map("Danger.TButton",
             background=[("disabled", RENK["kum"]), ("active", RENK["yazi"])],
             bordercolor=[("disabled", RENK["kum"]), ("active", RENK["yazi"])],
             foreground=[("disabled", RENK["soluk"])])


def _build_girdi_stilleri(stil: ttk.Style):
    """Entry, Combobox, Spinbox ve DateEntry: beyaz alan, kum kenar, mercan odak."""
    for ad in ("TEntry", "TCombobox", "TSpinbox", "DateEntry"):
        stil.configure(ad, fieldbackground=RENK["yuzey"], foreground=RENK["yazi"],
                       bordercolor=RENK["cizgi"], lightcolor=RENK["yuzey"],
                       darkcolor=RENK["yuzey"], background=RENK["zebra"],
                       arrowcolor=RENK["yazi"], padding=6, insertcolor=RENK["yazi"])
        stil.map(ad, bordercolor=[("focus", RENK["mercan"])],
                 lightcolor=[("focus", RENK["yuzey"])],
                 fieldbackground=[("readonly", RENK["yuzey"]), ("disabled", RENK["zebra"])],
                 foreground=[("disabled", RENK["soluk"])],
                 selectbackground=[("focus", RENK["mercan"]), ("!focus", RENK["kum"])],
                 selectforeground=[("focus", RENK["yuzey"]), ("!focus", RENK["yazi"])])


def _build_tablo_stilleri(stil: ttk.Style):
    """Treeview ve kaydırma çubuğu."""
    stil.configure("Treeview", background=RENK["yuzey"], fieldbackground=RENK["yuzey"],
                   foreground=RENK["yazi"], rowheight=28, font=FONT["kucuk"],
                   bordercolor=RENK["cizgi"], lightcolor=RENK["cizgi"],
                   darkcolor=RENK["cizgi"], borderwidth=1)
    # Seçili satır rengi açıkça verilir (Tk 8.6.9'daki tag rengi hatasını da önler)
    stil.map("Treeview", background=[("selected", RENK["mercan"])],
             foreground=[("selected", RENK["yuzey"])])
    stil.configure("Treeview.Heading", background=RENK["zebra"], foreground=RENK["soluk"],
                   font=FONT["etiket"], relief="flat", padding=(6, 6),
                   bordercolor=RENK["cizgi"], lightcolor=RENK["zebra"],
                   darkcolor=RENK["zebra"])
    stil.map("Treeview.Heading", background=[("active", RENK["kum"])])

    stil.configure("Vertical.TScrollbar", background=RENK["kum"], troughcolor=RENK["zebra"],
                   bordercolor=RENK["zebra"], lightcolor=RENK["kum"],
                   darkcolor=RENK["kum"], arrowcolor=RENK["soluk"], gripcount=0)
    stil.map("Vertical.TScrollbar", background=[("active", RENK["soluk"])])


def get_takvim_ayarlari() -> dict:
    """tkcalendar DateEntry için ortak ayarlar: Türkçe, Pazartesi başlangıç, petrol başlık."""
    return {
        "date_pattern": "dd.mm.yyyy",
        "locale": "tr_TR",
        "firstweekday": "monday",
        "showweeknumbers": False,
        "font": FONT["rakam"],
        "background": RENK["petrol"],
        "foreground": RENK["yuzey"],
        "headersbackground": RENK["zebra"],
        "headersforeground": RENK["soluk"],
        "selectbackground": RENK["mercan"],
        "selectforeground": RENK["yuzey"],
        "normalbackground": RENK["yuzey"],
        "weekendbackground": RENK["zebra"],
        "weekendforeground": RENK["yazi"],
        "othermonthbackground": RENK["zemin"],
        "othermonthwebackground": RENK["zemin"],
        "bordercolor": RENK["cizgi"],
        "borderwidth": 0,
    }
