"""Uzun video fikirleri: az aboneli kanalların çok izlenen futbol videoları. YouTube'un açık aramasından gelir, anahtar istemez.
tohum.json vidIQ'dan elle alınan başlangıç listesidir. `python yatay.py test` kendini dener."""
import json, math, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

K = Path(__file__).parent
VERI = K / "veri"
ARA = ["futbol hikayesi", "futbol belgesel", "futbolcu hayatı", "futbol rekorları", "süper lig tarihi", "ilginç futbol bilgileri", "futbolcu tahmin et",
       "halı saha vlog", "maç günü vlog", "deplasman vlog", "futbol challenge", "futbol taktik analiz", "futbolcu kariyeri neden bitti",
       "şampiyonlar ligi hikayesi", "milli takım dünya kupası", "amatör futbol", "football manager kariyer", "futbol en iyi 10"]
SURE = {"ay": "CAMSBAgEEAE=", "yil": "CAMSBAgFEAE="}      # izlenmeye göre sıralı, yalnız video
FUTBOL = re.compile(r"futbol|football|galatasaray|fenerbah|beşikta|trabzonspor|süper lig|şampiyonlar ligi|dünya kupası|halı ?saha|kaleci|stadyum|stadı|deplasman|milli takım|messi|ronaldo|tribün|transfer|premier l|\bgol", re.I)
OLMAZ = re.compile(r"özet|canlı|maç sonu|basın toplantısı|\bbölüm\b|fragman|htalks|yorumcu|minecraft|roblox|efootball|\bpes\b|cs2|çizgi|çocuk|çocuğ|full maç|son dakika|haberleri|röportaj|şarkı|nihat kahveci|rıdvan dilmen|"
                   r"ahmet çakar|erman toroğlu|çilingiroğlu|serhat akın|sabuncuoğlu|beyaz futbol|ölüm|cinayet|güldür|kesit|istiyor|is different|serotto", re.I)
TURKCE = re.compile(r"[ğışĞİŞ]|\b(ve|bir|için|nasıl|neden|en|bu)\b")
TUR = [("Tahmin ve quiz", r"tahmin|quiz|bulmaca|bul!|logoyu"), ("Vlog", r"vlog|günü|deplasman|tribün|gittim|gittik"), ("Halı saha", r"halı ?saha"),
       ("Oyun", r"football manager|\bfm ?\d|menajerlik|simülasyon"), ("Liste", r"\d+ (futbol|oyuncu|süper|yıldız|gol|maç|takım)|rekor|en kötü|en iyi|en tuhaf|en ilginç"), ("Taktik", r"taktik|analiz|nasıl oynuyor"),
       ("Meydan okuma", r"challenge|kapış|ödül|gün boyunca|\d+ gün"), ("Hikâye", r"")]


def sayi(s):
    """'1,61 bin abone' -> 1610, '445.326 görüntüleme' -> 445326"""
    m = re.search(r"(\d[\d.,]*)\s*(bin|b|mn|milyon)?(?![a-zçğıöşü])", (s or "").replace("\xa0", " ").lower())
    if not m: return 0
    kat = {"bin": 1e3, "b": 1e3, "mn": 1e6, "milyon": 1e6}.get(m[2])
    return round(float(m[1].replace(".", "").replace(",", ".")) * kat) if kat else int(re.sub(r"\D", "", m[1]))


def saniye(s):
    n = 0
    for p in (s or "0").split(":"): n = n * 60 + int(p or 0)
    return n


def yas(s):
    m = re.search(r"(\d+) (saat|gün|hafta|ay|yıl)", s or "")
    return int(m[1]) * {"saat": 0, "gün": 1, "hafta": 7, "ay": 30, "yıl": 365}[m[2]] if m else 0


def gez(o, k):
    if isinstance(o, dict):
        for a, b in o.items():
            if a == k: yield b
            else: yield from gez(b, k)
    elif isinstance(o, list):
        for b in o: yield from gez(b, k)


yaz = lambda o: (o or {}).get("simpleText") or "".join(x.get("text", "") for x in (o or {}).get("runs", []))


def sor(yol, **k):
    r = requests.post("https://www.youtube.com/youtubei/v1/" + yol, timeout=25,
                      json={"context": {"client": {"clientName": "WEB", "clientVersion": "2.20261201.00.00", "hl": "tr", "gl": "TR"}}, **k})
    r.raise_for_status()
    return r.json()


def ara(is_):
    q, p = is_
    o = []
    for v in gez(sor("search", query=q, params=SURE[p]), "videoRenderer"):
        kn = next(gez(v.get("ownerText"), "browseId"), "")
        o.append({"id": v["videoId"], "b": yaz(v.get("title")), "iz": sayi(yaz(v.get("viewCountText"))), "sn": saniye(yaz(v.get("lengthText"))),
                  "g": int(time.time()) - yas(yaz(v.get("publishedTimeText"))) * 86400, "k": yaz(v.get("ownerText")).strip(), "kid": kn})
    return o


