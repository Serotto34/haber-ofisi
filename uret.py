"""Siteleri tarar, public/ klasörünü yazar. GitHub Actions çalıştırır.
Her bölüm denetçinin gözetiminde ayrı çalışır: biri bozulursa öbürleri ve sayfadaki son sağlam hali kalır, program hata koduyla çıkmaz."""
import base64, importlib, io, json, shutil, sys
from pathlib import Path
import denetci

sys.stdout.reconfigure(encoding="utf-8")
K = Path(__file__).parent
P = K / "public"
V = denetci.V
D = denetci.Denetci(); D.basla(); shutil.rmtree(P, ignore_errors=True)
BOLUM = ("mac", "yatay", "tm", "oyuncular", "kupa", "fotmob", "kariyer", "tara", "x", "transfer", "ucak")      # sıra önemli: x, transfer ve ucak taranan haberlerden beslenir
DENE = ("denetci", "tara", "x", "mac", "yatay", "transfer", "ucak")
for ad in DENE: D.calis("deneme: " + ad, lambda: importlib.import_module(ad).test())
for ad in BOLUM: D.calis(ad, lambda: importlib.import_module(ad).main())


def yayin():
    import gorsel
    from PIL import Image
    p = json.loads((V / "pano.json").read_text("utf-8"))
    if p["taranan"] < 100: raise RuntimeError("az haber geldi, eski sayfa kalıyor")
    shutil.rmtree(P, ignore_errors=True); shutil.copytree(K / "site", P)
    k = json.loads((K / "x/k.json").read_text("utf-8"))
    def kisi_foto(h):
        f = gorsel.DEPO / (h["kisi"][1] or "yok")
        if f.is_file(): k[h["kisi"][1]] = "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    for f in (K / "x").glob("x*.json"): shutil.copy(f, P / f.name)
    if (V / "x.json").exists() and (xv := json.loads((V / "x.json").read_text("utf-8")))["haberler"]:
        del xv["ham"]
        gorsel.paketle([{"id": h["id"], "g": h["gor"]} for h in xv["haberler"]], "x", 4)
        for i, h in enumerate(xv["haberler"]): h["pk"] = f"x{i // 10}" if h.pop("gor") else ""; h["tk"] = False; kisi_foto(h)
        for f in (V / "yayin").glob("x?.json"): shutil.copy(f, P / f.name)
        (P / "x.json").write_text(json.dumps(xv, ensure_ascii=False), "utf-8")
    gorsel.paketle([{"id": h["id"], "g": h["gor"]} for h in p["haberler"]], "h", 9)
    for f in (V / "yayin").glob("h?.json"): shutil.copy(f, P / f.name)
    if (V / "uzun.json").exists():
        u = json.loads((V / "uzun.json").read_text("utf-8"))
        (P / "uzun.json").write_text(json.dumps({"t": u["t"], "liste": u["liste"]}, ensure_ascii=False), "utf-8")
    for f in (V / "mac.json", V / "foto.json", V / "ad.json", V / "ucak.json", V / "transfer/transfer.json", *V.glob("lig-*.json")):
        if f.exists(): shutil.copy(f, P / f.name)
    for ad, isaret in (("tm", None), ("fotmob", "dizin.json"), ("kariyer", "durum.json"), ("kupa", "liste.json")):
        if (V / ad / isaret).exists() if isaret else importlib.import_module("tm").hazir(): shutil.copytree(V / ad, P / ad, ignore=shutil.ignore_patterns("durum.json", "*.gecici"))
    for i, h in enumerate(p["haberler"]):
        h["pk"] = f"h{i // 10}" if h.pop("gor") else ""
        if len(h["o"]) > 260: h["o"] = h["o"][:260].rsplit(" ", 1)[0] + "…"
        kisi_foto(h)
    (P / "k.json").write_text(json.dumps(k), "utf-8")
    (P / "haber.json").write_text(json.dumps(p, ensure_ascii=False), "utf-8")
    # paketlerdeki her görsel ayrı dosya olur: tam boy ve kartlar için 480 px'lik küçük boy
    (P / "g").mkdir()
    for f in [P / "k.json", *P.glob("h?.json"), *P.glob("x?.json")]:
        for i, v in json.loads(f.read_text("utf-8")).items():
            try:
                b = base64.b64decode(v.split(",", 1)[1]); im = Image.open(io.BytesIO(b)); im.load()
                if f.stem != "k": im.thumbnail((480, 480)); im.save(P / "g" / f"{i}-k.webp", quality=78)
                (P / "g" / (i.removesuffix(".webp") + ".webp")).write_bytes(b)
            except (OSError, ValueError) as e: D.not_al(f"görsel {i} açılmadı, atlandı")
    D.yayin(P)
    print("hazır:", len(p["haberler"]), "konu,", len(list((P / "g").iterdir())), "görsel")


if not D.calis("yayın", yayin): shutil.rmtree(P, ignore_errors=True)      # yarım sayfa yüklenmez, sitede son sağlam hali kalır
D.bitir(P)
