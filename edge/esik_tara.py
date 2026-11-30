#!/usr/bin/env python3
# Karar kuralı eşik taraması (30 Kas 2026; v2: ızgara genişletildi, P/R ve sınır uyarısı yazdırılıyor)
# Girdi: pi_toplu_benzetim.py'nin yazdığı benzetim_sonuc/ozellikler.csv (slot başına iou, benzerlik, doku, gerçek durum)
# Görüntüler sabit tohumla ikiye bölünür: 15 ayar (eşikler burada seçilir), 15 test (yalnızca raporlanır).
# Model gerekmez, sadece numpy; Pi'de birkaç saniyede biter.
#
# Kural (genelleştirilmiş C):
#   tespit   = iou >= iou_esik
#   dusuk    = benzerlik < eksik_benzerlik
#   eksik    = dusuk & ( (~tespit & doku < doku_tespitsiz) | (tespit & doku < doku_esik) )
#   degismis = ~eksik & benzerlik < yanlis_benzerlik & (tespit, degismis_tespit_ister=True ise)
# doku_tespitsiz = sonsuz ve degismis_tespit_ister = True iken bu kural raf_analiz.py'deki yöntem C ile aynıdır.
#
# Kullanım: python3 esik_tara.py --girdi benzetim_sonuc/ozellikler.csv --eski secilen_esikler.json
import argparse, csv, itertools, json
import numpy as np

INF = 9.0  # doku oranı en fazla 2 olduğundan "sonsuz" yerine yeter


