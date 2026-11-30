import random, cv2
from ultralytics import YOLO
GIRDI, CIKTI = 'raf1.jpg', 'raf1_degisik.jpg'
img = cv2.imread(GIRDI)
r = YOLO('best_hailo_model').predict(img, conf=0.30, iou=0.7, max_det=1000, verbose=False)[0]
k = r.boxes.xyxy.cpu().numpy().astype(int)
print('Tespit edilen ürün (slot):', len(k))
random.seed(1)
sec = random.sample(range(len(k)), 6)
eksik, yanlis = sec[:4], sec[4:]
out, beklenen = img.copy(), img.copy()
for i in eksik:                                   # ürünü sil: yerine koyu düz renk (boş raf arkası gibi)
    x1, y1, x2, y2 = k[i]
    out[y1:y2, x1:x2] = (35, 35, 35)
    cv2.rectangle(beklenen, (x1, y1), (x2, y2), (0, 0, 255), 4)
for i in yanlis:                                  # yanlış ürün: başka bir ürünün görüntüsünü bu slota yapıştır
    j = max(range(len(k)), key=lambda t: abs(k[t][0] - k[i][0]) + abs(k[t][1] - k[i][1]))  # en uzaktaki ürün
    x1, y1, x2, y2 = k[i]; a1, b1, a2, b2 = k[j]
    out[y1:y2, x1:x2] = cv2.resize(img[b1:b2, a1:a2], (x2 - x1, y2 - y1))
    cv2.rectangle(beklenen, (x1, y1), (x2, y2), (0, 165, 255), 4)
cv2.imwrite(CIKTI, out); cv2.imwrite('beklenen.jpg', beklenen)
print('Silinen 4 ürün (kırmızı) ve yeri değişen 2 ürün (turuncu) beklenen.jpg dosyasında.')
print('Kaydedildi:', CIKTI)
