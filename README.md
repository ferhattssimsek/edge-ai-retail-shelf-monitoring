# Edge-AI and Agentic Computer Vision Based Intelligent Retail Shelf Monitoring and Decision Support System

**Uç Birimde Yapay Zekâ ve Ajan Tabanlı Bilgisayarlı Görü ile Akıllı Market Rafı İzleme ve Karar Destek Sistemi**

Bilgisayar Mühendisliği bitirme projesi · İstanbul Rumeli Üniversitesi · 2026–2027

> **English summary.** A low-cost edge device (Raspberry Pi 5 + AI HAT+ with a Hailo-8L NPU + Camera Module 3) watches a single retail shelf. When the shelf is fully stocked, the store manager takes a *reference* image; each detected product becomes a slot. The device then compares every new frame with the reference and reports empty spots, missing products, misplaced (wrong) products and price-tag mismatches (OCR). No images leave the device: only analysis results (JSON) are sent to an ASP.NET Core back-end with PostgreSQL. A tool-calling LLM agent in the back-end turns stable alerts into prioritized, justified task suggestions and purchase-order drafts, which the store manager approves in a Blazor web dashboard. ERP data (products, stock, prices, sales) is read from read-only simulated ERP tables. **Current status:** the product detector (YOLOv8n, SKU-110K) runs on the Hailo-8L at 40 FPS end-to-end on the Pi; the reference-comparison logic is tuned in simulation on 30 real shelf images (held-out test set: missing-product F1 0.94, wrong-product F1 0.86). Back-end, dashboard and agent are in design/early development.

---

## Proje tanımı

Marketlerde raf kontrolü çoğunlukla personelin gözle dolaşmasıyla yapılır. Boş raf geç fark edilir, hangi işin önce yapılacağına sezgiyle karar verilir, etiketteki yanlış fiyat da müşteri güvenini zedeler. Bulut tabanlı kamera çözümleri ise bant genişliği ve gizlilik (KVKK) sorunu yaratır.

Bu projede rafın önüne konan bir uç cihaz, görüntüyü cihaz dışına çıkarmadan şunları yapar:

- **Boş yer ve eksik ürün tespiti:** Referans görüntüdeki her ürün yeri (slot) güncel karede tespit, görüntü benzerliği ve doku ölçütleriyle kontrol edilir.
- **Yanlış ürün tespiti:** Slotta ürün var ama referanstaki ürüne benzemiyorsa "yanlış ürün" uyarısı.
- **Fiyat uyuşmazlığı:** Fiyat etiketi tespit edilip OCR ile okunur, ERP'deki fiyatla karşılaştırılır (şimdilik lira kısmı).

Sunucudaki LLM destekli **karar destek ajanı**, kararlı uyarılardan mağaza müdürü için öncelikli ve gerekçeli **görev önerileri** ("reyona taşı", "ürünü yerine taşı", "etiketi güncelle") ve **sipariş taslakları** üretir. Müdür onaylamadan hiçbir sipariş gönderilmez. Sistemi yalnızca mağaza müdürü kullanır.

## Donanım

| Kalem | Kullanım amacı |
|---|---|
| Raspberry Pi 5 (8 GB) | Uç birim ana bilgisayarı |
| Raspberry Pi AI HAT+ (Hailo-8L, 13 TOPS) | Ürün ve fiyat etiketi tespiti için NPU |
| Raspberry Pi Camera Module 3 | Raf görüntüsü |
| 5" dokunmatik ekran | Rafın yanında "referans al" ve slot–ürün eşleme |
| Aktif soğutucu, kasa, 27 W adaptör, 128 GB microSD | Kesintisiz çalışma |

## Sistem mimarisi

Görüntü işleme tamamen raf önündeki cihazda yapılır. Sunucuya yalnızca analiz sonucu (JSON) gider. Analiz kareleri saklanmaz; referans karesi yalnızca cihazda, slot eşlemesi için tutulur.

```mermaid
flowchart LR
    subgraph EDGE["Uç cihaz — Raspberry Pi 5 + Hailo-8L"]
        CAM["Camera Module 3"] --> DET["Ürün ve fiyat etiketi tespiti<br/>YOLOv8n (Hailo-8L)"]
        DET --> ANA["Referansla karşılaştırma<br/>boş yer · eksik · yanlış ürün"]
        DET --> OCR["Fiyat okuma<br/>RapidOCR"]
        SCR["5'' ekran<br/>referans al · slot eşleme"]
    end
    subgraph SRV["Sunucu — Docker Compose"]
        API["ASP.NET Core<br/>Controller → Service → Repository"] --> DB[("PostgreSQL<br/>public + erp (simüle ERP, salt okunur)")]
        AGT["Karar destek ajanı<br/>(LLM + araçlar, kural tabanlı yedek)"]
        WEB["Blazor panel<br/>(aynı uygulama)"]
    end
    LLM["LLM servisi"]
    ANA -- "analiz sonucu (JSON)" --> API
    OCR -- "okunan fiyat (JSON)" --> API
    API <--> AGT
    AGT <--> LLM
    API --> WEB --> MGR["Mağaza müdürü"]
```

