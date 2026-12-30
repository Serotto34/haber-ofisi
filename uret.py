"""Siteleri tarar, public/ klasörünü yazar. GitHub Actions çalıştırır."""
import base64, io, json, shutil, sys
from pathlib import Path
from PIL import Image
import fotmob, gorsel, kariyer, kupa, mac, oyuncular, tara, tm, transfer, yatay
import x as xm

sys.stdout.reconfigure(encoding="utf-8")
K = Path(__file__).parent
P = K / "public"
for m in (mac, yatay, tm, oyuncular, kupa, fotmob, kariyer):    # yan bölümler bozulursa haberler yine çıksın
    try: m.main()
    except Exception as x: print(m.__name__, "hata:", repr(x)[:200])
tara.main()
try: transfer.main()                            # söylentiler az önce taranan haberlerden çıkar
except Exception as x: print("transfer hata:", repr(x)[:200])
p = json.loads((tara.VERI / "pano.json").read_text("utf-8"))
if p["taranan"] < 100: sys.exit("az haber geldi, eski sayfa kalsın")
shutil.rmtree(P, ignore_errors=True); shutil.copytree(K / "site", P)
for f in (K / "x").glob("x*.json"): shutil.copy(f, P / f.name)
k = json.loads((K / "x/k.json").read_text("utf-8"))
def kisi_foto(h):
    if h["kisi"][1]: k[h["kisi"][1]] = "data:image/webp;base64," + base64.b64encode((gorsel.DEPO / h["kisi"][1]).read_bytes()).decode()
try:                                           # X masası bozulursa son hali kalsın
    xm.main(); xv = json.loads(xm.CIKTI.read_text("utf-8")); del xv["ham"]
    if xv["haberler"]:
        gorsel.paketle([{"id": h["id"], "g": h["gor"]} for h in xv["haberler"]], "x", 4)
        for i, h in enumerate(xv["haberler"]): h["pk"] = f"x{i // 10}" if h.pop("gor") else ""; h["tk"] = False; kisi_foto(h)
        for f in (tara.VERI / "yayin").glob("x?.json"): shutil.copy(f, P / f.name)
        (P / "x.json").write_text(json.dumps(xv, ensure_ascii=False), "utf-8")
except Exception as e: print("x hata:", repr(e)[:200])
gorsel.paketle([{"id": h["id"], "g": h["gor"]} for h in p["haberler"]], "h", 9)
for f in (tara.VERI / "yayin").glob("h?.json"): shutil.copy(f, P / f.name)
if (tara.VERI / "mac.json").exists(): shutil.copy(tara.VERI / "mac.json", P / "mac.json")
if (tara.VERI / "uzun.json").exists():
    u = json.loads((tara.VERI / "uzun.json").read_text("utf-8"))
    (P / "uzun.json").write_text(json.dumps({"t": u["t"], "liste": u["liste"]}, ensure_ascii=False), "utf-8")
for f in tara.VERI.glob("lig-*.json"): shutil.copy(f, P / f.name)
if tm.hazir(): shutil.copytree(tm.D, P / "tm")
if (tara.VERI / "foto.json").exists(): shutil.copy(tara.VERI / "foto.json", P / "foto.json")
if (tara.VERI / "ad.json").exists(): shutil.copy(tara.VERI / "ad.json", P / "ad.json")
if (fotmob.D / "dizin.json").exists(): shutil.copytree(fotmob.D, P / "fotmob", ignore=shutil.ignore_patterns("durum.json"))
if (kariyer.D / "durum.json").exists(): shutil.copytree(kariyer.D, P / "kariyer", ignore=shutil.ignore_patterns("durum.json"))
if (transfer.D / "transfer.json").exists(): shutil.copy(transfer.D / "transfer.json", P / "transfer.json")
if (kupa.D / "liste.json").exists(): shutil.copytree(kupa.D, P / "kupa")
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
        b = base64.b64decode(v.split(",", 1)[1]); (P / "g" / (i.removesuffix(".webp") + ".webp")).write_bytes(b)
        if f.stem != "k":
            im = Image.open(io.BytesIO(b)); im.thumbnail((480, 480)); im.save(P / "g" / f"{i}-k.webp", quality=78)
print("hazır:", len(p["haberler"]), "konu,", len(list((P / "g").iterdir())), "görsel")
