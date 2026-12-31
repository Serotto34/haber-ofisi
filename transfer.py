"""Transfer sekmesinin verisi. Resmî transferler ve kadrolar FotMob'un açık sayfalarından, söylentiler taranan haberlerden gelir.
Kural: haberde yazmayan rakam yazılmaz, oyuncunun güncel kulübü haberden değil kadrodan alınır, kuşkulu eşleşme atılır."""
import json, re, sys, time, unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import requests
import tara
from fotmob import Kapali, an, sayfa

D = tara.VERI / "transfer"
LIG = {71: "Süper Lig", 47: "Premier Lig", 87: "La Liga", 55: "Serie A", 54: "Bundesliga", 53: "Ligue 1", 57: "Hollanda", 61: "Portekiz", 536: "Suudi Arabistan", 63: "Rusya", 40: "Belçika", 268: "Brezilya", 130: "ABD", 48: "Championship", 135: "Yunanistan", 64: "İskoçya"}
BES = (47, 87, 55, 54, 53)
DORT = {8637: "gs", 8695: "fb", 9752: "ts", 10188: "bjk"}
GUN, TAVAN, ARSIV_GUN = 86400, 80, 10
AD = {"Bayern München": "Bayern Münih", "Paris Saint-Germain": "PSG", "FC Porto": "Porto", "Free agent": "Kulüpsüz", "Olympiacos": "Olympiakos", "Atletico Madrid": "Atlético Madrid"}
# haberlerdeki yazılış -> FotMob adı
TAKMA = {"PSG": "Paris Saint-Germain", "Bayern Munih": "Bayern München", "Bayern": "Bayern München", "Dortmund": "Borussia Dortmund", "Leverkusen": "Bayer Leverkusen", "Leipzig": "RB Leipzig", "Betis": "Real Betis", "Man United": "Manchester United",
         "Porto": "FC Porto", "Sporting Lizbon": "Sporting CP", "Sporting": "Sporting CP", "Athletic Bilbao": "Athletic Club", "Brugge": "Club Brugge", "PSV": "PSV Eindhoven", "Newcastle": "Newcastle United", "West Ham": "West Ham United", "Leeds": "Leeds United",
         "Brighton": "Brighton & Hove Albion", "Wolves": "Wolverhampton Wanderers", "Wolverhampton": "Wolverhampton Wanderers", "Marsilya": "Marseille", "Olympiakos": "Olympiacos", "Stuttgart": "VfB Stuttgart", "Wolfsburg": "VfL Wolfsburg", "Frankfurt": "Eintracht Frankfurt",
         "Atletico": "Atletico Madrid", "Al Ahli": "Al Ahli", "Zenit": "Zenit St. Petersburg", "Spartak Moskova": "Spartak Moscow", "Karagumruk": "Fatih Karagümrük", "Erzurumspor": "Erzurumspor FK", "Amedspor": "Amed Sportif", "Gaziantep": "Gaziantep FK", "Corum": "Çorum FK"}
