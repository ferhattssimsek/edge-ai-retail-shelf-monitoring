#!/usr/bin/env python3
# Tespit teşhisi: kameradan (otomatik odaklı) ya da dosyadan bir kare alır,
# Hailo modeli ve best.pt ile dener, kutu sayılarını yazar ve sonuçları resim olarak kaydeder.
import argparse, os, time, cv2
from ultralytics import YOLO
ap = argparse.ArgumentParser()
ap.add_argument('--goruntu', default=None, help='verilmezse kameradan kare alınır')
ap.add_argument('--conf', type=float, default=0.05)
a = ap.parse_args()
if a.goruntu:
    img = cv2.imread(a.goruntu)
    if img is None:
        raise SystemExit(f'Okunamadı: {a.goruntu}')
    ad = 'dosya_kare.jpg'
else:
    from picamera2 import Picamera2
    cam = Picamera2()
    cam.configure(cam.create_still_configuration(main={'size': (2304, 1296), 'format': 'RGB888'}))
    cam.start(); time.sleep(1)
    try:
        ok = cam.autofocus_cycle()          # Camera Module 3: odağı bir kez ayarla ve bitmesini bekle
        print('Otomatik odak:', 'tamam' if ok else 'başarısız')
    except Exception as e:
        print('Otomatik odak yok/çalışmadı:', e)
    img = cam.capture_array(); cam.stop(); cam.close()
    ad = 'kamera_kare.jpg'
cv2.imwrite(ad, img)
keskinlik = cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
print(f'Kare kaydedildi: {ad} {img.shape} parlaklık {img.mean():.1f} keskinlik {keskinlik:.0f}')
for yol in ['best_hailo_model', 'best.pt']:
    if not os.path.exists(yol):
        print(yol, 'yok, atlandı'); continue
    r = YOLO(yol).predict(img, conf=a.conf, max_det=1000, verbose=False)[0]
    c = r.boxes.conf.cpu().numpy()
    print(f"{yol}: {len(c)} kutu (conf>={a.conf}), conf>=0.30: {(c >= 0.30).sum()}, en yüksek conf: {c.max() if len(c) else 0:.2f}")
    cv2.imwrite(f"teshis_{os.path.splitext(os.path.basename(yol))[0]}.jpg", r.plot(labels=False, line_width=2))
