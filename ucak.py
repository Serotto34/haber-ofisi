"""Uçak Takip: haberlerdeki ve gömülü X gönderilerindeki uçuş ipuçlarını transfer kartındaki oyuncuyla eşler, İstanbul çevresindeki uçakları okur.
veri/ucak.json yazar. Konumlar adsb.lol (ODbL), güzergâh adsbdb.com. `python ucak.py test` kendini dener.
Yakındaki özel jetler yalnız adaydır: hangi uçakta kimin olduğu bu veriden bilinmez, sayfada da öyle yazılır."""
import json, math, re, sys, threading, time
import requests
import tara, transfer

CIKTI = tara.VERI / "ucak.json"
API, IST = "https://api.adsb.lol/v2/", (41.1, 28.9)
JET = set("GL5T GL6T GL7T GLEX GLF4 GLF5 GLF6 GA4C GA5C GA6C GA7C GA8C G150 G280 GALX ASTR C25A C25B C25C C25M C510 C525 C550 C551 C560 C56X C650 C680 C68A C700 C750 CL30 CL35 CL60 E35L E50P E545 E550 E55P F2TH F900 FA10 FA20 FA50 FA6X FA7X FA8X H25A H25B H25C HA4T HDJT LJ31 LJ35 LJ40 LJ45 LJ55 LJ60 LJ75 LJ85 PC24 PRM1 BE40 SBR1 SF50 WW24".split())
KAZA = re.compile(r"kaza|düş(?:en|tü|mesi)|hayatını kaybe|yaşamını yitir|enkaz|facia|vefat|savaş uça|\bİHA\b|uçak bilet", re.I)
TAKIM = re.compile(r"kafile|deplasman|antrenman|idman|kamp(?:ı|a|ta)\b|maç(?:ı|a) için|taraftar\w* .{0,30}uça", re.I)      # takım yolculuğu ipucu değildir
# haberde geçen sefer sayısı: yalnız bilinen havayolu kodları, yoksa "EU 2025" gibi yazılar da kod sanılır
HAVAYOLU = "TK PC VF XQ AJ LH AF BA KL IB VY FR U2 W6 W9 AZ LX OS SN SK TP LO RO JU A3 OA EK QR EY FZ SV GF MS AT TU AH EW DE HV TO SU J2 AC DL AA UA LA G3 AD AR".split()
SEFER = re.compile(r"\b(" + "|".join(HAVAYOLU) + r")[ -]?(\d{2,4})\b")
TESCIL = re.compile(r"\b(TC-[A-Z]{3}|[DFGI]-[A-Z]{4}|(?:9H|OE|VP|T7|LX|HB|EC|CS|SP|OK|LZ|YR|SX|YU|A6|A7|HZ)-[A-Z]{3,4})\b")
GUN = 86400


def kodlar(m): return list(dict.fromkeys([a + b for a, b in SEFER.findall(m)] + TESCIL.findall(m)))


def ipuclari(S, kart, yazilar):
    """yazilar: [{b başlık, c cümleler, u, s kaynak adı, t}] -> ipucu listesi. Cümlede ya da başlıkta transfer kartı olan tek bir oyuncu geçmeli."""
    out = {}
    for h in yazilar:
        bas = {p["i"] for p, _ in S.kisiler(transfer.duz(h["b"]))}
        for c in h["c"]:
            if not tara.UCUS.search(c) or KAZA.search(c + " " + h["b"]) or TAKIM.search(c): continue
            ki = {p["i"] for p, _ in S.kisiler(transfer.duz(c))} or bas
            if len(ki) != 1 or (i := next(iter(ki))) not in kart: continue
            x, k = kart[i], kodlar(c); e = out.get((i, h["u"]))
            if e and (len(e["kod"]) >= len(k)): continue      # aynı haberden bir cümle: kod taşıyan önce gelir
            out[i, h["u"]] = {"i": i, "ad": x["ad"], "a": x["a"], "b": x["b"], "aad": x["aad"], "bad": x["bad"], "c": c[:260], "kod": k, "u": h["u"], "s": h["s"], "t": h["t"]}
    return list(out.values())


