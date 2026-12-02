---
name: "RafGöz — Akıllı Raf Takibi"
description: "Tek bir mağaza müdürünün tek bir makarna rafını (Raf A1) izlediği sade, açık temalı karar destek paneli."
---

# RafGöz — Akıllı Raf Takibi
## Overview
Tek bir mağaza müdürünün tek bir makarna rafını (Raf A1) izlediği sade, açık temalı karar destek paneli. Rafın yanındaki cihaz rafı analiz eder; sunucuya yalnızca sonuç gelir. Web panelinde fotoğraf ya da görüntü yoktur; raf her zaman “raf şeması” olarak çizilir. Bütün metin Türkçe.
## Colors
- Ana renk (birincil düğme, seçili menü): #003653, üstünde beyaz yazı. İkincil düğme: beyaz zemin, #003653 çerçeve ve yazı.
- Zemin #F9F9FC · Kart #FFFFFF, 1 px çerçeve #C1C7CE · Yazı #1A1C1E · İkincil yazı #41474D
- Dolu yer: dolgu #E3F5EB, çerçeve #1E7E48
- Boş yer (B) ve Eksik ürün: kesikli çerçeve #B45309, zemin #FEF3C7, yazı #78350F
- Yanlış ürün (Y): dolgu #BA1A1A, içinde beyaz “Y”; rozet zemini #FFDAD6, yazı #93000A
- Fiyat uyuşmazlığı (₺): rozet #7C3AED, içinde beyaz “₺”; açık zemin #EDE9FE, yazı #5B21B6
- Kamera kayması ve bağlantı yok: yazı #41474D, zemin #EDEEF1
- Uyumlu / Tamamlandı: yazı #13522E, zemin #E3F5EB · Bilgi: yazı #175CD3, zemin #D1E9FF

```yaml
colors:
  primary: "#003653"
  on-primary: "#FFFFFF"
  surface: "#F9F9FC"
  on-surface: "#1A1C1E"
  on-surface-muted: "#41474D"
  card: "#FFFFFF"
  on-card: "#1A1C1E"
  outline: "#C1C7CE"
  filled: "#E3F5EB"
  on-filled: "#13522E"
  filled-border: "#1E7E48"
  empty: "#FEF3C7"
  on-empty: "#78350F"
  empty-border: "#B45309"
  wrong: "#BA1A1A"
  on-wrong: "#FFFFFF"
  wrong-badge: "#FFDAD6"
  on-wrong-badge: "#93000A"
  price: "#7C3AED"
  on-price: "#FFFFFF"
  price-badge: "#EDE9FE"
  on-price-badge: "#5B21B6"
  neutral-badge: "#EDEEF1"
  on-neutral-badge: "#41474D"
  info: "#D1E9FF"
  on-info: "#175CD3"
  scrim: "#1A1C1E"
```

## Typography
Başlıklar Red Hat Text (sayfa 24/700, bölüm 18/600), gövde Instrument Sans 14/400, saat ve yer kodları Source Code Pro. Sayılar tablo hizalı. Biçim: 21,90 ₺ · %92 · (59/64) · 14:32:20. Büyük harfli başlık yok.

