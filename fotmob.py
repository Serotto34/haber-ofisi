"""FotMob'un herkese açık maç sayfalarından istatistik, şut haritası ve baskı grafiği.
robots.txt'in kapattığı /api/ adreslerine gidilmez. Biten maç bir kez okunur, süren maç her turda tazelenir."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import requests

D = Path(__file__).parent / "veri/fotmob"
LIG = {71: "tur.1", 151: "tur.kupa", 42: "uefa.champions", 73: "uefa.europa", 10216: "uefa.europa.conf", 47: "eng.1", 87: "esp.1", 55: "ita.1", 54: "ger.1", 53: "fra.1", 9806: "uefa.nations"}
TAVAN = 40    # tek turda en çok bu kadar maç sayfası; geçmiş maçlar turlara yayılır
SITE = "https://www.fotmob.com"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
TUR = {"Goal": "Goal", "Miss": "Shot Off Target", "AttemptSaved": "Shot On Target", "Post": "Shot Hit Woodwork"}
YARI = {"FirstHalf": 1, "SecondHalf": 2, "FirstHalfExtra": 3, "SecondHalfExtra": 4}


class Kapali(Exception): pass


def sayfa(yol):
    r = requests.get(SITE + yol, headers=UA, timeout=25)
    if r.status_code in (403, 429): raise Kapali(r.status_code)     # istemiyorsa zorlama, sonraki tura bırak
    r.raise_for_status(); r.encoding = "utf-8"
    return json.loads(re.search(r'__NEXT_DATA__[^>]*>(.*?)</script>', r.text, re.S)[1])["props"]["pageProps"]


an = lambda s: int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())
yuv = lambda x, n=2: None if x is None else round(float(x), n)


def liste(p):
    return [[int(m["id"]), an(m["status"]["utcTime"]), m["pageUrl"]] for m in p["fixtures"]["allMatches"] if not m["status"].get("cancelled")]


def ozet(p):
    """Maç sayfasından yalnız sitede çizilenler."""
    g, c = p["general"], p["content"]; ev = g["homeTeam"]["id"]; ist = {}
    for i, k in enumerate(("All", "FirstHalf", "SecondHalf")):
        b = (((c.get("stats") or {}).get("Periods") or {}).get(k) or {}).get("stats") or []
        l = [[s["key"], [[x["key"], *x["stats"], {"home": 1, "away": 2}.get(x.get("highlighted"), 0)] for x in s["stats"] if x.get("type") != "title" and None not in x["stats"]]] for s in b]
        if any(x[1] for x in l): ist[i] = [x for x in l if x[1]]
    sut = [[0 if s["teamId"] == ev else 1, s.get("fullName") or s.get("playerName") or "", s["min"], s.get("minAdded") or 0, yuv(s["x"], 1), yuv(s["y"], 1), yuv(s.get("expectedGoals")), yuv(s.get("expectedGoalsOnTarget")),
            yuv(s.get("goalCrossedY")), yuv(s.get("goalCrossedZ")), s.get("shotType"), s.get("situation"),
            "Own Goal" if s.get("isOwnGoal") else "Shot Blocked" if s.get("isBlocked") else TUR.get(s["eventType"], "Shot Off Target"), YARI[s["period"]]]
           for s in (c.get("shotmap") or {}).get("shots") or [] if s.get("period") in YARI]
    r = g.get("teamColors") or {}; bk = (((c.get("momentum") or {}) or {}).get("main") or {}).get("data") or []
    return {"id": int(g["matchId"]), "t": an(g["matchTimeUTCDate"]), "z": int(time.time()), "son": bool(g["finished"]), "ad": [g["homeTeam"]["name"], g["awayTeam"]["name"]],
            "renk": [[(r.get(m) or {}).get(t) for t in ("home", "away")] for m in ("darkMode", "lightMode")], "ist": ist, "sut": sut, "bas": [[int(x["minute"]), x["value"]] for x in bk]}


def main():
    D.mkdir(parents=True, exist_ok=True)
    f = D / "durum.json"; e = json.loads(f.read_text("utf-8")) if f.exists() else {"lig": {}, "mac": {}}
    simdi, lig, mac = time.time(), e["lig"], e["mac"]      # mac: {id: [lig, zaman, ev, dep, bitti, okundu, istatistik var]}
    yaz = lambda f, o: f.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), "utf-8")
    try:
        for i, s in LIG.items():
            if simdi - lig.get(s, {}).get("z", 0) > 6 * 3600: lig[s] = {"z": int(simdi), "m": liste(sayfa(f"/leagues/{i}/fixtures"))}
        is_ = []
        for s, x in lig.items():
            for i, t, u in x["m"]:
                o = mac.get(str(i)); once = simdi - t
                if once < 300 or o and (o[4] or simdi - o[5] < (600 if once < 4 * 3600 else 86400)): continue
                is_.append((0 if once < 2 * 86400 else 1 if s.startswith("tur.") else 2, once, i, s, u))
        is_ = sorted(is_)[:TAVAN]

        def al(q):
            _, _, i, s, u = q; o = ozet(sayfa(u.split("#")[0] + f"?matchId={i}")); time.sleep(.5)
            if o["id"] != i: o = ozet(sayfa(f"/match/{i}"))
            return i, s, o
        with ThreadPoolExecutor(3) as h:
            for q in [h.submit(al, q) for q in is_]:
                try: i, s, o = q.result()
                except Kapali: raise
                except Exception as x: print("fotmob maç hata:", repr(x)[:120]); continue
                if o["id"] != i: print("fotmob başka maç geldi:", i, o["id"]); continue
                var = bool(o["ist"] or o["sut"]); mac[str(i)] = [s, o["t"], *o["ad"], o["son"], o["z"], var]
                if var: yaz(D / f"{i}.json", o)
    except Kapali as x: print("fotmob kapalı, eski veri kalıyor:", x)
    yaz(f, e); yaz(D / "dizin.json", {"t": int(simdi), "m": [[int(i), *o[:4]] for i, o in mac.items() if o[6]]})
    print("fotmob:", sum(o[6] for o in mac.values()), "maç istatistikli")


def test():
    s = {"teamId": 1, "playerName": "A B", "min": 45, "minAdded": 2, "x": 93.61, "y": 39.04, "expectedGoals": .0502, "goalCrossedY": 34, "goalCrossedZ": 1.95, "shotType": "Header", "situation": "Penalty", "eventType": "AttemptSaved", "period": "FirstHalf"}
    p = {"general": {"matchId": "7", "homeTeam": {"id": 1, "name": "A"}, "awayTeam": {"id": 2, "name": "B"}, "matchTimeUTCDate": "2026-12-13T16:00:00.000Z", "finished": True},
         "content": {"stats": {"Periods": {"All": {"stats": [{"key": "shots", "stats": [{"key": "shots", "stats": [None, None], "type": "title"}, {"key": "total_shots", "stats": [15, 12], "type": "text", "highlighted": "home"}]}]}}},
                     "shotmap": {"shots": [s, {**s, "isBlocked": True, "teamId": 2}, {**s, "period": "PenaltyShootout"}]}, "momentum": False}}
    o = ozet(p); assert o["t"] == 1797177600 and o["ist"] == {0: [["shots", [["total_shots", 15, 12, 1]]]]} and len(o["sut"]) == 2, o
    assert o["sut"][0][:7] == [0, "A B", 45, 2, 93.6, 39.0, .05] and o["sut"][0][12] == "Shot On Target" and o["sut"][1][12] == "Shot Blocked" and o["bas"] == []
    assert ozet({**p, "content": {"stats": None, "shotmap": None}})["ist"] == {}
    print("fotmob testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
