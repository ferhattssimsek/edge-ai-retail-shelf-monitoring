#!/usr/bin/env python3
# Pi 5'te fiyat okuma (RapidOCR) süresi ve doğruluğu (30 Kas 2026)
# ocr_deneme_v3.py'deki (Colab) seçim ve kırpmanın aynısı: Open Food Facts price-tag-detection val setinden
# 30 görüntü (seed 0), her görüntüde en büyük 3 etiket -> 65 kırpıntı. OCR Pi CPU'sunda çalışır.
# Etiket tespiti burada yalnızca kırpıntıları üretmek için CPU'da (.pt) yapılır; süre ölçümüne katılmaz.
#
# Aynı klasörde olmalı: ocr_kurallari.py, degerlendir.py, dogru_fiyatlar.csv, etiket_best.pt
# İsteğe bağlı: ham_ocr_colab.json (Colab çıktısı; okunan metinler Colab'la karşılaştırılır)
# Kurulum (venv açıkken, bir kez): pip install "rapidocr>=3.4,<3.5" onnxruntime huggingface_hub pyarrow
# Çalıştırma: python3 ocr_pi_olcum.py
# Çıktı: ocr_pi_sonuc/ (ozet.json, karsilastirma.csv, ham_ocr.json)
import csv, glob, io, json, os, platform, random, sys, time

BURASI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BURASI)
VERI = os.path.join(BURASI, 'ocr_veri')
CIKTI = os.path.join(BURASI, 'ocr_pi_sonuc')
N_GORUNTU, KIRP_BASINA = 30, 3  # Colab v2/v3 ile aynı

for gerekli in ('ocr_kurallari.py', 'degerlendir.py', 'dogru_fiyatlar.csv', 'etiket_best.pt'):
    if not os.path.exists(os.path.join(BURASI, gerekli)):
        raise SystemExit(f'Eksik dosya: {gerekli} (bu betikle aynı klasörde olmalı)')

import cv2
import numpy as np
from PIL import Image
import ocr_kurallari as kurallar
import degerlendir as dg

# 1) Val görüntüleri (yalnızca val bölümü, bir kez indirilir)
VAL_DIZIN = os.path.join(VERI, 'val')
VAL = sorted(glob.glob(os.path.join(VAL_DIZIN, '*.jpg')))
if not VAL:
    print('price-tag-detection val görüntüleri indiriliyor (bir kez)...', flush=True)
    from huggingface_hub import snapshot_download
    import pyarrow.parquet as pq
    kaynak = snapshot_download('openfoodfacts/price-tag-detection', repo_type='dataset',
                               allow_patterns=['data/val-*'], local_dir=os.path.join(VERI, 'hf'))
    os.makedirs(VAL_DIZIN, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(kaynak, 'data', 'val-*.parquet'))):
        for r in pq.read_table(f, columns=['image_id', 'image']).to_pylist():
            ad = str(r['image_id']).replace('/', '_')
            Image.open(io.BytesIO(r['image']['bytes'])).convert('RGB').save(os.path.join(VAL_DIZIN, f'{ad}.jpg'), quality=95)
    VAL = sorted(glob.glob(os.path.join(VAL_DIZIN, '*.jpg')))
print('Val görüntüsü:', len(VAL), flush=True)

# 2) Kırpıntılar (Colab'daki ile aynı seçim ve kırpma)
from ultralytics import YOLO
dedektor = YOLO(os.path.join(BURASI, 'etiket_best.pt'))
secim = random.Random(0).sample(VAL, min(N_GORUNTU, len(VAL)))
kirpintilar, adlar = [], []
for yol in secim:
    img = cv2.imread(yol)
    h, w = img.shape[:2]
    kutular = dedektor.predict(img, conf=0.4, imgsz=640, verbose=False)[0].boxes.xyxy.cpu().numpy()
    if len(kutular) == 0:
        continue
    alan = (kutular[:, 2] - kutular[:, 0]) * (kutular[:, 3] - kutular[:, 1])
    for k in kutular[np.argsort(-alan)[:KIRP_BASINA]]:
        x1, y1, x2, y2 = k
        bw, bh = x2 - x1, y2 - y1
        x1, x2 = int(max(0, x1 - 0.10 * bw)), int(min(w, x2 + 0.10 * bw))
        y1, y2 = int(max(0, y1 - 0.15 * bh)), int(min(h, y2 + 0.15 * bh))
        kirp = img[y1:y2, x1:x2]
        if kirp.size == 0:
            continue
        pay = int(0.25 * max(kirp.shape[:2]))
        kirp = cv2.copyMakeBorder(kirp, pay, pay, pay, pay, cv2.BORDER_REPLICATE)
        olcek = max(1.0, 256 / kirp.shape[0])
        buyuk = cv2.resize(kirp, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_CUBIC) if olcek > 1 else kirp
        kirpintilar.append(buyuk)
        adlar.append(os.path.basename(yol))
print('Kırpıntı:', len(kirpintilar), flush=True)

# 3) OCR (Pi CPU), ısınma çağrısından sonra her kırpıntı ayrı ölçülür
from rapidocr import RapidOCR
try:
    motor = RapidOCR(params={'Det.box_thresh': 0.3, 'Det.unclip_ratio': 2.0})
    surum = 'RapidOCR, box_thresh 0.3, unclip 2.0'
