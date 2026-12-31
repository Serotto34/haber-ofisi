"""15 spor sitesini tarar, aynı haberleri birleştirir, yıldızlar -> veri/pano.json
Kullanım: python tara.py        (tarama)
          python tara.py test   (birleştirme öz-denetimi)"""
import concurrent.futures as cf, hashlib, html, json, math, re, sys, time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import requests
from bs4 import BeautifulSoup
import gorsel

VERI = Path(__file__).parent / "veri"
TR = timezone(timedelta(hours=3))
PENCERE = 30 * 3600      # panoda kalan haber yaşı (sn)
SAYFA_BASINA = 60        # siteden alınan en fazla haber linki
ESIK = 0.40              # iki haberin "aynı" sayılması için benzerlik
PANO_BOYU = 90
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}

# id: (ad, adres, yayın grubu, haber adresinde aranan desen)
SITELER = {
    "fanatik": ("Fanatik", "https://www.fanatik.com.tr/", "Demirören", r"fanatik\.com\.tr/.+-\d{6,}$"),
    "haber7": ("Haber7", "https://spor.haber7.com/", "Haber7", r"spor\.haber7\.com/.+/\d{6,}-"),
    "skorer": ("Skorer", "https://www.milliyet.com.tr/skorer/", "Demirören", r"milliyet\.com\.tr/skorer/.+-\d{6,}$"),
    "sporarena": ("Spor Arena", "https://www.hurriyet.com.tr/sporarena/", "Demirören", r"hurriyet\.com\.tr/sporarena/.+-\d{6,}$"),
    "ntvspor": ("NTV Spor", "https://www.ntvspor.net/", "Doğuş", r"ntvspor\.net/.+-\d{5,}$"),
    "aspor": ("A Spor", "https://www.aspor.com.tr/", "Turkuvaz", r"aspor\.com\.tr/.*\d{4}/\d\d/\d\d/"),
    "aa": ("AA", "https://www.aa.com.tr/tr/spor", "AA", r"aa\.com\.tr/tr/(spor|futbol)/.+/\d{6,}$"),
    "fotomac": ("Fotomaç", "https://www.fotomac.com.tr/", "Turkuvaz", r"fotomac\.com\.tr/.*\d{4}/\d\d/\d\d/"),
    "sabah": ("Sabah", "https://www.sabah.com.tr/spor-haberleri", "Turkuvaz", r"sabah\.com\.tr/.*spor/.*\d{4}/\d\d/\d\d/"),
    "turkiye": ("Türkiye", "https://www.turkiyegazetesi.com.tr/spor", "İhlas", r"turkiyegazetesi\.com\.tr/spor/.+-\d{6,}$"),
    "sozcu": ("Sözcü", "https://www.sozcu.com.tr/spor", "Sözcü", r"sozcu\.com\.tr/.+-p\d{5,}$"),
    "sporx": ("Sporx", "https://www.sporx.com/", "Sporx", r"sporx\.com/.+SXHBQ\d+SXQ"),
    "mackolik": ("Mackolik", "https://www.mackolik.com/haberler/arsiv", "Mackolik", r"mackolik\.com/.+/haber/.+/[0-9a-f-]{36}$"),
    "haberturk": ("Habertürk", "https://www.haberturk.com/spor", "Habertürk", r"haberturk\.com/.+-\d{6,}(-spor)?$"),
    "htspor": ("HT Spor", "https://www.htspor.com/", "Habertürk", r"(htspor|haberturk)\.com/.+-\d{6,}(-spor)?$"),
}
ATLA = re.compile(r"canli-skor|puan-durumu|fikstur|/yazarlar?/|kose-yazi|iddaa|hangi-kanal|saat-kacta|ne-zaman-saat|muhtemel-11|canli-izle|/video/|foto-galeri/magazin", re.I)

ETIKET = [  # ilk 4'ü takım; sıra önemli değil, hepsi denenir
    ("Galatasaray", r"galatasaray|g\.saray|cimbom|okan buruk|osimhen"),
    ("Fenerbahçe", r"fenerbah[çc]e|f\.bah[çc]e"),
    ("Beşiktaş", r"be[şs]ikta[şs]"),
    ("Trabzonspor", r"trabzonspor"),
    ("Milli Takım", r"milli tak[ıi]m|a milli|montella|bizim [çc]ocuklar"),
    ("Avrupa", r"real madrid|barcelona|arda g[üu]ler|kenan y[ıi]ld[ıi]z|juventus|inter\b|milan\b|manchester|liverpool|chelsea|arsenal|tottenham|bayern|dortmund|psg|napoli|roma\b|atletico|premier lig|la liga|serie a|bundesliga|messi|ronaldo|mbappe|neymar"),
]
DIGER = re.compile(r"basketbol|voleybol|satran|fiba|euroleague|nba\b|formula 1|\bf1\b|tenis|g[üu]re[şs]|atletizm|hentbol|boks|judo|tekvando|motogp|y[üu]zme|olimpi|filenin|sultanlar|potan[ıi]n|rockets|lakers|beko|efes", re.I)

