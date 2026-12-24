"""Yaklaşan maçlar: ESPN'in anahtarsız fikstür adresinden çeker, veri/mac.json yazar. `python mac.py test` kendini dener."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests

VERI = Path(__file__).parent / "veri"
KURAL = 2      # onem() değişince artır: önbellekteki liste hemen yenilenir
LIG = {"tur.1": "Süper Lig", "uefa.champions": "Şampiyonlar Ligi", "uefa.europa": "Avrupa Ligi", "uefa.europa.conf": "Konferans Ligi",
       "eng.1": "Premier Lig", "esp.1": "La Liga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
       "fifa.world": "Dünya Kupası", "uefa.euro": "Euro 2028", "uefa.euroq": "Euro elemeleri", "fifa.worldq.uefa": "Dünya Kupası elemeleri",
       "uefa.nations": "Uluslar Ligi", "fifa.friendly": "Hazırlık maçı", "club.friendly": "Kulüp hazırlık maçı"}
TURNUVA = {"fifa.world", "uefa.euro"}
MILLI = {"uefa.euroq", "fifa.worldq.uefa", "uefa.nations", "fifa.friendly"}
DORT = {"Galatasaray", "Fenerbahce", "Besiktas", "Trabzonspor"}
DERBI = [{"AC Milan", "Internazionale"}, {"AS Roma", "Lazio"}, {"Juventus", "Torino"}, {"Liverpool", "Everton"}, {"Real Betis", "Sevilla"}, {"Athletic Club", "Real Sociedad"},
         {"Barcelona", "Espanyol"}, {"Newcastle United", "Sunderland"}, {"Borussia Dortmund", "Schalke 04"}, {"Hamburg SV", "Werder Bremen"}, {"Marseille", "Lyon"}]
TURKIYE = {"Türkiye", "Turkey", "Turkiye"}
BUYUK = {"Real Madrid", "Barcelona", "Atlético Madrid", "Manchester City", "Manchester United", "Liverpool", "Arsenal", "Chelsea", "Tottenham Hotspur",
         "Bayern Munich", "Borussia Dortmund", "Juventus", "AC Milan", "Internazionale", "Napoli", "AS Roma", "Paris Saint-Germain", "Marseille"}
ULKE = {"Germany", "France", "Spain", "England", "Italy", "Portugal", "Netherlands", "Argentina", "Brazil", "Belgium", "Croatia"}
TR = {"Fenerbahce": "Fenerbahçe", "Besiktas": "Beşiktaş", "Istanbul Basaksehir": "Başakşehir", "Kasimpasa": "Kasımpaşa", "Caykur Rizespor": "Rizespor",
      "Genclerbirligi": "Gençlerbirliği", "Goztepe": "Göztepe", "Eyupspor": "Eyüpspor", "Erzurum BB": "Erzurumspor", "Bayern Munich": "Bayern Münih",
      "Internazionale": "Inter", "AC Milan": "Milan", "AS Roma": "Roma", "Paris Saint-Germain": "PSG", "Marseille": "Marsilya", "FC Cologne": "Köln",
      "Red Star Belgrade": "Kızılyıldız", "AEK Athens": "AEK", "Turkey": "Türkiye", "Turkiye": "Türkiye", "Germany": "Almanya", "France": "Fransa",
      "Spain": "İspanya", "England": "İngiltere", "Italy": "İtalya", "Portugal": "Portekiz", "Netherlands": "Hollanda", "Argentina": "Arjantin",
      "Brazil": "Brezilya", "Belgium": "Belçika", "Croatia": "Hırvatistan"}


def onem(lig, a, b):
    """4: dört büyükler. 3: Türkiye, büyük turnuva. 2: iki büyük takım, derbi. 1.7: Şampiyonlar Ligi'nde bir büyük takım. 1.5: Avrupa kupası. 1: diğer lig maçı. 0: gösterme."""
    ik = {a, b}
    if ik & DORT: return 4
    if ik & TURKIYE or lig in TURNUVA: return 3
    if ik <= BUYUK or ik <= ULKE or ik in DERBI: return 2
    if lig == "uefa.champions" and ik & BUYUK: return 1.7
    if lig in ("uefa.champions", "uefa.europa"): return 1.5
    return 0 if lig in MILLI or lig == "club.friendly" else 1


