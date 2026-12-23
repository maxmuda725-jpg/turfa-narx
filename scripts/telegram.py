"""TUR-FA Telegram kanalidagi rasmlarni rasmi yo'q tovarlarga bog'laydi.

1) Kanalning ochiq sahifasidan (t.me/s/...) post matnlari olinadi -> baza/telegram_postlar.csv (id;narx;matn)
2) Postdagi kod, narx va so'zlar Billz nomi bilan solishtiriladi. Shubhali postlar OLINMAYDI:
   noto'g'ri rasm noto'g'ri narxdan ham yomon.
3) Mos post rasmlari GitHub relizga ko'chiriladi -> baza/telegram.csv (kod;post;havola;asset_id)
billz_sync.py shu ro'yxatdan faqat boshqa rasmi yo'q tovarlarga rasm beradi.

Muhit: TG_SAHIFA — bir ishda ko'pi bilan nechta sahifa, TG_RASM — nechta tovarga rasm olinadi, TG_SINOV=1 — rasm yuklanmaydi.
"""
import collections, csv, html, os, re, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

KANAL = os.environ.get("TG_KANAL", "Sovgalar_optom_quqon")
POSTLAR, NATIJA = "baza/telegram_postlar.csv", "baza/telegram.csv"
SAHIFA, RASM = int(os.environ.get("TG_SAHIFA", "60")), int(os.environ.get("TG_RASM", "60"))
SINOV = os.environ.get("TG_SINOV") == "1"
QADAM, HAR_TOVARGA = 18, 3

KOD = re.compile(r"(?<![\w.,-])[a-zа-я]{0,3}\d+(?:-[a-z0-9]+)+(?![\w-])|(?<![\w.,-])\d{4,6}(?![\w.,-])", re.I)
SUZ = re.compile(r"[a-zа-яё]{3,}")
# Tovarni ajratmaydigan so'zlar
UMUMIY = set("mil xil hil xildagi narhi narxi narx kod kodi razmer nomi soni dona donasi pachka pachkasi kottasi kattasi kichigi kichkina katta jupi nabor the sifat sifatli top optom faqat muborak karim ramadan mubarak uzunligi balandligi eni boyi sht pcs inch".split())


def get(url, n=4):
    for i in range(n):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (turfa-narx)", "Accept-Language": "en"})
            with urllib.request.urlopen(r, timeout=40) as x:
                return x.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(20 * (i + 1) if e.code == 429 else 3)
        except Exception:
            time.sleep(3)
    return None


def matn(h):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<br\s*/?>", " ", h)))).replace(";", ",").strip()


def sahifa(before):
    b = get(f"https://t.me/s/{KANAL}" + (f"?before={before}" if before else ""))
    if b is None: return None
    out = {}
    for blok in b.decode("utf-8", "replace").split('class="tgme_widget_message_wrap')[1:]:
        m = re.search(r'data-post="[^"/]+/(\d+)"', blok)
        t = re.search(r'class="tgme_widget_message_text[^>]*>(.*?)</div>', blok, re.S)
        # faqat rasmli postlar (video ham bo'lishi mumkin, lekin rasm shart)
        if m: out[int(m[1])] = matn(t[1])[:220] if t and "tgme_widget_message_photo_wrap" in blok else ""
    return out


def narxi(t):
    m = re.search(r"\bna[rp][xh]i?i?\W{0,3}(\d{1,4}(?:[ .,]{1,2}\d{3})+(?!\d)|\d{4,8})", t, re.I)
    return int(re.sub(r"\D", "", m[1])) if m else 0


def oqi_postlar():
    p = {}
    if os.path.exists(POSTLAR):
        for r in csv.reader(open(POSTLAR, encoding="utf-8"), delimiter=";"):
            if r and r[0].isdigit(): p[int(r[0])] = r[2]
    return p