FIIL = re.compile(r"transfer|imza|bonservis|teklif|anlaş|kirala|görüşme|girişim|istiyor|istedi|talip|gündem|liste|radar|harekete geç|kadrosuna kat|peşin|ilgilen|takip|hamle|bomba|harekat|temas|servet|gözden çıkar", re.I)
YOK = re.compile(r"öneri|yorum|canlı|maç özeti|ilk 11|muhtemel 11|sakatlığı hakk|sponsor|övgü|süper kupa|göze gir|en yakını|takım arkadaşı|feshet|yalanla|formalı|benzet", re.I)
# soyadı olarak tek başına geçince oyuncu sanılmasın
SOZCUK = {"Yildiz", "Demir", "Aslan", "Kartal", "Altin", "Guler", "Genc", "Kaya", "Sahin", "Celik", "Kaplan", "Deniz", "Bulut", "Gunes", "Yavuz", "Yilmaz", "Kara", "Ozturk", "Kilic", "Tekin", "Baris"}
HAREKET = re.compile(r"transfer|teklif|anlaş|kirala|görüşme|girişim|istiyor(?!u[zm])|istedi(?!kleri)|talip|gündem|liste|radar|harekete geç|kadrosuna kat|ilgilen|hamle|temas|anıl|devreye gir|talib|peşin|bonservis|yolcu", re.I)
RET = re.compile(r"redde[td]|geri çevir|rest çek|kapıyı kapat|olumsuz yanıt|hayır ded|['’]?[dt][ae]n (?:\w+ )?ret\b", re.I)
ANLASMA = re.compile(r"anlaşma(?:ya|sı)? (?:var|sağla)|\banlaştı|el sıkış|sona yaklaş|imzayı at|prensipte", re.I)
OLMADI = re.compile(r"anlaşma (?:sağlana|yok)|anlaşama|anlaşmaya varıla(?:ma|mad)", re.I)
TEKLIF = re.compile(r"teklif (?:yap|sun|ilet|götür|ver|hazır)|teklifi(?:ni)? (?:yap|sun|ilet|art|yüksel)|resmi teklif|resmî teklif|yeni teklif|yaptığı teklif", re.I)
GORUSME = re.compile(r"görüşme|temas|masaya otur|pazarlı", re.I)
PARA = re.compile(r"(\d{1,3}(?:[.,]\d{1,2})?)(?:\s*(?:-|–|ile|ila|ilâ)\s*(\d{1,3}(?:[.,]\d{1,2})?))?\s*(buçuk\s+)?milyon\s*(euro|avro|€|sterlin|£|dolar|\$)", re.I)
TUR = [("maas", r"maaş|yıllık(?! (?:sözleşme|anlaşma|mukavele|imza))|senelik|sezonluk|yılda|net ücret|kazan"), ("serbest", r"serbest kal"), ("istenen", r"iste(?:di|n|r|yor|yen)|talep|beklenti|bekliyor|kapı|değer biç|fiyat etiket|altında|aşağı"), ("teklif", r"teklif|öner|gözden çıkar|el sıkış|öde|bütçe|talip")]
CUMLE = re.compile(r"(?<=[.!?…])\s+")
MEVKI = {"GK", "CB", "LB", "RB", "CDM", "CM", "CAM", "LM", "RM", "LW", "RW", "ST"}
MEVKI_ES = {"LWB": "LB", "RWB": "RB", "DM": "CDM", "AM": "CAM", "CF": "ST", "SS": "ST", "FW": "ST"}


def mevki(s):
    """'LB,LWB,CB' -> 'LB,CB': ilk mevki asıl mevkidir."""
    return ",".join(dict.fromkeys(m for a in (s or "").replace(" ", "").split(",") if (m := MEVKI_ES.get(a, a)) in MEVKI))


def duz(s):
    """Aksansız ama büyük harfi korunmuş metin: 'Nice' kulübü ile 'nice' sözcüğü karışmaz."""
    s = unicodedata.normalize("NFD", s.replace("ı", "i").replace("İ", "I").replace("’", "'").replace("‘", "'").replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("đ", "d").replace("æ", "ae").replace("ß", "ss"))
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).replace("-", " ").split())


def oku(ad, bos): return json.loads(f.read_text("utf-8")) if (f := D / ad).exists() else bos
def yaz(ad, v): (D / ad).write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), "utf-8")


def lig_oku(i):
    p = sayfa(f"/leagues/{i}/transfers"); t = p["table"][0]["data"]
    grup = [t["table"]] if t.get("table") else [x["table"] for x in t["tables"]]
    return {"t": int(time.time()), "takim": {str(x["id"]): x["name"] for g in grup for x in g["all"]},
            "tr": [[x["playerId"], x["name"], an(x["transferDate"]), x["fromClubId"], x["fromClub"], x["toClubId"], x["toClub"], (x["fee"] or {}).get("value"), (x["fee"] or {}).get("localizedFeeText", ""), bool(x["onLoan"]), x.get("marketValue"), mevki((x.get("position") or {}).get("label"))]
                   for x in p["transfers"]["data"] if not x["contractExtension"]]}


def kadro_oku(i):
    s = sayfa(f"/teams/{i}/squad")["fallback"][f"team-{i}"]["squad"]["squad"]
    return {"t": int(time.time()), "o": [[m["id"], m["name"], m.get("transferValue") or 0, m.get("age") or 0, 1 if g["title"] == "coach" else 0, mevki(m.get("positionIdsDesc"))] for g in s for m in g["members"]]}


