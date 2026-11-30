# backend/ — Sunucu (geliştiriliyor)

**Planlanan yapı:**
- ASP.NET Core (.NET), Controller tabanlı katmanlı mimari: Controller → Service → Repository
- EF Core + PostgreSQL. `public` şeması: raflar, referanslar, slotlar, uyarılar, görevler, sipariş taslakları. `erp` şeması: simüle ERP (ürün, depo stoğu, sistem fiyatı, satış), salt okunur veritabanı rolüyle okunur (`IErpOkuyucu`)
- Uç cihaz API'si: analiz sonuçlarını (JSON) alır; yalnızca kararlı sonuçtan uyarı üretir
- Karar destek ajanı ve Blazor panel aynı uygulamada (bkz. [`agent/`](../agent/), [`web/`](../web/))
- Docker Compose: API ve veritabanı ayrı servis