def oku(yol):
    d = {k: [] for k in ('dosya', 'silme', 'iou', 'benzerlik', 'doku', 'gercek')}
    with open(yol, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            for k in d:
                d[k].append(r[k])
    for k in ('silme', 'iou', 'benzerlik', 'doku'):
        d[k] = np.array(d[k], dtype=np.float32)
    for k in ('dosya', 'gercek'):
        d[k] = np.array(d[k])
    return d


def karar(d, m, iou_esik, eksik_benzerlik, doku_esik, doku_tespitsiz, yanlis_benzerlik, degismis_tespit_ister):
    iou, b, doku = d['iou'][m], d['benzerlik'][m], d['doku'][m]
    t = iou >= iou_esik
    dusuk = b < eksik_benzerlik
    eksik = dusuk & ((~t & (doku < doku_tespitsiz)) | (t & (doku < doku_esik)))
    deg = ~eksik & (b < yanlis_benzerlik)
    if degismis_tespit_ister:
        deg &= t
    return eksik, deg


def f1(tahmin, gercek):
    tp = int((tahmin & gercek).sum()); th = int(tahmin.sum()); gr = int(gercek.sum())
    p = tp / th if th else 0.0; r = tp / gr if gr else 0.0
    return (2 * p * r / (p + r) if p + r else 0.0), p, r


def degerlendir(d, m, p):
    """Silme oranı başına eksik ve değişmiş F1/P/R; ayrıca ortalama skor."""
    sonuc = {}
    for oran in sorted(set(d['silme'][m].tolist())):
        mm = m & (d['silme'] == oran)
        e, g = karar(d, mm, **p)
        ge, gd = d['gercek'][mm] == 'eksik', d['gercek'][mm] == 'degismis'
        ef, ep, er = f1(e, ge); df, dp, dr = f1(g, gd)
        sonuc[f'%{int(round(oran * 100))}'] = dict(
            eksik=dict(F1=round(ef, 3), P=round(ep, 3), R=round(er, 3)),
            degismis=dict(F1=round(df, 3), P=round(dp, 3), R=round(dr, 3)),
            degisen_eksik_sayildi=int((e & gd).sum()), degisen_sayisi=int(gd.sum()))
    ort_e = np.mean([v['eksik']['F1'] for v in sonuc.values()])
    ort_d = np.mean([v['degismis']['F1'] for v in sonuc.values()])
    min_er = min(v['eksik']['R'] for v in sonuc.values())
    return sonuc, float(ort_e), float(ort_d), float(min_er)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', default='benzetim_sonuc/ozellikler.csv')
    ap.add_argument('--eski', default='secilen_esikler.json', help='şu anki eşikler (karşılaştırma için)')
    ap.add_argument('--model-adi', default='YOLOv8n')
    ap.add_argument('--min-eksik-R', type=float, default=0.95, help='ayar setinde eksik recall bu değerin altına düşmesin')
    ap.add_argument('--tohum', type=int, default=0)
    ap.add_argument('--cikti', default='benzetim_sonuc/esik_tarama.json')
    a = ap.parse_args()

    d = oku(a.girdi)
    dosyalar = sorted(set(d['dosya'].tolist()))
    sira = np.random.default_rng(a.tohum).permutation(len(dosyalar))
    yari = len(dosyalar) // 2
    ayar_d = sorted(dosyalar[i] for i in sira[:yari])
    test_d = sorted(dosyalar[i] for i in sira[yari:])
    ayar = np.isin(d['dosya'], ayar_d); test = np.isin(d['dosya'], test_d)
    print(f'Slot: {len(d["dosya"])}, görüntü: {len(dosyalar)} (ayar {len(ayar_d)}, test {len(test_d)})')

    # Şu anki eşikler (yöntem C)
    eski = dict(iou_esik=0.30, eksik_benzerlik=0.80, doku_esik=0.5, yanlis_benzerlik=0.40)
    try:
        s = json.load(open(a.eski)).get(a.model_adi, {}); s = s.get('C', s)
        eski.update({k: v for k, v in s.items() if k in eski})
    except (OSError, ValueError):
        pass
    eski.update(doku_tespitsiz=INF, degismis_tespit_ister=True)

    izgara = dict(
        iou_esik=[0.3, 0.4, 0.5, 0.6, 0.7],
        eksik_benzerlik=[0.75, 0.80, 0.85, 0.90, 0.95, 0.98],
        doku_esik=[0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3],
        doku_tespitsiz=[0.6, 0.8, 1.0, 1.2, 1.5, INF],
        yanlis_benzerlik=[0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55],
        degismis_tespit_ister=[True, False])
    anahtarlar = list(izgara)
    en_iyi, en_iyi_skor, sayac = None, -1.0, 0
    for degerler in itertools.product(*izgara.values()):
        p = dict(zip(anahtarlar, degerler))
        _, oe, od, mr = degerlendir(d, ayar, p)
        sayac += 1
        if mr < a.min_eksik_R:
            continue
        skor = (oe + od) / 2
        if skor > en_iyi_skor:
            en_iyi, en_iyi_skor = p, skor
    print(f'{sayac} kombinasyon denendi (ayar setinde, eksik R >= {a.min_eksik_R} koşuluyla).')
    if en_iyi is None:
        raise SystemExit('Koşulu sağlayan kombinasyon yok; --min-eksik-R değerini düşür.')

    for k, v in en_iyi.items():
        if isinstance(v, bool) or v == INF:
            continue
        if v in (izgara[k][0], izgara[k][-1]):
            print(f'UYARI: {k}={v} ızgaranın ucunda; daha geniş aralık denenmeli.')

    rapor = {'ayar_gorselleri': ayar_d, 'test_gorselleri': test_d, 'kosul_min_eksik_R': a.min_eksik_R,
             'eski_esikler': eski, 'yeni_esikler': en_iyi}
    for ad, p in (('eski', eski), ('yeni', en_iyi)):
        for kume, m in (('ayar', ayar), ('test', test)):
            sonuc, oe, od, _ = degerlendir(d, m, p)
            rapor[f'{ad}_{kume}'] = dict(ort_eksik_F1=round(oe, 3), ort_degismis_F1=round(od, 3), oranlar=sonuc)
    json.dump(rapor, open(a.cikti, 'w'), ensure_ascii=False, indent=2)

    def yaz(p):
        return ', '.join(f'{k}={"sonsuz" if v == INF else v}' for k, v in p.items())
    print('\nEski eşikler:', yaz(eski))
    print('Yeni eşikler:', yaz(en_iyi))
    print(f'\nTEST SETİ ({len(test_d)} görüntü, ayarda hiç kullanılmadı)')
    print(f'{"":8}{"eski eksik F1":>15}{"yeni eksik F1":>15}{"eski değişmiş F1":>18}{"yeni değişmiş F1":>18}{"değişen→eksik (eski/yeni)":>28}')
    for oran in rapor['eski_test']['oranlar']:
        e, y = rapor['eski_test']['oranlar'][oran], rapor['yeni_test']['oranlar'][oran]
        print(f'{oran:8}{e["eksik"]["F1"]:>15}{y["eksik"]["F1"]:>15}{e["degismis"]["F1"]:>18}{y["degismis"]["F1"]:>18}'
              f'{str(e["degisen_eksik_sayildi"]) + "/" + str(y["degisen_eksik_sayildi"]) + " (" + str(e["degisen_sayisi"]) + ")":>28}')
    print('\nTEST SETİ P / R (yeni eşikler)')
    for oran, y in rapor['yeni_test']['oranlar'].items():
        print(f'{oran:8} eksik P {y["eksik"]["P"]} R {y["eksik"]["R"]} | değişmiş P {y["degismis"]["P"]} R {y["degismis"]["R"]}')
    print(f'\nOrtalama (test): eksik F1 {rapor["eski_test"]["ort_eksik_F1"]} -> {rapor["yeni_test"]["ort_eksik_F1"]}, '
          f'değişmiş F1 {rapor["eski_test"]["ort_degismis_F1"]} -> {rapor["yeni_test"]["ort_degismis_F1"]}')
    print(f'Ayrıntı (P/R dahil): {a.cikti}')


if __name__ == '__main__':
    main()
