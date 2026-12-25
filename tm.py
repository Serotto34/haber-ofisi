"""Transfermarkt verisi: açık veri setinden (github.com/dcaribou/transfermarkt-datasets, CC0) oyuncu, piyasa değeri ve transferler.
Doğum ayına göre küçük parçalara bölünür; sayfa yalnız açılan oyuncunun parçasını indirir. Haftada bir yenilenir."""
import csv, gzip, io, json, re, shutil, sys, time, unicodedata
from collections import defaultdict
from pathlib import Path
import requests

VERI = Path(__file__).parent / "veri"
D = VERI / "tm"
KAYNAK = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/"
SURUM = 1
MEVKI = {"Goalkeeper": "KL", "Centre-Back": "STP", "Left-Back": "SLB", "Right-Back": "SGB", "Defensive Midfield": "DOS", "Central Midfield": "OS", "Attacking Midfield": "OOS",
         "Left Midfield": "SLO", "Right Midfield": "SGO", "Left Winger": "SLK", "Right Winger": "SGK", "Second Striker": "İF", "Centre-Forward": "SF"}
KULUP = {"Fenerbahce": "Fenerbahçe", "Beşiktaş Jimnastik Kulübü": "Beşiktaş", "Besiktas": "Beşiktaş", "Basaksehir FK": "Başakşehir", "Basaksehir": "Başakşehir", "Caykur Rizespor": "Rizespor", "Gençlerbirliği Spor Kulübü": "Gençlerbirliği",
         "Kasimpasa": "Kasımpaşa", "Istanbulspor": "İstanbulspor", "Erzurumspor FK": "Erzurumspor", "Fatih Karagümrük": "Karagümrük", "Without Club": "Kulüpsüz", "Retired": "Futbolu bıraktı", "Unknown": "Bilinmiyor", "Career break": "Ara verdi"}
kl = lambda a: KULUP.get(a, a)
bin_ = lambda v: round(float(v) / 1000) if v else 0


def sade(s):
    s = unicodedata.normalize("NFD", s.replace("ı", "i").replace("İ", "i").lower())
    return "".join(c for c in s if not unicodedata.combining(c)).replace("ø", "o").replace("ł", "l").replace("đ", "d").replace("ß", "ss").replace("æ", "ae")


def kelime(s): return {k for k in re.split(r"[^a-z0-9]+", sade(s)) if len(k) > 1}


def oku(ad):
    r = requests.get(f"{KAYNAK}{ad}.csv.gz", timeout=90); r.raise_for_status()
    return csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(r.content)), "utf-8"))


def kur(oyuncular, degerler, transferler):
    """Üç tablodan {ay: [satır]}, piyasa listesi ve en pahalı transferler."""
    A = {p["player_id"]: p for p in oyuncular if p["last_season"] >= "2024" and p["date_of_birth"]}
    dg, tr = defaultdict(dict), defaultdict(list); son = ""
    for v in degerler:
        son = max(son, v["date"])
        if v["player_id"] in A and v["market_value_in_eur"]: dg[v["player_id"]][v["date"]] = bin_(v["market_value_in_eur"])
    for t in transferler:
        if t["player_id"] in A: tr[t["player_id"]].append([t["transfer_date"], kl(t["from_club_name"]), kl(t["to_club_name"]), bin_(t["transfer_fee"]) if t["transfer_fee"] else None])
    yil = f"{int(son[:4]) - 1}{son[4:]}"; ay, piyasa, pahali = defaultdict(list), [], []
    for i, p in A.items():
        dob, g = p["date_of_birth"][:10], sorted(dg[i].items())
        m = re.search(r"/header/\d+-([^?]+)", p["image_url"]); foto = m[1] if m else ""
        v, soz, mev = bin_(p["market_value_in_eur"]), p["contract_expiration_date"][:10], MEVKI.get(p["sub_position"], "")
        ts = sorted(tr[i], key=lambda t: t[0], reverse=True); ulke, ad = p["country_of_citizenship"], p["name"]
        ay[dob[:7].replace("-", "")].append([int(i), ad, dob, ulke, p["city_of_birth"].strip(), mev, p["foot"][:1], int(p["height_in_cm"] or 0), soz, p["agent_name"], foto,
                                            int(p["international_caps"] or 0), int(p["international_goals"] or 0), kl(p["current_club_name"]), v, bin_(p["highest_market_value_in_eur"]), g, ts, p["player_code"]])
        lig = p["current_club_domestic_competition_id"]
        if p["last_season"] >= "2025" and (v >= 1000 or v and lig == "TR1"):
            once = next((x for t, x in reversed(g) if t <= yil), 0)
            piyasa.append([int(i), ad, dob, kl(p["current_club_name"]), lig, mev, v, once, soz[:7], ulke, foto])
        for t in ts:
            if t[3] and "2025-06-01" <= t[0] <= son[:4] + "-12-31": pahali.append([t[0], int(i), ad, dob, t[1], t[2], t[3], foto])
    piyasa.sort(key=lambda x: -x[6]); pahali.sort(key=lambda x: -x[6])
    return son, ay, piyasa, pahali[:300]


