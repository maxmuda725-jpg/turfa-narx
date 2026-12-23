"""Billz API -> baza/products.csv (faqat Turfa do'koni).
Tannarx (supply_price) HECH QACHON yozilmaydi.
Kalit GitHub secret'dan olinadi: BILLZ_SECRET_TOKEN."""
import csv, io, json, os, re, sys, urllib.request

API = "https://api-admin.billz.ai"
# Ilovadan yuklangan tovar rasmlari (Do'kon Yordamchisi serveri, faqat o'qish)
RASM_URL = os.environ.get("RASM_URL", "https://dokon-yordamchisi.maxmuda725.workers.dev/api/public/rasmlar")

ARCHIVE_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "baza", "rasmlar.csv")

def _sku_at(name):
    """Fayl nomi: <sku base64url>__<ms>_<rand>.jpg -> (sku, ms)"""
    import base64
    enc, _, rest = name.partition("__")
    try:
        sku = base64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)).decode("utf-8").strip()
        return sku, int(rest.split("_")[0])
    except Exception:
        return "", 0

def archived_photos():
    """GitHub'ga ko'chirilgan rasmlar (baza/rasmlar.csv) — serverga bog'liq emas, hech qachon yo'qolmaydi."""
    out = []
    try:
        for line in open(ARCHIVE_CSV, encoding="utf-8"):
            p = line.strip().split(";")
            if len(p) >= 2 and p[0] != "nom" and p[1].startswith("http"):
                sku, at = _sku_at(p[0])
                if sku:
                    out.append((at, p[0], sku, p[1]))
    except FileNotFoundError:
        pass
    return out

def channel_photos():
    """Telegram kanalidan olingan rasmlar (scripts/telegram.py) — faqat boshqa rasmi yo'q tovarlar uchun."""
    out = {}
    path = os.path.join(os.path.dirname(ARCHIVE_CSV), "telegram.csv")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter=";"):
                out.setdefault(r["kod"], []).append(r["havola"])
    return out


