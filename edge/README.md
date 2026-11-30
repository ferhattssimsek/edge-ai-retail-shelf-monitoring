# edge/ — Uç cihaz (Raspberry Pi 5 + AI HAT+)

Raf önündeki cihazda çalışan yazılım. Ürün tespiti Hailo-8L üzerinde, karşılaştırma Pi 5 CPU'sunda yapılır.

## Yaklaşım: "referans al"

1. Raf açılışta tam dolu dizilir, referans görüntü alınır. Modelin bulduğu her ürün kutusu bir **slot** olur.
2. Her analizde güncel karedeki tespitler referans slotlarıyla eşleştirilir (IoU). Her slot için referansa **görüntü benzerliği** (gri NCC + renk histogramı) ve **doku oranı** (Laplace varyansı) hesaplanır.
3. Karar kuralı her slotu `tamam`, `eksik` ya da `degismis` (yanlış/yer değiştirmiş ürün) olarak etiketler.

## Dosyalar

| Dosya | Görev |
|---|---|
| `raf_analiz.py` | Çekirdek fonksiyonlar: IoU, benzerlik, doku, karar kuralı (v2) |
| `raf_izle_pi.py` | Referans kaydetme ve periyodik izleme. Kaynak: kamera, video dosyası ya da fotoğraf klasörü (`--kaynak`) |
| `secilen_esikler_v2.json` | Benzetimle ayarlanmış eşikler (geçerli) |
| `secilen_esikler.json`, `raf_analiz_v1.py` | Önceki eşikler ve kural (karşılaştırma için) |
| `pi_toplu_benzetim.py` | 30 SKU-110K görüntüsünde ürün silip/değiştirerek toplu benzetim; slot özelliklerini `ozellikler.csv`'ye yazar |
| `esik_tara.py` | Eşik taraması: görüntüleri 15 ayar / 15 test olarak böler, eşikleri ayar setinde seçer, test setinde raporlar |
| `benzet.py` | Tek fotoğrafla benzetim |
| `pi_fps_olcum.py`, `fps_sonuclari.csv` | Pi'de hız ölçümü |
| `teshis.py` | Kamera karesi teşhisi (odak vb.) |
| `run_demo.sh` | İlk kurulumdaki Hailo hazır YOLOv8 (COCO) demosu |

Modeller (`best_hailo_model/`, `.pt`, `.hef`), test görüntüleri ve çıktılar repoya eklenmez.

## Kullanım

```bash
source venv/bin/activate
# 1) Raf tam doluyken referans al
python3 raf_izle_pi.py --model best_hailo_model --referans-kaydet --esikler secilen_esikler_v2.json
# 2) İzle (her 10 sn'de bir analiz, sonuç JSON satırı)
python3 raf_izle_pi.py --model best_hailo_model --aralik 10 --esikler secilen_esikler_v2.json
# Kamera yerine video ya da fotoğraf klasörü
python3 raf_izle_pi.py --model best_hailo_model --kaynak fotolar/ --esikler secilen_esikler_v2.json
```

## Sonuçlar (Pi 5 + Hailo-8L, YOLOv8n)

Benzetim: 30 SKU-110K test görüntüsü (görüntü başına ortalama 142 slot); ürünlerin %5 / %15 / %30'u silindi, kalanların %5'inin yerine uzaktaki başka bir ürün yapıştırıldı. Değerler, eşik seçiminde kullanılmayan 15 görüntülük test setindendir.

| Silme oranı | Eksik F1 (v1 → v2) | Yanlış ürün F1 (v1 → v2) |
|---|---|---|
| %5 | 0,747 → 0,926 | 0,590 → 0,901 |
| %15 | 0,876 → 0,946 | 0,609 → 0,840 |
| %30 | 0,933 → 0,951 | 0,556 → 0,834 |

v1'de yeri değiştirilen ürünlerin yaklaşık yarısı "eksik" sayılıyordu (ürün tespit edilse bile doku kuralı yüzünden). v2'de bu oran %5'in altına indi. Süre: tespit ~26 ms, karşılaştırma ~177 ms.

**Sınırlılık:** Silme yapay (düz renk / inpaint) ve güncel kare referansla piksel piksel aynı hizada. Gerçek kamerada titreşim kutuları kaydırabilir (`iou_esik` 0,7). Eşikler kamerayla ve gerçek market denemeleriyle yeniden doğrulanacak.

## Planlanan

- Kamerayla canlı deneme: odak, mesafe, değişmeyen karelerde yanlış alarm oranı
- Fiyat etiketi tespiti + RapidOCR ile fiyat okuma, Pi'de süre ölçümü
- Sonuçların kararlılık bilgisiyle sunucuya gönderimi, bağlantı koparsa yerel kuyruk (SQLite)
- 5" ekranda yerel web sayfası (Chromium kiosk): referans al, slot–ürün eşleme
