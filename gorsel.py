"""Haber görselleri, konu kişisinin portresi ve Shorts puanı."""
import concurrent.futures as cf, hashlib, io, json, re, threading, time, unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import cv2, numpy as np, requests
from PIL import Image, ImageFilter, ImageOps

VERI = Path(__file__).parent / "veri"
DEPO = VERI / "gorsel"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143.0 Safari/537.36"}
YUZ = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_alt2.xml")
YUZ2 = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


KILIT = threading.Lock()      # OpenCV bulucusu aynı anda iki işte kullanılamaz


def yuzler(im):
    with KILIT: return _yuzler(im)


def _yuzler(im):
    """Yüzler [x, y, w, h], büyükten küçüğe."""
    g = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2GRAY)
    k = 480 / max(g.shape)
    b = YUZ.detectMultiScale(cv2.resize(g, None, fx=k, fy=k), 1.08, 5, minSize=(34, 34))
    b = [r for r in b if (r[1] + r[3] / 2) < g.shape[0] * k * .6]      # alt yarıdaki "yüz" çoğunlukla bacak ya da reklam
    out = []
    for x, y, w, h in sorted(b, key=lambda r: -r[2] * r[3]):
        x, y, w, h = (int(v / k) for v in (x, y, w, h))
        p = g[max(0, y - h // 3):y + h + h // 3, max(0, x - w // 3):x + w + w // 3]      # ikinci bulucu da onaylasın (kulak, desen elenir)
        if len(YUZ2.detectMultiScale(cv2.resize(p, (200, 200)), 1.08, 4, minSize=(80, 80))): out.append([x, y, w, h])
    return out


def yuz(im): return next(iter(yuzler(im)), None)


def kirp(im, oran, y=None):
    """Hedef orana kırpar; yüz varsa kadrajda ve üstünde boşlukla kalır."""
    W, H = im.size
    w, h = (W, W / oran) if W / H < oran else (H * oran, H)
    mx, my = (y[0] + y[2] / 2, y[1] + y[3] * .9) if y else (W / 2, h / 2 if H > W else H / 2)
    x0, y0 = min(max(mx - w / 2, 0), W - w), min(max(my - h / 2, 0), H - h)
    return im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h)))


