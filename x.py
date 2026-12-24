"""X masası: 15 sitenin haberlerine gömdüğü gönderiler + (varsa) elle okunan veri/x_ham.txt -> veri/x.json
Kendiliğinden yenilenir; X'e giriş gerekmez, metin X'in resmi gömme servisinden gelir. Gömülü gönderide beğeni sayısı yoktur.
Satır: <gönderi id> <beğeni ya da 0> [görsel kodu, örn. media/HaU8_l5WcAAjA6v] [t = takip akışından]
Haber siteleriyle hiç karışmaz. Kullanım: python x.py | python x.py test"""
import concurrent.futures as cf, html, json, math, re, sys, time
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import gorsel, tara

HAM, CIKTI = tara.VERI / "x_ham.txt", tara.VERI / "x.json"
TOHUM = Path(__file__).parent / "x/ham.json"      # bulutta: elle okunan son gönderiler
PENCERE = 30 * 3600
MASA = {"transfer": ("Transfer muhabirleri", "fabrizioromano yagosabuncuoglu nevzatdindar ertemsener sercanhamzaoglu matteomoretto plettigoal nexustransfer davidornstein"),
        "resmi": ("Resmi hesaplar", "galatasaraysk fenerbahce besiktas trabzonspor millitakimlar tff_org superlig uefacom_tr championsleague"),
        "haber": ("Haber hesapları", "aa_spor htspor mackolik beinsports_tr ntvspor sporarena ajansspor futbolarena spordepormedya aspor fanatikcomtr skorer demarkesports buzzspor bpthaber bulvarpress futaspor"),
        "dunya": ("Dünya futbolu", "433 brfootball squawka optajose realmadrid fcbarcelona premierleague espnfc footballcritix")}
HESAP = {h: m for m, (_, l) in MASA.items() for h in l.split()}
AD = {**{m: a for m, (a, _) in MASA.items()}, "taraftar": "Taraftar sayfaları"}
FUTBOL = re.compile(r"futbol|\bgol|\bma[çc]|transfer|stad|teknik direkt|lig\b|hakem|penalt|kupa|forma\b|taraftar|vlahovic|rashica|le[ãa]o\b|icardi|richarlison|italiano|talisca", re.I)
REKLAM = re.compile(r"bahis|iddaa|bonus|kupon|freebet|çekiliş|indirim kodu|yetişkin", re.I)
SPOR_HESAP = re.compile(r"spor|sport|kartal|cimbom|gala|fener|be[sş]iktas|bjk|futbol|gsaray|aslan", re.I)


def satirlar(t):
    out = {}
    for s in t.splitlines():
        m = re.fullmatch(r"\s*(\d{15,20})\s+(\d+)((?:\s+\S+)*)\s*", s)
        if not m: continue
        ek = m[3].split()
        # yalnız X'in kendi görsel yolları kabul edilir
        g = next((e for e in ek if re.fullmatch(r"(media|(amplify|ext_tw)_video_thumb/\d+/(img|pu/img)|tweet_video_thumb)/[\w-]+", e)), "")
        out[m[1]] = {"id": m[1], "l": int(m[2]) or None, "m": g, "tk": "t" in ek}
    return out


def gomulu(onb, simdi):
    """Haberlerin kullandığı gönderiler: kaç site kullandı ve haberin fotoğrafı."""
    out = {}
    for m in sorted(onb.values(), key=lambda m: -m["t"]):
        for i in m.get("tw", []):
            if 0 <= simdi - zaman(i) < PENCERE:
                x = out.setdefault(i, {"id": i, "l": None, "m": "", "tk": False, "st": [], "gr": m.get("gr", "")})
                x["st"] = sorted({*x["st"], *m["s"]})
    return out