DURAK = set("""ve ile bir bu da de mi mu için icin son dakika flaş flas haber haberi haberleri spor sporda iddia iddiası oldu olan olarak
daha çok cok en ne nasıl neden kim kimdir hangi var yok geldi verdi etti yaptı dedi açıkladı açıklama açıklaması açıklandı resmen işte detaylar göre sonra önce
karşı maç maçı maçında maçının süper lig ligi ligde kupası türkiye futbol futbolcu oyuncu yıldız takım teknik direktör sarı kırmızılı lacivertli siyah beyazlı bordo mavili
kırmızılılar lacivertliler beyazlılar mavililer ara transfer transferi transferde dönemi büyük yeni ilk tüm canlı sonucu belli gündem yer aldı ekibi temsilcimiz sezon milyon euro ziraat trendyol tur""".split())
BUYUK = {"galat", "fener", "beşik", "trabz"}   # her haberde geçer, tek başına kanıt değil
SUS = re.compile(r"^(son dak[iİ]ka|flaş|maç özeti izle|özel haber|resmen|transfer haberi)[^|:!]{0,25}[|:!]\s*", re.I)   # başlık süsü
CANLI = re.compile(r"canlı anlat|\bcanlı\b|canlı skor|hangi kanalda|saat kaçta|gazetelerde günün", re.I)