def sigdir(im, oran=16 / 9):
    """Kapak kadrajı: hiçbir yüz kesilmez. Yüzler kırpılan alana sığmıyorsa ya da dik fotoğrafta yüz bulunamadıysa
    fotoğrafın tamamı, kendi bulanık halinin üstünde gösterilir."""
    W, H = im.size
    b = [y for y in yuzler(im) if y[2] > .07 * W]
    if W / H >= oran: return kirp(im, oran, b[0] if b else None)
    h = W / oran
    if b:
        ust, alt = max(0, min(y[1] - y[3] * .5 for y in b)), min(H, max(y[1] + y[3] * 1.25 for y in b))
        if alt - ust <= h:
            y0 = int(min(max((ust + alt) / 2 - h / 2, 0), H - h)) if alt - ust > h * .6 else int(min(max(ust - h * .06, 0), H - h))
            return im.crop((0, y0, W, y0 + int(h)))
    elif W / H >= 1.45: return im.crop((0, 0, W, int(h)))      # az kesilir: kafa üstte olduğu için alttan
    g = H * oran
    zemin = kirp(im, oran).resize((240, 135)).filter(ImageFilter.GaussianBlur(9)).point(lambda p: p * 6 // 10).resize((int(g), H))
    zemin.paste(im, ((int(g) - W) // 2, 0))
    return zemin


def indir(u):
    for _ in range(3):
        r = requests.get(u, headers={"User-Agent": "haber-panosu/1.0"} if "wikimedia" in u else UA, timeout=15)
        if r.status_code != 429: break
        time.sleep(min(int(r.headers.get("retry-after", 3)) + 1, 10))
    r.raise_for_status()
    return ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")


def asil(u):
    """Turkuvaz siteleri paylaşım görselini ortadan kırpıp kafayı kesiyor; ?u= içindeki asıl fotoğraf tamdır."""
    g = parse_qs(urlparse(u).query).get("u", [""])[0]
    return g if re.match(r"https://i\w*\.tmgrup\.com\.tr/", g) else u


def kapak(adresler):
    """Yüzü görünen ilk aday, yoksa ilk yeterli aday 960 px 16:9 webp olur; dosya adını döndürür. Yüzlü dosyanın adı y ile biter."""
    DEPO.mkdir(parents=True, exist_ok=True)
    yedek = []
    for u in map(asil, adresler[:5]):
        if "wikimedia" in u and yedek and yedek[0][0] < 2: continue      # haberin kendi fotoğrafı varken arşiv fotoğrafı yalnız kesik görselin yerine geçer
        ad = hashlib.md5(("4" + u).encode()).hexdigest()[:16]      # kadraj kuralı değişince sayı artar, görseller yeniden hazırlanır
        yol, yuzlu, kotu = DEPO / f"{ad}.webp", DEPO / f"{ad}y.webp", DEPO / f"{ad}.yok"
        if yuzlu.exists(): return yuzlu.name
        if kotu.exists(): continue
        try:
            if not yol.exists():
                im = indir(u)
                if im.width < 500 or im.height < 280: raise ValueError("küçük")
                k = np.asarray(im.convert("L").resize((64, 36)))
                if k.std() < 18 or np.percentile(k, 95) < 60: raise ValueError("boş ya da kapkara")
                var = bool(yuzler(im)); im = sigdir(im)
                en = min(960, im.width)
                im.resize((en, round(en * 9 / 16)), Image.LANCZOS).save(gecici := DEPO / f"{ad}-{threading.get_ident()}.tmp", "WEBP", quality=82, method=4)
                gecici.replace(yuzlu if var else yol)      # aynı fotoğrafı iki haber isteyebilir, yarım dosya okunmasın
                if var: return yuzlu.name
            # Haber7 paylaşım görselini ortadan kırpar; yüz de bulunamadıysa kafa büyük olasılıkla kesiktir
            yedek = sorted(yedek + [(2 if "og_image" in u else 0 if Image.open(yol).width >= 900 else 1, yol.name)], key=lambda x: x[0])
        except requests.RequestException: continue      # geçici olabilir, sonraki taramada yeniden denenir
        except (ValueError, OSError) as x:
            if not isinstance(x, PermissionError): kotu.touch()
    return yedek[0][1] if yedek else ""


# ---- kişiler ----
SOZ = r"[A-ZÇĞİÖŞÜÁÉÍÓÚÃÕ][a-zçğıöşüâîáéíóúãõñäëïćčšžø]+"
AD = re.compile(rf"\b{SOZ}(?: (?:de |da |van |di |El |Al )?{SOZ}){{1,2}}")
MESLEK = re.compile(r"futbol|football|teknik direkt|antren|manager|coach|basket|voleybol|volleyball|hakem|referee|spor|sport|başkan|president", re.I)
DEGIL = re.compile(r"kulüb|club|stad|lig|league|takım|team|kupa|cup|sezon|season|dernek|federasyon|anlam ayrımı|disambig|liste|maç|match|turnuva|tournament|competition|organiz", re.I)


def sade(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.replace("ı", "i").lower()) if not unicodedata.combining(c))


def adlar(s):
    """Metindeki ardışık büyük harfli 2'li ve 3'lü adlar (kesme ekinden önce)."""
    out = []
    for m in AD.finditer(re.sub(r"[’']\w+", " ,", s)):
        p = m.group().split()
        out += [" ".join(p[i:j]) for i in range(len(p)) for j in range(i + 2, len(p) + 1)]
    return out


def wiki(dil, p):
    """Vikipedi API; 429'da Retry-After kadar bekler, olmazsa hata verir."""
    for _ in range(4):
        time.sleep(1.5)
        r = requests.get(f"https://{dil}.wikipedia.org/w/api.php", timeout=20, headers={"User-Agent": "haber-panosu/1.0"}, params=p)
        if r.status_code != 429: break
        time.sleep(min(int(r.headers.get("retry-after", 5)) + 1, 30))
    r.raise_for_status()
    return r.json()


def viki(isimler, onb):
    """Tam ad = Vikipedi başlığı eşleşmesi; yalnız spor insanı ise kabul. onb: {ad: [başlık, görsel]}"""
    for dil in ("tr", "en"):
        kalan = [a for a in isimler if not onb.get(a) or (not onb[a][1] and onb[a][2] != dil and dil == "en")]
        for i in range(0, len(kalan), 40):
            r = wiki(dil, {
                "action": "query", "format": "json", "redirects": 1, "titles": "|".join(kalan[i:i + 40]),
                "prop": "pageimages|description", "piprop": "thumbnail", "pithumbsize": 960, "pilimit": 50}).get("query", {})
            yon = {x["from"]: x["to"] for x in r.get("normalized", []) + r.get("redirects", [])}
            sayfa = {p["title"]: p for p in r.get("pages", {}).values()}
            for a in kalan[i:i + 40]:
                h = a
                for _ in range(3): h = yon.get(h, h)
                p, d = sayfa.get(h, {}), sayfa.get(h, {}).get("description", "")
                g = p.get("thumbnail", {}).get("source", "")
                # yönlendirme kulübe ya da başka birine gitmesin: soyad başlıkta kalmalı
                uygun = g and MESLEK.search(d) and not DEGIL.search(d + " " + h) and sade(a.split()[-1]) in sade(h)
                onb[a] = [h, g if uygun else "", dil, int(time.time())]
    # adaş varsa (Luis Suárez gibi) yanlış kişiyi göstermektense portre koyma
    yeni = [a for a in isimler if onb.get(a) and onb[a][1] and len(onb[a]) == 4]
    for i in range(0, len(yeni), 25):
        grup = yeni[i:i + 25]
        for dil, ek in (("en", " (disambiguation)"), ("tr", " (anlam ayrımı)")):
            r = wiki(dil, {"action": "query", "format": "json", "titles": "|".join({ad + ek for a in grup for ad in (a, onb[a][0].split(" (")[0])})})
            var = {p["title"] for p in r["query"]["pages"].values() if "missing" not in p}
            for a in grup:
                if {a + ek, onb[a][0].split(" (")[0] + ek} & var: onb[a][1] = ""
        for a in grup: onb[a].append(1)      # adaş denetimi yapıldı


STAT = {"Galatasaray": "Rams Park", "Fenerbahçe": "Şükrü Saracoğlu Stadyumu", "Beşiktaş": "Beşiktaş Stadyumu", "Trabzonspor": "Şenol Güneş Spor Kompleksi"}


def statlar():
    """{takım: stat fotoğrafı}: görseli ve kişisi olmayan kulüp gönderilerine kapak."""
    yol = VERI / "stat.json"
    if not yol.exists():
        out = {}
        for t, ad in STAT.items():
            r = wiki("tr", {"action": "query", "format": "json", "redirects": 1, "titles": ad, "prop": "pageimages", "piprop": "thumbnail", "pithumbsize": 1280})
            out[t] = next((p["thumbnail"]["source"] for p in r["query"]["pages"].values() if "thumbnail" in p), "")
        yol.write_text(json.dumps(out, ensure_ascii=False), "utf-8")
    return json.loads(yol.read_text("utf-8"))


def portre(u):
    ad = "k" + hashlib.md5(u.encode()).hexdigest()[:15] + ".webp"
    yol = DEPO / ad
    if yol.exists(): return ad
    DEPO.mkdir(parents=True, exist_ok=True)
    time.sleep(.8)
    im = indir(u)
    y = yuz(im)
    if y:
        k = min(y[2] * 2.3, *im.size); mx, my = y[0] + y[2] / 2, y[1] + y[3] * .55
        x0, y0 = min(max(mx - k / 2, 0), im.width - k), min(max(my - k / 2, 0), im.height - k)
        im = im.crop((int(x0), int(y0), int(x0 + k), int(y0 + k)))
    else:
        k = min(im.size); im = im.crop(((im.width - k) // 2, 0, (im.width + k) // 2, k))
    im.resize((224, 224), Image.LANCZOS).save(yol, "WEBP", quality=84)
    return ad


def kisiler(konular, butun):
    """konular: {id: (başlık, tüm metin)}; butun: ad sözlüğü için bütün metinler. -> {id: (ad, dosya, büyük foto adresi)}"""
    yol = VERI / "kisiler.json"
    onb = json.loads(yol.read_text("utf-8")) if yol.exists() else {}
    onb = {a: v for a, v in onb.items() if v[1] or time.time() - v[3] < 7 * 86400}   # bulunamayan haftada bir yeniden
    sozluk = Counter(a for t in butun for a in adlar(t))
    soyad = {}
    for a, n in sozluk.most_common():
        if len(a.split()) == 2 and n > 1: soyad.setdefault(a.split()[-1], a)
    # Richarlison gibi tek adla bilinenler: haberlerde sık geçen, soyadı olarak görünmeyen sözcükler
    tek = {w for w, n in Counter(w for t in butun for w in re.findall(SOZ, re.sub(r"[’']\w+", " ", t))).items() if n >= 8}
    aday = {}
    for i, (b, t) in konular.items():
        c = Counter()
        for a in adlar(b): c[a] += 4
        for a in adlar(t): c[a] += 1
        for w in re.findall(SOZ, re.sub(r"[’']\w+", " ", b)):
            if w in soyad: c[soyad[w]] += 4
            if w in tek: c[w] += 3
        aday[i] = [a for a, _ in c.most_common(5)]
    try: viki(sorted({a for l in aday.values() for a in l}), onb)
    except requests.RequestException as e: print("Vikipedi eksik kaldı:", e)   # portresiz de yayınlanır, sonraki tarama tamamlar
    out = {}
    for i, l in aday.items():
        for a in l:
            if onb.get(a, ["", ""])[1]:
                try: out[i] = (onb[a][0].split(" (")[0], portre(onb[a][1]), onb[a][1]); break
                except Exception: break      # foto inemediyse başka kişiye geçme, sonraki tarama yeniden dener
    yol.write_text(json.dumps(onb, ensure_ascii=False), "utf-8")
    return out


# ---- Shorts puanı ----
DUYGU = [("kavga ve gerilim", r"kavga|tart[ıi][şs]|gergin|isyan|tepki|sert|[şs]ok|olay|ate[şs] p[üu]sk|kriz|skandal|protesto|dayak"),
         ("ayrılık ve istifa", r"istifa|ayr[ıi]l|veda|kovul|g[öo]nder|yollar"),
         ("rekor ve ilk", r"rekor|tarihe|tarihi|ilk kez|hat.?trick|en golc"),
         ("transfer", r"transfer|imza|bonservis|anla[şs]|teklif|resmen|resm[iî]"),
         ("ceza ve hakem", r"ceza|hakem|var karar|penalt|pfdk|tahkim|soru[şs]turma"),
         ("duygusal", r"g[öo]zya[şs]|a[ğg]lad|vefa|s[üu]rpriz|duygu|ailesi|e[şs]i\b|o[ğg]lu"),
         ("para", r"milyon|maa[şs]|servet|bor[çc]")]


def duygu(s):
    s = s.replace("I", "ı").replace("İ", "i").lower()
    return [ad for ad, d in DUYGU if re.search(d, s)]


def paketle(kayitlar, onek, adet, boy=10):
    """Görselleri boy'luk JSON paketlerine yazar; adet sabit ki yayın listesi hiç değişmesin."""
    import base64
    Y = VERI / "yayin"; Y.mkdir(exist_ok=True)
    for p in range(adet):
        d = {k["id"]: "data:image/webp;base64," + base64.b64encode((DEPO / k["g"]).read_bytes()).decode()
             for k in kayitlar[p * boy:(p + 1) * boy] if k["g"] and (DEPO / k["g"]).exists()}
        (Y / f"{onek}{p}.json").write_text(json.dumps(d), "utf-8")


def topla(gorevler):
    with cf.ThreadPoolExecutor(12) as p: return list(p.map(kapak, gorevler))


def temizle():
    for f in DEPO.glob("*"):
        if time.time() - f.stat().st_mtime > 6 * 86400: f.unlink()


def test():
    assert "Victor Osimhen" in adlar("Galatasaray'da Victor Osimhen'den haber var")
    assert asil("https://iaftm.tmgrup.com.tr/a?u=https://iftm.tmgrup.com.tr/b.jpg") == "https://iftm.tmgrup.com.tr/b.jpg" and asil("https://a.com/b?u=https://c.com") == "https://a.com/b?u=https://c.com"
    assert duygu("Başkandan istifa kararı")[0] == "ayrılık ve istifa"
    assert kirp(Image.new("RGB", (800, 1200)), 16 / 9).size == (800, 450)
    assert abs((lambda s: s[0] / s[1])(sigdir(Image.new("RGB", (800, 1200))).size) - 16 / 9) < .01      # dik fotoğraf kesilmez
    x = kirp(Image.new("RGB", (1600, 900)), 1, [1400, 100, 100, 100]); assert x.size == (900, 900)
