# Okunan fiyatları elle hazırlanmış doğru fiyat tablosuyla karşılaştırır.
# Kullanım: from degerlendir import degerlendir; degerlendir(tahminler, 'dogru_fiyatlar.csv')
import csv


def normal(f):
    """'56,50' / '56.50' / '056,5' gibi yazımları karşılaştırılabilir hale getirir."""
    f = (f or '').strip().replace('.', ',')
    if not f:
        return ''
    if ',' in f:
        t, k = f.split(',', 1)
        t = t.lstrip('0') or '0'
        k = (k + '00')[:2]
        return f'{t},{k}'
    return f.lstrip('0') or '0'


def tam_sayi(f):
    return normal(f).split(',')[0] if f else ''


def kategori(tahmin, dogru):
    t, d = normal(tahmin), normal(dogru)
    if not t:
        return 'bos'
    if t == d:
        return 'tam_dogru'
    if tam_sayi(t) == tam_sayi(d):
        return 'tam_sayi_dogru'
    return 'yanlis'


def oku_dogru(yol):
    return list(csv.DictReader(open(yol, encoding='utf-8')))


def degerlendir(tahminler, dogru_yol, sadece_emin=True):
    """tahminler: sıra numarasına göre fiyat listesi (v2/v3 çıktısı).
    Dönüş: özet sözlüğü ve satır bazında sonuç listesi."""
    satirlar = oku_dogru(dogru_yol)
    if len(tahminler) != len(satirlar):
        raise ValueError(f'{len(tahminler)} tahmin var, doğru tablosunda {len(satirlar)} satır var')
    ozet = dict(tam_dogru=0, tam_sayi_dogru=0, yanlis=0, bos=0, degerlendirilen=0, okunamaz=0, okunamaz_ama_fiyat_verdi=0,
                sadece_tam_sayi_belli=0, sadece_tam_sayi_belli_dogru=0)
    detay = []
    for s, t in zip(satirlar, tahminler):
        if s['emin'] == 'okunamaz':
            ozet['okunamaz'] += 1
            if normal(t):
                ozet['okunamaz_ama_fiyat_verdi'] += 1
            detay.append((s['sira'], t, '', 'okunamaz'))
            continue
        if s['emin'] == 'tam_sayi':                # kuruşu insan da okuyamıyor: sadece tam sayı ölçüsüne girer
            ozet['sadece_tam_sayi_belli'] += 1
            dogru_mu = bool(normal(t)) and tam_sayi(t) == tam_sayi(s['dogru_fiyat'])
            ozet['sadece_tam_sayi_belli_dogru'] += dogru_mu
            detay.append((s['sira'], t, s['dogru_fiyat'], 'tam_sayi_ok' if dogru_mu else 'tam_sayi_yanlis'))
            continue
        if sadece_emin and s['emin'] != 'evet':
            detay.append((s['sira'], t, s['dogru_fiyat'], 'emin_degil'))
            continue
        k = kategori(t, s['dogru_fiyat'])
        ozet[k] += 1
        ozet['degerlendirilen'] += 1
        detay.append((s['sira'], t, s['dogru_fiyat'], k))
    n = ozet['degerlendirilen'] or 1
    ozet['tam_dogru_oran'] = round(ozet['tam_dogru'] / n, 3)
    # Tam sayı ölçüsü: kuruşu belli etiketler + sadece tam sayısı belli etiketler
    n2 = n + ozet['sadece_tam_sayi_belli']
    ozet['tam_sayi_degerlendirilen'] = n2
    ozet['en_az_tam_sayi_oran'] = round((ozet['tam_dogru'] + ozet['tam_sayi_dogru'] + ozet['sadece_tam_sayi_belli_dogru']) / n2, 3)
    return ozet, detay
