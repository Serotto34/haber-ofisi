"""Her oyuncunun kariyeri: sezon sezon performans, transferler, sakatlıklar ve isim dizini.
Kaynak iki açık veri seti: github.com/salimt/football-datasets ve github.com/dcaribou/transfermarkt-datasets.
Sayfa yalnız aranan adın dizinini ve açılan oyuncunun parçasını indirir. Kaynak değişmedikçe yeniden kurulmaz."""
import csv, gzip, json, re, shutil, sys, tempfile, time
from collections import defaultdict
from pathlib import Path
import requests
import tm
from tm import kl, sade

D = Path(__file__).parent / "veri/kariyer"
HAM = "https://raw.githubusercontent.com/salimt/football-datasets/main/datalake/transfermarkt/"
LFS = "https://media.githubusercontent.com/media/salimt/football-datasets/main/datalake/transfermarkt/"
PARCA, SURUM = 600, 1
TURU = {"Loan": "K", "Return from loan": "D", "Draft": "S"}
MEV = {"Centre-Back": "STP", "Centre-Forward": "SF", "Goalkeeper": "KL", "Sweeper": "STP", **tm.MEVKI}
LIG = {"TR1": "Süper Lig", "TR2": "1. Lig", "TRP": "Türkiye Kupası", "CL": "Şampiyonlar Ligi", "CLQ": "Şampiyonlar Ligi elemesi", "EL": "Avrupa Ligi", "ELQ": "Avrupa Ligi elemesi", "UCOL": "Konferans Ligi", "ECLQ": "Konferans Ligi elemesi", "UEFA": "UEFA Kupası",
       "GB1": "Premier Lig", "ES1": "La Liga", "FR1": "Ligue 1", "L1": "Bundesliga", "IT1": "Serie A", "CDR": "Kral Kupası", "DFB": "Almanya Kupası", "CIT": "İtalya Kupası", "FRC": "Fransa Kupası", "USC": "UEFA Süper Kupa", "KLUB": "Kulüpler Dünya Kupası", "BRA1": "Brezilya Ligi", "BRC": "Brezilya Kupası", "A1": "Avusturya Ligi", "PO1": "Portekiz Ligi", "NL1": "Hollanda Ligi", "BE1": "Belçika Ligi"}
MILLI = {"FIWC", "AFCN", "EURO", "AM22", "CAMU", "COPA"}

