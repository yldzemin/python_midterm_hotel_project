"""
BasePage: bütün sayfaların ve yönetici bölümlerinin atası.
Ortak işler burada: servis erişimi, hata/bilgi mesajları, başlık ve bağlantı oluşturma.
Sayfalar "girdiyi al → servisi çağır → sonucu göster" kalıbını run_islem() ile uygular.
"""

import tkinter as tk
from tkinter import messagebox

from backend.hatalar import (OtelHatasi, DogrulamaHatasi, CakismaHatasi, BulunamadiHatasi,
                     YetkiHatasi, DepoHatasi)
from backend import utils
from gui.theme import RENK, FONT

# Hata türüne göre mesaj kutusunun başlığı
HATA_BASLIKLARI = {
    DogrulamaHatasi: "Geçersiz bilgi",
    CakismaHatasi: "Oda bu tarihlerde dolu",
    BulunamadiHatasi: "Kayıt bulunamadı",
    YetkiHatasi: "Giriş yapılamadı",
    DepoHatasi: "Dosya hatası",
}


def show_hata(hata: OtelHatasi, parent):
    """Hatanın türüne uygun başlıkla hata mesajı gösterir (modal pencereler de kullanır)."""
    baslik = HATA_BASLIKLARI.get(type(hata), "İşlem yapılamadı")
    messagebox.showerror(baslik, str(hata), parent=parent)


class BasePage(tk.Frame):
    """Tüm sayfaların ortak sınıfı. app: OtelApp, otel: OtelYonetimi servisi."""

    def __init__(self, parent, app, bg: str = RENK["zemin"]):
        super().__init__(parent, bg=bg)
        self.app = app
        self.otel = app.otel

    def on_show(self):
        """Sayfa her gösterildiğinde çağrılır; alt sınıflar veriyi burada yeniler."""

    def on_hide(self):
        """Sayfadan çıkılırken çağrılır; zamanlayıcısı olan sayfalar onu burada durdurur."""

    # ------------------------------------------------------------ servis çağrısı

    def run_islem(self, fonksiyon, *argumanlar):
        """
        Servis fonksiyonunu çalıştırır. OtelHatasi olursa mesaj kutusunda gösterir ve
        None döndürür; böylece hiçbir hatalı girdi programı kapatmaz.
        """
        try:
            return fonksiyon(*argumanlar)
        except OtelHatasi as hata:
            self.show_hata(hata)
            return None

    # ------------------------------------------------------------ mesajlar

    def show_hata(self, hata: OtelHatasi):
        """Hatayı bu sayfanın penceresi üzerinde gösterir."""
        show_hata(hata, self.winfo_toplevel())

    def show_uyari(self, baslik: str, mesaj: str):
        """Servise gitmeden önceki basit uyarılar (örn. tabloda seçim yok)."""
        messagebox.showwarning(baslik, mesaj, parent=self.winfo_toplevel())

    def show_bilgi(self, baslik: str, mesaj: str):
        """Başarılı işlem bilgisi."""
        messagebox.showinfo(baslik, mesaj, parent=self.winfo_toplevel())

    def ask_onay(self, baslik: str, mesaj: str) -> bool:
        """Silme / iptal gibi geri alınamaz işlemlerden önce Evet/Hayır sorusu."""
        return messagebox.askyesno(baslik, mesaj, parent=self.winfo_toplevel())

    # ------------------------------------------------------------ ortak parçalar

    def build_link(self, parent, metin: str, komut) -> tk.Label:
        """Tıklanabilir yazı bağlantısı ("‹ Ana Sayfa" gibi)."""
        link = tk.Label(parent, text=metin, font=FONT["metin"], fg=RENK["soluk"],
                        bg=parent["bg"], cursor="hand2")
        link.bind("<Button-1>", lambda olay: komut())
        link.bind("<Enter>", lambda olay: link.configure(fg=RENK["mercan"]))
        link.bind("<Leave>", lambda olay: link.configure(fg=RENK["soluk"]))
        return link

    def build_baslik(self, parent, metin: str, aciklama: str = "") -> tk.Frame:
        """Bölüm başlığı (serif) ve altında soluk açıklama satırı."""
        kutu = tk.Frame(parent, bg=parent["bg"])
        tk.Label(kutu, text=metin, font=FONT["baslik"], fg=RENK["yazi"],
                 bg=parent["bg"]).pack(anchor="w")
        if aciklama:
            tk.Label(kutu, text=aciklama, font=FONT["metin"], fg=RENK["soluk"],
                     bg=parent["bg"]).pack(anchor="w", pady=(2, 0))
        return kutu

    def build_etiket(self, parent, metin: str) -> tk.Label:
        """KÜÇÜK BÜYÜK HARF bölüm etiketi."""
        return tk.Label(parent, text=utils.tr_upper(metin), font=FONT["etiket"], fg=RENK["soluk"],
                        bg=parent["bg"])