def mevki_oku(l):
    """Kadro listelerinde mevkisi olmayan kartlar için oyuncu sayfası: asıl mevki önce gelir. Tur başına 25 oyuncu, sonuç 10 gün saklanır."""
    M, simdi = oku("mevki.json", {}), time.time()
    def bak(x):
        try:
            f = sayfa(f"/players/{x['i']}")["fallback"][f"player:{x['i']}"].get("positionDescription") or {}
            return x["i"], mevki(",".join(a["strPosShort"]["label"] for a in sorted(f.get("positions") or [], key=lambda a: (not a["isMainPosition"], -(a.get("occurences") or 0)))))
        except Exception as h: print("transfer: mevki", x["i"], repr(h)[:80]); return x["i"], None
    with ThreadPoolExecutor(4) as p:
        for i, m in p.map(bak, [x for x in l if not x["m"] and simdi - M.get(str(x["i"]), [0])[0] > 10 * GUN][:25]):
            if m is not None: M[str(i)] = [int(simdi), m]
    for x in l: x["m"] = x["m"] or M.get(str(x["i"]), [0, ""])[1]
    yaz("mevki.json", {i: v for i, v in M.items() if simdi - v[0] < 60 * GUN})


def tazele():
    """Lig listeleri ve kadrolar; tur başına en çok TAVAN kadro sayfası, geri kalanı sonraki tura kalır."""
    L, T, simdi = oku("lig.json", {}), oku("kadro.json", {}), time.time()
    def dene(f, i):
        try: return i, f(i)
        except Kapali: raise
        except Exception as x: print("transfer:", f.__name__, i, repr(x)[:80]); return i, None
    with ThreadPoolExecutor(6) as p:
        try:
            for i, v in p.map(lambda i: dene(lig_oku, i), [i for i in LIG if simdi - L.get(str(i), {"t": 0})["t"] > (1800 if i == 71 else 4 * 3600)]):
                if v and v["takim"]: L[str(i)] = v
            sira = [k for i in LIG for k in L.get(str(i), {}).get("takim", {})]
            eski = [k for k in sira if simdi - T.get(k, {"t": 0})["t"] > (GUN if int(k) in DORT else 4 * GUN) or len(T[k]["o"][0]) < 6]      # 6: mevkisiz eski kayıt
            for k, v in p.map(lambda k: dene(kadro_oku, k), sorted(eski, key=lambda k: k in T)[:TAVAN]):
                if v and v["o"]: T[k] = v
        except Kapali as x: print("transfer: FotMob istemedi", x)
    yaz("lig.json", L); yaz("kadro.json", T)
    for v in L.values(): v["tr"] = [(r + [""])[:12] for r in v["tr"]]
    return L, T


