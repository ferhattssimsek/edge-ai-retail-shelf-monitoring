#!/usr/bin/env python3
# Pi 5 + Hailo-8L üzerinde model hız ölçümü (HEF klasörleri, .onnx ya da .pt)
#   python3 pi_fps_olcum.py --modeller yolov8n_hailo_model yolo26n_hailo_model yolo26s_hailo_model --kare 200
# Sabit bir görüntüyle (--goruntu) ya da kameradan alınan tek kareyle ölçer.
# Sonuç: fps_sonuclari.csv (ön işleme + çıkarım + son işleme dahil, Ultralytics predict süresi)
import argparse, csv, os, time
import numpy as np, cv2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--modeller', nargs='+', required=True)
    ap.add_argument('--goruntu', default=None, help='verilmezse kameradan bir kare alınır')
    ap.add_argument('--kare', type=int, default=200)
    ap.add_argument('--conf', type=float, default=0.30)
    a = ap.parse_args()
    from ultralytics import YOLO
    if a.goruntu:
        img = cv2.imread(a.goruntu)
    else:
        from picamera2 import Picamera2
        cam = Picamera2()
        cam.configure(cam.create_still_configuration(main={'size': (2304, 1296), 'format': 'RGB888'}))
        cam.start(); time.sleep(2)
        img = cam.capture_array(); cam.stop()
    satirlar = []
    for yol in a.modeller:
        model = YOLO(yol)
        for _ in range(10):   # ısınma
            model.predict(img, conf=a.conf, max_det=1000, verbose=False)
        sureler, adet, pre, inf, post = [], [], [], [], []
        for _ in range(a.kare):
            t = time.perf_counter()
            r = model.predict(img, conf=a.conf, max_det=1000, verbose=False)[0]
            sureler.append((time.perf_counter() - t) * 1000)
            adet.append(len(r.boxes))
            pre.append(r.speed['preprocess']); inf.append(r.speed['inference']); post.append(r.speed['postprocess'])
        s = np.array(sureler)
        satir = dict(model=os.path.basename(os.path.normpath(yol)), ort_ms=round(s.mean(), 2), p95_ms=round(np.percentile(s, 95), 2),
                     fps=round(1000 / s.mean(), 1), on_isleme_ms=round(np.mean(pre), 2), cikarim_ms=round(np.mean(inf), 2),
                     son_isleme_ms=round(np.mean(post), 2), ort_tespit=round(float(np.mean(adet)), 1))
        print(satir, flush=True)
        satirlar.append(satir)
    with open('fps_sonuclari.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader(); w.writerows(satirlar)
    print('Kaydedildi: fps_sonuclari.csv')


if __name__ == '__main__':
    main()
