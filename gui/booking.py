"""
Rezervasyon akışı: misafir bilgileri, ücret fişi, onay butonu ve başarı penceresi.
'Oda Ara' sekmesi ile açılan oda tipi kartı aynı akışı kullanır; kod iki kez yazılmaz.
Akış hiçbir hesap yapmaz, her şeyi servise sorar.
"""

import tkinter as tk
from tkinter import ttk

from backend import utils
from gui.widgets import FormField, ReceiptView, ModalPencere
from gui.theme import RENK, FONT, BOSLUK


class RezervasyonAkisi:
    """
    Seçilen oda için fişi gösterir ve misafir bilgileriyle rezervasyonu oluşturur.
    sayfa: hataları gösterecek BasePage, form_alani: misafir alanlarının konacağı çerçeve,
    fis_alani: fiş ve onay butonunun konacağı çerçeve, on_tamam(rez): başarılı olunca çağrılır.
    """

    def __init__(self, sayfa, form_alani, fis_alani, on_tamam):
        self.sayfa = sayfa
        self.otel = sayfa.otel
        self.on_tamam = on_tamam
        self.secim = None           # (oda_no, giris, cikis, kisi): fişte görünen seçim
        satir = tk.Frame(form_alani, bg=form_alani["bg"])
        # Alanlar fişle aynı sütundaysa araya boşluk girer (Oda Ara sekmesi)
        alt_bosluk = BOSLUK["s"] if form_alani is fis_alani else 0
        satir.pack(fill="x", pady=(0, alt_bosluk))
        self.ad = FormField(satir, "Ad", genislik=12)
        self.soyad = FormField(satir, "Soyad", genislik=12)
        self.telefon = FormField(satir, "Telefon", genislik=14)
        for alan in (self.ad, self.soyad, self.telefon):
            alan.pack(side="left", padx=(0, BOSLUK["xs"]))
        self.fis = ReceiptView(fis_alani)
        self.fis.pack(fill="x")
        ttk.Button(fis_alani, text="Rezervasyonu Onayla", style="Accent.TButton",
                   command=self.create_rezervasyon).pack(anchor="e", pady=(BOSLUK["s"], 0))

    def set_secim(self, oda_no: str, giris, cikis, kisi) -> bool:
        """Seçilen odanın ücret dökümünü fişte gösterir. Başarılıysa True döner."""
        detay = self.sayfa.run_islem(self.otel.get_rezervasyon_onizleme, oda_no, giris, cikis)
        if detay is None:
            return False
        self.secim = (oda_no, giris, cikis, kisi)
        self.fis.show(detay)
        return True

    def clear_secim(self):
        """Seçimi kaldırır ve fişi boşaltır (yeni arama yapılınca)."""
        self.secim = None
        self.fis.clear()

    def reset(self):
        """Misafir alanlarını ve fişi boşaltır (panelden çıkılınca)."""
        for alan in (self.ad, self.soyad, self.telefon):
            alan.clear()
        self.clear_secim()

    def create_rezervasyon(self):
        """Seçili oda ve misafir bilgileriyle rezervasyonu oluşturur."""
        if self.secim is None:
            self.sayfa.show_uyari("Oda seçilmedi", "Önce listeden bir oda seçin.")
            return
        oda_no, giris, cikis, kisi = self.secim
        rez = self.sayfa.run_islem(self.otel.create_rezervasyon, self.ad.get(),
                                   self.soyad.get(), self.telefon.get(), oda_no, giris,
                                   cikis, kisi)
        if rez is None:
            return
        self.reset()
        self.on_tamam(rez)                  # sayfa listesini yenilesin (oda artık dolu)
        BasariPenceresi(self.sayfa, rez)


class BasariPenceresi(ModalPencere):
    """Rezervasyon oluşturulunca açılan pencere; rezervasyon numarası büyük yazılır."""

    def __init__(self, parent, rez):
        super().__init__(parent, "Rezervasyon oluşturuldu")
        tk.Label(self, text="REZERVASYON NUMARANIZ", font=FONT["etiket"], fg=RENK["soluk"],
                 bg=RENK["zemin"]).pack(anchor="w")
        tk.Label(self, text=rez.rez_no, font=FONT["rakam_dev"], fg=RENK["mercan"],
                 bg=RENK["zemin"]).pack(anchor="w", pady=(2, BOSLUK["s"]))
        ozet = (rez.musteri.get_tam_ad() + "\nOda " + rez.oda_no + " · " + rez.oda_tipi
                + "\n" + utils.format_tarih(rez.giris) + " → " + utils.format_tarih(rez.cikis)
                + " · " + str(rez.get_gece_sayisi()) + " gece · "
                + utils.format_para(rez.toplam_ucret))
        tk.Label(self, text=ozet, font=FONT["rakam"], fg=RENK["yazi"], bg=RENK["zemin"],
                 justify="left").pack(anchor="w")
        tk.Label(self, text="Telefon numaranızla (" + rez.musteri.telefon
                 + ") 'Rezervasyon Sorgula' sekmesinden\n"
                 "rezervasyonunuzu görüntüleyebilir ya da iptal edebilirsiniz.",
                 font=FONT["kucuk"], fg=RENK["soluk"], bg=RENK["zemin"], justify="left").pack(
            anchor="w", pady=(BOSLUK["s"], BOSLUK["m"]))
        ttk.Button(self, text="Tamam", style="Accent.TButton",
                   command=self.destroy).pack(anchor="e")
        self.show_modal()
