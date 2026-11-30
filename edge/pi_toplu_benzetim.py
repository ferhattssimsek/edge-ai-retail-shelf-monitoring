#!/usr/bin/env python3
# Pi'de toplu benzetim: pi_test.zip'teki 30 SKU-110K görüntüsüyle "referans al" yaklaşımını dener (30 Kas 2026)
# Her görüntü için: referans = ham görüntü, slotlar = modelin referansta bulduğu kutular.
# Slotların bir kısmı silinir (koyu/açık düz renk ya da inpaint), kalanların bir kısmının yerine
# uzaktaki başka bir ürün yapıştırılır; sonra güncel görüntü raf_analiz ile karşılaştırılır.
# Kamera kullanmaz.
#
# Kullanım (Pi'de, ~/raf klasöründe, venv açıkken):
#   python3 pi_toplu_benzetim.py --model best_hailo_model --veri pi_test --esikler secilen_esikler.json
# Çıktı: benzetim_sonuc/ altında sonuclar.csv (görüntü başına), ozellikler.csv (slot başına: iou, benzerlik,
#        doku, gerçek durum — esik_tara.py bunu kullanır), ozet.json, ornek_*.jpg (ilk 3 görüntü)
# v2 (30 Kas 2026): ozellikler.csv eklendi.
import argparse, csv, glob, json, os, sys, time
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import raf_analiz as R


def tespit(model, img, conf):
    r = model.predict(img, conf=conf, iou=0.7, imgsz=640, max_det=1000, verbose=False)[0]
    return r.boxes.xyxy.cpu().numpy()


def sil(img, kutu, yontem):
    x1, y1, x2, y2 = [int(round(v)) for v in kutu]
    if yontem == 'koyu':
        img[y1:y2, x1:x2] = (25, 25, 25)
    elif yontem == 'acik':
        img[y1:y2, x1:x2] = (225, 225, 225)
    else:  # inpaint
        maske = np.zeros(img.shape[:2], np.uint8)
        maske[y1:y2, x1:x2] = 255
        img[:] = cv2.inpaint(img, maske, 3, cv2.INPAINT_TELEA)


def degistir(img, kaynak_img, hedef, kaynak):
    hx1, hy1, hx2, hy2 = [int(round(v)) for v in hedef]
    kx1, ky1, kx2, ky2 = [int(round(v)) for v in kaynak]
    parca = kaynak_img[ky1:ky2, kx1:kx2]
    if parca.size == 0 or hx2 <= hx1 or hy2 <= hy1:
        return False
    img[hy1:hy2, hx1:hx2] = cv2.resize(parca, (hx2 - hx1, hy2 - hy1))
    return True


def benzetim(img, kutular, silme, degisim, rng):
    """Güncel görüntüyü üretir; silinen ve değiştirilen slot indekslerini döndürür."""
    n = len(kutular)
    cur = img.copy()
    sira = rng.permutation(n)
    n_sil = int(round(n * silme))
    silinen = sorted(sira[:n_sil].tolist())
    kalan = sira[n_sil:]
    n_deg = int(round(len(kalan) * degisim))
    degisen = []
    merkez = np.c_[(kutular[:, 0] + kutular[:, 2]) / 2, (kutular[:, 1] + kutular[:, 3]) / 2]
    for i in kalan[:n_deg]:
        uzak = int(np.argmax(np.linalg.norm(merkez - merkez[i], axis=1)))  # en uzak ürün: görünüşü büyük olasılıkla farklı
        if degistir(cur, img, kutular[i], kutular[uzak]):
            degisen.append(int(i))
    for i in silinen:
        sil(cur, kutular[i], rng.choice(['koyu', 'acik', 'inpaint']))
    return cur, set(silinen), set(degisen)