```yaml
typography:
  headline-lg:
    fontFamily: "Red Hat Text"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Red Hat Text"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.15px
  title-md:
    fontFamily: "Red Hat Text"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
  mono-md:
    fontFamily: "Source Code Pro"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Source Code Pro"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout
Masaüstü 1440 px: sol menü 240 px, üst çubuk 64 px, kart aralığı 16 px, köşe 8 px. Telefon 390 px: menü hamburger, dokunma alanı en az 44 px. Raf cihazı ekranı yatay 800×480: yazı en az 20 px, düğme en az 60 px yüksek.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  sidebar-width: 240px
  topbar-height: 64px

rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  full: 9999px

motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Components
- Sol menü (sıra sabit): Genel Bakış · Raf · Uyarılar · Ajan Önerileri · Görevler · Fiyat Kontrolü · Raporlar · Cihaz ve Ayarlar. Varsayılan sayaçlar: Uyarılar (4) ve Ajan Önerileri (3) renkli, Görevler (2) gri. Bir işlemin sonrasını gösteren ekranda sayaç o işleme göre değişir. Menü altında küçük gri “Stok verisi: simüle ERP (salt okunur)”.
- Üst çubuk: solda “RafGöz · Demo mağaza · Raf A1”, sağda “Ahmet Yılmaz · Mağaza Müdürü” ve [Çıkış] ikon düğmesi.
- Sayfa başlığının altında “Son analiz 14:32:20 · her 20 sn”.
- Raf şeması: 4 satır × 16 kutu; kutu genişlikleri hafifçe farklı (cihazın bulduğu ürün kutularına göre, eşit ızgara değil). Solda “Kat 1 (üst)” … “Kat 4 (alt)”, satır üstünde ürün grubu adları, satır altında ince etiket şeridi. Durum her zaman renk ve harfle: B, Y, ₺. Altında yazılı lejant.
- Rozet: açık zemin, koyu yazı, ikon; hap biçimli.
- Pencere: ortada; arka plan #1A1C1E %40 ve bulanık; köşe 12 px; Escape ve dışarı tıklama kapatır.
- Bildirim: ekranın altında tek satır kısa metin.

## İş kuralları (her ekranda geçerli)
- Kullanıcı: Sistemi yalnızca mağaza müdürü kullanır. Personel hesabı, kişi adı, “Atandı”, “Personel seçimi”, “Yeniden ata” yoktur. Müdür görevi o an mağazadaki personele kendisi iletir.
- Uyarı türleri: Boş yer · Eksik ürün (ürünün bütün yerleri boş) · Yanlış ürün · Fiyat uyuşmazlığı · Kamera kayması. Uyarı, aynı sonuç art arda 2 analizde görülünce açılır; durum art arda 2 analizde düzelince kendiliğinden kapanır.
- Ajan her uyarı için görev önerisi hazırlar: boş yer ve eksik ürün → depodan rafa taşı; yanlış ürün → ürünü yerine taşı; fiyat uyuşmazlığı → etiketi güncelle. Gerekirse sipariş taslağı da hazırlar. Kamera kaymasında ajan çalışmaz.
- Görev önerisi: Onay bekliyor → [Onayla] → Görev listesinde → raf düzelince Kendiliğinden kapandı; ya da [Reddet] → Reddedildi; uyarı önce kapanırsa Geçersiz. Panelde elle görev oluşturma, “Yanlış alarm” ve görev iptali yoktur.
- Sipariş taslağı: Onay bekliyor → Onaylandı ya da Reddedildi; Onaylandı → [Teslim alındı olarak işaretle] → Teslim alındı. Sistem tedarikçiye sipariş göndermez.
- Sayıları kural motoru hesaplar; dil modeli (LLM) yalnızca öncelik ve gerekçe yazar, görüntü görmez. Dil modeline ulaşılamazsa öneri kural tabanlı ve şablon gerekçeyle gelir.
- Referans: Raf cihazının ekranından alınır; web panelindeki Referans Onayı ekranında bütün yerler ürünle eşlenip raf derinliği girilince onaylanır ya da reddedilir. Onaylanana kadar analiz önceki referansla sürer.
- Depo stoğu ve sistem fiyatı simüle ERP'den salt okunur gelir; panelde yalnızca raf derinliği ve güvenlik stoğu düzenlenir. Analiz ayarları cihazdadır ve panelde salt okunurdur; panelden cihaza komut gönderilmez.
## Do's and Don'ts
- Yer adı her zaman “Kat 2 · Yer 5”.
- Renk her zaman harf ya da yazıyla birlikte.
- Düğme adları sabit: “Ajan önerisini incele”, “Onayla”, “Reddet”, “Göreve git”, “Uyarıyı aç”, “Teslim alındı olarak işaretle”.
- Kullanılmayacak: fotoğraf ve görsel yer tutucu (yalnızca cihaz ekranındaki referans karesi hariç), Ahmet Yılmaz dışında kişi adı, “Atandı”, “Acil”, “Geri al”, “slot”, “planogram”, “canlı”, “gerçek zamanlı”, “FPS”, İngilizce kelime.
