"""FotMob'un herkese açık maç sayfalarından istatistik, şut haritası ve baskı grafiği.
robots.txt'in kapattığı /api/ adreslerine gidilmez. Biten maç bir kez okunur, süren maç her turda tazelenir."""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
import requests

D = Path(__file__).parent / "veri/fotmob"
LIG = {71: "tur.1", 151: "tur.kupa", 42: "uefa.champions", 73: "uefa.europa", 10216: "uefa.europa.conf", 47: "eng.1", 87: "esp.1", 55: "ita.1", 54: "ger.1", 53: "fra.1", 9806: "uefa.nations"}
# bu liglerde yalnız yaklaşan maçın kadrosu okunur, biten maçı alınmaz
EK = {133: "eng.league_cup", 132: "eng.fa", 138: "esp.copa_del_rey", 141: "ita.coppa_italia", 209: "ger.dfb_pokal", 186: "por.taca.portugal", 57: "ned.1", 61: "por.1", 40: "bel.1", 64: "sco.1", 123: "sco.2", 135: "gre.1", 536: "ksa.1",
      48: "eng.2", 108: "eng.3", 109: "eng.4", 117: "eng.5", 140: "esp.2", 86: "ita.2", 146: "ger.2", 110: "fra.2", 113: "aus.1", 130: "usa.1", 268: "bra.1", 112: "arg.1"}
KAD = {"standard": 0, "predicted": 1, "lastStarting11": 2}      # 0 kesin 11, 1 muhtemel 11, 2 son maçın 11'i
GUN = 86400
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


def kadro_ek(p):
    """Diziliş ve eksikler. Konum: x soldan sağa, y kaleden ileri. Maç başladıysa tahmin değil, yalnız kesin 11 alınır."""
    l, g = p["content"].get("lineup") or {}, p["general"]; t = [l.get(k) or {} for k in ("homeTeam", "awayTeam")]; tur = KAD.get(l.get("lineupType")); once = not (g.get("started") or g.get("finished"))
    o = {"kad": [], "tur": tur, "eks": [[[q["name"], (q.get("unavailability") or {}).get("type") or "", (q.get("unavailability") or {}).get("expectedReturn") or ""] for q in x.get("unavailable") or []] for x in t] if once else []}
    if (tur == 0 or tur and once) and all(len(x.get("starters") or []) == 11 for x in t):
        o["kad"] = [{"d": x.get("formation") or "", "yas": yuv(x.get("averageStarterAge"), 1), "deger": x.get("totalStarterMarketValue"), "hoca": (x.get("coach") or {}).get("name") or "",
                     "o": [[q["name"], str(q.get("shirtNumber") or ""), *(yuv((q.get("verticalLayout") or {}).get(e) or 0, 3) for e in "xy")] for q in x["starters"]],
                     "s": [[q["name"], str(q.get("shirtNumber") or "")] for q in x.get("subs") or []]} for x in t]
    return o


def kupa_ek(p):
    """Kupa maçında ESPN yok: olaylar, son maçlar ve geçmiş de FotMob'dan alınır."""
    c, g = p["content"], p["general"]; f = c.get("matchFacts") or {}; o = {"olay": [], "form": [], "gec": []}
    for e in (f.get("events") or {}).get("events") or []:
        if e.get("isPenaltyShootoutEvent") or not e.get("nameStr"): continue
        dk = f"{e['time']}" + (f"+{e['overloadTime']}" if e.get("overloadTime") else "")
        if e["type"] == "Goal":      # kimin hanesine yazıldığı skor değişiminden okunur; kendi kalesine golde de doğru kalır
            y = 0 if e["newScore"][0] > e["homeScore"] else 1
            o["olay"].append(["O" if e.get("ownGoal") else "P" if e.get("goalDescriptionKey") == "penalty" or e.get("goalDescription") == "Penalty" else "G", dk, y, e["nameStr"]])
        elif e["type"] == "Card": o["olay"].append(["Y" if e.get("card") == "Yellow" else "R", dk, 0 if e["isHome"] else 1, e["nameStr"]])
    o["form"] = [[[an(x["date"]["utcTime"]), x["home"]["name"], x["away"]["name"], x["score"], x["resultString"]] for x in b if x.get("score")] for b in f.get("teamForm") or []]
    o["gec"] = [[an(x["time"]["utcTime"]), x["home"]["name"], x["away"]["name"], x["status"]["scoreStr"]] for x in (c.get("h2h") or {}).get("matches") or [] if x["status"].get("scoreStr") and an(x["time"]["utcTime"]) < an(g["matchTimeUTCDate"])][:6]
    return o


