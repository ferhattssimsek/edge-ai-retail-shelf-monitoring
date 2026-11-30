#!/usr/bin/env python3
# Raspberry Pi 5 + Hailo-8L raf izleme — "referans al" yaklaşımı
# Gerekenler (Pi): sudo apt install hailo-all python3-picamera2 ; pip install ultralytics
#                 raf_analiz.py bu dosyayla aynı klasörde olmalı.
# Model: Ultralytics format="hailo" export klasörü (ör. best_hailo_model/, içinde .hef + metadata.yaml).
#        Test için .pt veya .onnx de verilebilir (CPU'da çalışır, yavaştır).
#
# 1) Referans kaydet (raf %100 dolu dizilmişken):
#    python3 raf_izle_pi.py --model best_hailo_model --referans-kaydet
# 2) İzle (her 10 sn'de bir analiz, sonuç JSON satırı olarak yazılır):
#    python3 raf_izle_pi.py --model best_hailo_model --aralik 10
# Kamera yerine video/fotoğraf klasörü: --kaynak raf.mp4  ya da  --kaynak fotolar/
import argparse, glob, json, os, sys, time
from datetime import datetime
import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import raf_analiz as R


class Kaynak:
    """Kamera (Picamera2), video dosyası ya da fotoğraf klasöründen BGR kare verir."""
    def __init__(self, kaynak, cozunurluk=(2304, 1296)):
        self.tip, self.cam, self.cap, self.dosyalar, self.i = None, None, None, [], 0
        if kaynak == 'kamera':
            from picamera2 import Picamera2
            self.cam = Picamera2()
            self.cam.configure(self.cam.create_still_configuration(main={'size': cozunurluk, 'format': 'RGB888'}))
            self.cam.start()
            time.sleep(2)   # pozlama otursun
            self.tip = 'kamera'
        elif os.path.isdir(kaynak):
            self.dosyalar = sorted(sum([glob.glob(os.path.join(kaynak, u)) for u in ('*.jpg', '*.jpeg', '*.png')], []))
            self.tip = 'klasor'
        else:
            self.cap = cv2.VideoCapture(kaynak)
            self.tip = 'video'

    def oku(self):
        if self.tip == 'kamera':
            return self.cam.capture_array()   # RGB888 -> OpenCV'de BGR sırasıyla gelir
        if self.tip == 'klasor':
            if self.i >= len(self.dosyalar):
                return None
            img = cv2.imread(self.dosyalar[self.i]); self.i += 1
            return img
        ok, img = self.cap.read()
        return img if ok else None


def hizala(ref, cur, en_az_eslesme=30):
    """Kamera hafif kaydıysa güncel kareyi referansa ORB + homografi ile hizalar. Başarısızsa olduğu gibi döner."""
    orb = cv2.ORB_create(3000)
    g1, g2 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), cv2.cvtColor(cur, cv2.COLOR_BGR2GRAY)
    k1, d1 = orb.detectAndCompute(g1, None)
    k2, d2 = orb.detectAndCompute(g2, None)
    if d1 is None or d2 is None:
        return cur, False
    es = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d2, d1), key=lambda m: m.distance)[:500]
    if len(es) < en_az_eslesme:
        return cur, False
    p2 = np.float32([k2[m.queryIdx].pt for m in es])
    p1 = np.float32([k1[m.trainIdx].pt for m in es])
    H, ic = cv2.findHomography(p2, p1, cv2.RANSAC, 4.0)
    if H is None or ic.sum() < en_az_eslesme:
        return cur, False
    return cv2.warpPerspective(cur, H, (ref.shape[1], ref.shape[0])), True


def tespit(model, img, conf):
    r = model.predict(img, conf=conf, iou=0.7, imgsz=640, max_det=1000, verbose=False)[0]
    return r.boxes.xyxy.cpu().numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True)
    ap.add_argument('--kaynak', default='kamera')
    ap.add_argument('--klasor', default='raf_veri', help='referans ve çıktıların klasörü')
    ap.add_argument('--referans-kaydet', action='store_true')
    ap.add_argument('--conf', type=float, default=0.30)
    ap.add_argument('--aralik', type=float, default=10.0, help='analizler arası saniye')
    ap.add_argument('--esikler', default=None, help='secilen_esikler.json (Colab deneyinden), yoksa varsayılan')
    ap.add_argument('--model-adi', default='YOLOv8n', help='esikler dosyasındaki model adı')
    ap.add_argument('--hizalama', action='store_true', help='kamera kayabiliyorsa aç')
    ap.add_argument('--tek', action='store_true', help='tek analiz yap ve çık')
    a = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(a.model)
    os.makedirs(a.klasor, exist_ok=True)
    kaynak = Kaynak(a.kaynak)
    esik = dict(R.VARSAYILAN)
    if a.esikler and os.path.exists(a.esikler):
        s = json.load(open(a.esikler)).get(a.model_adi, {})
        s = s.get('C', s)   # deney dosyasında yöntem C (tespit + benzerlik + doku) eşikleri
        esik.update({k: v for k, v in s.items() if k in esik})

    ref_yol, ref_json = os.path.join(a.klasor, 'referans.jpg'), os.path.join(a.klasor, 'referans.json')
    if a.referans_kaydet:
        img = kaynak.oku()
        kutular = tespit(model, img, a.conf)
        cv2.imwrite(ref_yol, img)
        json.dump({'zaman': datetime.now().isoformat(timespec='seconds'), 'kutular': kutular.round(1).tolist(),
                   'conf': a.conf}, open(ref_json, 'w'))
        cv2.imwrite(os.path.join(a.klasor, 'referans_kutular.jpg'), R.ciz(img, kutular, ['tamam'] * len(kutular)))
        print(json.dumps({'olay': 'referans_kaydedildi', 'slot': len(kutular)}, ensure_ascii=False))
        return

    ref = cv2.imread(ref_yol)
    ref_k = np.array(json.load(open(ref_json))['kutular'], dtype=np.float32)
    print(json.dumps({'olay': 'basladi', 'slot': len(ref_k), 'esikler': esik}, ensure_ascii=False), flush=True)
    while True:
        t0 = time.time()
        img = kaynak.oku()
        if img is None:
            break
        hizali = False
        if a.hizalama:
            img, hizali = hizala(ref, img)
        t1 = time.time()
        cur_k = tespit(model, img, a.conf)
        t2 = time.time()
        s = R.raf_durumu(ref, ref_k, img, cur_k, **esik)
        t3 = time.time()
        zaman = datetime.now().strftime('%Y%m%d_%H%M%S')
        kayit = {'zaman': zaman, 'slot': s['slot'], 'eksik': s['eksik'], 'degismis': s['degismis'],
                 'doluluk': round(s['doluluk'], 3), 'tespit_sayisi': int(len(cur_k)), 'hizalandi': hizali,
                 'eksik_slotlar': [i for i, d in enumerate(s['durum']) if d == 'eksik'],
                 'degismis_slotlar': [i for i, d in enumerate(s['durum']) if d == 'degismis'],
                 'sure_ms': {'tespit': round((t2 - t1) * 1000, 1), 'karsilastirma': round((t3 - t2) * 1000, 1)}}
        print(json.dumps(kayit, ensure_ascii=False), flush=True)
        with open(os.path.join(a.klasor, 'durum_gunlugu.jsonl'), 'a') as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + '\n')
        if a.tek:
            break
        time.sleep(max(0.0, a.aralik - (time.time() - t0)))


if __name__ == '__main__':
    main()