class Sozluk:
    def __init__(self, L, T, metinler):
        self.kulup, self.ligi, self.o = {}, {}, {}
        for l, v in L.items():
            for k, ad in v["takim"].items(): self.kulup[int(k)] = ad; self.ligi[int(k)] = int(l)
        ad_id = {ad: k for k, ad in self.kulup.items()}
        K = {duz(ad): k for ad, k in ad_id.items()} | {a: ad_id[h] for a, h in TAKMA.items() if h in ad_id}
        K |= {a.upper(): k for a, k in K.items() if k in DORT}
        self.K = K; self.kre = re.compile(r"\b(" + "|".join(sorted(map(re.escape, K), key=len, reverse=True)) + r")\b(?:'(\w+))?")
        # güncel kulüp: kadro sayfası, ondan sonra duyurulan transfer varsa o
        for k, v in T.items():
            for i, ad, deger, yas, hoca, *mv in v["o"]:
                if i not in self.o or v["t"] > self.o[i]["t"]: self.o[i] = {"i": i, "ad": ad, "k": int(k), "d": deger, "y": yas, "h": hoca, "t": v["t"], "m": mv[0] if mv else ""}
        for v in L.values():
            for i, ad, t, a, _, b, *_ in v["tr"]:
                if i in self.o and self.o[i]["k"] == a and t > self.o[i]["t"] - 2 * GUN: self.o[i]["k"] = b
        self.tam, say, tek = {}, Counter(), defaultdict(list)
        for o in sorted(self.o.values(), key=lambda o: o["d"]):
            p = duz(o["ad"]).split()
            if len(p) > 1: self.tam[" ".join(p)] = o; say[p[-1]] += 1; tek[p[-1]].append(o)
            if len(p) == 1 and len(p[0]) > 5 and o["d"] >= 3e6: tek[p[0]].append(o); say[p[0]] += 1
            if len(p) == 3: self.tam.setdefault(" ".join(p[:2]), o)
            if len(p) > 3: self.tam.setdefault(p[0] + " " + p[-1], o)
        self.en = max((len(a.split()) for a in self.tam), default=2)
        # soyadı: haberlerde tam adıyla geçen kişi; hiç geçmiyorsa bütün kadrolarda tek ve değerli olan
        gecen = Counter(o["i"] for m in metinler for o, _ in self.tamlar(m)); self.soy = {}
        for s, l in tek.items():
            if len(s) < 4 or s in K or s in SOZCUK: continue
            g = [o for o in l if gecen[o["i"]]]
            if len(g) == 1: self.soy[s] = g[0]
            elif not g and len(l) == 1 and len(s) > 5 and l[0]["d"] >= 5e6: self.soy[s] = l[0]

    def tamlar(self, m):
        w = [(x.group(), x.start()) for x in re.finditer(r"[^\W\d_]+", m)]; i, out = 0, []
        while i < len(w):
            for n in range(min(self.en, len(w) - i), 1, -1):
                if w[i][0][0].isupper() and (o := self.tam.get(" ".join(x[0] for x in w[i:i + n]))): out.append((o, w[i][1])); i += n - 1; break
            i += 1
        return out

    def kisiler(self, m):
        """Metindeki oyuncular: [(oyuncu, yer)]. Hocalar ve 'X'in yerine' denen kişi atlanır."""
        out = self.tamlar(m); dolu = [(y, y + len(duz(o["ad"]))) for o, y in out]
        aday, ret = [], set()
        for x in re.finditer(r"[^\W\d_]+", m):
            if not (o := self.soy.get(x.group())) or any(a <= x.start() < b for a, b in dolu): continue
            # 'Andre Henrique' ya da 'Thiago Pitarch' başka kişidir: o metinde bu soyadına hiç güvenme
            on = re.search(r"(?<![.!?:] )(?<!^)\b([A-Z][^\W\d_]{2,}) $", m[:x.start()]); ar = re.match(r" ([A-Z][^\W\d_]{2,})", m[x.end():])
            if any(z and z[1] not in self.K and not self.kre.match(z[1]) and z[1] not in duz(o["ad"]).split() for z in (on, ar)): ret.add(o["i"])
            else: aday.append((o, x.start()))
        self.ret = ret; out += [z for z in aday if z[0]["i"] not in ret]
        return [(o, y) for o, y in out if not o["h"] and not re.search(r"^[^.!?]{0,12}(?:'\w+)? (?:yerine|yerini|sakatli\w+|ardindan)\b", m[y + len(duz(o["ad"]).split()[-1]):][:60])]

    def kulupler(self, m):
        """[(kulüp, yer, kaynak mı)]: 'Lille'den X'i', 'Lille forması giyen', 'Monza'nın golcüsü' oyuncunun geldiği yerdir."""
        out = []
        for x in self.kre.finditer(m):
            ek, son = (x[2] or "").lower(), m[x.end():x.end() + 70]
            kay = bool(re.match(r" (?:formasi|ile sozlesmesi)|(?: \w+)? (?:'\w+ )?gonderm|[^.!?]{0,30}(?:gondermisti|satmisti)", son)) \
                or (bool(re.fullmatch(r"[dt][ae]n", ek)) and not re.match(r"(?: [^\s.!?]+){0,6} (?:\S*(?:hamle|teklif|bomba|harek|atag|atak|kanca|girisim|adim|karar|talip|surpriz|yakin|operasyon|taarruz)\w*)", son)) \
                or (bool(re.fullmatch(r"n?[iu]n", ek)) and bool(re.match(r"(?: \S+){0,2} (?:\S*(?:yildiz|golcu|oyuncu|futbolcu|stoper|kaleci|forvet|kanat|bek|orta saha|genc)\w*)", son)))
            out.append((self.K[x[1]], x.start(), kay))
        return out


