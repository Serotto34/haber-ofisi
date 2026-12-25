"""Türkiye Kupası: ESPN'de yok, TFF'nin fikstür ve maç sayfalarından okunur. veri/kupa/liste.json ve maç başına kNNN.json yazar.
Maç dosyası ESPN özetiyle aynı biçimdedir, takip.html ikisini de aynı ekranda gösterir. `python kupa.py test` kendini dener."""
import collections, html, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
import requests
import tm

D = Path(__file__).parent / "veri" / "kupa"
U = "https://www.tff.org/default.aspx?pageID="
SURUM = 4                                      # biçim değişince artır: maç dosyaları yeniden yazılır
TSI = timezone(timedelta(hours=3))
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
# TFF kulüp no: (ESPN takım no, ad). Arma ve takım sayfası ESPN numarasıyla açılır
KULUP = {"3604": ("432", "Galatasaray"), "3592": ("436", "Fenerbahçe"), "3590": ("1895", "Beşiktaş"), "3596": ("997", "Trabzonspor"),
         "3665": ("7914", "Başakşehir"), "3600": ("7648", "Konyaspor"), "39": ("6870", "Kasımpaşa"), "3678": ("132335", "Amed SFK"),
         "3606": ("996", "Gençlerbirliği"), "3597": ("11429", "Samsunspor"), "4123": ("19267", "Erzurumspor"), "3631": ("7656", "Rizespor"),
         "51": ("9078", "Alanyaspor"), "3672": ("20070", "Gaziantep FK"), "132": ("995", "Kocaelispor"), "3688": ("789", "Göztepe"), "3199": ("132334", "Çorum FK")}
AD = {"3661": "Ümraniyespor", "4844": "Yeşilyurtspor", "9498": "Adana 01 FK", "2035": "Erzincanspor", "74": "Sivasspor", "3611": "Fatih Karagümrük",
      "2375": "1461 Trabzon", "6": "Keçiörengücü", "8486": "Gemlik Sümerbey", "31": "Şanlıurfaspor", "2861": "Manisa FK", "1484": "Isparta 32 Spor",
      "9908": "Kahramanmaraş İstiklal", "3602": "Sarıyer", "964": "Esenler Erokspor", "3623": "Pendikspor", "4152": "Eskişehir Anadolu", "4258": "İskenderunspor", "4517": "Karaköprü Belediyespor", "10337": "Mazıdağı Fosfatspor", "98": "Düzcespor", "3641": "Erbaaspor", "37": "Elazığspor",
      "2020": "Vanspor", "3595": "Ankaragücü", "4342": "Kastamonuspor", "746": "Gebzespor", "131": "İnegölspor", "72": "Kayserispor", "9387": "Iğdır FK", "3095": "Gaziemir GOG",
      "6039": "Arnavutköy Belediyesi", "4398": "Erciyes 38", "8742": "Adana Adaletgücü", "4491": "Kartal Bulvarspor", "3690": "Karadeniz Ereğli", "4499": "Kırşehir FSK", "3051": "Osmaniyespor", "8722": "Muşspor", "10300": "Sebatspor", "130": "Bandırmaspor"}
KISA = {"FK", "SK", "FC", "BB", "GSK"}


def sade(s): return s.replace("İ", "i").replace("I", "i").lower().replace("ı", "i").translate(str.maketrans("çğöşüâîû", "cgosuaiu"))


def baslik(s, soz={}, tr=False):
    """BÜYÜK HARFLİ adı düzeltir. TFF 'I' harfini hem I hem İ yerine yazıyor: önce bilinen oyuncu adlarına bakılır"""
    tr = tr or bool(re.search("[İŞĞ]", s))
    def k(m):
        w = m[0]
        if w in KISA: return w
        if "I" in w and (b := soz.get(sade(w))): return b
        w = w.replace("İ", "i").replace("I", "ı" if tr else "i").lower()
        return ("İ" if w[0] == "i" and tr else w[0].upper()) + w[1:]
    return re.sub(r"[^\W\d_]+", k, re.sub(r"\s+", " ", s).strip())