def yazilar():
    simdi = time.time()
    onb = json.loads((tara.VERI / "makaleler.json").read_text("utf-8")); out = []
    for u, m in onb.items():
        if m["s"] and simdi - m["t"] < 4 * GUN: out.append({"b": m["b"], "c": [m["b"], *transfer.CUMLE.split(m["o"]), *m.get("uc", [])], "u": u, "s": tara.SITELER.get(m["s"][0], [m["s"][0]])[0], "t": min(m["t"], int(simdi))})
    f = tara.VERI / "x.json"
    for h in json.loads(f.read_text("utf-8"))["haberler"] if f.exists() else []:
        for k in h["kaynak"]:
            if simdi - k["t"] < 4 * GUN: out.append({"b": k["b"], "c": [k["b"]], "u": k["u"], "s": "X: " + k["ad"], "t": k["t"]})
    return out


def uzak(a, b, c, d):
    """İki nokta arası deniz mili ve ilk yön."""
    a, b, c, d = map(math.radians, (a, b, c, d))
    m = 2 * math.asin(math.sqrt(math.sin((c - a) / 2) ** 2 + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2)) * 3440.065
    return m, math.degrees(math.atan2(math.sin(d - b) * math.cos(c), math.cos(a) * math.sin(c) - math.sin(a) * math.cos(c) * math.cos(d - b))) % 360


def ozet(a):
    """adsb.lol kaydı -> [hex, çağrı, tescil, tip, enlem, boylam, irtifa ft, hız kt, yön, tırmanış, özel jet, İstanbul'a dönük]"""
    if a.get("lat") is None or a.get("alt_baro") == "ground" or a.get("t") in (None, "TWR"): return None
    m, y = uzak(a["lat"], a["lon"], *IST); fark = abs((y - (a.get("track") or 0) + 180) % 360 - 180); alt = a.get("alt_baro") or a.get("alt_geom") or 0
    return [a["hex"], (a.get("flight") or "").strip(), a.get("r") or "", a["t"], round(a["lat"], 3), round(a["lon"], 3), alt, round(a.get("gs") or 0), round(a.get("track") or 0), a.get("baro_rate") or 0,
            int(a["t"] in JET), int((a.get("gs") or 0) > 80 and ((fark < 20 and alt < 200 * max(m, 20)) or (m < 45 and alt < 12000 and (a.get("baro_rate") or 0) < -200)))]


def getir(yol):
    r = requests.get(yol, headers={"User-Agent": "haber-ofisi/1.0"}, timeout=20); r.raise_for_status(); return r.json()


def rota(kod):
    """TK1984 -> {cagri, k: [şehir, IATA, enlem, boylam], v: ...}; bilinmiyorsa None."""
    try: f = getir("https://api.adsbdb.com/v0/callsign/" + kod)["response"]["flightroute"]
    except (requests.RequestException, KeyError, TypeError, ValueError): return None
    y = lambda a: [a["municipality"], a["iata_code"], a["latitude"], a["longitude"]]
    return {"cagri": f["callsign_icao"], "hy": (f.get("airline") or {}).get("name", ""), "k": y(f["origin"]), "v": y(f["destination"])}


CANLI, KILIT = {"gun": "", "n": 0, "son": {}, "rota": {}}, threading.Lock()


def canli(k=""):
    """Yayın sunucusunun /ucus adresi: k boşsa İstanbul çevresi, doluysa tek uçuş (TK1984, TC-JJE ya da hex).
    shortcut: günlük sayaç bellekte, sunucu yeniden açılınca sıfırlanır; adsb.lol günde 500 sorgu verir, aşarsa kendisi durdurur."""
    k = k.upper()
    if not re.fullmatch(r"[A-Z0-9-]{0,9}", k): raise ValueError("geçersiz uçuş")
    with KILIT:
        e, simdi, gun = CANLI["son"].get(k), int(time.time()), time.strftime("%Y%m%d")
        if e and simdi - e["ht"] < 25: return e
        if CANLI["gun"] != gun: CANLI.update(gun=gun, n=0)
        if CANLI["n"] >= 450: return {**(e or {"ht": 0, "hava": []}), "dolu": True}
        if not k: yol = f"point/{IST[0]}/{IST[1]}/250"
        elif "-" in k or re.match(r"N\d|JA\d|HL\d", k): yol = "reg/" + k
        elif re.fullmatch(r"[0-9A-F]{6}", k): yol = "hex/" + k.lower()
        else:
            if k not in CANLI["rota"]: CANLI["rota"][k] = rota(k)
            r = CANLI["rota"][k]; yol = "callsign/" + ",".join(dict.fromkeys([k, r["cagri"]] if r else [k]))
        CANLI["n"] += 1
        CANLI["son"][k] = {"ht": simdi, "hava": [z for z in map(ozet, getir(API + yol)["ac"]) if z]}
        return CANLI["son"][k]