# sakatlık adları: sık geçenler tam çeviri, kalanı bölgesinden
AD = {k: v for s in """unknown injury=Bilinmeyen sakatlık|muscle injury=Kas sakatlığı|hamstring injury=Arka adale sakatlığı|knee injury=Diz sakatlığı|muscular problems=Kas sorunu|ankle injury=Ayak bileği sakatlığı|ill=Hastalık|cruciate ligament tear=Çapraz bağ kopması|knock=Darbe|minor knock=Hafif darbe|corona virus=Koronavirüs|knee problems=Diz sorunu|thigh problems=Uyluk sorunu|torn muscle fiber=Kas lifi yırtığı|muscle fiber tear=Kas lifi yırtığı|fitness=Kondisyon eksiği|shoulder injury=Omuz sakatlığı|calf injury=Baldır sakatlığı|adductor pain=İç adale ağrısı|foot injury=Ayak sakatlığı|adductor injury=İç adale sakatlığı|groin injury=Kasık sakatlığı|hamstring strain=Arka adale zorlanması|rest=Dinlendirildi|ankle sprain=Ayak bileği burkulması|calf problems=Baldır sorunu|knee surgery=Diz ameliyatı|back problems=Sırt sorunu|flu=Grip|influenza=Grip|leg injury=Bacak sakatlığı|meniscus injury=Menisküs sakatlığı|muscle fatigue=Kas yorgunluğu|concussion=Beyin sarsıntısı|hip injury=Kalça sakatlığı|groin problems=Kasık sorunu|bruise=Ezilme|achilles tendon problems=Aşil tendonu sorunu|hamstring muscle injury=Arka adale sakatlığı|ankle problems=Ayak bileği sorunu|cruciate ligament injury=Çapraz bağ sakatlığı|metatarsal fracture=Tarak kemiği kırığı|torn muscle bundle=Kas demeti yırtığı|strain=Zorlanma|back injury=Sırt sakatlığı|dead leg=Uyluğa darbe|quarantine=Karantina|muscle tear=Kas yırtığı|injury to the ankle=Ayak bileği sakatlığı|muscle strain=Kas zorlanması|cold=Soğuk algınlığı|head injury=Baş sakatlığı|achilles tendon rupture=Aşil tendonu kopması|fever=Ateş|stomach flu=Mide gribi|hip problems=Kalça sorunu|ligament injury=Bağ sakatlığı|meniscus tear=Menisküs yırtığı|torn ankle ligaments=Ayak bileği bağ kopması|ankle ligament tear=Ayak bileği bağ kopması|torn thigh muscle=Uyluk kası yırtığı|surgery=Ameliyat|calf strain=Baldır zorlanması|infection=Enfeksiyon|inner ligament injury=İç bağ sakatlığı|torn lateral knee ligament=Diz dış bağ kopması|broken nose bone=Burun kemiği kırığı|inflammation of pubic bone=Kasık kemiği iltihabı|pubalgia=Kasık kemiği iltihabı|toe injury=Ayak parmağı sakatlığı|broken fibula=Kaval kemiği kırığı|broken tibia=Kaval kemiği kırığı|cruciate ligament surgery=Çapraz bağ ameliyatı|foot bruise=Ayak ezilmesi|broken collarbone=Köprücük kemiği kırığı|calf muscle tear=Baldır kası yırtığı|ankle surgery=Ayak bileği ameliyatı|bruised ribs=Kaburga ezilmesi|broken foot=Ayak kırığı|torn lateral ankle ligament=Ayak bileği dış bağ kopması|virus=Virüs|knee bruise=Diz ezilmesi|bruised knee=Diz ezilmesi|groin surgery=Kasık ameliyatı|meniscus damage=Menisküs hasarı|broken toe=Ayak parmağı kırığı|rib fracture=Kaburga kırığı|torn knee ligaments=Diz bağ kopması|hand injury=El sakatlığı|ligament stretching=Bağ gerilmesi|knee medial ligament tear=Diz iç bağ kopması|inner knee ligament tear=Diz iç bağ kopması|syndesmotic ligament tear=Sindesmoz bağı kopması|syndesmosis ligament tear=Sindesmoz bağı kopması|groin strain=Kasık zorlanması|broken hand=El kırığı|muscle stiffness=Kas sertliği|calf stiffness=Baldır sertliği|elbow injury=Dirsek sakatlığı|inner ligament stretch of the knee=Diz iç bağ gerilmesi|torn muscle fiber in the adductor area=İç adale lif yırtığı|adductor tear=İç adale yırtığı|capsular injury=Kapsül sakatlığı|cartilage damage=Kıkırdak hasarı|inguinal hernia=Kasık fıtığı|abdominal muscle strain=Karın kası zorlanması|injury to abdominal muscles=Karın kası sakatlığı|tendonitis=Tendon iltihabı|heel injury=Topuk sakatlığı|heel problems=Topuk sorunu|lumbago=Bel ağrısı|broken ankle=Ayak bileği kırığı|broken leg=Bacak kırığı|broken arm=Kol kırığı|broken jaw=Çene kırığı|broken cheekbone=Elmacık kemiği kırığı|broken finger=Parmak kırığı|finger injury=Parmak sakatlığı|torn ligaments=Bağ kopması|sprain=Burkulma|heart problems=Kalp sorunu|stomach problems=Mide sorunu|herniated disc=Bel fıtığı|foot surgery=Ayak ameliyatı|achilles tendon surgery=Aşil tendonu ameliyatı|achilles tendon irritation=Aşil tendonu tahrişi|bone edema=Kemik ödemi|fatigue fracture=Stres kırığı|appendectomy=Apandisit ameliyatı|appendicitis=Apandisit|tonsillitis=Bademcik iltihabı|edema in the knee=Dizde ödem|inflammation in the knee=Diz iltihabı|partial muscle tear=Kısmi kas yırtığı|muscle contusion=Kas ezilmesi""".split("|") for k, v in [s.split("=")]}
BOLGE = [("cruciate", "Çapraz bağ"), ("menisc", "Menisküs"), ("achilles", "Aşil tendonu"), ("hamstring", "Arka adale"), ("adductor", "İç adale"), ("ankle", "Ayak bileği"), ("knee", "Diz"), ("patella", "Diz kapağı"), ("thigh", "Uyluk"), ("calf", "Baldır"), ("groin", "Kasık"), ("shoulder", "Omuz"), ("acromio", "Omuz"), ("hip", "Kalça"), ("pelvi", "Leğen kemiği"),
         ("toe", "Ayak parmağı"), ("heel", "Topuk"), ("foot", "Ayak"), ("shin", "Kaval kemiği"), ("tibia", "Kaval kemiği"), ("fibula", "Kaval kemiği"), ("leg", "Bacak"), ("wrist", "El bileği"), ("metacarp", "El"), ("finger", "Parmak"), ("thumb", "Başparmak"), ("hand", "El"), ("elbow", "Dirsek"), ("arm", "Kol"), ("rib", "Kaburga"), ("vertebr", "Omur"), ("spin", "Omurga"), ("back", "Sırt"), ("lumbar", "Bel"),
         ("neck", "Boyun"), ("nose", "Burun"), ("nasal", "Burun"), ("jaw", "Çene"), ("eye", "Göz"), ("facial", "Yüz"), ("dental", "Diş"), ("tooth", "Diş"), ("head", "Baş"), ("abdom", "Karın"), ("stomach", "Mide"), ("heart", "Kalp"), ("ligament", "Bağ"), ("tendon", "Tendon"), ("muscle", "Kas"), ("bone", "Kemik")]