def kulup(no, ad):
    if no in KULUP: return KULUP[no]
    a = re.sub(r"\b(A\.Ş\.?|KULÜBÜ|SPORTİF FAALİYETLER|FAALİYETLERİ|YATIRIMLARI|FUTBOL)(?!\w)", " ", ad)
    a = re.sub(r"(SPOR)(\s+SPOR)+\b", r"\1", re.sub(r"\s+", " ", a))
    return "k" + no, AD.get(no) or baslik(a, tr=True)


def al(u):
    r = requests.get(u, timeout=25); r.raise_for_status()
    return r.content.decode("cp1254", "replace")


def tarih(s):
    g, ay, y, sa = s.split()
    return int(datetime(int(y), AYLAR.index(ay) + 1, int(g), *map(int, sa.split(":")), tzinfo=TSI).timestamp())


def durum(t, skor, simdi):
    """[ESPN durumu, yazı]. TFF 'oynanıyor' demiyor: başlama saatinden sonraki iki saat canlı sayılır"""
    if skor: return ["canli", "Oynanıyor"] if t <= simdi < t + 7200 else ["son", "MS"]
    return ["once", ""] if simdi < t + 10800 else ["yok", "Sonuç yok"]


def liste(s, simdi):
    m, tur = [], ""
    for r in re.split(r'(?=<span id="[^"]*lbl(?:Grup|Tarih)">)', s)[1:]:
        if g := re.match(r'<span id="[^"]*lblGrup">([^<]*)', r):
            tur = re.sub(r"\.(?=\w)", ". ", html.unescape(g[1]).replace("Maçları", "").strip()) or tur; continue
        x = re.search(r'lblTarih">([^<]*)<.*?kulupID=(\d+)">([^<]*)<.*?macId=(\d+)"[^>]*>([^<]*)<.*?kulupID=(\d+)">([^<]*)<', r, re.S)
        if not x: continue
        try: t = tarih(x[1])
        except ValueError: continue            # günü belli olmayan eşleşme
        k = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", x[5]); a, b = kulup(x[2], html.unescape(x[3])), kulup(x[6], html.unescape(x[7]))
        m.append({"id": "k" + x[4], "t": t, "tur": tur, "d": durum(t, k, simdi), "ev": {"id": a[0], "ad": a[1], "s": int(k[1]) if k else 0},
                  "dep": {"id": b[0], "ad": b[1], "s": int(k[2]) if k else 0}})
    m.sort(key=lambda x: x["t"])
    for x in m:                                # berabere biten maçta turu geçeni sonraki maçı gösterir
        if x["d"][0] == "son" and x["ev"]["s"] == x["dep"]["s"]:
            g = [k["id"] for k in (x["ev"], x["dep"]) if any(y["t"] > x["t"] and k["id"] in (y["ev"]["id"], y["dep"]["id"]) for y in m)]
            if len(g) == 1: x["gec"] = g[0]
    return m


def foto_bul(ad, kulup_ad, buyuk, dizin):
    """TFF oyuncusunun Transfermarkt fotoğrafı. TFF doğum günü yazmıyor: kulüp de tutmalı, ya da Süper Lig takımında o adı taşıyan tek kişi olmalı"""
    k = tm.kelime(ad); l = {p[0]: p for w in k for p in dizin.get(w, []) if len(tm.kelime(p[1])) > 1 and tm.kelime(p[1]) <= k}.values()
    ayni = [p for p in l if tm.kelime(p[13] or "") & tm.kelime(kulup_ad)]
    p = ayni[0] if len(ayni) == 1 else next(iter(l)) if buyuk and len(l) == 1 else None
    return f"{p[0]}-{p[10]}" if p and p[10] else ""