| Klasör | İçerik |
|---|---|
| [`edge/`](edge/) | Uç cihaz yazılımı (Pi 5 + Hailo-8L): referansla karşılaştırma, benzetim ve ölçüm betikleri |
| [`backend/`](backend/) | ASP.NET Core API, EF Core + PostgreSQL, simüle ERP |
| [`web/`](web/) | Blazor panel (back-end ile aynı uygulamada) |
| [`agent/`](agent/) | Karar destek ajanı (back-end içinde çalışır) |
| [`docs/`](docs/) | Belgeler |

## Ajan döngüsü

```mermaid
flowchart TD
    START(["Kararlı uyarı"]) --> TOOLS{{"Araçlar<br/>raf durumu · stok (simüle ERP)<br/>satış geçmişi · açık siparişler"}}
    TOOLS --> LLM["LLM: önceliklendirme + gerekçe"]
    LLM --> OUT["Görev önerisi / sipariş taslağı<br/>(miktar formülle hesaplanır)"]
    START -. "LLM erişilemezse" .-> RULE["Kural tabanlı öncelik<br/>+ şablon gerekçe"] --> OUT
    OUT --> APPROVE["Müdür onaylar"] --> TASK["Görev listesi / sipariş"]
```

Kamera kayması uyarısında ajan çalışmaz; bu uyarı doğrudan müdüre gider (çözümü referansı yeniden almaktır).

## Ölçülen sonuçlar

| Deney | Sonuç |
|---|---|
| Ürün dedektörü YOLOv8n, SKU-110K test seti (2.935 görüntü) | mAP50 0,914 · mAP50-95 0,561 |
| Karşılaştırma: YOLO26n / YOLO26s, aynı test seti | mAP50-95 0,557 / 0,584 (YOLO26s ~2,4 kat yavaş) |
| Fiyat etiketi dedektörü YOLOv8n, Open Food Facts doğrulama seti | mAP50 0,942 |
| Hailo-8L, yalnızca çip (`hailortcli run`) | 105 FPS |
| Pi 5 + Hailo-8L uçtan uca (kamera karesi, ön/son işleme dahil) | 40,1 FPS (24,95 ms) |
| Referansla karşılaştırma, Pi'de 30 SKU-110K raf görüntüsüyle benzetim, ayarda kullanılmayan 15 görüntülük test seti | eksik ürün F1 0,94 · yanlış ürün F1 0,86 (ayardan önce 0,85 / 0,59) |
| Analiz süresi (Pi, görüntü başına ~142 slot) | tespit 26 ms + karşılaştırma 177 ms |
| Fiyat okuma, 53–56 etiket (Colab, ilk deneme) | tam fiyat %66 · lira kısmı %75 |

Benzetimde ürünler yapay olarak silinip (düz renk / inpaint) yer değiştirildiği için bu değerler gerçek market denemeleriyle doğrulanacaktır. Ayrıntılar: [`edge/`](edge/).

## Mevcut durum

- [x] Pi 5 + AI HAT+ kurulumu, Hailo sürücüsü (HailoRT 4.23)
- [x] Ürün dedektörü eğitimi (YOLOv8n, YOLO26n, YOLO26s) ve Hailo-8L için derleme (HEF, INT8)
- [x] Pi'de hız ölçümü
- [x] "Referans al" karşılaştırması, Pi'de toplu benzetim ve karar kuralı eşik ayarı
- [x] Fiyat etiketi dedektörü ve ilk OCR denemesi
- [x] Web paneli arayüz tasarımı
- [ ] Gereksinim analizi ve sistem tasarımı raporu (yazılıyor)
- [ ] Back-end (ASP.NET Core + EF Core + PostgreSQL) — iskelet başladı
- [ ] Kamerayla canlı deneme (odak ve mesafe), Pi'de OCR süresi
- [ ] Blazor panel, karar destek ajanı, uç cihaz → sunucu bağlantısı
- [ ] Gerçek bir markette izinli deneme oturumları (müşteri yokken, yüzler bulanıklaştırılarak)
- [ ] CI/CD (GitHub Actions, Docker)

Final sunumu: Mayıs 2027.