except Exception as e:
    print('Parametreler kabul edilmedi, varsayılan:', e)
    motor, surum = RapidOCR(), 'RapidOCR varsayılan'
try:
    import importlib.metadata as md
    surum += f" (rapidocr {md.version('rapidocr')}, onnxruntime {md.version('onnxruntime')})"
except Exception:
    pass

t0 = time.perf_counter()
motor(kirpintilar[0])
isinma_ms = (time.perf_counter() - t0) * 1000
ham, sureler = [], []
for i, (k, ad) in enumerate(zip(kirpintilar, adlar)):
    t0 = time.perf_counter()
    o = motor(k)
    ms = (time.perf_counter() - t0) * 1000
    sureler.append(ms)
    txts = [str(t) for t in (getattr(o, 'txts', None) or [])]
    bx = getattr(o, 'boxes', None)
    bx = [] if bx is None else [np.asarray(b).tolist() for b in bx]
    ham.append(dict(sira=i, goruntu=ad, txts=txts, kutular=bx, ocr_ms=round(ms, 1)))
    print(f'[{i + 1}/{len(kirpintilar)}] {ms:.0f} ms  {" | ".join(txts)[:60]}', flush=True)
os.makedirs(CIKTI, exist_ok=True)
json.dump(dict(ocr=surum, kirpintilar=ham), open(os.path.join(CIKTI, 'ham_ocr.json'), 'w'), ensure_ascii=False)

s = np.array(sureler)
ozet = dict(ocr=surum, cihaz=platform.machine(), kirpinti=len(ham), isinma_ms=round(isinma_ms, 1),
            ocr_ms=dict(ortalama=round(float(s.mean()), 1), medyan=round(float(np.median(s)), 1),
                        p95=round(float(np.percentile(s, 95)), 1), en_az=round(float(s.min()), 1), en_cok=round(float(s.max()), 1)))

# 4) Doğruluk: doğru fiyat tablosu aynı kırpıntılara aitse
dogru = dg.oku_dogru(os.path.join(BURASI, 'dogru_fiyatlar.csv'))
if adlar == [d['goruntu'] for d in dogru]:
    v2 = [kurallar.ana_fiyat_v2(r['txts'], r['kutular']) if r['kutular'] else '' for r in ham]
    v3 = [kurallar.ana_fiyat_v3(r['txts'], r['kutular']) if r['kutular'] else '' for r in ham]
    oz2, det2 = dg.degerlendir(v2, os.path.join(BURASI, 'dogru_fiyatlar.csv'))
    oz3, det3 = dg.degerlendir(v3, os.path.join(BURASI, 'dogru_fiyatlar.csv'))
    ozet.update(v2=oz2, v3=oz3)
    with open(os.path.join(CIKTI, 'karsilastirma.csv'), 'w', newline='', encoding='utf-8') as f:
        yaz = csv.writer(f)
        yaz.writerow(['sira', 'goruntu', 'dogru', 'emin', 'v2', 'v3', 'v2_sonuc', 'v3_sonuc', 'ocr_ms', 'metin'])
        for d, a, b, x, y, r in zip(dogru, v2, v3, det2, det3, ham):
            yaz.writerow([d['sira'], d['goruntu'], d['dogru_fiyat'], d['emin'], a, b, x[3], y[3], r['ocr_ms'], ' | '.join(r['txts'])])
else:
    print(f'UYARI: kırpıntı sırası doğru fiyat tablosuyla uyuşmuyor ({len(adlar)} / {len(dogru)}); doğruluk hesaplanmadı.')

# 5) Colab'la aynı metin mi?
colab_yol = os.path.join(BURASI, 'ham_ocr_colab.json')
if os.path.exists(colab_yol):
    c = json.load(open(colab_yol))
    c = c.get('kirpintilar', c)
    if len(c) == len(ham):
        ozet['colab_ile_ayni_metin'] = sum(a['txts'] == b['txts'] for a, b in zip(ham, c))
        ozet['colab_ocr_ms_ortalama'] = round(float(np.mean([b.get('ocr_ms', np.nan) for b in c])), 1)

json.dump(ozet, open(os.path.join(CIKTI, 'ozet.json'), 'w'), ensure_ascii=False, indent=2)
print('\nÖZET')
print(f"OCR: {surum}")
o = ozet['ocr_ms']
print(f"Kırpıntı başına (Pi 5 CPU): ortalama {o['ortalama']} ms, medyan {o['medyan']} ms, p95 {o['p95']} ms "
      f"(en az {o['en_az']}, en çok {o['en_cok']}); ısınma {ozet['isinma_ms']} ms")
if 'v3' in ozet:
    for ad in ('v2', 'v3'):
        z = ozet[ad]
        print(f"{ad}: tam fiyat {z['tam_dogru']}/{z['degerlendirilen']} ({z['tam_dogru_oran']:.1%}), "
              f"lira kısmı {z['en_az_tam_sayi_oran']:.1%} ({z['tam_sayi_degerlendirilen']} etiket), "
              f"okunamaza fiyat uydurma {z['okunamaz_ama_fiyat_verdi']}/{z['okunamaz']}")
if 'colab_ile_ayni_metin' in ozet:
    print(f"Colab'la aynı OCR metni: {ozet['colab_ile_ayni_metin']}/{len(ham)} kırpıntı; Colab CPU ortalaması {ozet['colab_ocr_ms_ortalama']} ms")
print(f'Dosyalar: {CIKTI}/')