def ozet(s, m, soz, dizin={}):
    ev, dep = m["ev"], m["dep"]
    ic = lambda no, ad: [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(rf'grdTakim{no}_{ad}"[^>]*>(.*?)</(?:a|span)>', s, re.S)]
    dk = lambda x: (re.search(r"\d+(?:\+\d+)?", x) or [""])[0]
    olay, kadro = [], []
    def ekle(tur, d, tk, *kisi, **ek):
        olay.append({"type": {"text": tur}, "clock": {"displayValue": d + "'"}, "team": {"id": tk}, "participants": [{"athlete": {"displayName": k}} for k in kisi], **ek})
    for no, k, r in ((1, ev, dep), (2, dep, ev)):
        ad = lambda x: baslik(x, soz)
        gol, kart = collections.Counter(), {}
        for x in ic(no, r"rptGoller_ctl\d+_lblGol"):
            g = re.fullmatch(r"(.*),\s*([\d+]+)\.?\s*dk\s*\((\w)\)", x, re.S)
            if not g: continue
            a = ad(g[1])
            if g[3] == "S": continue
            if g[3] != "K": gol[a] += 1
            ekle({"K": "Own Goal", "P": "Penalty - Scored"}.get(g[3], "Goal"), g[2], (r if g[3] == "K" else k)["id"], a, scoringPlay=True, ownGoal=g[3] == "K", penaltyKick=g[3] == "P", athletesInvolved=[{"displayName": a}])
        for ikon, a, d in re.findall(rf'grdTakim{no}_rptKartlar_ctl\d+_k" src="[^"]*icon\.(\w+)\.gif".*?_lblKart"[^>]*>([^<]*)<.*?_d">([^<]*)<', s, re.S):
            a, kir = ad(html.unescape(a)), "kirmizi" in ikon
            kart[a] = "redCards" if kir else kart.get(a, "yellowCards"); ekle("Red Card" if kir else "Yellow Card", dk(d), k["id"], a, redCard=kir)
        gir, cik = ({ad(a): dk(d) for a, d in zip(ic(no, rf"rpt{b}_ctl\d+_lbl{c}"), ic(no, rf"rpt{b}_ctl\d+_{e}"))} for b, c, e in (("Girenler", "Giren", "og"), ("Cikanlar", "Cikan", "oc")))
        for d in sorted({*gir.values(), *cik.values()}):   # TFF kimin kimin yerine girdiğini yazmıyor: aynı dakikadakiler birlikte gösterilir
            ekle("Substitution", d, k["id"], ", ".join(a for a in gir if gir[a] == d), ", ".join(a for a in cik if cik[a] == d))
        oy = []
        for b in ("Kadrolar", "Yedekler"):
            for n, a in zip(ic(no, rf"rpt{b}_ctl\d+_formaNo"), ic(no, rf"rpt{b}_ctl\d+_lnkOyuncu")):
                a = ad(a); d = gir.get(a) or cik.get(a)
                oy.append({"starter": b == "Kadrolar", "subbedIn": a in gir, "jersey": n.strip("."), "athlete": {"id": f"k{no}-{len(oy)}", "displayName": a, "shortName": a.split()[-1], "f": foto_bul(a, k["ad"], k["id"][0] != "k", dizin)},
                           "stats": [{"name": "totalGoals", "value": gol[a]}] + ([{"name": kart[a], "value": 1}] if a in kart else []), "plays": [{"substitution": True, "clock": {"displayValue": d + "'"}}] if d else []})
        kadro.append({"homeAway": "home" if no == 1 else "away", "team": {"id": k["id"], "displayName": k["ad"]}, "hoca": ad((ic(no, r"rptTeknikKadro_ctl\d+_lnkTeknikSorumlu") or [""])[0]), "roster": oy})
    sira = lambda o: [int(x) for x in (o["clock"]["displayValue"].strip("'") or "0").split("+")]
    olay.sort(key=sira)
    for o in olay:
        if o["type"]["text"] in ("Goal", "Own Goal", "Penalty - Scored") or o.get("redCard"): o["participants"][0]["athlete"]["shortName"] = o["participants"][0]["athlete"]["displayName"].split()[-1]
    stat = re.search(r'_lnkStad"[^>]*>([^<]*)<', s); hak = re.search(r'_lnkHakem"[^>]*>([^<(]*)\(Hakem\)', s)
    return {"rosters": kadro if any(k["roster"] for k in kadro) else [], "keyEvents": olay, "stat": baslik(html.unescape(stat[1]).split(" - ")[0]) if stat else "", "hakem": baslik(html.unescape(hak[1]), soz) if hak else ""}


def uzat(m, olay):
    """Listedeki skor 90 dakikanın skoru. Uzatmada gol varsa sonuç gollerden sayılır"""
    g = [sum(1 for o in olay if o.get("scoringPlay") and o["team"]["id"] == k["id"]) for k in (m["ev"], m["dep"])]
    if m["d"][0] == "son" and sum(g) > m["ev"]["s"] + m["dep"]["s"] and any(o.get("scoringPlay") and int(re.match(r"\d*", o["clock"]["displayValue"])[0] or 0) > 90 for o in olay):
        m["ev"]["s"], m["dep"]["s"] = g; m["d"] = ["son", "Uz."]
        if g[0] != g[1]: m.pop("gec", None)