def cift(S, b, o):
    """Haber -> [(oyuncu, hedef kulüp, başlıkta mı)]"""
    B, O = duz(b), duz(o)
    if YOK.search(b + " " + o[:200]) or not FIIL.search(b + " " + o): return []
    S.kisiler(B + " . " + O); ret = S.ret
    kb, ko = ([z for z in S.kisiler(m) if z[0]["i"] not in ret] for m in (B, O)); tek = {x["i"]: x for x, _ in kb} or {x["i"]: x for x, _ in ko}
    if not kb and len(tek) != 1: return []
    cumle = [(c, S.kisiler(c), True) for c in CUMLE.split(B)] + [(c, S.kisiler(c), False) for c in CUMLE.split(O)]; out = {}
    for i, x in tek.items():
        for c, ki, bas in cumle:
            var = {p["i"] for p, _ in ki}
            if (i not in var and (var or len({p["i"] for _, l, _ in cumle for p, _ in l}) > 1)) or not (bas or HAREKET.search(c)): continue
            baska = {p["k"] for p, _ in ki if p["i"] != i} - {x["k"]}
            for k, yk, kay in S.kulupler(c):
                if not bas and len(var) > 1 and min(ki, key=lambda z: abs(z[1] - yk))[0]["i"] != i: continue      # iki oyunculu cümlede kulüp yakınındakinindir
                if k != x["k"] and not kay and k not in baska and (bas or not var - {i} or not any(a == i and v for (a, _), v in out.items())): out[i, k] = out.get((i, k), False) or (bas and bool(kb))
    return [(i, k, bas) for (i, k), bas in list(out.items())[:6]]


def tutar(m):
    """[(tür, alt, üst, para birimi)]; tür, rakama aynı cümlede en yakın sözcükten okunur, yoksa ''."""
    out = []
    for x in PARA.finditer(m):
        s = lambda v: float(v.replace(",", ".")) + (.5 if x[3] else 0)
        a, b = s(x[1]), s(x[2]) if x[2] else None
        yakin = [(min(abs(y.start() - x.end()), abs(x.start() - y.end())), t) for t, d in TUR for y in re.finditer(d, m, re.I)]
        br = {"s": "£", "£": "£", "d": "$", "$": "$"}.get(x[4][0].lower(), "€")
        out.append((min(yakin)[1] if yakin and min(yakin)[0] < 60 else "", a, b, br))
    return out


def soylenti(S, haberler):
    P = defaultdict(list)
    for h in haberler:
        for i, k, bas in cift(S, h["b"], h["o"]): P[i, k].append((h, bas))
    out = []
    for (i, k), l in P.items():
        x, siteler = S.o[i], {s for h, _ in l for s in h["s"]}
        if not any(b for _, b in l) and len(siteler) < 2: continue
        l.sort(key=lambda a: -a[0]["t"]); para = defaultdict(list)
        ad, soy, kulup = duz(x["ad"]), duz(x["ad"]).split()[-1], duz(S.kulup[k])
        for h, _ in l:
            baska = {p["i"] for p, _ in S.kisiler(duz(h["b"]))} - {i}
            for c in [h["b"], *CUMLE.split(h["o"]), *h.get("mil", [])]:
                if not PARA.search(c): continue
                C = duz(c); ic = {p["i"] for p, _ in S.kisiler(C)}; ks = {a for a, _, _ in S.kulupler(C)} - {x["k"]}
                if ic - {i} or (i not in ic and baska) or (ks and k not in ks): continue      # rakam başka oyuncunun ya da başka kulübün olabilir
                for t, *v in tutar(c):
                    if t and not (t == "maas" and v[0] > 25): para[t].append((*v, h["s"][0], h["t"]))
        def sec(t):
            v = para.get(t)
            if not v: return None
            n = Counter(a[:3] for a in v); a = max(v, key=lambda a: (n[a[:3]], a[4])); return [*a[:3], a[3]]
        def var(d, yer=lambda h: [*CUMLE.split(h["b"]), *CUMLE.split(h["o"])]):      # bu oyuncu ve bu kulüp için geçen en yeni kanıtın zamanı
            z = 0
            for h, _ in l:
                hedef = {a for a, _, kay in S.kulupler(duz(h["b"] + " . " + h["o"])) if a != x["k"] and not kay}
                for c in yer(h):
                    if not d.search(c): continue
                    C = duz(c); ki, ku = {p["i"] for p, _ in S.kisiler(C)}, {a for a, _, _ in S.kulupler(C)}
                    if (not ki or i in ki) and (k in ku or hedef == {k}): z = max(z, h["t"])
            return z
        ret, anl = var(RET, lambda h: [h["b"]]), var(ANLASMA) if not var(OLMADI) else 0
        asama = "ret" if ret and ret >= anl else "anlasma" if anl else "teklif" if var(TEKLIF) or para.get("teklif") else "gorusme" if var(GORUSME) else "ilgi"
        if len(siteler) < 2 and asama != "ret": asama = "ilgi"      # tek site yazdıysa kartta "anlaşma" ya da "teklif" denmez
        bas = next((h for h, b in l if b), l[0][0])
        out.append({"i": i, "ad": x["ad"], "yas": x["y"], "m": x["m"], "a": x["k"], "b": k, "d": x["d"], "as": asama, "n": len(siteler), "t": l[0][0]["t"], "teklif": sec("teklif"), "istenen": sec("istenen") or sec("serbest"), "serbest": not para.get("istenen") and bool(para.get("serbest")), "maas": sec("maas"),
                    "k": [[h["s"][0], h["u"], h["b"]] for h, _ in [(bas, 0)] + [z for z in l if z[0] is not bas]][:6]})
    return out


