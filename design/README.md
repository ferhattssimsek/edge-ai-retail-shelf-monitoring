# RafGöz arayüz tasarımı

Web paneli, telefon ve raf cihazı (Raspberry Pi 5, 5 inç dokunmatik ekran) için Google Stitch ile hazırlanan ekran tasarımları. Bu sürüm 27 Kasım 2026'da kesinleşti.

Renkler, yazı tipleri, ölçüler ve her ekranda geçerli iş kuralları [TASARIM_SISTEMI.md](TASARIM_SISTEMI.md) dosyasında.

## Ekranları açmak

Her ekran tek başına açılan bir HTML dosyası. Dosyayı tarayıcıda açman yeterli. Stiller (Tailwind) ve ikonlar internetten yüklendiği için internet bağlantısı gerekiyor. Bağlantı yoksa ikonların yerinde adları yazı olarak görünür.

Tasarımlar dışa aktarılmış statik ekranlar. Menüler ve düğmeler başka ekrana gitmez.

## Ekran listesi

### Web paneli (masaüstü, 1440 px)

| Dosya | Ekran |
|---|---|
| `ekranlar/web/giris.html` | Giriş |
| `ekranlar/web/genel_bakis.html` | Genel Bakış |
| `ekranlar/web/genel_bakis_baglanti_yok.html` | Genel Bakış (cihaz bağlantısı yok) |
| `ekranlar/web/raf_a1_makarna.html` | Raf A1 – Makarna |
| `ekranlar/web/raf_a1_kamera_kaymasi.html` | Raf A1 – Makarna (kamera kayması) |
| `ekranlar/web/uyarilar.html` | Uyarılar |
| `ekranlar/web/ajan_onerileri.html` | Ajan Önerileri |
| `ekranlar/web/ajan_onerileri_onay_sonrasi.html` | Ajan Önerileri (onay sonrası) |
| `ekranlar/web/ajan_onerileri_kural_tabanli.html` | Ajan Önerileri (dil modeline ulaşılamadığında, kural tabanlı) |
| `ekranlar/web/siparis_taslagini_onayla.html` | Sipariş taslağını onayla (pencere) |
| `ekranlar/web/gorevler.html` | Görevler |
| `ekranlar/web/fiyat_kontrolu.html` | Fiyat Kontrolü |
| `ekranlar/web/raporlar.html` | Raporlar · Günlük özetler |
| `ekranlar/web/cihaz_ve_ayarlar.html` | Cihaz ve Ayarlar |
| `ekranlar/web/urun_ayarlari.html` | Ürün ayarları |
| `ekranlar/web/referans_onayi.html` | Referans Onayı |

### Telefon (390 px)

| Dosya | Ekran |
|---|---|
| `ekranlar/telefon/genel_bakis.html` | Genel Bakış |
| `ekranlar/telefon/ajan_onerileri.html` | Ajan Önerileri |

### Raf cihazı ekranı (800×480)

| Dosya | Ekran |
|---|---|
| `ekranlar/cihaz/yerel_arayuz.html` | Ana ekran |
| `ekranlar/cihaz/yeni_referans.html` | Yeni referans |
| `ekranlar/cihaz/yerleri_esle.html` | Yerleri eşle |
| `ekranlar/cihaz/referans_kaydedilmedi.html` | Referans kaydedilmedi |
| `ekranlar/cihaz/kamera_kaymasi.html` | Kamera kayması |
| `ekranlar/cihaz/baglanti_yok.html` | Bağlantı yok |

### Wireframe'ler

| Dosya | Ekran |
|---|---|
| `ekranlar/wireframe/genel_bakis_raf_a1.html` | Genel Bakış / Raf A1 |
| `ekranlar/wireframe/ajan_onerileri.html` | Ajan Önerileri |
| `ekranlar/wireframe/pi_cihaz_ekrani.html` | Pi 5 inç cihaz ekranı (800×480) |