def yigish():
    p = oqi_postlar()
    bor = max(p, default=0)
    bosh = sahifa(None)
    if not bosh:
        print("Kanal ochilmadi"); return p
    oxir = max(bosh)
    # yangi postlar + hali o'qilmagan eskilari (id 0 qatori: qayergacha o'qilgan)
    past = int(p.pop(0, "") or bor or oxir + 1)
    yangi = list(range(oxir, bor, -QADAM)) if bor else []
    eski = list(range(past, 1, -QADAM))[:max(0, SAHIFA - len(yangi))]
    p.update(bosh); xato = 0
    with ThreadPoolExecutor(4) as ex:
        for s, r in zip(yangi + eski, ex.map(sahifa, yangi + eski)):
            if r is None: xato += 1
            else: p.update(r)
    chegara = (eski[-1] - QADAM if eski else past)
    print(f"Kanal: oxirgi post {oxir}, o'qilgan sahifa {len(yangi) + len(eski)}, xato {xato}, rasmli+matnli post {sum(bool(v) for v in p.values())}, eskidan qoldi: {max(0, chegara)}")
    with open(POSTLAR, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow([0, 0, max(2, chegara)])
        for i in sorted(p):
            if p[i]: w.writerow([i, narxi(p[i]), p[i]])
    return p


def kodlar(t):
    t = re.sub(r"\bna[rp][xh]i?i?\W{0,3}[\d .,]+", " ", t, flags=re.I)              # narx kod emas
    t = re.sub(r"\d+\s*(?:(?:sm|cm|mm|m|sht|pcs)(?![a-z])|[x*×][\d*x×.,]*)", " ", t, flags=re.I)  # o'lcham ham
    return {k.lower() for k in KOD.findall(t)}


def suzlar(t):
    t = re.sub(r"['`ʻʼ‘’]", "", t.lower()).replace("x", "h")
    return {w[:5] for w in SUZ.findall(t) if w not in UMUMIY}


def moslash(postlar, rows):
    """-> {sku: [post id, yangisi oldin]}"""
    idx = collections.defaultdict(list)
    for r in rows:
        nar = {int(x) for x in [r["dona narx"], *r["optom narx"].split("-")] if x.isdigit() and int(x)}
        q = (r["kod"], suzlar(r["nomi"]), nar)
        for k in kodlar(r["nomi"]): idx[k].append(q)
    out = collections.defaultdict(list); sabab = collections.Counter()
    for i in sorted(postlar, reverse=True):
        t = postlar[i]
        if not t: continue
        ks = kodlar(t)
        if len(ks) != 1: sabab["kodsiz" if not ks else "bir nechta kod"] += 1; continue
        k = ks.pop(); n, ws = narxi(t), suzlar(t)
        nomz = idx.get(k)
        if not nomz: sabab["Billz'da yo'q kod"] += 1; continue
        uzun = 2 if k.count("-") >= 2 or re.fullmatch(r"\d{4,}", k) else 0
        ball = []
        for sku, pw, nar in nomz:
            soz = bool(ws & pw); b = uzun + 2 * soz
            if not soz and k.count("-") < 2 and n not in nar: continue   # qisqa kod: so'z ham, narx ham mos emas
            if not soz and k.isdigit(): continue
            if n and nar:
                f = min(abs(n - x) / x for x in nar)
                if f > .5: continue                                       # narx umuman boshqa (to'plam emas, bitta dona)
                b += 2 if f == 0 else 1 if f <= .2 else -1
            ball.append((b, sku))
        if not ball: sabab["narx to'g'ri kelmadi"] += 1; continue
        ball.sort(reverse=True)
        if ball[0][0] < 3: sabab["ishonch past"] += 1; continue
        if len(ball) > 1 and ball[1][0] == ball[0][0]: sabab["ikki tovar bir xil"] += 1; continue
        sabab["mos"] += 1; out[ball[0][1]].append(i)
    print("Postlar:", dict(sabab))
    return out


def natija_oqi():
    r = collections.defaultdict(list)
    if os.path.exists(NATIJA):
        for x in csv.reader(open(NATIJA, encoding="utf-8"), delimiter=";"):
            if len(x) >= 4 and x[0] != "kod": r[x[0]].append(x)
    return r


def rasm_havolalari(post):
    b = get(f"https://t.me/{KANAL}/{post}?embed=1&mode=tme")
    if not b: return []
    return list(dict.fromkeys(re.findall(r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'\)", b.decode("utf-8", "replace"))))


def kochirish(mos, rows):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import urllib.parse
    from rasm_arxiv import find_asset, gh, target_release
    bor = natija_oqi()
    qoldiq = lambda r: float(r["qoldiq"] or 0) > 0
    kerak = sorted((r for r in rows if not r["rasm"] and r["kod"] in mos and r["kod"] not in bor), key=lambda r: not qoldiq(r))[:RASM]
    rel = target_release() if kerak else None
    yangi = 0
    for r in kerak:
        sku, olindi = r["kod"], []
        for post in mos[sku][:2]:
            for u in rasm_havolalari(post):
                if len(olindi) >= HAR_TOVARGA: break
                d = get(u)
                if not d or len(d) < 3000: continue
                nom = f"tg_{re.sub(r'[^A-Za-z0-9-]', '', sku)}_{post}_{len(olindi) + 1}.jpg"
                yukla = lambda: gh("POST", "", raw=d, ctype="image/jpeg", base=rel["upload_url"].split("{")[0] + "?" + urllib.parse.urlencode({"name": nom}))
                st, a = yukla()
                if st == 422:
                    a = find_asset(nom)
                    if a is None:
                        rel = target_release(); st, a = yukla()
                        if st >= 300: a = None
                elif st >= 300: a = None
                if a: olindi.append([sku, post, a["browser_download_url"], a["id"]])
            if olindi: break
        if olindi: bor[sku] = olindi; yangi += 1
        time.sleep(.3)
    with open(NATIJA, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n"); w.writerow(["kod", "post", "havola", "asset_id"])
        for s in sorted(bor): w.writerows(bor[s])
    print(f"Kanaldan rasm olindi: {yangi} ta tovar, jami {len(bor)}")


def main():
    p = yigish()
    rows = list(csv.DictReader(open("baza/products.csv", encoding="utf-8-sig"), delimiter=";"))
    mos = moslash(p, rows)
    rs = [r for r in rows if not r["rasm"]]; b = [r for r in rs if r["kod"] in mos]
    print(f"Rasmi yo'q tovar: {len(rs)}, kanaldan topildi: {len(b)} (omborda bor: {sum(float(r['qoldiq'] or 0) > 0 for r in b)})")
    if SINOV:
        with open("baza/telegram_sinov.csv", "w", encoding="utf-8") as f:
            for r in b: f.write(f"{r['nomi']};{r['kod']};{r['dona narx']};{r['optom narx']};{mos[r['kod']][0]};{p[mos[r['kod']][0]]}\n")
    else: kochirish(mos, rows)


if __name__ == "__main__":
    main()