def cek(is_):
    lig, ay = is_
    r = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lig}/scoreboard", params={"dates": ay, "limit": 500}, timeout=25)
    r.raise_for_status()
    o = []
    for e in r.json().get("events", []):
        if e["status"]["type"]["state"] != "pre" or e["status"]["type"]["name"] in ("STATUS_POSTPONED", "STATUS_CANCELED"): continue
        t = {c["homeAway"]: c["team"] for c in e["competitions"][0]["competitors"]}
        if len(t) < 2: continue
        a, b = t["home"]["displayName"], t["away"]["displayName"]
        n = onem(lig, a, b)
        if not n: continue
        logo = lambda x: x.get("logo", "") if x.get("logo", "").startswith("https://a.espncdn.com/") else ""
        o.append({"id": e["id"], "t": int(datetime.strptime(e["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc).timestamp()), "l": LIG[lig], "n": n,
                  "a": TR.get(a, a), "b": TR.get(b, b), "ga": logo(t["home"]), "gb": logo(t["away"]), "k": e["competitions"][0].get("timeValid", True)})
    return o


def main():
    dosya = VERI / "mac.json"
    eski = json.loads(dosya.read_text("utf-8")) if dosya.exists() else {"t": 0, "maclar": []}
    simdi = time.time()
    if eski.get("kural") == KURAL and simdi - eski["t"] < 3000: return print("maçlar taze")
    g = datetime.now(timezone.utc)
    aylar = sorted({(g + timedelta(days=d)).strftime("%Y%m") for d in (0, 14, 35)})
    isler = [(l, a) for l in LIG for a in aylar]

    def dene(i):
        try: return cek(i)
        except Exception as x: print("maç alınamadı:", *i, repr(x)[:90]); return None
    with ThreadPoolExecutor(8) as p: son = list(p.map(dene, isler))
    eksik = {LIG[l] for (l, _), s in zip(isler, son) if s is None}
    hepsi = {m["id"]: m for m in eski["maclar"] if m["l"] in eksik} | {m["id"]: m for s in son if s for m in s}
    gun = lambda m: (m["t"] - simdi) / 86400
    maclar = sorted((m for m in hepsi.values() if -.1 < gun(m) < (35 if m["n"] > 1 else 14)), key=lambda m: (m["t"], -m["n"], m["a"]))
    if len(eksik) == len(LIG): return print("maç kaynağına ulaşılamadı, eski liste kalıyor")
    VERI.mkdir(exist_ok=True); dosya.write_text(json.dumps({"t": int(simdi), "kural": KURAL, "maclar": maclar}, ensure_ascii=False), "utf-8")
    print(len(maclar), "maç")


def test():
    assert onem("tur.1", "Besiktas", "Goztepe") == 4 and onem("fifa.friendly", "Türkiye", "Malta") == 3 and onem("uefa.euro", "Malta", "Wales") == 3
    assert onem("eng.1", "Arsenal", "Chelsea") == 2 and onem("eng.1", "Arsenal", "Fulham") == 1
    assert onem("uefa.champions", "Ajax", "Lens") == 1.5 and onem("uefa.champions", "Arsenal", "Lens") == 1.7 and onem("ita.1", "Lazio", "AS Roma") == 2 and onem("uefa.champions", "Internazionale", "Liverpool") == 2
    assert onem("fifa.friendly", "Qatar", "Malta") == 0 and onem("club.friendly", "Galatasaray U19", "Malta") == 0
    print("maç testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if "test" in sys.argv else main()
