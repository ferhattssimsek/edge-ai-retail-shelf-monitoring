# agent/ — Karar destek ajanı (planlanan)

Ajan ayrı bir servis değil, back-end uygulamasının içinde çalışır (bellek içi kuyruk + arka plan işi).

- LLM destekli, araç kullanan ajan: raf durumu, stok, satış ve açık sipariş bilgisini araçlarla sorgular
- Kararlı uyarılardan görev önerileri ("reyona taşı", "ürünü yerine taşı", "etiketi güncelle") ve sipariş taslakları üretir; her öneride gerekçe metni zorunlu
- Sipariş miktarı formülle hesaplanır; ERP satış verisi yalnızca önceliklendirme ve gerekçede bağlam olarak kullanılır
- Öneriler müdür onaylayınca geçerli olur; onaysız sipariş yok
- LLM erişilemezse kural tabanlı öncelik (eksik ürün → boş yer → yanlış ürün → fiyat uyuşmazlığı) ve şablon gerekçe
- Değerlendirme için yalnızca kural tabanlı mod ayarı