def oembed(x):
    """X'in herkese açık resmi gömme adresi: yazar ve metin."""
    try:
        r = requests.get("https://publish.twitter.com/oembed", timeout=12, params={"url": f"https://twitter.com/i/status/{x['id']}", "omit_script": 1, "lang": "tr"})
        if not r.ok: return None
        j = r.json()
        p = BeautifulSoup(j["html"], "html.parser").find("p")
        for br in p.find_all("br"): br.replace_with(" ")
        t = re.sub(r"https?://\S+|pic\.twitter\.com/\S+", "", html.unescape(p.get_text()))
        return {**x, "k": j["author_url"].rsplit("/", 1)[-1], "ad": j["author_name"][:60], "x": " ".join(t.split())[:400]}
    except (requests.RequestException, KeyError, ValueError, AttributeError): return None


def zaman(i): return ((int(i) >> 22) + 1288834974657) // 1000


def uygun(x):
    m = x["x"]
    return len(m) > 12 and not REKLAM.search(m) and bool(FUTBOL.search(m) or any(re.search(d, tara.kucuk(m)) for _, d in tara.ETIKET) or
                                                      x["k"].lower() in HESAP or SPOR_HESAP.search(x["k"])) and not tara.DIGER.search(m)


def puan(l, saat, n, metin, video, site=0):
    """Shorts puanı: saatteki beğeni ağırlıklı. shortcut: elle verilmiş ağırlıklar, izlenme verisi birikince ayarlanmalı."""
    d = gorsel.duygu(metin)
    hiz = (l or 0) / max(saat, .5)
    v = min(55, 16 * math.log10(1 + hiz)) + max(0, 1 - saat / 24) * 10 + min(len(d), 2) * 9 + min(n - 1, 3) * 5 + (4 if video else 0) + min(site, 4) * 9
    return min(100, round(v)), ([f"{site} haber sitesi kullandı"] if site > 1 else ["haber sitesi kullandı"] if site else []) + ([f"{n} hesap paylaştı"] if n > 1 else []) + ([f"saatte {round(hiz)} beğeni"] if hiz >= 100 else []) + d[:2]