def onem(x):
    dort = x["b"] in DORT or x["a"] in DORT
    return min(x["n"], 6) + min(x["d"] / 1e7, 5) + {"anlasma": 3, "teklif": 2, "ret": 2, "gorusme": 1}.get(x["as"], 0) + 2 * dort


def main():
    D.mkdir(parents=True, exist_ok=True)
    L, T = tazele(); simdi = int(time.time())
    onb = json.loads((tara.VERI / "makaleler.json").read_text("utf-8")); A = oku("arsiv.json", {})
    A |= {u: {"b": m["b"], "o": m["o"], "mil": m.get("mil", []), "s": m["s"], "t": min(m["t"], simdi)} for u, m in onb.items() if m["s"] and FIIL.search(m["b"] + " " + m["o"]) and not tara.DIGER.search(tara.kucuk(m["b"] + " " + u))}
    A = {u: m for u, m in A.items() if simdi - m["t"] < ARSIV_GUN * GUN}; yaz("arsiv.json", A)
    hs = [{**m, "u": u} for u, m in A.items()]
    S = Sozluk(L, T, [duz(h["b"] + " . " + h["o"]) for h in hs])
    resmi, gor = [], set()
    for v in L.values():
        for i, ad, t, a, aad, b, bad, ucret, tur, kira, deger, mv in v["tr"]:
            if (i, b) in gor or simdi - t > 45 * GUN: continue
            gor.add((i, b)); resmi.append({"i": i, "ad": ad, "yas": S.o.get(i, {}).get("y", 0), "m": S.o.get(i, {}).get("m") or mv, "a": a, "b": b, "aad": aad, "bad": bad, "d": deger or 0, "t": t, "ucret": ucret, "tur": "kira" if kira else "bedelsiz" if "free" in tur else ""})
    son = {r["i"]: r["t"] for r in resmi}
    kira = {(v[0], v[3], v[5]) for g in L.values() for v in g["tr"] if v[9]}
    soy = [x for x in soylenti(S, hs) if (x["i"], x["b"], x["a"]) not in kira and x["t"] > son.get(x["i"], 0) and simdi - x["t"] < 7 * GUN]
    for x in soy: x["v"] = round(onem(x), 1)
    soy.sort(key=lambda x: -x["v"])
    ad = {k: AD.get(v, v) for k, v in S.kulup.items()}
    kart = lambda x, r: {**{k: v for k, v in x.items() if k not in ("aad", "bad")}, "r": r, "aad": ad.get(x["a"]) or AD.get(x.get("aad"), x.get("aad", "")), "bad": ad.get(x["b"]) or AD.get(x.get("bad"), x.get("bad", ""))}
    hep = [kart(x, 0) for x in soy] + [kart(x, 1) for x in sorted(resmi, key=lambda x: -x["t"])]
    sek = {k: [] for k in ("onemli", *DORT.values(), "sl", "avrupa")}
    for n, x in enumerate(hep):
        d = {DORT[k] for k in (x["a"], x["b"]) if k in DORT}; l = {S.ligi.get(x["a"]), S.ligi.get(x["b"])}
        for k in d: sek[k].append(n)
        if not d and 71 in l: sek["sl"].append(n)
        if not d and 71 not in l and l & set(BES) and (not x["r"] or (x["ucret"] or 0) >= 5e6 or x["d"] >= 8e6): sek["avrupa"].append(n)
        if not x["r"] and x["v"] >= 9 and len(sek["onemli"]) < 9: sek["onemli"].append(n); x["o"] = 1
    lazim = sorted({n for l in sek.values() for n in l}); yer = {n: j for j, n in enumerate(lazim)}
    mevki_oku([hep[n] for n in lazim])
    yaz("transfer.json", {"t": simdi, "site": {s: v[0] for s, v in tara.SITELER.items()}, "k": [hep[n] for n in lazim], "s": {a: [yer[n] for n in l] for a, l in sek.items()}})
    print("transfer:", len(T), "kadro,", len(hs), "haber,", len(soy), "söylenti,", len(resmi), "resmî", {a: len(l) for a, l in sek.items()})