def kucuk(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def kokler(s):
    s = kucuk(s).replace("g.saray", "galatasaray").replace("f.bahçe", "fenerbahçe").replace("’", "'")
    s = re.sub(r"'\w+", "", s)                       # özel ad ekleri
    # kaba kök: ilk 5 harf; Türkçe ekleri eler
    return [k[:5] for k in re.findall(r"\w+", s) if (len(k) > 2 or k.isdigit()) and k not in DURAK]


def getir(u):
    r = requests.get(u, headers=UA, timeout=20)
    r.raise_for_status()
    try: return r.content.decode("utf-8")
    except UnicodeDecodeError: return r.content.decode("cp1254", "replace")   # Sporx eski Türkçe kodlama kullanıyor


def linkler(sid):
    _, adres, _, desen = SITELER[sid]
    out = []
    for a in BeautifulSoup(getir(adres), "html.parser").select("a[href]"):
        u = urljoin(adres, a["href"].strip()).split("#")[0].split("?")[0]
        if u.startswith("https://") and u not in out and re.search(desen, u) and not ATLA.search(u):
            out.append(u)
    return out[:SAYFA_BASINA]


def zaman(s):
    try:
        d = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        return int((d if d.tzinfo else d.replace(tzinfo=TR)).timestamp())
    except ValueError:
        return None


def tweetler(t):
    """Sayfaya gömülü gönderilerin numaraları (düz, kaçışlı HTML ya da JSON içinde)."""
    return list(dict.fromkeys(re.findall(r"(?:twitter|x)\.com\\?/\w+\\?/status(?:es)?\\?/(\d{15,20})", t)))[:6]


MILYON = re.compile(r"\d.{0,30}milyon")        # transfer kartlarının bonservis ve maaş satırı
UCUS = re.compile(r"\b[uU]ça[kğ]|[öÖ]zel jet|[hH]ava ?(?:liman|alan)|[tT]arifeli|\b[uU]çuş|\bTC-[A-Z]{3}\b|İstanbul'a (?:gel|in|ayak|var)")        # Uçak Takip ipuçları


def cumleler(s, desen):
    """Gövdede desene uyan cümleler."""
    c = [x for p in s.find_all("p") for x in re.split(r"(?<=[.!?…])\s+", " ".join(p.get_text(" ").split()))]
    return list(dict.fromkeys(x for x in c if len(x) < 260 and desen.search(x)))[:8]


def makale(u):
    t = getir(u)
    s = BeautifulSoup(t, "html.parser")

    def m(*adlar):
        for ad in adlar:
            e = s.find("meta", attrs={"property": ad}) or s.find("meta", attrs={"name": ad}) or s.find("meta", attrs={"itemprop": ad})
            if e and e.get("content", "").strip():
                return " ".join(html.unescape(e["content"]).split())
        return ""
    h1 = s.find("h1")
    baslik = (h1.get_text(" ", strip=True) if h1 else "") or m("og:title")
    baslik = " ".join(html.unescape(baslik).split())
    z = re.search(r'"datePublished"\s*:\s*"([^"]+)"', t) or re.search(r'itemprop="datePublished" datetime="([^"]+)"', t)
    gr = urljoin(u, m("og:image", "twitter:image")) if m("og:image", "twitter:image") else ""
    return {"b": baslik[:220], "gr": gr if gr.startswith("http") else "", "tw": tweetler(t), "o": m("og:description", "description")[:500], "mil": cumleler(s, MILYON), "uc": cumleler(s, UCUS),
            "t": zaman(z.group(1) if z else "") or zaman(m("article:published_time", "datePublished"))}


def kumele(hs):
    """Başlık (2x) + özet üzerinde IDF ağırlıklı kosinüs; ortalama bağlantı."""
    n = len(hs)
    torba = []
    for h in hs:
        c = Counter()
        for k in kokler(h["b"]): c[k] += 3
        for k in kokler(h["o"]): c[k] += 1
        torba.append(c)
    df = Counter(k for c in torba for k in c)
    vek = []
    for c in torba:
        v = {k: (1 + math.log(f)) * math.log(1 + n / df[k]) * (.4 if k in BUYUK else 1) for k, f in c.items()}
        boy = math.sqrt(sum(x * x for x in v.values())) or 1
        vek.append({k: x / boy for k, x in v.items()})

    kulup = [BUYUK & set(kokler(h["b"])) for h in hs]
    # "Sivasspor'da genel kurul" ile "Gaziantep FK'de genel kurul" gibi kalıp başlıklar
    kulup2 = [{w[:5] for w in re.findall(r"\w{3,}spor\b|gaziantep|göztepe|hatay", kucuk(h["b"]))} for h in hs]

    def benzer(i, j):
        if kulup[i] and kulup[j] and not kulup[i] & kulup[j]: return -1   # "GS'de istifa" ile "FB'de istifa" ayrı haber
        a, b = vek[i], vek[j]
        if len(a) > len(b): a, b = b, a
        ceza = .5 if kulup2[i] and kulup2[j] and not kulup2[i] & kulup2[j] else 1
        return ceza * sum(x * b[k] for k, x in a.items() if k in b)
    kume = []
    for i in sorted(range(n), key=lambda i: hs[i]["t"]):
        en, puan = None, ESIK
        for k in kume:
            if abs(hs[i]["t"] - hs[k[-1]]["t"]) > 24 * 3600: continue
            p = sum(benzer(i, j) for j in k) / len(k)
            if p >= puan: en, puan = k, p
        if en is None: kume.append([i])
        else: en.append(i)
    # ikinci geçiş: sonradan birbirine yaklaşan kümeleri birleştir
    degisti = True
    while degisti:
        degisti = False
        for a in range(len(kume)):
            for b in range(len(kume) - 1, a, -1):
                p = sum(benzer(i, j) for i in kume[a] for j in kume[b]) / (len(kume[a]) * len(kume[b]))
                if p >= ESIK:
                    kume[a] += kume.pop(b); degisti = True
    return [[hs[i] for i in k] for k in kume]


def yildiz(n):
    return 5 if n >= 7 else 4 if n >= 5 else 3 if n >= 3 else n


def etiketle(k):
    b = kucuk(" ".join(h["b"] for h in k))
    if DIGER.search(b + " " + " ".join(h["u"] for h in k)): return ["Diğer sporlar"]
    # haberlerin yarısında (başlık ya da özet) geçen takım etiket olur
    return [ad for ad, d in ETIKET if sum(bool(re.search(d, kucuk(h["b"] + " " + h["o"]))) for h in k) * 2 >= len(k)] or ["Futbol"]


def shorts(k, n, e, simdi):
    """0-100 Shorts potansiyeli tahmini ve gerekçeleri. shortcut: elle verilmiş ağırlıklar, izlenme verisi birikince ölçülerek ayarlanmalı."""
    son = max(h["t"] for h in k)
    hizli = len({s for h in k for s in h["s"] if simdi - h["t"] < 3 * 3600})
    d = gorsel.duygu(max((h["b"] for h in k), key=len) + " " + k[0]["b"])
    ilgi = 1 if set(e) & {"Galatasaray", "Fenerbahçe", "Beşiktaş", "Trabzonspor", "Milli Takım", "Avrupa"} else .3
    v = min(n, 8) / 8 * 35 + min(hizli, 4) / 4 * 15 + max(0, 1 - (simdi - son) / 86400) * 15 + ilgi * 15 + min(len(d), 2) * 10
    if e == ["Diğer sporlar"]: v *= .5
    return {"v": round(min(v, 100)), "ne": ([f"{n} sitede"] if n > 2 else []) + (["son 3 saatte yayılıyor"] if hizli > 2 else []) + d[:2]}


def main():
    VERI.mkdir(exist_ok=True); gorsel.temizle()      # görseller seçilmeden önce: sonra silinirse seçilen dosya kaybolur, yayın çöker
    simdi = int(time.time())
    onb_yol, pano_yol = VERI / "makaleler.json", VERI / "pano.json"
    onb = json.loads(onb_yol.read_text("utf-8")) if onb_yol.exists() else {}
    eski = json.loads(pano_yol.read_text("utf-8")) if pano_yol.exists() else {"haberler": []}

    durum, sahip = {}, defaultdict(set)
    with cf.ThreadPoolExecutor(15) as p:
        isler = {p.submit(linkler, s): s for s in SITELER}
        for f in cf.as_completed(isler):
            s = isler[f]
            try:
                ls = f.result()
                durum[s] = {"hata": "" if ls else "haber bulunamadı"}
                for u in ls: sahip[u].add(s)
            except Exception as e:
                durum[s] = {"hata": type(e).__name__}
    yeni = [u for u in sahip if u not in onb or (not {"gr", "tw", "mil"} <= onb[u].keys() and simdi - onb[u]["t"] < PENCERE)]
    # aynı siteye yüklenmemek için linkler siteler arasında sırayla dağıtılır
    yeni.sort(key=lambda u: hashlib.md5(u.encode()).digest())

    def al(u):
        try: return u, makale(u)
        except Exception: return u, None
    with cf.ThreadPoolExecutor(16) as p:
        for u, m in p.map(al, yeni):
            if m and m["b"]: onb[u] = {**m, "t": m["t"] or onb.get(u, {}).get("t", simdi), "tahmini": not m["t"], "s": onb.get(u, {}).get("s", [])}
    for u, ss in sahip.items():
        if u in onb: onb[u]["s"] = sorted(ss | set(onb[u]["s"]))
    onb = {u: m for u, m in onb.items() if simdi - m["t"] < 5 * 86400 or u in sahip}   # sahip: eski haberi tekrar indirme
    onb_yol.write_text(json.dumps(onb, ensure_ascii=False), "utf-8")

    hs = [{"u": u, **m, "t": min(m["t"], simdi)} for u, m in onb.items() if simdi - m["t"] < PENCERE and m["s"] and not CANLI.search(kucuk(m["b"]))]
    for s in SITELER: durum[s]["n"] = sum(s in h["s"] for h in hs)

    eski_id = {k["u"]: h["id"] for h in eski["haberler"] for k in h["kaynak"]}
    kullanilan, out = set(), []
    for k in sorted(kumele(hs), key=len, reverse=True):
        siteler = {s for h in k for s in h["s"]}
        gruplar = {SITELER[s][2] for s in siteler}
        kimlik = next((i for i, _ in Counter(eski_id[h["u"]] for h in k if h["u"] in eski_id).most_common() if i not in kullanilan), None) \
            or hashlib.md5(min(h["u"] for h in k).encode()).hexdigest()[:12]
        if kimlik in kullanilan: kimlik = hashlib.md5((k[0]["u"] + "x").encode()).hexdigest()[:12]
        kullanilan.add(kimlik)
        # site başına en yeni haber gösterilir
        kay, gor = [], set()
        for h in sorted(k, key=lambda h: -h["t"]):
            for s in h["s"]:
                if s not in gor:
                    gor.add(s); kay.append({"s": s, "u": h["u"], "b": h["b"], "t": h["t"]})
        temsil = max(k, key=lambda h: (30 < len(h["b"]) < 100, len(h["o"])))
        ilk, son = min(h["t"] for h in k), max(h["t"] for h in k)
        n = len(siteler)
        out.append({"id": kimlik, "b": SUS.sub("", temsil["b"]), "o": temsil["o"], "y": yildiz(n), "n": n, "g": len(gruplar),
                    "ilk": ilk, "son": son, "e": etiketle(k), "kaynak": kay, "g_aday": [h["gr"] for h in sorted(k, key=lambda h: (h is not temsil, -len(h["o"]))) if h.get("gr")],
                    "hepsi": " . ".join(h["b"] + " . " + h["o"] for h in k), **shorts(k, n, etiketle(k), simdi)})
    out.sort(key=lambda h: -h["v"])
    # panoda 15 masanın hepsi temsil edilsin diye tek kaynaklılar puana göre kesilir
    pano = {"t": simdi, "taranan": len(hs), "konu": len(out),
            "siteler": [{"id": s, "ad": v[0], "adres": v[1], "grup": v[2], **durum[s]} for s, v in SITELER.items()],
            "haberler": out[:PANO_BOYU]}
    kisi = gorsel.kisiler({h["id"]: (h["b"], h["hepsi"]) for h in pano["haberler"]}, [m["b"] + " . " + m["o"] for m in onb.values()])
    for h, g in zip(pano["haberler"], gorsel.topla([h["g_aday"][:4] + [k for k in kisi.get(h["id"], ("", "", ""))[2:] if k] for h in pano["haberler"]])):
        h["gor"] = g; h["kisi"] = kisi.get(h["id"], ("", ""))[:2]
        del h["g_aday"], h["hepsi"]
    pano_yol.write_text(json.dumps(pano, ensure_ascii=False), "utf-8")
    print(f"{len(yeni)} yeni sayfa, {len(hs)} haber, {len(out)} konu, {pano_yol.stat().st_size // 1024} KB")
    for s in pano["siteler"]: print(f"  {s['ad']:<11}{s['n']:>4}  {s['hata']}")
    for h in out[:25]: print("★" * h["y"], f"[{h['id']}] {h['n']} site/{h['g']} grup", "/".join(h["e"]), "-", h["b"])


def test():
    t = 1_000_000
    h = lambda b, i: {"b": b, "o": "", "t": t + i, "u": str(i), "s": ["aa"]}
    dolgu = [h(b, 50 + i) for i, b in enumerate(["Kayserispor kaleci arıyor", "Juventus Kenan Yıldız sözleşme uzattı", "Montella aday kadroyu duyurdu",
                                                "Arda Güler Sevilla karşısında asist yaptı", "Göztepe stadı kapanıyor", "Samsunspor kampa girdi"])]
    k = kumele([h("Galatasaray'a PSG'den stoper takviyesi", 1), h("Galatasaray PSG'li stoperi istiyor", 2), h("Galatasaray'da Icardi sakatlandı", 3),
                h("Fenerbahçe Mourinho ile görüştü", 4)] + dolgu)
    g = {x["u"]: i for i, c in enumerate(k) for x in c}
    assert g["1"] == g["2"], "aynı haber birleşmedi"
    assert g["1"] != g["3"] and g["1"] != g["4"], "farklı haberler karıştı"
    k = kumele([h("Fenerbahçe'de istifa KAP'a bildirildi", 1), h("Galatasaray'da istifa KAP'a bildirildi", 2)] + dolgu)
    assert not any({"1", "2"} <= {x["u"] for x in c} for c in k), "rakip kulüpler karıştı"
    k = kumele([h("Sivasspor'da olağanüstü genel kurul ertelendi", 1), h("Gaziantep FK'de olağanüstü genel kurul kararı", 2)] + dolgu)
    assert not any({"1", "2"} <= {x["u"] for x in c} for c in k), "kalıp başlıklar karıştı"
    assert [yildiz(n) for n in (1, 2, 3, 5, 7)] == [1, 2, 3, 4, 5]
    assert zaman("2026-12-24T10:00:00+03:00") == zaman("2026-12-24T07:00:00Z")
    h = lambda s, saat: {"b": "Galatasaray'da istifa", "t": 100000 - saat * 3600, "s": s}
    assert shorts([h(list("abcdefg"), 1)], 7, ["Galatasaray"], 100000)["v"] > shorts([h(["a"], 9)], 1, ["Galatasaray"], 100000)["v"]
    assert tweetler('<a href="https://x.com/a/status/2136174525020577952?r=1"> &#34;https://twitter.com/a/status/2136174525020577952&#34; "https:\\/\\/x.com\\/b\\/status\\/2136174525020577953" x.com/c') == ["2136174525020577952", "2136174525020577953"]
    gorsel.test()
    print("tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if sys.argv[1:] == ["test"] else main()