def ozetle(s):
    """Açıklamadan iki kısa cümle; bağlantı, etiket ve abone çağrısı atılır."""
    s = re.sub(r"https?://\S+|www\.\S+|[#@]\S+", "", s or "")
    t = [re.sub(r"\s+", " ", x).strip(" -–|•*►▶") for x in re.split(r"\n+|(?<=[^\d][.!?…])\s+", s)]
    t = [x for x in t if len(x) > 35 and not re.search(r"abone|beğen|takip et|instagram|tiktok|iletişim|sponsor|telif|copyright|kanal[ıa]|katıl|müzik|e-?posta|yorumlar|\d:\d\d|indirim|fair use|yorum bırak|hype|sosyal medya|rights|canlı yayın|izlemek için|iyi seyirler", x, re.I)]
    o = " ".join(t[:2])
    return o if len(o) <= 230 else o[:230].rsplit(" ", 1)[0] + "…"


def ayrinti(v):
    d = sor("next", videoId=v["id"])
    ik = next(gez(d, "videoSecondaryInfoRenderer"), {})
    v["ab"] = sayi(yaz(next(gez(ik.get("owner"), "subscriberCountText"), {})))
    ac = (ik.get("attributedDescription") or {}).get("content", "")
    v["o"] = ozetle(ac)
    if v["o"][:25].lower() == v["b"][:25].lower(): v["o"] = ""       # açıklama başlığın tekrarı
    v["iz"] = sayi(yaz(next(gez(d, "videoViewCountRenderer"), {}).get("viewCount"))) or v["iz"]
    return v if FUTBOL.search(v["b"]) or len(FUTBOL.findall(ac)) > 2 else None


def uygun(v): return v["iz"] >= 20000 and 300 <= v["sn"] <= 5400 and TURKCE.search(v["b"]) and not OLMAZ.search(v["b"] + " " + v["k"])


def puan(v, simdi): return math.log10(v["iz"] / (v["ab"] + 1000)) + .5 * math.log10(v["iz"]) - (simdi - v["g"]) / 86400 / 150


def main():
    dosya = VERI / "uzun.json"; simdi = time.time()
    d = json.loads(dosya.read_text("utf-8")) if dosya.exists() else {"t": 0, "havuz": {}, "buyuk": {}}
    if simdi - d["t"] < 6 * 3600 and d["havuz"]: return print("uzun video listesi taze")
    havuz, buyuk = d["havuz"], {k: t for k, t in d["buyuk"].items() if simdi - t < 30 * 86400}   # buyuk: 100 bini geçen kanallar

    def dene(f, i):
        try: return f(i)
        except Exception as x: print("youtube:", repr(x)[:110]); return None
    isler = [(q, p) for q in ARA for p in SURE]
    with ThreadPoolExecutor(6) as p: son = list(p.map(lambda i: dene(ara, i), isler))
    if not any(son) and havuz: return print("YouTube cevap vermedi, eski liste kalıyor")
    aday = {}
    for (q, _), s in zip(isler, son):
        for v in s or []:
            v["q"] = q
            if v["id"] in havuz: havuz[v["id"]]["iz"] = max(v["iz"], havuz[v["id"]]["iz"])
            elif uygun(v) and v["kid"] not in buyuk: aday.setdefault(v["id"], v)
    for v in json.loads((K / "tohum.json").read_text("utf-8")):
        if v["id"] not in havuz: aday[v["id"]] = v
    with ThreadPoolExecutor(6) as p: gelen = list(p.map(lambda v: dene(ayrinti, v), list(aday.values())[:260]))
    for v in gelen:
        if not v or not v["ab"]: continue
        if v["ab"] > 100000: buyuk[v["kid"]] = int(simdi)
        elif v["iz"] >= v["ab"]: havuz[v["id"]] = v
    havuz = {k: v for k, v in havuz.items() if simdi - v["g"] < 270 * 86400}
    sec, kac = [], {}
    for v in sorted(havuz.values(), key=lambda v: -puan(v, simdi)):
        if kac.get(v["kid"], 0) < 2 and len(sec) < 45:
            kac[v["kid"]] = kac.get(v["kid"], 0) + 1
            sec.append({k: v[k] for k in ("id", "b", "iz", "ab", "sn", "g", "k", "o")} | {"vq": v.get("vq", 0), "tur": next(a for a, r in TUR if re.search(r, v["b"], re.I))})
    if not sec: return print("uzun video bulunamadı")
    VERI.mkdir(exist_ok=True); dosya.write_text(json.dumps({"t": int(simdi), "havuz": havuz, "buyuk": buyuk, "liste": sec}, ensure_ascii=False), "utf-8")
    print(len(aday), "aday,", len(havuz), "havuzda,", len(sec), "fikir")


def test():
    assert sayi("1,61 bin abone") == 1610 and sayi("1,61\xa0B abone") == 1610 and sayi("445.326 görüntüleme") == 445326 and sayi("2,5 Mn abone") == 2500000 and sayi("") == 0 and sayi("940 abone") == 940
    assert saniye("1:12:12") == 4332 and yas("3 hafta önce") == 21
    v = {"b": "Futbolun en tuhaf kuralları", "k": "Deneme", "q": "futbol", "iz": 50000, "sn": 600}
    assert uygun(v) and not uygun(v | {"b": "Maç özeti ve goller"}) and not uygun(v | {"sn": 60}) and not uygun(v | {"b": "The best goals"})
    assert ozetle("Abone ol: https://a.co\nBu videoda futbolun en tuhaf beş kuralını tek tek anlatıyoruz. #futbol") == "Bu videoda futbolun en tuhaf beş kuralını tek tek anlatıyoruz."
    print("uzun video testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if "test" in sys.argv else main()