def main():
    simdi = int(time.time()); eski = json.loads(CIKTI.read_text("utf-8")) if CIKTI.exists() else {}
    kart = {}
    for x in json.loads((transfer.D / "transfer.json").read_text("utf-8"))["k"]:
        if not x["r"] or simdi - x["t"] < 14 * GUN: kart.setdefault(x["i"], x)
    y = yazilar(); L, T = transfer.oku("lig.json", {}), transfer.oku("kadro.json", {})
    S = transfer.Sozluk(L, T, [transfer.duz(h["b"] + " . " + " ".join(h["c"][1:])) for h in y])
    ip = {(a["i"], a["u"]): a for a in eski.get("ip", []) if simdi - a["t"] < 4 * GUN and a["i"] in kart} | {(a["i"], a["u"]): a for a in ipuclari(S, kart, y)}
    ip = sorted(ip.values(), key=lambda a: (-bool(a["kod"]), -a["t"]))[:40]
    kod = list(dict.fromkeys(k for a in ip for k in a["kod"]))[:20]; er = eski.get("rota", {})
    ro = {k: er.get(k) or rota(k) for k in kod if "-" not in k}
    hava, ht = eski.get("hava", []), eski.get("ht", 0)
    try:
        ac = getir(f"{API}point/{IST[0]}/{IST[1]}/250")["ac"]
        for tur, l in (("callsign", [v["cagri"] for v in ro.values() if v]), ("reg", [k for k in kod if "-" in k])):
            if l: ac += getir(f"{API}{tur}/{','.join(l)}")["ac"]
        hava, ht = list({z[0]: z for z in map(ozet, ac) if z}.values()), simdi
    except (requests.RequestException, ValueError, KeyError) as x: print("uçak: konum alınamadı, son hali kaldı", repr(x)[:120])
    CIKTI.write_text(json.dumps({"t": simdi, "ht": ht, "ip": ip, "rota": {k: v for k, v in ro.items() if v}, "hava": hava}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"uçak: {len(y)} yazı, {len(ip)} ipucu, {len(kod)} kod, {len(hava)} uçak, {sum(z[10] for z in hava)} özel jet")


def test():
    L = {"71": {"takim": {"8637": "Galatasaray", "2": "Monaco"}, "tr": []}}
    T = {"2": {"t": 1, "o": [[6, "Aleksandr Golovin", 15e6, 29, 0, "CAM"], [7, "Takumi Minamino", 15e6, 30, 0, "LW"]]}}
    kart = {6: {"ad": "Aleksandr Golovin", "a": 2, "b": 8637, "aad": "Monaco", "bad": "Galatasaray"}}
    y = lambda b, *c: {"b": b, "c": [b, *c], "u": b, "s": "x", "t": 5}
    hs = [y("Golovin İstanbul'a geliyor", "Aleksandr Golovin, TK1984 sefer sayılı uçakla yola çıktı.", "Yıldız oyuncu TC-ABC tescilli özel jetle gelecek."), y("Eski futbolcu Aleksandr Golovin uçak kazasında hayatını kaybetti"),
          y("Takumi Minamino özel uçakla geldi"), y("Galatasaray kafilesi uçakla yola çıktı", "Aleksandr Golovin kafileyle uçağa bindi.")]
    S = transfer.Sozluk(L, T, [transfer.duz(" . ".join(h["c"])) for h in hs]); r = ipuclari(S, kart, hs)
    assert len(r) == 1 and r[0]["kod"] == ["TK1984"], r
    assert kodlar("AB 2025 yılında TK 1984 ve TC-JJE") == ["TK1984", "TC-JJE"]
    m, yon = uzak(48.35, 11.78, *IST); assert 840 < m < 870 and 110 < yon < 125, (m, yon)
    a = {"hex": "a", "t": "GL5T", "lat": 42.5, "lon": 26, "alt_baro": 20000, "gs": 400, "track": yon}; assert ozet(a)[10:] == [1, 1] and ozet({**a, "track": 300})[11] == 0 and not ozet({**a, "alt_baro": "ground"})
    print("uçak testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