CINS = [("surgery", "ameliyatı"), ("operation", "ameliyatı"), ("fracture", "kırığı"), ("broken", "kırığı"), ("rupture", "kopması"), ("tear", "yırtığı"), ("torn", "yırtığı"), ("bruise", "ezilmesi"), ("contusion", "ezilmesi"), ("strain", "zorlanması"), ("sprain", "burkulması"), ("inflam", "iltihabı"), ("irritation", "tahrişi"), ("dislocat", "çıkığı"), ("problem", "sorunu"), ("pain", "ağrısı")]


def sakat(s):
    k = s.strip().lower()
    if k in AD: return AD[k]
    b, c = next((v for a, v in BOLGE if a in k), ""), next((v for a, v in CINS if a in k), "sakatlığı")
    return f"{b} {c}" if b else "Sakatlık"


def yil(s): return int(s) if s.isdigit() else (2000 if int(s[:2]) < 50 else 1900) + int(s[:2])
def sz(y): return f"{y}-{(y + 1) % 100:02d}"
sayi = lambda v: int(float(v or 0))
temiz = lambda s: re.sub(r"\s*\(\d+\)$", "", s).strip()


def performans(satirlar, tamlar, takim):
    """{oyuncu: {(sezon, lig, takım): [maç, gol, asist, sarı, kırmızı, dakika, yenilen, gol yemediği]}}
    Kaynağın dakika sütunu gol atan oyuncuda 'gol başına dakika'dır, gol sayısıyla çarpılınca gerçek süre çıkar."""
    P, ad, tek = defaultdict(dict), dict(LIG), {}
    for r in satirlar:
        i, s, l, t = int(r["player_id"]), r["season_name"], r["competition_id"], int(r["team_id"] or 0)
        if not re.fullmatch(r"\d{4}|\d\d/\d\d", s): continue
        ad.setdefault(l, r["competition_name"]); takim[t] = r["team_name"]; tek[l] = s.isdigit()
        n, g = sayi(r["nb_on_pitch"]), sayi(r["goals"])
        if n: P[i][(str(yil(s)) if s.isdigit() else sz(yil(s)), l, t)] = [n, g, sayi(r["assists"]), sayi(r["yellow_cards"]), sayi(r["second_yellow_cards"]) + sayi(r["direct_red_cards"]), dk if (dk := round(float(r["minutes_played"] or 0) * (g or 1))) and dk <= n * 120 else None, sayi(r["goals_conceded"]), sayi(r["clean_sheets"])]
    for (i, y, l, t), a in tamlar.items():          # maç maç sayılan veri daha yeniyse ya da eşitse onun dakikası geçer
        if l in MILLI: continue
        k = (str(y) if tek.get(l) else sz(y), l, t); e = P[i].get(k)
        if not e or a[0] >= e[0]: P[i][k] = [*a, *(e[6:] if e and e[0] == a[0] else [None, None])]
    return P, ad


