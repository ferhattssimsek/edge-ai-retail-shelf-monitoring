# Fiyat etiketi OCR çıktısından ana fiyatı seçen kurallar (v2 ve v3.1), 23 Kas 2026.
# v3.1: işaretli kuruşta ('EUR 26') boy sınırı gevşek; üst simge kuruş ana sayı seçilirse soldaki sayıya geçilir.
# OCR'ı çalıştırmadan, kaydedilmiş ham OCR çıktısı (metin + kutu) üzerinde de çalışır;
# böylece kurallar Colab'a gitmeden denenebilir.
import re
import numpy as np


# ---------------------------------------------------------------- v2 (ocr_deneme_v2.py'den aynen)
def ana_fiyat_v2(txts, kutular):
    aday = []
    for t, k in zip(txts, kutular):
        rakam = re.sub(r'[^0-9.,]', '', t.replace('O', '0').replace('o', '0'))
        if not re.search(r'\d', rakam):
            continue
        k = np.asarray(k)
        yuk = float(k[:, 1].max() - k[:, 1].min())
        aday.append((yuk, rakam, k))
    if not aday:
        return ''
    yuk, r, k = max(aday, key=lambda a: a[0])
    if re.fullmatch(r'\d{1,3}', r):
        for y2, r2, k2 in aday:
            if r2 != r and re.fullmatch(r'\d{2}', r2) and y2 < yuk and k2[:, 0].min() >= k[:, 0].max() - 0.2 * (k[:, 0].max() - k[:, 0].min()) \
                    and k2[:, 1].min() < k[:, 1].min() + 0.6 * yuk:
                return f'{r},{r2}'
    m = re.search(r'(\d+)[.,](\d{2})', r)
    if m:
        return f'{m.group(1)},{m.group(2)}'
    d = re.sub(r'\D', '', r)
    if len(d) >= 3:
        return f'{d[:-2]},{d[-2:]}'
    return d


# ---------------------------------------------------------------- v3
# Birim fiyat, gramaj, kampanya ve eski fiyat metinleri ana fiyat olamaz.
ATLA = re.compile(
    r'(/\s*k?g\b|\bkg\b|€\s*kg|per\s*(kg|lb|oz|ounce|l|100)|\bounce\b|le\s*kg|/\s*l\b|/\s*100|%'
    r'|\bfor\b|\bsave\b|\breg\b|\bwas\b|\bstatt\b|\beski\b|\bunit\b)', re.I)
GRAMAJ = re.compile(r'\d\s*(gr?|kg|ml|cl|l|oz|lb)\w?$', re.I)
# Fiyatın yanında anlam taşımayan ekler (para birimi, adet)
EKLER = re.compile(r'(/\s*(each|ea|stk|st|pc|pcs)\b|\b(each|ea)\b|la\s*pi[eè]ce|\bkr\b|eur|€|¤|\$|£|tl\b|₺)', re.I)
TAM_FIYAT = re.compile(r'(?<!\d)(\d{1,4})\s*(?:[.,]|eur|€|¤)\s*(\d{2})(?!\d)', re.I)


def _rakam_orani(t):
    """Para birimi/adet eklerini çıkardıktan sonra karakterlerin ne kadarı rakam."""
    s = EKLER.sub('', t)
    s = re.sub(r'(?<![a-z])s(?=\d)', '', s, flags=re.I)   # OCR $'ı 's' okuyabiliyor: s11.75
    alnum = [c for c in s if c.isalnum()]
    if not alnum:
        return 0.0
    return sum(c.isdigit() for c in alnum) / len(alnum)


def _kutu(k):
    k = np.asarray(k, dtype=float)
    return k[:, 0].min(), k[:, 1].min(), k[:, 0].max(), k[:, 1].max()


def adaylar_v3(txts, kutular):
    """Her OCR kutusunu sınıflar: 'tam' (12,34), 'tamsayi' (12), 'kurus' (,34 / -34 / €34 / EUR 34)."""
    sonuc = []
    for t, k in zip(txts, kutular):
        ham = (t or '').strip()
        if not re.search(r'\d', ham):          # içinde rakam yoksa (POTATOES, XODIC) aday değil
            continue
        if ATLA.search(ham) or GRAMAJ.search(ham):
            continue
        # O/o -> 0 sadece zaten rakam içeren metinde (13O -> 130)
        s = re.sub(r'(?<=\d)[Oo]|[Oo](?=\d)', '0', ham)
        if _rakam_orani(s) < 0.6:              # ESTA1869, PATE 3.6%MG gibi metin ağırlıklı kutular
            continue
        x1, y1, x2, y2 = _kutu(k)
        g = dict(metin=ham, x1=x1, y1=y1, x2=x2, y2=y2, h=y2 - y1, w=x2 - x1)
        m = TAM_FIYAT.search(EKLER.sub(lambda e: e.group(0) if e.group(0).lower() in ('eur', '€', '¤') else ' ', s))
        rakamlar = re.sub(r'\D', '', s)
        if m:
            g.update(tur='tam', tam=m.group(1), kurus=m.group(2))
        elif len(rakamlar) >= 5:               # barkod, ürün kodu
            continue
        elif re.fullmatch(r'\d{2}', rakamlar) and re.match(r'^\s*[^\w\s]|^\s*eur', s, re.I):
            g.update(tur='kurus', kurus=rakamlar)   # ,79  -01  €49  EUR 26
        else:
            g.update(tur='tamsayi', tam=rakamlar)
        sonuc.append(g)
    return sonuc


