# Raf analizi çekirdek fonksiyonları — "referans al" yaklaşımı
# Referans: raf açılışta %100 dolu dizilmiş haldeyken çekilen görüntü ve içindeki ürün kutuları (slotlar).
# Güncel görüntüde her slot için iki soru sorulur:
# 1) Bu slotta hâlâ bir ürün tespit ediliyor mu? (detektör: YOLO kutuları, IoU eşleşmesi)
# 2) Slotun görüntüsü referanstakine benziyor mu? (parlaklık değişimine dayanıklı benzerlik skoru)
# 3) Slot dokusu referansa göre ne kadar azaldı? (boş raf/arka duvar, ürün önyüzünden daha düz görünür)
# Karar: benzerlik düşük ve (tespit yok ya da doku belirgin azalmış) -> "eksik"
# tespit var + benzerlik çok düşük + doku korunmuş -> "degismis" (yanlış/yer değiştirmiş ürün adayı)
# diğer durumlar -> "tamam"
# Hem Colab'daki deneyde hem Pi 5 kodunda aynı dosya kullanılır.
#
# v2 (30 Kas 2026): karar_ver'e iki parametre eklendi (esik_tara.py ile Pi'deki 30 görüntülük benzetimden):
#   doku_tespitsiz: tespit YOKKEN "eksik" demek için doku oranı bu değerin altında olmalı (None = şart yok, eski davranış)
#   degismis_tespit_ister: True ise "degismis" için slotta tespit şart (eski davranış); False ise şart değil
#   doku_esik artık yalnızca tespit VARKEN uygulanır (eskiden tespitsiz slotlar zaten eksik sayıldığı için sonuç aynı).
# Varsayılanlar eski yöntem C ile birebir aynı sonucu verir; yeni eşikler secilen_esikler_v2.json'da.
import numpy as np
import cv2

VARSAYILAN = dict(iou_esik=0.30, eksik_benzerlik=0.80, yanlis_benzerlik=0.40, doku_esik=0.5,
                  doku_tespitsiz=None, degismis_tespit_ister=True)


def iou_matrisi(a, b):
    """a: Nx4, b: Mx4 (x1, y1, x2, y2) -> NxM IoU."""
    a = np.asarray(a, dtype=np.float32).reshape(-1, 4)
    b = np.asarray(b, dtype=np.float32).reshape(-1, 4)
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    kesisim = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    alan_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    alan_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return kesisim / (alan_a[:, None] + alan_b[None, :] - kesisim + 1e-9)


def _kirp(img, kutu):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = [int(round(v)) for v in kutu]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w, x2), min(h, y2)
    if x2 - x1 < 4 or y2 - y1 < 4:
        return None
    return img[y1:y2, x1:x2]


def benzerlik(ref_img, guncel_img, kutu, boyut=32):
    """Slotun referans ve güncel görüntüleri arasındaki benzerlik (yaklaşık -1..1, 1 = aynı).
    Gri tonlamada normalize çapraz korelasyon (parlaklık/kontrast değişimine dayanıklı)
    ile renk (H-S) histogram korelasyonunun ortalaması."""
    a, b = _kirp(ref_img, kutu), _kirp(guncel_img, kutu)
    if a is None or b is None:
        return 1.0
    ga = cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (boyut, boyut), interpolation=cv2.INTER_AREA).astype(np.float32)
    gb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (boyut, boyut), interpolation=cv2.INTER_AREA).astype(np.float32)
    ga, gb = cv2.GaussianBlur(ga, (3, 3), 0), cv2.GaussianBlur(gb, (3, 3), 0)
    sa, sb = ga.std(), gb.std()
    if sa < 3 and sb < 3:  # ikisi de düz renk
        ncc = 1.0 if abs(ga.mean() - gb.mean()) < 25 else 0.0
    elif sa < 3 or sb < 3:  # biri dokulu, diğeri düz (ör. ürün alındı, arka duvar göründü)
        ncc = 0.0
    else:
        ncc = float(((ga - ga.mean()) * (gb - gb.mean())).mean() / (sa * sb))
    ha = cv2.calcHist([cv2.cvtColor(a, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256])
    hb = cv2.calcHist([cv2.cvtColor(b, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256])
    cv2.normalize(ha, ha)
    cv2.normalize(hb, hb)
    renk = float(cv2.compareHist(ha, hb, cv2.HISTCMP_CORREL))
    return 0.5 * ncc + 0.5 * renk


def doku_orani(ref_img, guncel_img, kutu, boyut=64):
    """Güncel slotun doku miktarının (Laplace varyansı) referansa oranı; 1 = aynı, 0'a yakın = düzleşmiş."""
    a, b = _kirp(ref_img, kutu), _kirp(guncel_img, kutu)
    if a is None or b is None:
        return 1.0
    va = cv2.Laplacian(cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (boyut, boyut), interpolation=cv2.INTER_AREA), cv2.CV_32F).var()
    vb = cv2.Laplacian(cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (boyut, boyut), interpolation=cv2.INTER_AREA), cv2.CV_32F).var()
    return float(min(2.0, vb / (va + 1e-6)))