def tamam(e, m):
    """Kadro ve skordaki bütün goller girilmiş mi"""
    return bool(e["rosters"] and e["keyEvents"]) and sum(1 for o in e["keyEvents"] if o.get("scoringPlay")) >= m["ev"]["s"] + m["dep"]["s"]


def sozluk():
    """Oyuncu adlarındaki kelimelerin doğru yazılışı (yilmaz -> Yılmaz, diogo -> Diogo) ve kelimeden oyuncuya dizin"""
    c = collections.defaultdict(collections.Counter); dizin = collections.defaultdict(list)
    for f in (D.parent / "tm").glob("d-*.json"):
        for o in json.loads(f.read_text("utf-8"))["o"]:
            for w in re.findall(r"[^\W\d_]+", o[1]): c[sade(w)][w] += 1
            for w in tm.kelime(o[1]): dizin[w].append(o)
    # veri setinde bazı Türk adları "Firat" diye geçiyor: ı'lı yazılış varsa o doğrudur
    return {k: next((w for w, _ in v.most_common() if "ı" in w), v.most_common(1)[0][0]) for k, v in c.items()} | {"firat": "Fırat", "tatli": "Tatlı"}, dizin


def main():
    D.mkdir(parents=True, exist_ok=True); f = D / "liste.json"; simdi = time.time()
    eski = json.loads(f.read_text("utf-8")) if f.exists() else {"t": 0, "m": [], "surum": 0}
    yakin = any(-3600 < simdi - m["t"] < 4 * 3600 for m in eski["m"])
    bekleyen = lambda m: m["d"][0] in ("canli", "son") and not (D / f"{m['id']}.json").exists()
    if eski["surum"] == SURUM and simdi - eski["t"] < (600 if yakin else 3 * 3600) and not eski.get("eksik") and not any(map(bekleyen, eski["m"])): return print("kupa taze")
    ml = liste(al(U + "598"), simdi)
    if len(ml) < 10: return print("kupa sayfası okunamadı, eski liste kalıyor")
    biten = lambda l: sum(m["d"][0] in ("canli", "son") for m in l)
    # TFF ara sıra sayfayı skorsuz gönderiyor: bilinen sonuçlar silinmez
    if biten(ml) < biten(eski["m"]) or len(ml) > 40 and not biten(ml): return print("kupa sayfası skorsuz geldi, eski liste kalıyor")
    oku, soz, dizin = [], None, None
    # önce yeniler; biten maç bir kez, son 6 saatteki maç her turda, yaklaşan maçın kadrosu son bir saatte okunur.
    # TFF bazı maçların kadrosunu ya da gollerini günler sonra giriyor: eksik kalan maç iki hafta boyunca 3 saatte bir yeniden denenir
    for m in sorted(ml, key=lambda m: -m["t"]):
        y = D / f"{m['id']}.json"; fark = simdi - m["t"]
        if m["d"][0] == "yok" or fark < -3600: continue
        if y.exists() and fark > 6 * 3600:
            e = json.loads(y.read_text("utf-8"))
            if e["surum"] == SURUM and e["alindi"] > m["t"] + 6 * 3600 and (tamam(e, m) or fark > 14 * 86400 or simdi - e["alindi"] < 3 * 3600): continue
        oku.append(m)
    def cek(m):
        try:
            (D / f"{m['id']}.json").write_text(json.dumps({"surum": SURUM, "alindi": int(simdi), **ozet(al(f"{U}29&macId={m['id'][1:]}"), m, soz, dizin)}, ensure_ascii=False, separators=(",", ":")), "utf-8")
        except Exception as x: print("kupa maçı alınamadı:", m["id"], repr(x)[:90])
    if oku[:45]:
        soz, dizin = sozluk()
        with ThreadPoolExecutor(4) as p: list(p.map(cek, oku[:45]))
    gol = collections.Counter(); tk = {}; mac = collections.Counter()
    for m in ml:
        if m["d"][0] not in ("canli", "son") or not (y := D / f"{m['id']}.json").exists(): continue
        e = json.loads(y.read_text("utf-8")); uzat(m, e["keyEvents"])
        for r in e["rosters"]:
            for o in r["roster"]:
                k = (o["athlete"]["displayName"], r["team"]["id"])
                if o["starter"] or o["subbedIn"]: mac[k] += 1
                if g := o["stats"][0]["value"]: gol[k] += g; tk[k] = r["team"]["displayName"]
    kral = [[k[0], k[1], tk[k], mac[k], g] for k, g in sorted(gol.items(), key=lambda x: (-x[1], mac[x[0]], x[0][0]))[:30]]
    f.write_text(json.dumps({"t": int(simdi), "surum": SURUM, "eksik": len(oku) > 45, "m": ml, "gol": kral}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("kupa:", len(ml), "maç,", len(oku[:45]), "maç sayfası okundu")


def test():
    s = {"yilmaz": "Yılmaz", "diogo": "Diogo"}
    assert baslik("BARIŞ ALPER YILMAZ", s) == "Barış Alper Yılmaz" and baslik("DIOGO  GONÇALVES", s) == "Diogo Gonçalves" and baslik("İLHAN IŞIK") == "İlhan Işık" and baslik("CLAUDIO WINCK") == "Claudio Winck"
    assert tarih("22 Aralık 2026 14:30") == 1797939000
    assert durum(1000, True, 2000)[0] == "canli" and durum(1000, True, 9000)[0] == "son" and durum(1000, None, 900)[0] == "once" and durum(1000, None, 99999)[0] == "yok"
    r = lambda t, a, i, k, b: f'<span id="x_lblTarih">{t}</span><a href="?kulupID={a}">A SPOR</a><a href="?macId={i}">{k}</a><a href="?kulupID={b}">B SPOR</a>'
    m = liste('<span id="x_lblGrup">2.Tur Maçları</span>' + r("5 Ekim 2026 20:00", 1, 11, "-", 3) + '<span id="x_lblGrup">1.Tur Maçları</span>' + r("1 Ekim 2026 20:00", 1, 10, "1-1", 2), tarih("3 Ekim 2026 12:00"))
    assert [x["tur"] for x in m] == ["1. Tur", "2. Tur"] and m[0]["gec"] == "k1" and m[1]["d"][0] == "once"
    o = ozet('<a id="grdTakim1_rptKadrolar_ctl01_formaNo">9.</a><a id="grdTakim1_rptKadrolar_ctl01_lnkOyuncu">ALİ CAN</a><span id="grdTakim1_rptGoller_ctl01_lblGol">ALİ CAN,90+2.dk (F)</span><span id="grdTakim1_rptGoller_ctl02_lblGol">ALİ CAN,7.dk (K)</span>', m[0], {})
    assert [(e["team"]["id"], e["clock"]["displayValue"]) for e in o["keyEvents"]] == [("k2", "7'"), ("k1", "90+2'")] and o["rosters"][0]["roster"][0]["stats"][0]["value"] == 1
    u = {"d": ["son", "MS"], "ev": {"id": "a", "s": 1}, "dep": {"id": "b", "s": 1}}; gl = lambda t, d: {"scoringPlay": True, "team": {"id": t}, "clock": {"displayValue": d + "'"}}
    uzat(u, [gl("a", "5"), gl("b", "90+2")]); assert u["d"][1] == "MS"
    uzat(u, [gl("a", "5"), gl("b", "80"), gl("b", "104")]); assert (u["ev"]["s"], u["dep"]["s"], u["d"][1]) == (1, 2, "Uz.")
    m1 = {"ev": {"s": 1}, "dep": {"s": 0}}; assert tamam({"rosters": [1], "keyEvents": [gl("a", "5")]}, m1) and not tamam({"rosters": [1], "keyEvents": []}, m1) and not tamam({"rosters": [], "keyEvents": [gl("a", "5")]}, m1)
    p = [7, "Ali Can", *[0] * 8, "9.jpg", 0, 0, "Göztepe"]; dz = {"ali": [p], "can": [p]}
    assert foto_bul("Ali Veli Can", "Göztepe", False, dz) == "7-9.jpg" and foto_bul("Ali Can", "Boluspor", False, dz) == "" and foto_bul("Ali Can", "Trabzonspor", True, dz) == "7-9.jpg" and foto_bul("Ali Veli", "Göztepe", True, dz) == ""
    print("kupa testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    test() if "test" in sys.argv else main()