def kurus_bul(ana, adaylar):
    """Ana rakamın sağında, ondan küçük ve aynı yükseklik bandındaki en yakın 2 rakamlı kutu."""
    secenek = []
    for a in adaylar:
        if a is ana:
            continue
        iki = a.get('kurus') if a['tur'] == 'kurus' else (a['tam'] if a['tur'] == 'tamsayi' and len(a['tam']) == 2 else None)
        if not iki:
            continue
        xm, ym = (a['x1'] + a['x2']) / 2, (a['y1'] + a['y2']) / 2
        # kuruş ana rakamdan küçük yazılır; 'EUR 26', ',79' gibi işaretli kuruşta OCR kutusu
        # ana rakamla aynı boyda çıkabiliyor (v3 #55, #57), orada sınır gevşek
        sinir = 1.3 if a['tur'] == 'kurus' else 0.95
        if a['h'] >= sinir * ana['h']:
            continue
        if xm <= (ana['x1'] + ana['x2']) / 2:                  # sağında olmalı
            continue
        if a['x1'] > ana['x2'] + 1.5 * ana['h']:               # çok uzakta olmamalı
            continue
        if not (ana['y1'] - 0.2 * ana['h'] <= ym <= ana['y2'] + 0.1 * ana['h']):   # üstte ya da altta olabilir (1€20, 56⁵⁰)
            continue
        secenek.append((max(0.0, a['x1'] - ana['x2']), iki))
    return min(secenek)[1] if secenek else None


def ana_fiyat_v3(txts, kutular, detay=False):
    """Dönüş: fiyat metni ('12,34' / '12' / ''); detay=True ise (fiyat, ana_kutu, kuruş_eksik_mi).
    Kuruş okunamadıysa sadece tam sayı döner (23 Kas kararı: karşılaştırma tam sayı üzerinden)."""
    ad = adaylar_v3(txts, kutular)
    adaylar = [a for a in ad if a['tur'] in ('tam', 'tamsayi')]
    if not adaylar:
        return ('', None, False) if detay else ''
    # En büyük yazı ana fiyattır; tam fiyat biçimindekiler (12,34) hafif öncelikli
    ana = max(adaylar, key=lambda a: a['h'] * (1.15 if a['tur'] == 'tam' else 1.0))
    kurus_eksik = False
    # Seçilen 2 haneli sayı aslında üst simge kuruş olabilir (4⁹⁹: OCR '99' kutusunu '4'ten uzun çizdi, v3 #47).
    # Hemen solunda, ondan aşağıda duran ve boyu yakın 1-2 haneli bir sayı varsa ana fiyat odur.
    if ana['tur'] == 'tamsayi' and len(ana['tam']) == 2:
        ym = (ana['y1'] + ana['y2']) / 2
        for a in adaylar:
            if a is ana or a['tur'] != 'tamsayi' or len(a['tam']) > 2:
                continue
            if (a['x2'] <= ana['x1'] + 0.5 * ana['w'] and a['x2'] >= ana['x1'] - 0.5 * ana['h']
                    and a['h'] >= 0.8 * ana['h'] and (a['y1'] + a['y2']) / 2 > ym + 0.25 * ana['h']):
                return (f"{a['tam']},{ana['tam']}", a, False) if detay else f"{a['tam']},{ana['tam']}"
    if ana['tur'] == 'tam':
        fiyat = f"{ana['tam']},{ana['kurus']}"
    else:
        d = ana['tam']
        k = kurus_bul(ana, ad) if len(d) <= 2 else None
        if k:
            fiyat = f'{d},{k}'
        elif len(d) >= 3:                                      # 5650 -> 56,50 (üst simge kuruş bitişik okunmuş)
            fiyat = f'{d[:-2]},{d[-2:]}'
        else:
            fiyat, kurus_eksik = d, True                       # kuruş okunamadı, tam sayı yeterli
    return (fiyat, ana, kurus_eksik) if detay else fiyat