def slot_ozellikleri(ref_img, ref_kutular, guncel_img, guncel_kutular):
    """Her referans slotu için (en iyi IoU, benzerlik, doku oranı) döndürür."""
    M = iou_matrisi(ref_kutular, guncel_kutular)
    kutular = np.asarray(ref_kutular).reshape(-1, 4)
    en_iyi = M.max(1) if M.shape[1] else np.zeros(len(kutular), dtype=np.float32)
    skor = np.array([benzerlik(ref_img, guncel_img, k) for k in kutular], dtype=np.float32)
    doku = np.array([doku_orani(ref_img, guncel_img, k) for k in kutular], dtype=np.float32)
    return en_iyi, skor, doku


def karar_ver(en_iyi_iou, skor, doku=None, iou_esik=0.30, eksik_benzerlik=0.80, yanlis_benzerlik=0.40, doku_esik=0.5,
              doku_tespitsiz=None, degismis_tespit_ister=True):
    """Slot durumları: 'eksik', 'degismis', 'tamam'.
    eksik_benzerlik=None -> sadece tespit (yöntem A). doku_esik=None -> doku kullanılmaz (yöntem B).
    doku_tespitsiz / degismis_tespit_ister: v2 parametreleri (dosya başındaki nota bakın)."""
    tespit = en_iyi_iou >= iou_esik
    if eksik_benzerlik is None:
        eksik = ~tespit
    else:
        dusuk = skor < eksik_benzerlik
        tespitsiz_eksik = ~tespit
        if doku_tespitsiz is not None and doku is not None:
            tespitsiz_eksik = tespitsiz_eksik & (doku < doku_tespitsiz)
        eksik = dusuk & tespitsiz_eksik
        if doku_esik is not None and doku is not None:
            eksik = eksik | (dusuk & tespit & (doku < doku_esik))
    if yanlis_benzerlik is None:
        degismis = np.zeros_like(tespit)
    else:
        degismis = (skor < yanlis_benzerlik) & ~eksik
        if degismis_tespit_ister:
            degismis = degismis & tespit
    durum = np.full(len(skor), 'tamam', dtype=object)
    durum[eksik] = 'eksik'
    durum[degismis] = 'degismis'
    return durum


def raf_durumu(ref_img, ref_kutular, guncel_img, guncel_kutular, **esikler):
    p = dict(VARSAYILAN)
    p.update(esikler)
    en_iyi, skor, doku = slot_ozellikleri(ref_img, ref_kutular, guncel_img, guncel_kutular)
    durum = karar_ver(en_iyi, skor, doku, **p)
    n = len(durum)
    return dict(durum=durum, skor=skor, iou=en_iyi, doku=doku,
                eksik=int((durum == 'eksik').sum()), degismis=int((durum == 'degismis').sum()),
                doluluk=float((durum != 'eksik').mean()) if n else 1.0, slot=n)


def ciz(img, kutular, durum, kalinlik=2):
    renk = {'eksik': (0, 0, 255), 'degismis': (0, 165, 255), 'tamam': (0, 200, 0)}
    out = img.copy()
    for k, d in zip(np.asarray(kutular).reshape(-1, 4), durum):
        x1, y1, x2, y2 = [int(v) for v in k]
        cv2.rectangle(out, (x1, y1), (x2, y2), renk[d], kalinlik if d == 'tamam' else kalinlik + 2)
    return out