def kulup(uzun, kisa):
    """Resmî uzun ad yerine bilinen ad: 'S. A. F. Botafogo' değil 'Botafogo'."""
    return kl(uzun if uzun and len(uzun) <= 20 and not re.search(r"Club|S\. ?A|Football|Soci|Sport|Verein", uzun) else kisa or uzun or "").replace("Fenerbahce", "Fenerbahçe")


def transferler(satirlar, yeni, takim, kisa):
    """Ücret -1: kaynak 'bedelsiz' ile 'açıklanmadı' arasında ayrım yapmıyor."""
    T = defaultdict(dict)
    for r in satirlar:
        a, b = int(r["from_team_id"] or 0), int(r["to_team_id"] or 0); kisa[a], kisa[b] = r["from_team_name"], r["to_team_name"]
        if r["transfer_date"] < "2100": T[int(r["player_id"])][r["transfer_date"]] = [r["transfer_date"], kulup(takim.get(a), kisa[a]), kulup(takim.get(b), kisa[b]), TURU.get(r["transfer_type"], ""), sayi(r["value_at_transfer"]) // 1000, sayi(r["transfer_fee"]) // 1000 or -1]
    for t in yeni:                                   # ücreti boş bırakılan 'açıklanmadı' demektir, 0 bedelsizdir
        i, g = int(t["player_id"]), t["transfer_date"]; u = round(float(t["transfer_fee"]) / 1000) if t["transfer_fee"] else None; e = T[i].get(g)
        if e: e[5] = e[5] if (e[5] or 0) > 0 else u
        else: T[i][g] = [g, kl(t["from_club_name"]), kl(t["to_club_name"]), "", round(float(t["market_value_in_eur"] or 0) / 1000), u]
    return T


def dizin(kisiler):
    """Adın her kelimesinin ilk üç harfine göre küçük dosyalar. Tam ad da aranır: 'Danilo Santos' yazan Danilo'yu bulur."""
    A = defaultdict(list)
    for k in kisiler:
        kel = {w for w in re.split(r"[^a-z0-9]+", sade(k[1] + " " + k[2])) if len(w) > 1}
        for on in {w[:3] for w in kel}: A[on].append(k)
    return {o: sorted(l, key=lambda k: (-k[6], -k[7])) for o, l in A.items()}


def main():
    f = D / "durum.json"; e = json.loads(f.read_text("utf-8")) if f.exists() else {}
    if e.get("s") == SURUM and time.time() - e["z"] < 7 * 86400: return
    al = lambda u, **k: requests.get(u, timeout=120, **k)
    def isaret(u):
        r = al(u); r.raise_for_status(); return r.text[:200]
    imza = [isaret(HAM + x) for x in ("player_performances/player_performances.csv", "transfer_history/transfer_history.csv")] + [requests.head(tm.KAYNAK + "appearances.csv.gz", timeout=60).headers.get("etag")]
    if e.get("s") == SURUM and e.get("i") == imza:
        f.write_text(json.dumps({**e, "z": int(time.time())}), "utf-8"); return
    with tempfile.TemporaryDirectory() as g:
        def indir(u, ad):
            y = Path(g) / ad
            with requests.get(u, timeout=120, stream=True) as r:
                r.raise_for_status()
                with y.open("wb") as h: shutil.copyfileobj(r.raw, h) if ad.endswith("gz") else [h.write(b) for b in r.iter_content(1 << 20)]
            return y
        ac = lambda y: csv.DictReader(gzip.open(y, "rt", encoding="utf-8") if y.suffix == ".gz" else y.open(encoding="utf-8", newline=""))
        liste = al("https://api.github.com/repos/salimt/football-datasets/contents/datalake/transfermarkt/player_injuries").json()
        sak = max((x["name"] for x in liste if x["name"].endswith(".csv")), key=lambda n: (re.findall(r"\d{8}", n) or ["0"])[0])
        y = {a: indir(u, a) for a, u in {"perf.csv": LFS + "player_performances/player_performances.csv", "tr.csv": LFS + "transfer_history/transfer_history.csv", "profil.csv": HAM + "player_profiles/player_profiles.csv", "deger.csv": HAM + "player_latest_market_value/player_latest_market_value.csv", "sak.csv": HAM + "player_injuries/" + sak,
                                        **{x + ".csv.gz": tm.KAYNAK + x + ".csv.gz" for x in ("appearances", "games", "clubs", "transfers", "players")}}.items()}
        kur(y, ac, imza, (re.findall(r"\d{8}", sak) or [""])[0])


def kur(y, ac, imza, sakgun):
    kisa, takim = {}, {int(r["club_id"]): r["name"] for r in ac(y["clubs.csv.gz"])}
    mac = {r["game_id"]: int(r["season"]) for r in ac(y["games.csv.gz"])}; tam = defaultdict(lambda: [0] * 6); son = ""
    for r in ac(y["appearances.csv.gz"]):
        s = mac.get(r["game_id"]); son = max(son, r["date"])
        if s: a = tam[int(r["player_id"]), s, r["competition_id"], int(r["player_club_id"] or 0)]; a[0] += 1; a[1] += int(r["goals"]); a[2] += int(r["assists"]); a[3] += int(r["yellow_cards"]); a[4] += int(r["red_cards"]); a[5] += int(r["minutes_played"])
    P, lig = performans(ac(y["perf.csv"]), tam, takim); T = transferler(ac(y["tr.csv"]), ac(y["transfers.csv.gz"]), takim, kisa); S = defaultdict(list)
    for r in ac(y["sak.csv"]): S[int(r["player_id"])].append([sz(yil(r["season_name"])) if "/" in r["season_name"] else r["season_name"], sakat(r["injury_reason"]), r["from_date"], r["end_date"], sayi(r["days_missed"]), sayi(r["games_missed"])])
    dg = {int(r["player_id"]): sayi(r["value"]) // 1000 for r in ac(y["deger.csv"])}
    B = {}
    for r in ac(y["profil.csv"]):
        i = int(r["player_id"]); m = re.search(r"/header/\d+-([\w.]+)", r["player_image_url"]); c = r["contract_expires"][:10]
        B[i] = [temiz(r["player_name"]), r["name_in_home_country"].strip(), r["date_of_birth"][:10], r["citizenship"].split("  ")[0], r["place_of_birth"], MEV.get(r["position"].split(" - ")[-1], ""), r["foot"][:1] if r["foot"] in ("left", "right", "both") else "", sayi(r["height"]), kl(r["current_club_name"]), c, m[1] if m else "", dg.get(i, 0), r["player_agent_name"], r["player_slug"], r["date_of_death"][:10]]
    dob = {}
    for p in ac(y["players.csv.gz"]):                # güncel seçki: değer, kulüp ve fotoğraf buradan
        i = int(p["player_id"]); d = p["date_of_birth"][:10]; m = re.search(r"/header/\d+-([^?]+)", p["image_url"]); o = B.setdefault(i, [p["name"], "", d, p["country_of_citizenship"], p["city_of_birth"].strip(), tm.MEVKI.get(p["sub_position"], ""), p["foot"][:1], sayi(p["height_in_cm"]), "", "", "", 0, p["agent_name"], p["player_code"], ""])
        o[0], o[8] = p["name"], kl(p["current_club_name"]) or o[8]; o[11] = tm.bin_(p["market_value_in_eur"]) or o[11]; o[10] = m[1] if m else o[10]; o[9] = p["contract_expiration_date"][:10] or o[9]
        if p["last_season"] >= "2024" and d: dob[i] = d[:7].replace("-", "")     # bunların değer eğrisi tm/d-… dosyasında
    if len(B) < 60000 or len(P) < 60000: print("kariyer: az oyuncu geldi, eskisi kalıyor"); return
    bugun = time.strftime("%Y-%m-%d")
    for i, b in B.items():
        if g := [t for t in T.get(i, {}).values() if t[0] <= bugun]: b[8] = max(g)[2] or b[8]
    yaz = lambda f, o: f.write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), "utf-8")
    G = D.with_name("kariyer-yeni"); shutil.rmtree(G, ignore_errors=True); G.mkdir(parents=True); par = defaultdict(dict)
    for i, b in B.items():
        p = [[s, lig[l], kulup(takim.get(t), kisa.get(t)), *v] for (s, l, t), v in P.get(i, {}).items()]; p.sort(key=lambda x: (x[0], x[3]), reverse=True)
        kal = b[5] == "KL"; par[i % PARCA][i] = {"b": b, "d": dob.get(i, ""), "p": [x if kal else x[:9] for x in p], "r": sorted(T.get(i, {}).values(), reverse=True), "s": sorted(S.get(i, []), key=lambda x: x[2], reverse=True)}
    for n, o in par.items(): yaz(G / f"k-{n}.json", {"t": son, "z": f"{sakgun[:4]}-{sakgun[4:6]}-{sakgun[6:]}" if sakgun else "", "o": o})
    for on, l in dizin([[i, b[0], b[1] if re.search("[A-Za-z]", b[1]) else "", b[8], b[2][:4], b[10], b[11], sum(v[0] for v in P.get(i, {}).values())] for i, b in B.items()]).items(): yaz(G / f"a-{on}.json", l)
    yaz(G / "durum.json", {"s": SURUM, "z": int(time.time()), "i": imza}); shutil.rmtree(D, ignore_errors=True); G.rename(D)
    print("kariyer:", len(B), "oyuncu, maçlar", son, "gününe, sakatlıklar", sakgun, "gününe kadar")