def prf(tahmin, gercek):
    tp = len(tahmin & gercek)
    p = tp / len(tahmin) if tahmin else 0.0
    r = tp / len(gercek) if gercek else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return tp, p, r, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--veri', default='pi_test', help='pi_test.zip açılmış klasör (içinde gorseller/)')
    ap.add_argument('--esikler', default=None)
    ap.add_argument('--model-adi', default='YOLOv8n')
    ap.add_argument('--conf', type=float, default=0.30)
    ap.add_argument('--silme', default='0.05,0.15,0.30', help='silinecek ürün oranları (virgülle)')
    ap.add_argument('--degisim', type=float, default=0.05, help='kalan ürünlerden yeri değiştirilecek oran')
    ap.add_argument('--cikti', default='benzetim_sonuc')
    ap.add_argument('--tohum', type=int, default=0)
    a = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(a.model)
    esik = dict(R.VARSAYILAN)
    if a.esikler and os.path.exists(a.esikler):
        s = json.load(open(a.esikler)).get(a.model_adi, {})
        s = s.get('C', s)
        esik.update({k: v for k, v in s.items() if k in esik})
    print('Eşikler:', esik, flush=True)

    dosyalar = sorted(glob.glob(os.path.join(a.veri, 'gorseller', '*.jpg')))
    if not dosyalar:
        raise SystemExit(f"{a.veri}/gorseller/ altında görüntü yok. pi_test.zip'i ~/raf içinde açtın mı?")
    os.makedirs(a.cikti, exist_ok=True)
    oranlar = [float(x) for x in a.silme.split(',')]
    satirlar, ozellik = [], []
    model.predict(cv2.imread(dosyalar[0]), imgsz=640, verbose=False)  # ısınma (ilk çağrı yavaş olur)

    for gi, yol in enumerate(dosyalar):
        ad = os.path.basename(yol)
        img = cv2.imread(yol)
        if img is None:
            print('Okunamadı:', ad); continue
        t0 = time.time()
        ref_k = tespit(model, img, a.conf)
        t_ref = (time.time() - t0) * 1000
        if len(ref_k) < 5:
            print(f'{ad}: referansta yalnızca {len(ref_k)} kutu, atlandı'); continue
        for oi, oran in enumerate(oranlar):
            rng = np.random.default_rng(a.tohum + 1000 * gi + oi)
            cur, silinen, degisen = benzetim(img, ref_k, oran, a.degisim, rng)
            t1 = time.time()
            cur_k = tespit(model, cur, a.conf)
            t2 = time.time()
            s = R.raf_durumu(img, ref_k, cur, cur_k, **esik)
            t3 = time.time()
            for i in range(len(ref_k)):
                ozellik.append((ad, oran, i, round(float(s['iou'][i]), 4), round(float(s['skor'][i]), 4),
                                round(float(s['doku'][i]), 4),
                                'eksik' if i in silinen else ('degismis' if i in degisen else 'tamam')))
            eksik = {i for i, d in enumerate(s['durum']) if d == 'eksik'}
            deg = {i for i, d in enumerate(s['durum']) if d == 'degismis'}
            e_tp, e_p, e_r, e_f = prf(eksik, silinen)
            d_tp, d_p, d_r, d_f = prf(deg, degisen)
            satirlar.append(dict(
                dosya=ad, silme=oran, slot=len(ref_k), silinen=len(silinen), degisen=len(degisen),
                eksik_tahmin=len(eksik), eksik_tp=e_tp, eksik_P=round(e_p, 3), eksik_R=round(e_r, 3), eksik_F1=round(e_f, 3),
                degismis_tahmin=len(deg), degismis_tp=d_tp, degismis_P=round(d_p, 3), degismis_R=round(d_r, 3), degismis_F1=round(d_f, 3),
                degisen_eksik_sayildi=len(eksik & degisen),
                ref_tespit_ms=round(t_ref, 1), tespit_ms=round((t2 - t1) * 1000, 1), karsilastirma_ms=round((t3 - t2) * 1000, 1)))
            if gi < 3 and oi == 1:
                cv2.imwrite(os.path.join(a.cikti, f'ornek_{gi + 1}.jpg'),
                            np.hstack([R.ciz(img, ref_k, ['tamam'] * len(ref_k)), R.ciz(cur, ref_k, s['durum'])]))
        print(f'[{gi + 1}/{len(dosyalar)}] {ad}: {len(ref_k)} slot', flush=True)

    with open(os.path.join(a.cikti, 'sonuclar.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader(); w.writerows(satirlar)

    with open(os.path.join(a.cikti, 'ozellikler.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['dosya', 'silme', 'slot', 'iou', 'benzerlik', 'doku', 'gercek'])
        w.writerows(ozellik)

    # Özet: oran başına toplam (mikro) P/R/F1 ve ortalama süreler
    ozet = {'goruntu': len({s['dosya'] for s in satirlar}), 'esikler': esik, 'conf': a.conf, 'degisim': a.degisim, 'oranlar': {}}
    for oran in oranlar:
        ss = [s for s in satirlar if s['silme'] == oran]
        def mikro(tp, tahmin, gercek):
            tp, th, gr = sum(s[tp] for s in ss), sum(s[tahmin] for s in ss), sum(s[gercek] for s in ss)
            p = tp / th if th else 0.0; r = tp / gr if gr else 0.0
            return dict(P=round(p, 3), R=round(r, 3), F1=round(2 * p * r / (p + r), 3) if p + r else 0.0, tp=tp, tahmin=th, gercek=gr)
        ozet['oranlar'][f'%{int(oran * 100)}'] = dict(
            eksik=mikro('eksik_tp', 'eksik_tahmin', 'silinen'),
            degismis=mikro('degismis_tp', 'degismis_tahmin', 'degisen'),
            degisen_eksik_sayildi=sum(s['degisen_eksik_sayildi'] for s in ss),
            ort_slot=round(float(np.mean([s['slot'] for s in ss])), 1),
            ort_tespit_ms=round(float(np.mean([s['tespit_ms'] for s in ss])), 1),
            ort_karsilastirma_ms=round(float(np.mean([s['karsilastirma_ms'] for s in ss])), 1))
    json.dump(ozet, open(os.path.join(a.cikti, 'ozet.json'), 'w'), ensure_ascii=False, indent=2)
    print('\nÖZET')
    print(json.dumps(ozet['oranlar'], ensure_ascii=False, indent=2))
    print(f"\nDosyalar: {a.cikti}/sonuclar.csv, ozellikler.csv, ozet.json, ornek_1-3.jpg")


if __name__ == '__main__':
    main()
