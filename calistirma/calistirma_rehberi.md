# Çalıştırma rehberi

Bu belge, Küçükyalı Otel Rezervasyon Sistemi'nin Windows, Linux ve macOS'ta nasıl kurulup çalıştırılacağını anlatır.
Ayrıca eksik kütüphaneleri bulan dosyaların ne yaptığını ve nasıl kullanılacağını açıklar.

Çalıştırmayla ilgili bütün dosyalar bu **`calistirma/`** klasöründedir:

| Dosya | Görevi |
|---|---|
| `kur.bat` / `kur.sh` | Kurulum (Windows / Linux ve macOS) |
| `baslat.bat` / `baslat.sh` | Programı açar |
| `kontrol.py` | Eksik kütüphane ve kurulum kontrolü |
| `veri_sifirla.bat` / `veri_sifirla.sh` | Örnek veriyi yeniden yazar (sunumdan önce; onay ister) |
| `build_exe.bat` | Windows için .exe paketi |
| `calistirma_rehberi.md` | Bu belge |

Betikler bu klasörde durur ama işlerini **proje kökünde** yapar: `.venv` sanal ortamı kökte oluşur, program kökteki `main.py` ile açılır.
Bu yüzden betikler hangi klasörden çağrılırsa çağrılsın aynı şekilde çalışır.

Kısaca:

| İşletim sistemi | 1. Kurulum (bir kez) | 2. Çalıştırma |
|---|---|---|
| Windows | `calistirma\kur.bat` dosyasına çift tıklayın | `calistirma\baslat.bat` dosyasına çift tıklayın |
| Linux | `./calistirma/kur.sh` | `./calistirma/baslat.sh` |
| macOS | `./calistirma/kur.sh` | `./calistirma/baslat.sh` |

(Komutlar proje kökünden yazılmıştır. `calistirma` klasörünün içindeyseniz `./kur.sh` yeterlidir.)