def uploaded_photos():
    # (vaqt, fayl nomi, sku, havola): serverdagilar + GitHub arxividagilar (nomi bo'yicha takrorlanmaydi)
    rows = {}
    try:
        r = urllib.request.Request(RASM_URL, headers={"Accept": "application/json", "User-Agent": "turfa-narx"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            items = json.load(resp).get("items") or []
        for it in items:
            u = str(it.get("url") or "")
            if u.startswith("http") and it.get("sku"):
                name = str(it.get("name") or u)
                rows[name] = (int(it.get("at") or 0), name, str(it["sku"]).strip(), u)
        print(f"Serverdan: {len(rows)} ta rasm")
    except Exception as e:
        print("Server rasmlari olinmadi:", type(e).__name__)
    arch = archived_photos()
    added = 0
    for at, name, sku, u in arch:
        if name not in rows:
            rows[name] = (at, name, sku, u); added += 1
    print(f"GitHub arxividan: {len(arch)} ta, shundan serverda yo'q edi: {added} ta")
    out = {}
    for at, name, sku, u in sorted(rows.values()):
        out.setdefault(sku, []).append(u)
    print(f"Ilovadan yuklangan rasmlar: {sum(map(len, out.values()))} ta, {len(out)} ta tovar")
    return out
SHOP = os.environ.get("BILLZ_SHOP", "turfa").lower()

def req(method, path, token=None, body=None):
    r = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.load(resp)

def num(v):
    try: return int(round(float(v or 0)))
    except (TypeError, ValueError): return 0

def backfill_dates(products, seen, today):
    """Bir martalik: oxirgi ~30 kunda yaratilgan tovarlarning sanasini tiklash.
    Billz shtrix-kodni ketma-ket beradi (katta = yangi). Tovar rasmi yuklangan sana >= yaratilgan sana,
    rasmi yo'q tovarga undan kattaroq shtrix-kodli eng yaqin tovarning sanasi beriladi."""
    import datetime, email.utils
    lim = (datetime.date.fromisoformat(today) - datetime.timedelta(days=30)).isoformat()
    bc = sorted(((int(p["barcode"]), p) for p in products if re.fullmatch(r"2000000\d{6}", (p.get("barcode") or "").strip())), key=lambda t: t[0])
    cur, n_old = today, 0
    for b, p in reversed(bc):
        u = p.get("main_image_url_full") or ""
        if u.startswith("http"):
            try:
                with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=20) as r:
                    lm = r.headers.get("Last-Modified")
                if lm:
                    d = email.utils.parsedate_to_datetime(lm) + datetime.timedelta(hours=5)
                    cur = min(today, d.date().isoformat())   # rasmi yo'qlarga — qo'shni tovar sanasi
            except Exception: pass
        sku = (p.get("sku") or "").strip()
        if cur < lim:
            n_old += 1
            if n_old >= 15: break       # 15 ta ketma-ket eski — yetarli
            continue
        n_old = 0
        if sku: seen[sku] = cur
    import collections
    print("Tiklangan sanalar:", sorted(collections.Counter(v for v in seen.values() if v >= lim).items()))

def main():
    secret = os.environ["BILLZ_SECRET_TOKEN"].strip()
    token = req("POST", "/v1/auth/login", body={"secret_token": secret})["data"]["access_token"]
    products, page = [], 1
    while True:
        d = req("GET", f"/v2/products?limit=500&page={page}&include_empty_stocks=true", token)
        batch = d.get("products") or []
        products += batch
        print(f"page {page}: {len(batch)} (jami {d.get('count')})")
        if not batch or len(products) >= (d.get("count") or 0): break
        page += 1

    # Turfa do'konining id si (qoldiq faqat shu do'kon bo'yicha)
    turfa_id = next((s.get("shop_id") for p in products for s in p.get("shop_prices") or []
                     if SHOP in (s.get("shop_name") or "").lower() and s.get("shop_id")), None)
    print("Turfa shop_id:", "topildi" if turfa_id else "TOPILMADI (qoldiq yozilmaydi)")

    # Kategoriyalar (diagnostika): Billz'da qanday kategoriyalar borligini ko'rish
    import collections
    ckeys = sorted({k for p in products for k in p if "categor" in k.lower()})
    print("Kategoriya maydonlari:", ckeys)
    def cat(p):
        for k in ckeys:
            v = p.get(k)
            if isinstance(v, list) and v:
                x = v[0]
                return (x.get("name") if isinstance(x, dict) else str(x)) or ""
            if isinstance(v, dict) and v.get("name"): return v["name"]
            if isinstance(v, str) and v: return v
        return ""
    cc = collections.Counter(cat(p) for p in products)
    print(f"Kategoriyasiz: {cc.get('', 0)} / {len(products)}, kategoriyalar soni: {len(cc) - (1 if '' in cc else 0)}")
    for n, c in cc.most_common(40): print(f"  {c:5d}  {n or '(yo`q)'}")

    # Tovar bazaga qachon qo'shilgani ("🆕 Yangi kelganlar" uchun): Billz'dagi yaratilgan sana,
    # bo'lmasa — birinchi marta ko'rilgan kun (baza/qoshilgan.json da saqlanadi)
    dkeys = sorted({k for p in products for k in p if "creat" in k.lower() or k.lower() in ("date", "added_at")})
    print("Sana maydonlari:", dkeys)
    def created(p):
        for k in dkeys:
            v = str(p.get(k) or "")
            m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if m: return m.group(1)
        return ""
    seen_path = "baza/qoshilgan.json"
    try: first_seen = json.load(open(seen_path, encoding="utf-8"))
    except Exception: first_seen = None   # birinchi ishga tushish: hozirgi hamma tovar "eski" hisoblanadi
    today = __import__("datetime").datetime.utcfromtimestamp(__import__("time").time() + 5 * 3600).strftime("%Y-%m-%d")
    seen_new = dict(first_seen or {})
    for p in products:
        sku = (p.get("sku") or "").strip()
        if sku and sku not in seen_new: seen_new[sku] = today if first_seen is not None else "2000-01-01"
    if not os.path.exists("baza/qoshilgan_tiklandi"):
        try: backfill_dates(products, seen_new, today)
        except Exception as e: print("Sana tiklashda xato:", e)
        open("baza/qoshilgan_tiklandi", "w").write(today)
    json.dump(seen_new, open(seen_path, "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    upl = uploaded_photos()
    kanal = channel_photos()
    skus = {(p.get("sku") or "").strip() for p in products}
    upl_codes = {k.lower(): v for k, v in upl.items() if k not in skus}   # bazada SKU emas — do'kon kodi
    rows = []
    for p in products:
        prices = p.get("shop_prices") or []
        # Asosiy narx — Turfa. Turfada narx bo'lmasa, boshqa do'kondagi narx (tovar tushib qolmasin).
        sp = next((s for s in prices if SHOP in (s.get("shop_name") or "").lower() and num(s.get("retail_price")) > 0), None) \
            or next((s for s in prices if num(s.get("retail_price")) > 0), None) or {}
        sid = sp.get("shop_id")
        opt = [num(x.get("wholesale_price")) for x in p.get("product_supplier_stock") or []
               if x.get("shop_id") == sid and num(x.get("wholesale_price")) > 0]
        if not opt:
            opt = [num(x.get("wholesale_price")) for x in p.get("product_supplier_stock") or []
                   if num(x.get("wholesale_price")) > 0]
        ph = sorted(p.get("photos") or [], key=lambda x: (not x.get("is_main"), x.get("sequence") or 0))
        cands = [p.get("main_image_url_full"), *[x.get("photo_url") for x in ph], p.get("main_image_url")]
        urls = list(dict.fromkeys(str(c) for c in cands if c and str(c).startswith("http")))[:5]
        # ilovadan yuklanganlar: Billz SKU bo'yicha, yoki "🏷 Kod chiqarish"da yozilgan do'kon kodi (43-39) bo'yicha
        mine = list(upl.get((p.get("sku") or "").strip(), []))
        for t in set(re.split(r"[\s,;/|()\[\]{}\"']+", (p.get("name") or "").lower())):
            if not any(ch.isdigit() for ch in t):
                continue
            parts = t.split("-")
            # "25-4-37-w05-15": 25-4-37-w05-15, 4-37-w05-15, ..., w05-15 — chiziqchali yoki chiziqchasiz yozilgan kod
            for i in range(len(parts) - 1):
                suf = "-".join(parts[i:])
                for key in (suf, suf.replace("-", "")):
                    if key in upl_codes:
                        mine += [u for u in upl_codes[key] if u not in mine]
            if t in upl_codes:
                mine += [u for u in upl_codes[t] if u not in mine]
        mine = mine[-6:]
        # O'zimiz olgan rasm ustun: kartada birinchi bo'lib chiqadi, Billz rasmlari keyin
        urls = mine[::-1] + [u for u in urls if u not in mine]
        if not urls: urls = kanal.get((p.get("sku") or "").strip(), [])
        photo = urls[0] if urls else ""
        extra = " ".join(urls[1:11])   # qo'shimcha rasmlar (rasm orqali qidirish uchun)
        if not photo and any(cands) and not globals().get("_shown"):
            globals()["_shown"] = True
            print("Rasm namunasi (to'liq havola emas):", [c for c in cands if c][:3])
        qty = ""
        if turfa_id:
            qty = str(num(sum(float(m.get("active_measurement_value") or 0)
                              for m in p.get("shop_measurement_values") or [] if m.get("shop_id") == turfa_id)))
        name = re.sub(r"\s+", " ", p.get("name") or "").strip()
        if not name: continue
        sku = (p.get("sku") or "").strip()
        added = created(p) or seen_new.get(sku, "")
        rows.append([name, sku, (p.get("barcode") or "").strip(),
                     str(num(sp.get("retail_price"))),
                     "-".join(map(str, sorted(set(opt)))), photo, qty, extra, added])

    if len(rows) < 100:
        sys.exit(f"Juda kam mahsulot ({len(rows)}), baza o'zgartirilmadi")
    nat = lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s.lower())]
    rows.sort(key=lambda r: nat(r[0]))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(["nomi", "kod", "shtrix", "dona narx", "optom narx", "rasm", "qoldiq", "rasmlar", "qoshilgan"])
    w.writerows(rows)
    open("baza/products.csv", "w", encoding="utf-8").write("﻿" + buf.getvalue())
    print(f"Yozildi: {len(rows)} ta (Billz'da {len(products)} ta), rasmli: {sum(1 for r in rows if r[5])} (qo'shimcha rasm: {sum(len(r[7].split()) for r in rows)}), narxsiz: {sum(1 for r in rows if r[3] == '0')}, "
          f"Turfada bor: {sum(1 for r in rows if r[6] not in ('', '0'))}")

if __name__ == "__main__":
    main()
