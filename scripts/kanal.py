"""Telegram kanalidagi rasmlarni rasm qidiruviga qo'shish (rasmi bor tovarlar uchun ham).

Mijoz kanaldagi (ko'pincha AI bilan bezatilgan) rasmni yuborsa ham tovar topilsin. Bog'lash qoidasi — telegram.moslash.
baza/telegram_qidiruv.csv: kod;post;n   (n = -1: post o'chgan yoki rasmi yo'q, qayta urinilmaydi)
"""
import csv, os, sys
from concurrent.futures import ThreadPoolExecutor

import telegram as T

FAYL = "baza/telegram_qidiruv.csv"
POST, RASM = 2, 2      # tovarga ko'pi bilan nechta post va har postdan nechta rasm


def oqi():
    if not os.path.exists(FAYL): return []
    return [(x["kod"], int(x["post"]), int(x["n"])) for x in csv.DictReader(open(FAYL, encoding="utf-8"), delimiter=";")]


def yoz(q):
    with open(FAYL, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n"); w.writerow(["kod", "post", "n"]); w.writerows(sorted(set(q)))


def nomzodlar():
    """{kod: [post, ...]} — rasmi bor, kanaldan hali rasm berilmagan tovarlar."""
    rows = list(csv.DictReader(open("baza/products.csv", encoding="utf-8-sig"), delimiter=";"))
    p = T.oqi_postlar(); p.pop(0, None)
    mos, bor = T.moslash(p, rows), T.natija_oqi()
    ombor = lambda r: not float(r["qoldiq"] or 0) > 0
    return {r["kod"]: mos[r["kod"]] for r in sorted(rows, key=ombor)
            if r["rasm"] and r["kod"] in mos and r["kod"] not in bor}


def olib_kel(post):
    """-> [bayt] yoki None (kanal javob bermadi — keyingi safar qayta uriniladi)."""
    if T.get(f"https://t.me/{T.KANAL}/{post}?embed=1&mode=tme", 2) is None: return None
    out = []
    for u in T.rasm_havolalari(post)[:RASM]:
        d = T.get(u, 2)
        if d and len(d) >= 3000: out.append(d)
    return out


def navbat(rows, known, soni):
    head = [h.strip().lower() for h in rows[0]]
    iN, iK = head.index("nomi"), head.index("kod")
    kalit = {r[iK].strip(): f"{r[iK].strip()}|{r[iN].strip()}" for r in rows[1:]}
    q = oqi()
    # vektori yo'qolgan qatorlar qayta olinadi
    q = [x for x in q if x[2] < 0 or f"tg:{x[1]}:{x[2]}" in known]
    qilingan = {(k, p) for k, p, _ in q}
    ish = [(k, p) for k, ps in nomzodlar().items() for p in ps[:POST] if (k, p) not in qilingan]
    navb = ish[:soni]
    baytlar = {}; javobsiz = 0
    with ThreadPoolExecutor(4) as ex:
        for (k, p), r in zip(navb, ex.map(olib_kel, [p for _, p in navb])):
            if r is None: javobsiz += 1; continue
            if not r: q.append((k, p, -1))
            for i, d in enumerate(r): q.append((k, p, i)); baytlar[f"tg:{p}:{i}"] = d
    yoz(q)
    print(f"Kanal (qidiruv uchun): navbatda {len(ish)} post, olindi {len(baytlar)} rasm, javobsiz {javobsiz}")
    return [(kalit[k], f"tg:{p}:{n}") for k, p, n in q if n >= 0 and k in kalit], baytlar