def main():
    D.mkdir(parents=True, exist_ok=True)
    f = D / "durum.json"; e = json.loads(f.read_text("utf-8")) if f.exists() else {"lig": {}, "mac": {}}
    simdi, lig, mac = time.time(), e["lig"], e["mac"]      # mac: {id: [lig, zaman, ev, dep, bitti, okundu, istatistik var]}
    yaz = lambda f, o: f.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), "utf-8")
    try:
        for i, s in {**LIG, **EK}.items():
            if simdi - lig.get(s, {}).get("z", 0) > 6 * 3600:
                try: l = liste(sayfa(f"/leagues/{i}/fixtures"))
                except Kapali: raise
                except Exception as x: print("fotmob lig hata:", s, repr(x)[:120]); continue      # bir lig bozulursa diğerleri sürsün
                lig[s] = {"z": int(simdi), "m": [m for m in l if s in LIG.values() or -GUN < m[1] - simdi < 8 * GUN]}
        is_ = []
        for s, x in lig.items():
            for i, t, u in x["m"]:
                o = mac.get(str(i)); once = simdi - t
                kp = s == "tur.kupa"       # kupada kadro maçtan önce de buradan gelir
                if once < 0:               # yaklaşan maç: kadro ve eksikler; maç yaklaştıkça sık okunur
                    if once < -7 * GUN or o and simdi - o[5] < (600 if once > -2 * 3600 else 3 * 3600 if once > -2 * GUN else 12 * 3600): continue
                elif s not in LIG.values() or once < (0 if kp else 300) or o and (o[4] and (o[6] or not kp) or kp and not o[6] and simdi - o[5] < 600 or simdi - o[5] < (600 if once < 4 * 3600 else 6 * 3600 if kp else GUN)): continue
                is_.append(((0 if s in LIG.values() else 1) if abs(once) < 2 * GUN else 1 if s.startswith("tur.") else 2, abs(once), i, s, u, t))
        is_ = sorted(is_)[:TAVAN]

        def al(q):
            _, _, i, s, u, t = q; p = sayfa(u.split("#")[0] + f"?matchId={i}"); time.sleep(.5)
            if int(p["general"]["matchId"]) != i: p = sayfa(f"/match/{i}")
            return i, s, {**ozet(p), **(kadro_ek(p) if s == "tur.kupa" or t > time.time() else {}), **(kupa_ek(p) if s == "tur.kupa" else {})}
        with ThreadPoolExecutor(3) as h:
            for q in [h.submit(al, q) for q in is_]:
                try: i, s, o = q.result()
                except Kapali: raise
                except Exception as x: print("fotmob maç hata:", repr(x)[:120]); continue
                if o["id"] != i: print("fotmob başka maç geldi:", i, o["id"]); continue
                var = bool(o["ist"] or o["sut"] or o.get("kad") or any(o.get("eks") or [])); mac[str(i)] = [s, o["t"], *o["ad"], o["son"], o["z"], var]
                if var: yaz(D / f"{i}.json", o)
    except Kapali as x: print("fotmob kapalı, eski veri kalıyor:", x)
    for i in [i for i, o in mac.items() if o[0] in EK.values() and simdi - o[1] > 2 * GUN]: del mac[i]; (D / f"{i}.json").unlink(missing_ok=True)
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
    q = {"starters": [{"name": f"A{i}", "shirtNumber": i, "verticalLayout": {"x": .5, "y": .1}} for i in range(11)], "formation": "4-3-3"}
    e = {"type": "Goal", "time": 90, "overloadTime": 2, "nameStr": "K", "homeScore": 0, "newScore": [0, 1], "isHome": True, "ownGoal": True}
    k = kupa_ek({"general": p["general"], "content": {"matchFacts": {"events": {"events": [e, {"type": "Half", "time": 90}, {**e, "isPenaltyShootoutEvent": True}]}}}})
    assert k["olay"] == [["O", "90+2", 1, "K"]]
    q["unavailable"] = [{"name": "S", "unavailability": {"type": "injury", "expectedReturn": "Doubtful"}}, {"name": "C"}]
    kd = lambda tur, **g: kadro_ek({"general": g, "content": {"lineup": {"lineupType": tur, "homeTeam": q, "awayTeam": q}}})
    assert kd("standard", started=True)["kad"][1]["o"][3] == ["A3", "3", .5, .1] and kd("predicted")["kad"] and kd("predicted")["tur"] == 1 and kd("lastStarting11")["tur"] == 2
    assert kd("predicted", started=True)["kad"] == [] and kd("unavailable")["kad"] == [] and kd("unavailable")["eks"][0] == [["S", "injury", "Doubtful"], ["C", "", ""]] and kadro_ek({"general": {}, "content": {}})["eks"] == [[], []]
    print("fotmob testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
