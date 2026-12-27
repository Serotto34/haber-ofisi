"""Oyuncu analizinin karşılaştırma havuzu: her lig için sezon istatistikleri (radar yüzdelikleri, sıralama, benzer oyuncu).
Her turda en eski lig yenilenir, süre dolunca kalan sonraki tura kalır. Oyuncu ve maç ayrıntısını sayfa kendisi canlı okur."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
import tm

VERI = Path(__file__).parent / "veri"
LIG = {"tur.1": "Süper Lig", "eng.1": "Premier Lig", "esp.1": "La Liga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
       "uefa.champions": "Şampiyonlar Ligi", "uefa.europa": "Avrupa Ligi"}
ALAN = ["minutes", "appearances", "starts", "totalGoals", "goalAssists", "totalShots", "shotsOnTarget", "shotAssists", "bigChanceCreated", "bigChanceMissed",
        "touches", "touchesInOppBox", "totalPasses", "accuratePasses", "totalLongBalls", "accurateLongBalls", "totalCrosses", "accurateCrosses", "progressiveCarries",
        "totalTackles", "effectiveTackles", "interceptions", "recoveries", "totalClearance", "duels", "duelsWon", "foulsCommitted", "foulsSuffered", "offsides",
        "yellowCards", "redCards", "saves", "goalsConceded", "cleanSheet", "bigChanceSaves"]
SITE = "https://site.api.espn.com/apis/site/v2/sports/soccer/"
CEK = "https://sports.core.api.espn.com/v2/sports/soccer/leagues/"
S = requests.Session(); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=16))


def al(u, **p):
    for i in range(3):
        try:
            r = S.get(u, params=p, timeout=20)
            if r.status_code == 404: return {}
            r.raise_for_status(); return r.json()
        except Exception:
            if i == 2: raise
            time.sleep(1 + i)


def duz(z): return {a["name"]: a.get("value", 0) for c in z.get("splits", {}).get("categories", []) for a in c.get("stats", [])}


def tm_ozet(o):
    """Transfermarkt eşi: [no, doğum ayı, fotoğraf, değer (bin €)]"""
    p = tm.hazir() and tm.bul(o["displayName"], (o.get("dateOfBirth") or "")[:10])
    return [p[0], p[2][:7].replace("-", ""), p[10], p[14]] if p else 0


def lig_cek(lig):
    yil = al(CEK + lig)["season"]["year"]
    takimlar = [t["team"] for t in al(SITE + lig + "/teams", limit=100)["sports"][0]["leagues"][0]["teams"]]
    with ThreadPoolExecutor(12) as p:
        kadro = [(o, t) for t, k in zip(takimlar, p.map(lambda t: al(f"{SITE}{lig}/teams/{t['id']}/roster"), takimlar)) for o in k.get("athletes", [])]

        def tek(ot):
            o, t = ot
            d = duz(al(f"{CEK}{lig}/seasons/{yil}/types/1/athletes/{o['id']}/statistics"))
            if not d.get("minutes"): return None
            return [o["id"], o["displayName"], t["id"], o["position"]["abbreviation"][:1], o.get("age") or 0, [round(d.get(a, 0), 1) for a in ALAN], tm_ozet(o)]
        oy = [x for x in p.map(tek, kadro) if x]
    foto = {o["id"]: f"{z[0]}-{z[2]}" for o, _ in kadro if (z := tm_ozet(o)) and z[2]}   # süre almayanlar da: maç kadrosunda yedek görünür
    yazim = {o["id"]: p[1] for o, _ in kadro if tm.hazir() and (p := tm.bul(o["displayName"], (o.get("dateOfBirth") or "")[:10])) and p[1] != o["displayName"] and tm.sade(p[1]) == tm.sade(o["displayName"])}   # ESPN Türkçe harfleri düşürüyor
    return {"t": int(time.time()), "tm": tm.hazir(), "lig": LIG[lig], "yil": yil, "foto": foto, "yazim": yazim, "alan": ALAN, "takim": {t["id"]: t["displayName"] for t in takimlar}, "oyuncular": list({o[0]: o for o in oy}.values())}


def main(sure=60):
    VERI.mkdir(exist_ok=True); bas = time.time()
    yas = {}
    for l in LIG:
        e = json.loads(f.read_text("utf-8")) if (f := VERI / f"lig-{l}.json").exists() else {"t": 0}
        yas[l] = 0 if tm.hazir() and not (e.get("foto") and "yazim" in e) else e["t"]
    for l in sorted(LIG, key=lambda l: yas[l]):
        if time.time() - yas[l] < 20 * 3600 or time.time() - bas > sure: break
        try:
            d = lig_cek(l)
            if len(d["oyuncular"]) < 100: print(l, "az oyuncu geldi, eskisi kalıyor"); continue
            (VERI / f"lig-{l}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), "utf-8")
            print(l, len(d["oyuncular"]), "oyuncu", round(time.time() - bas), "sn")
        except Exception as x: print(l, "hata:", repr(x)[:150])
    # Maç Takip bütün liglerin fotoğraflarını tek küçük dosyadan okur
    foto, ad = {}, {}
    for l in LIG:
        if (f := VERI / f"lig-{l}.json").exists():
            e = json.loads(f.read_text("utf-8")); foto |= e.get("foto") or {o[0]: f"{o[6][0]}-{o[6][2]}" for o in e["oyuncular"] if len(o) > 6 and o[6] and o[6][2]}; ad |= e.get("yazim") or {}
    if foto: (VERI / "foto.json").write_text(json.dumps(foto, separators=(",", ":")), "utf-8")
    if ad: (VERI / "ad.json").write_text(json.dumps(ad, ensure_ascii=False, separators=(",", ":")), "utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); main(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