def main():
    simdi = int(time.time())
    eski = json.loads(CIKTI.read_text("utf-8")) if CIKTI.exists() else {"ham": {}}
    ham = {i: x for i, x in eski["ham"].items() if simdi - zaman(i) < PENCERE}
    if TOHUM.exists():
        for i, x in json.loads(TOHUM.read_text("utf-8")).items():
            if simdi - zaman(i) < PENCERE: ham[i] = {**x, **{a: ham[i][a] for a in ("st", "gr") if a in ham.get(i, {})}}
    mk = tara.VERI / "makaleler.json"
    onb = json.loads(mk.read_text("utf-8")) if mk.exists() else {}
    gelen = {i: x for i, x in (satirlar(HAM.read_text("utf-8")) if HAM.exists() else {}).items() if simdi - zaman(i) < PENCERE}
    for i, g in gomulu(onb, simdi).items(): gelen[i] = {**g, **gelen.get(i, {})}
    with cf.ThreadPoolExecutor(6) as p:
        for x in p.map(oembed, [x for i, x in gelen.items() if i not in ham]):
            if x: ham[x["id"]] = x
    for i, x in gelen.items():
        if i in ham:
            ham[i].update(l=x["l"] or ham[i]["l"], m=x["m"] or ham[i]["m"], tk=x["tk"] or ham[i]["tk"], st=x.get("st") or ham[i].get("st", []), gr=x.get("gr") or ham[i].get("gr", ""))
    iyi = [x for x in ham.values() if uygun(x)]
    makale = [{"b": x["x"], "o": "", "t": zaman(x["id"]), "u": x["id"], "s": [x["k"]], "x": x} for x in iyi]
    out = []
    for k in tara.kumele(makale) if makale else []:
        xs = sorted((h["x"] for h in k), key=lambda x: -(x["l"] or 0))
        a, son = xs[0], max(h["t"] for h in k)
        n = len({x["k"].lower() for x in xs})
        l = sum(x["l"] or 0 for x in xs) or None
        v, ne = puan(l, (simdi - min(h["t"] for h in k)) / 3600, n, a["x"], "video" in a["m"], len({s for x in xs for s in x.get("st", [])}))
        masa = HESAP.get(a["k"].lower(), "taraftar")
        out.append({"id": "x" + min(x["id"] for x in xs), "b": a["x"], "o": "", "v": v, "ne": ne, "n": n, "l": l, "son": son, "e": tara.etiketle([{**h, "u": ""} for h in k]),
                    "masa": masa, "tk": any(x["tk"] for x in xs), "video": "video" in a["m"],
                    "kaynak": [{"s": x["k"], "ad": x["ad"], "u": f"https://x.com/{x['k']}/status/{x['id']}", "b": x["x"], "l": x["l"], "t": zaman(x["id"])} for x in xs[:6]],
                    "adaylar": [f"https://pbs.twimg.com/{x['m']}?format=jpg&name=large" for x in xs if x["m"]] + [x["gr"] for x in xs if x.get("gr")]})
    out.sort(key=lambda h: -h["v"])
    out = out[:40]
    sozluk = [m["b"] + " . " + m["o"] for m in onb.values()]
    kisi = gorsel.kisiler({h["id"]: (h["b"], " . ".join(k["b"] for k in h["kaynak"])) for h in out}, sozluk)
    # gönderinin görseli yoksa konu kişisinin, o da yoksa kulübün statının fotoğrafı kapak olur
    try: stat = gorsel.statlar()
    except (requests.RequestException, KeyError): stat = {}
    for h, g in zip(out, gorsel.topla([h["adaylar"] + [k for k in kisi.get(h["id"], ("", "", ""))[2:] if k] + [stat[t] for t in h["e"][:1] if stat.get(t)] for h in out])):
        h["gor"], h["kisi"] = g, kisi.get(h["id"], ("", ""))[:2]; del h["adaylar"]
    # haber sayfaları okunamadıysa zaman ilerlemesin, sayfa "eski" diye uyarır
    t = int(mk.stat().st_mtime) if mk.exists() else 0
    veri = {"t": t, "okunan": len(ham), "konu": len(out), "masalar": [{"id": m, "ad": a, "n": sum(h["masa"] == m for h in out)} for m, a in AD.items()], "haberler": out, "ham": ham}
    CIKTI.write_text(json.dumps(veri, ensure_ascii=False), "utf-8")
    print(f"X: {len(gelen)} gelen, {len(ham)} saklı, {len(iyi)} futbol, {len(out)} konu, görselsiz {sum(not h['gor'] for h in out)}")


def test():
    s = satirlar("2136184262046937263 57 media/HaVA-x_s t\nbozuk satır\n2136147264137744830 0 https://kotu.example/a.jpg\n")
    assert s["2136184262046937263"] == {"id": "2136184262046937263", "l": 57, "m": "media/HaVA-x_s", "tk": True}
    assert s["2136147264137744830"]["m"] == "" and s["2136147264137744830"]["l"] is None and len(s) == 2
    assert puan(9000, 2, 1, "x", False)[0] > puan(300, 2, 1, "x", False)[0]
    assert not uygun({"k": "onedio", "x": "Yılbaşı için en güzel tarifler burada"}) and uygun({"k": "onedio", "x": "Galatasaray yeni transferini duyurdu"})
    i = str((1_798_000_000 * 1000 - 1288834974657) << 22)
    g = gomulu({"a": {"t": 1, "tw": [i], "s": ["aa"], "gr": "ga"}, "b": {"t": 2, "tw": [i, "2000000000000000000"], "s": ["sabah"], "gr": "gb"}}, 1_798_000_100)
    assert list(g) == [i] and g[i]["st"] == ["aa", "sabah"] and g[i]["gr"] == "gb"
    assert puan(None, 2, 1, "x", False, 3)[0] > puan(None, 2, 1, "x", False, 1)[0] and "3 haber sitesi kullandı" in puan(None, 2, 1, "x", False, 3)[1]
    print("tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if sys.argv[1:] == ["test"] else main()