def test():
    r = dict(player_id="8", season_name="23/24", competition_id="GB1", competition_name="Premier League", team_id="703", team_name="Forest", nb_on_pitch="29", goals="2.0", assists="2", yellow_cards="4", second_yellow_cards="0", direct_red_cards="0", minutes_played="899.0", goals_conceded="0", clean_sheets="0")
    P, l = performans([r, {**r, "season_name": "2021", "competition_id": "BRA1", "minutes_played": ""}], {(8, 2023, "GB1", 703): [29, 2, 2, 4, 0, 1790], (8, 2024, "GB1", 703): [14, 0, 0, 1, 0, 600], (8, 2022, "FIWC", 3439): [1, 0, 0, 0, 0, 9]}, {})
    assert P[8][("2023-24", "GB1", 703)][5] == 1790 and P[8][("2021", "BRA1", 703)][5] is None and ("2024-25", "GB1", 703) in P[8] and len(P[8]) == 3 and l["GB1"] == "Premier Lig"
    P, _ = performans([r], {}, {}); assert P[8][("2023-24", "GB1", 703)][5] == 1798
    t = dict(player_id="8", transfer_date="2023-01-16", from_team_id="1", to_team_id="2", from_team_name="Palmeiras", to_team_name="Forest", transfer_type="Transfer", value_at_transfer="25000000", transfer_fee="0")
    y = dict(player_id="8", transfer_date="2023-01-16", from_club_name="Palmeiras", to_club_name="Forest", transfer_fee="20000000", market_value_in_eur="")
    T = transferler([t, {**t, "transfer_date": "2018-08-01", "transfer_type": "Loan"}], [y, {**y, "transfer_date": "2026-07-01", "transfer_fee": ""}], {2: "Nottingham Forest", 1: "Sociedade Esportiva Palmeiras"}, {})[8]
    assert T["2023-01-16"][1:3] == ["Palmeiras", "Nottingham Forest"] and T["2023-01-16"][5] == 20000 and T["2018-08-01"][3] == "K" and T["2018-08-01"][5] == -1 and T["2026-07-01"][5] is None
    d = dizin([[8, "Danilo", "Danilo dos Santos de Oliveira", "Botafogo", "2001", "", 32000, 90], [9, "Danilo Ruiz", "", "X", "1990", "", 0, 3]]); assert [k[0] for k in d["dan"]] == [8, 9] and d["san"][0][0] == 8
    assert sakat("Hamstring injury") == "Arka adale sakatlığı" and sakat("Shin bruise") == "Kaval kemiği ezilmesi" and sakat("xyz") == "Sakatlık" and temiz("Danilo (808509)") == "Danilo" and sz(1999) == "1999-00" and yil("99/00") == 1999
    print("kariyer testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test() if sys.argv[1:] == ["test"] else main()