Bir şey eksikse kurulum betiği bunu söyler ve çözümü yazar.
Sonradan kontrol etmek için: `python calistirma/kontrol.py` (bkz. [Bölüm 2](#2-eksik-kütüphane-kontrolü-nasıl-çalışır)).

---

## 1. Gerekenler

| Gereken | Neden | Nasıl gelir |
|---|---|---|
| **Python 3.9 veya üstü** (geliştirme: 3.12.3) | Program Python ile yazıldı | python.org/downloads |
| **Tkinter** | Pencere, buton, tablo gibi bütün arayüz | Windows/macOS: Python ile birlikte gelir. Linux: ayrı paket (`python3-tk`) |
| **tkcalendar** | Tarih seçme kutusu (takvim) | `kur.bat` / `kur.sh` kurar |
| **matplotlib** | İstatistik grafikleri | `kur.bat` / `kur.sh` kurar |
| **pillow** | Oda ve otel resimleri | `kur.bat` / `kur.sh` kurar |

Son üç paket proje kökündeki `requirements.txt` içinde yazılıdır.
Bu paketler bilgisayarın geneline değil, proje klasöründeki **`.venv`** adlı sanal ortama kurulur.
Böylece bilgisayardaki diğer Python projeleri etkilenmez. Klasörü silmek her şeyi kaldırmak için yeterlidir.

İlk kurulum için internet gerekir, çünkü paketler pip ile indirilir. Sonrasında program internetsiz çalışır.

---

## 2. Eksik kütüphane kontrolü nasıl çalışır?

Eksikler üç yerde, üç ayrı anda yakalanır:

| Dosya | Ne zaman çalışır | Neyi kontrol eder | Eksik varsa |
|---|---|---|---|
| `kur.bat` / `kur.sh` | Kurulumda | Python var mı, sürümü 3.9+ mı, Tkinter var mı, sanal ortam oluşturulabiliyor mu | Kurulumu durdurur, işletim sistemine göre çözümü yazar |
| `kontrol.py` | Kurulumun sonunda otomatik olarak; istenirse elle | Python sürümü, Tkinter, tkcalendar, matplotlib, pillow, `data/` klasörüne yazma izni | Her satırda `[EKSİK]` ve çözüm yazar, çıkış kodu 1 olur |
| `main.py` | Program her açıldığında | Python sürümü, Tkinter, üç paket | Pencere açmadan hata mesajı gösterir ve kapanır (Tkinter yoksa mesajı konsola yazar) |

### `kontrol.py`: kurulum kontrolü

İstediğiniz zaman çalıştırabilirsiniz. Hiçbir şeyi değiştirmez, sadece kontrol edip sonucu yazar.
Komutlar proje kökünden yazılır:

```bash
# Linux / macOS (sanal ortamdaki Python ile)
.venv/bin/python calistirma/kontrol.py

# Windows
.venv\Scripts\python calistirma\kontrol.py
```

Her şey kuruluysa:

```
Küçükyalı Otel - kurulum kontrolü (/.../java_midterm/.venv/bin/python)
  [TAMAM] Python 3.12.3
  [TAMAM] Tkinter (Tk 8.6)
  [TAMAM] tkcalendar 1.6.1
  [TAMAM] matplotlib 3.11.2
  [TAMAM] pillow 13.0.0
  [TAMAM] data klasörü yazılabilir (/.../java_midterm/data)
Her şey hazır. Programı calistirma/baslat.bat (ya da baslat.sh) ile açın.
```

Bir paket eksikse:

```
  [EKSİK] tkcalendar kurulu değil. Çözüm: calistirma/kur.bat (ya da kur.sh) veya pip install -r requirements.txt
1 eksik var. Yukarıdaki çözümleri uygulayıp tekrar deneyin.
```

İpucu: `kontrol.py`, hangi Python ile çalıştırırsanız onu kontrol eder ve ilk satırda o Python'un yolunu yazar.
`python calistirma/kontrol.py` bilgisayarın genel Python'unu, `.venv/...` ile başlayan komut ise projenin sanal ortamını kontrol eder.
Program `baslat` betikleriyle sanal ortamdan açıldığı için asıl önemli olan ikincisidir.

### `main.py`: açılış kontrolü

Program açılırken paketlerden biri eksikse, uzun bir hata metni (traceback) yerine şu pencere çıkar:

> **Eksik paket**: Eksik paket: tkcalendar. Lütfen calistirma klasöründeki kur.bat (Linux/macOS: kur.sh) dosyasını çalıştırın, ardından programı aynı klasördeki baslat.bat (baslat.sh) ile açın.

Tkinter'in kendisi yoksa pencere açılamaz; bu durumda aynı uyarı terminale yazılır.

---

## 3. Windows

### Kurulum

1. **Python'u kurun:** python.org/downloads adresinden Python 3.9 veya üstünü (önerilen 3.12) indirin. Kurulumun ilk ekranında:
   - **"Add python.exe to PATH"** kutusunu işaretleyin.
   - "Customize installation" seçerseniz **"tcl/tk and IDLE"** işaretli kalsın. Tkinter bununla gelir; varsayılan kurulumda zaten işaretlidir.
2. **`calistirma\kur.bat`** dosyasına çift tıklayın. Betik sırasıyla şunları yapar:
   - Python var mı, sürümü 3.9+ mı, Tkinter var mı diye bakar.
   - `.venv` sanal ortamını oluşturur.
   - `requirements.txt` içindeki paketleri kurar.
   - `kontrol.py` ile sonucu gösterir. Bütün satırlar `[TAMAM]` olmalı.

### Çalıştırma

**`calistirma\baslat.bat`** dosyasına çift tıklayın. Program siyah komut penceresi olmadan açılır, çünkü `pythonw.exe` ile başlatılır.

### Betik kullanmadan (komut satırından)

`cmd` ya da PowerShell'i proje klasöründe açın:

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python calistirma\kontrol.py
.venv\Scripts\python main.py
```

### .exe dosyası (isteğe bağlı)

Python kurulu olmayan bir bilgisayarda çalıştırmak için önce `calistirma\kur.bat`, sonra `calistirma\build_exe.bat` çalıştırın.
Sonuç proje kökünde `dist\KucukyaliOtel\KucukyaliOtel.exe` olur. **Bütün `dist\KucukyaliOtel` klasörü birlikte taşınmalıdır**; resimler (`assets`) de bu klasörün içine kopyalanır.
`data\` klasörü exe ilk açıldığında örnek verilerle oluşturulur.

---

## 4. Linux

### Kurulum

1. **Tkinter ve sanal ortam modülünü kurun.** Linux'ta bunlar Python'dan ayrı gelir:

   | Dağıtım | Komut |
   |---|---|
   | Ubuntu / Debian / Mint | `sudo apt install python3 python3-venv python3-tk` |
   | Fedora | `sudo dnf install python3 python3-tkinter` |
   | Arch | `sudo pacman -S python tk` |

2. Proje klasöründe terminal açıp kurulum betiğini çalıştırın:

   ```bash
   ./calistirma/kur.sh
   ```

   Betik Python sürümünü, Tkinter'i ve sanal ortamı kontrol eder. Eksik varsa durur ve yukarıdaki komutlardan uygun olanı yazar.
   Her şey yolundaysa paketleri kurar ve sonunda `kontrol.py` çıktısını gösterir.

### Çalıştırma

```bash
./calistirma/baslat.sh
```

### Betik kullanmadan

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python calistirma/kontrol.py
.venv/bin/python main.py
```

Not: Laboratuvar bilgisayarında `sudo` yetkiniz yoksa ve `python3-tk` kurulu değilse program açılamaz.
Bu durumda bilgisayar sorumlusundan paketi kurmasını isteyin. `python3 -c "import tkinter"` komutu hata vermiyorsa Tkinter kuruludur.

---

## 5. macOS

### Kurulum

1. **Python'u kurun.** Önerilen yol python.org/downloads adresindeki macOS yükleyicisidir; Tkinter onunla birlikte gelir.
   - Homebrew kullanıyorsanız Tkinter ayrı kurulur: `brew install python-tk` (belirli bir sürüm için örneğin `brew install python-tk@3.12`).
   - macOS ile gelen eski sistem Python'unu (`/usr/bin/python3`, eski Tk 8.5) kullanmayın.
2. Terminal'i açıp proje klasörüne gidin ve kurulum betiğini çalıştırın:

   ```bash
   cd ~/Desktop/java_midterm      # klasörün bulunduğu yer
   ./calistirma/kur.sh
   ```

   Proje zip olarak indirildiyse betiklerin çalıştırma izni kaybolmuş olabilir ("permission denied" hatası). O zaman önce şunu çalıştırın:

   ```bash
   chmod +x calistirma/kur.sh calistirma/baslat.sh
   ```

   Ya da betiği doğrudan `bash calistirma/kur.sh` ile çalıştırın.

### Çalıştırma

```bash
./calistirma/baslat.sh
```

### Betik kullanmadan

Komutlar Linux'takiyle aynıdır (bkz. [Bölüm 4](#4-linux)).

---

## 6. Diğer işler

| İş | Linux / macOS | Windows |
|---|---|---|
| Örnek veriyi sıfırlamak (sunumdan önce) | `./calistirma/veri_sifirla.sh` | `calistirma\veri_sifirla.bat` |
| Birim testlerini çalıştırmak | `.venv/bin/python -m unittest discover -s tests -v` | `.venv\Scripts\python -m unittest discover -s tests -v` |
| Kurulumu kontrol etmek | `.venv/bin/python calistirma/kontrol.py` | `.venv\Scripts\python calistirma\kontrol.py` |
| Her şeyi kaldırmak | `.venv` klasörünü silin | `.venv` klasörünü silin |

Yönetici girişi: kullanıcı adı **`admine`**, şifre **`admine`**.

Örnek veri sıfırlanınca bütün rezervasyonlar silinir ve 18 oda ile 35 rezervasyonluk örnek veri yeniden yazılır.
Tarihler o günün tarihine göre üretilir; açılışta 18 odadan 13'ü dolu görünür.

---

## 7. Sık karşılaşılan sorunlar

| Belirti | Sebep | Çözüm |
|---|---|---|
| `'python' is not recognized` (Windows) | Python PATH'e eklenmemiş | Python kurulumunu tekrar açıp "Add python.exe to PATH" seçin |
| Windows'ta `python` yazınca Microsoft Store açılıyor | Windows'un uygulama kısayolu | Ayarlar › Uygulamalar › Gelişmiş uygulama ayarları › Uygulama yürütme diğer adları: "python.exe" ve "python3.exe" kapatın, sonra Python'u python.org'dan kurun |
| `No module named '_tkinter'` / "Tkinter bulunamadı" | Tkinter kurulu değil | Linux: `sudo apt install python3-tk` · macOS: `brew install python-tk` · Windows: kurulumda "tcl/tk" seçin |
| `ensurepip is not available` (Linux) | `venv` modülü eksik | `sudo apt install python3-venv`, sonra `.venv` klasörünü silip `./calistirma/kur.sh` |
| "Eksik paket: …" penceresi | Paketler kurulmamış ya da program `.venv` dışındaki bir Python ile açılmış | `calistirma/kur.bat` (ya da `kur.sh`) çalıştırın; programı `baslat` betiğiyle açın |
| `Permission denied: ./calistirma/kur.sh` | Çalıştırma izni yok (zip'ten çıkarılmış) | `chmod +x calistirma/*.sh` ya da `bash calistirma/kur.sh` |
| "Veri dosyası okunamadı" penceresi | `data/` içindeki bir JSON dosyası elle düzenlenip bozulmuş | Dosya düzeltilmeli; program dosyanın üzerine yazmaz. Örnek veriye dönmek için `ornek_veri.py` çalıştırın |
| `[EKSİK] data klasörüne yazılamıyor` | Klasör salt okunur bir yerde (CD, ağ sürücüsü, korumalı klasör) | Proje klasörünü Masaüstü ya da Belgeler gibi yazılabilir bir yere kopyalayın |
| Kurulum `pip install` adımında duruyor | İnternet yok ya da proxy engelliyor | İnternet bağlantısını kontrol edip `kur` betiğini tekrar çalıştırın |
| Oda/otel resmi yerine düz renk görünüyor | Resim dosyası yok ya da bozuk | `assets/odalar/` ve `assets/otel/` içindeki dosya adlarını kontrol edin: oda tipleri `otel_1` (Tek) … `otel_4` (Suit), slayt `otel_1` … `otel_5`. Uzantı .png, .jpg, .jpeg ya da .webp olabilir. |