def main():
    f = D / "piyasa.json"
    if f.exists():
        e = json.loads(f.read_text("utf-8"))
        if e.get("s") == SURUM and time.time() - e["z"] < 7 * 86400: return
    son, ay, piyasa, pahali = kur(oku("players"), oku("player_valuations"), oku("transfers"))
    if len(piyasa) < 3000: print("tm: az oyuncu geldi, eskisi kalıyor"); return
    yaz = lambda f, o: f.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), "utf-8")
    G = VERI / "tm-yeni"; shutil.rmtree(G, ignore_errors=True); G.mkdir(parents=True)
    for a, l in ay.items(): yaz(G / f"d-{a}.json", {"t": son, "o": l})
    yaz(G / "piyasa.json", {"s": SURUM, "z": int(time.time()), "t": son, "o": piyasa, "p": pahali})
    shutil.rmtree(D, ignore_errors=True); G.rename(D)
    print("tm:", sum(map(len, ay.values())), "oyuncu,", len(piyasa), "piyasa satırı, son değer", son)


BEL = {}
def parca(a):
    if a not in BEL: BEL[a] = json.loads(f.read_text("utf-8"))["o"] if (f := D / f"d-{a}.json").exists() else []
    return BEL[a]


def hazir(): return (D / "piyasa.json").exists()


def bul(ad, dob):
    """ESPN oyuncusunu doğum günü ve adıyla eşler. Doğum günü tutmuyorsa aynı yılda adı birebir aynı olan tek kişi."""
    if not dob: return None
    k = kelime(ad); ayni = [p for p in parca(dob[:7].replace("-", "")) if p[2] == dob[:10]]
    puan = sorted(((len(k & kelime(p[1])), p[14], p) for p in ayni), key=lambda x: x[:2], reverse=True)
    if puan and puan[0][0]: return puan[0][2]
    l = [p for a in range(1, 13) for p in parca(f"{dob[:4]}{a:02d}") if kelime(p[1]) == k and len(k) > 1]
    return l[0] if len(l) == 1 else None


def test():
    o = dict(player_id="1", name="Uğurcan Çakır", last_season="2025", date_of_birth="1996-04-05 00:00:00", country_of_citizenship="Türkiye", city_of_birth="Antalya ", sub_position="Goalkeeper", foot="right", height_in_cm="", contract_expiration_date="2030-06-30 00:00:00",
             agent_name="", image_url="https://x/portrait/header/1-99.jpg?lm=1", international_caps="", international_goals="", current_club_name="Galatasaray", market_value_in_eur="15000000", highest_market_value_in_eur="18000000", player_code="u", current_club_domestic_competition_id="TR1")
    ikiz = {**o, "player_id": "2", "name": "Bambaşka Biri", "image_url": "https://x/header/default.jpg"}
    dg = [{"player_id": "1", "date": d, "market_value_in_eur": v} for d, v in (("2025-01-01", "10000000"), ("2026-06-12", "15000000"))]
    tr = [{"player_id": "1", "transfer_date": "2025-09-01", "from_club_name": "Trabzonspor", "to_club_name": "Fenerbahce", "transfer_fee": f} for f in ("27500000.000", "")]
    son, ay, pi, pa = kur([o, ikiz], dg, tr); BEL.update(ay)
    assert son == "2026-06-12" and pi[0][6:8] == [15000, 10000] and pi[0][10] == "99.jpg" and pa[0][5:7] == ["Fenerbahçe", 27500] and len(pa) == 1
    assert bul("Ugurcan Çakir", "1996-04-05")[0] == 1 and bul("Başka Kimse", "1996-04-05") is None and bul("Ugurcan Cakir", "1996-05-04")[0] == 1 and bul("Uğurcan", None) is None
    print("tm testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
