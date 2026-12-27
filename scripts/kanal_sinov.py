"""Sinov: kanal rasmlari qidiruvga qo'shilsa aniqlik qanday o'zgaradi (GitHub Actions'da, baza o'zgarmaydi).

A1  kanalning o'sha rasmi (skrinshotdek: kesilgan, siqilgan) bilan qidirish
A2  o'sha tovarning BOSHQA postidagi rasmi bilan qidirish (halol sinov: aynan shu rasm bazada yo'q)
B   Billz'dagi ikkinchi rasm bilan qidirish — boshqa tovarlarga zarar qilmaydimi
"""
import collections, csv, io, os, random, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import embed as E, kanal as K

N = int(os.environ.get("SINOV_N", "450"))
random.seed(7)
emb = vision.ImageEmbedder.create_from_options(vision.ImageEmbedderOptions(
    base_options=mpt.BaseOptions(model_asset_path="large.tflite"), l2_normalize=True, quantize=False))
det = vision.ObjectDetector.create_from_options(vision.ObjectDetectorOptions(
    base_options=mpt.BaseOptions(model_asset_path="detector.tflite"), max_results=10, score_threshold=0.1))


def vec(a):
    v = np.array(emb.embed(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(a))).embeddings[0].embedding, np.float32)
    return v / (np.linalg.norm(v) or 1)


def center(a, f):
    h, w = a.shape[:2]; ch, cw = int(h * f), int(w * f); t, l = (h - ch) // 2, (w - cw) // 2
    return a[t:t + ch, l:l + cw]


def baza_vec(a):
    c = E.main_crop(a, det)
    return [vec(a), vec(c) if c is not None else vec(a)]


def sorov(a):            # ilovadagi Visual.embedQuery
    out = [vec(a), vec(center(a, .75)), vec(center(a, .55))]
    c = E.main_crop(a, det)
    if c is not None: out += [vec(c), vec(center(c, .75)), vec(center(c, .55))]
    return np.stack(out)


def skrin(a):
    h, w = a.shape[:2]
    im = Image.fromarray(a).crop((int(w * .04), int(h * .06), int(w * .97), int(h * .95)))
    im.thumbnail((420, 420)); b = io.BytesIO(); im.save(b, "JPEG", quality=45)
    return np.asarray(Image.open(b).convert("RGB"))


_, ent = E.read_bin("baza/vectors-l.bin")
keys = [k.split("|")[0] for k, _, _ in ent]; urls = [u.split("#")[0] for _, u, _ in ent]
M = np.frombuffer(b"".join(v for _, _, v in ent), np.int8).reshape(len(ent), -1).astype(np.float32) / 127

nomz = K.nomzodlar(); kod = list(nomz)
kop = [k for k in kod if len(nomz[k]) >= 2]; random.shuffle(kop); random.shuffle(kod)
tan = list(dict.fromkeys(kop[:N // 2] + kod))[:N]
ish = [(k, p) for k in tan for p in nomz[k][:2]]
rasm = collections.defaultdict(list)
with ThreadPoolExecutor(4) as ex:
    for (k, p), r in zip(ish, ex.map(K.olib_kel, [p for _, p in ish])):
        for d in (r or [])[:1]:
            a = E.ochish("", d)[1]
            if a is not None: rasm[k].append((p, a))
print("tovar:", len(rasm), "rasm:", sum(map(len, rasm.values())))

ek = [(k, p, v) for k, l in rasm.items() for p, a in l for v in baza_vec(a)]
EK, EP = [k for k, _, _ in ek], [p for _, p, _ in ek]; EM = np.stack([v for _, _, v in ek])


def orin(q, togri, tashla_url=None, tashla_post=None, qosh=True):
    s = (M @ q.T).max(1); best = collections.defaultdict(lambda: -9.)
    for k, u, x in zip(keys, urls, s):
        if u != tashla_url and x > best[k]: best[k] = x
    if qosh:
        for k, p, x in zip(EK, EP, (EM @ q.T).max(1)):
            if p != tashla_post and x > best[k]: best[k] = x
    t = best.get(togri, -9)
    return 1 + sum(v > t for v in best.values())


def natija(nom, o):
    n = len(o) or 1
    print(f"NATIJA {nom}: 1-o'rin {sum(x == 1 for x in o)}/{n} ({100 * sum(x == 1 for x in o) // n}%), top-5 {sum(x <= 5 for x in o)}/{n} ({100 * sum(x <= 5 for x in o) // n}%)")


a0, a1, b0, b1 = [], [], [], []; juft = []
for k, l in rasm.items():
    p, a = l[0]; q = sorov(skrin(a)); o = orin(q, k, qosh=False); a0.append(o); a1.append(orin(q, k)); juft.append((k, a, o))
    if len(l) > 1:
        p, a = l[1]; q = sorov(a); b0.append(orin(q, k, qosh=False)); b1.append(orin(q, k, tashla_post=p))
natija("A1 kanaldagi rasm, HOZIR", a0); natija("A1 kanaldagi rasm, QO'SHILGANDA", a1)
natija("A2 boshqa post rasmi, HOZIR", b0); natija("A2 boshqa post rasmi, QO'SHILGANDA", b1)

P = list(csv.DictReader(open("baza/products.csv", encoding="utf-8-sig"), delimiter=";"))
t = [(p["kod"], u) for p in P for u in p["rasmlar"].split() if u != p["rasm"] and u.startswith("http")]
random.shuffle(t); c0, c1 = [], []; korgan = set()
t = [x for x in t if not (x[0] in korgan or korgan.add(x[0]))][:350]
with ThreadPoolExecutor(12) as ex:
    for (k, u), (_, a) in zip(t, ex.map(lambda x: E.fetch(x[1]), t)):
        if a is None: continue
        q = sorov(a); c0.append(orin(q, k, tashla_url=u, qosh=False)); c1.append(orin(q, k, tashla_url=u))
natija("B Billz ikkinchi rasmi, HOZIR", c0); natija("B Billz ikkinchi rasmi, QO'SHILGANDA", c1)

# Ko'z bilan tekshirish: chapda Billz rasmi, o'ngda kanal rasmi
os.makedirs("diag", exist_ok=True); by = {p["kod"]: p for p in P}
random.shuffle(juft); W = 170; sh = Image.new("RGB", (W * 2 * 5 + 40, (W + 22) * 8), "white"); d = ImageDraw.Draw(sh)
for i, (k, a, o) in enumerate(juft[:40]):
    x, y = (i % 5) * (W * 2 + 8), (i // 5) * (W + 22)
    b = E.fetch(by[k]["rasm"])[1]
    for j, m in enumerate((b, a)):
        if m is not None:
            im = Image.fromarray(m); im.thumbnail((W, W)); sh.paste(im, (x + j * W, y))
    d.text((x, y + W + 4), f"{k}  hozir {o}-orin", fill="black")
sh.save("diag/juftlar.jpg", quality=80)