def test():
    kadro = {"1": ["Fenerbahçe", 8695, [[1, "Romelu Lukaku", 9e6], [2, "Emre Hoca", 0, 50, 1]]], "2": ["Atletico Madrid", 2, [[3, "Alexander Sørloth", 2e7], [9, "Giuliano Simeone", 3e7]]], "3": ["Lille", 3, [[4, "Alexsandro Ribeiro", 2e7]]],
             "4": ["Beşiktaş", 10188, [[5, "Emmanuel Agbadou", 1e7]]], "5": ["Monaco", 5, [[6, "Aleksandr Golovin", 15e6]]], "6": ["Celta Vigo", 6, []], "7": ["Al Hilal", 7, []]}
    L = {"71": {"takim": {str(k): a for a, k, _ in kadro.values()}, "tr": []}}
    T = {str(k): {"t": 1, "o": [[*(o + [0, 0])[:5]] if len(o) < 5 else o for o in l]} for _, k, l in kadro.values()}
    hs = [("Fenerbahçe'de yeni yılın ilk transferi Golovin olabilir!", "Fenerbahçe'nin, Monaco forması giyen Aleksandr Golovin için harekete geçtiği öne sürüldü. Monaco 18 milyon euro bonservis bekliyor. Golovin'in yıllık maaşı 4,5 milyon euro."),
          ("Fenerbahçe'den Sörloth harekatı", "Celta Vigo ile anlaşan Romelu Lukaku ile yollarını ayırmaya hazırlanan Fenerbahçe, Alexander Sörloth için teklif yaptı."),
          ("Beşiktaş, Lille'den Alexsandro'yu gündemine aldı!", "Emmanuel Agbadou'nun sakatlığının ardından stoper arayan Beşiktaş, Lille forması giyen Alexsandro'yu listesine aldı."),
          ("Simeone transferi: Al Hilal harekete geçti", "Al Hilal, Diego Simeone için harekete geçti.")]
    hs = [{"b": b, "o": o, "s": ["x"], "t": 5, "u": "u"} for b, o in hs]; S = Sozluk(L, T, [duz(h["b"] + " . " + h["o"]) for h in hs])
    c = [{(S.o[i]["ad"], S.kulup[k]) for i, k, _ in cift(S, h["b"], h["o"])} for h in hs]
    assert c[0] == {("Aleksandr Golovin", "Fenerbahçe")} and c[1] == {("Alexander Sørloth", "Fenerbahçe")}, c
    assert not c[3], c[3]
    assert not any("Agbadou" in a for a, _ in c[2]) and not any(k == "Lille" for _, k in c[2]), c[2]
    g = next(x for x in soylenti(S, hs) if x["i"] == 6); assert g["istenen"][:3] == [18, None, "€"] and g["maas"][0] == 4.5 and not g["teklif"], g
    assert not cift(S, "Romelu Lukaku'ya büyük ilgi! Beşiktaş formalı kişiyle görüntüsü gündem oldu", "") and all(x["as"] in ("ilgi", "ret") for x in soylenti(S, hs))      # tek site
    assert tutar("8 buçuk milyon euro teklif")[0][:2] == ("teklif", 8.5) and tutar("20-25 milyon sterlin talep")[0] == ("istenen", 20, 25, "£") and tutar("3 milyon taraftar") == []
    assert mevki("LWB,LB,CB, XX") == "LB,CB" and mevki(None) == ""
    print("transfer testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
