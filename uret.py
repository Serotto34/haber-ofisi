"""Siteleri tarar, public/ klasörünü yazar. GitHub Actions çalıştırır."""
import base64, json, shutil, sys
from pathlib import Path
import gorsel, mac, oyuncular, tara, yatay

sys.stdout.reconfigure(encoding="utf-8")
K = Path(__file__).parent
P = K / "public"
for m in (mac, yatay, oyuncular):              # yan bölümler bozulursa haberler yine çıksın
    try: m.main()
    except Exception as x: print(m.__name__, "hata:", repr(x)[:200])
tara.main(); gorsel.temizle()
p = json.loads((tara.VERI / "pano.json").read_text("utf-8"))
if p["taranan"] < 100: sys.exit("az haber geldi, eski sayfa kalsın")
shutil.rmtree(P, ignore_errors=True); shutil.copytree(K / "site", P)
for f in (K / "x").glob("*.json"): shutil.copy(f, P / f.name)
gorsel.paketle([{"id": h["id"], "g": h["gor"]} for h in p["haberler"]], "h", 9)
for f in (tara.VERI / "yayin").glob("h?.json"): shutil.copy(f, P / f.name)
if (tara.VERI / "mac.json").exists(): shutil.copy(tara.VERI / "mac.json", P / "mac.json")
if (tara.VERI / "uzun.json").exists():
    u = json.loads((tara.VERI / "uzun.json").read_text("utf-8"))
    (P / "uzun.json").write_text(json.dumps({"t": u["t"], "liste": u["liste"]}, ensure_ascii=False), "utf-8")
for f in tara.VERI.glob("lig-*.json"): shutil.copy(f, P / f.name)
k = json.loads((K / "x/k.json").read_text("utf-8"))
for i, h in enumerate(p["haberler"]):
    h["pk"] = f"h{i // 10}" if h.pop("gor") else ""
    if len(h["o"]) > 260: h["o"] = h["o"][:260].rsplit(" ", 1)[0] + "…"
    if h["kisi"][1]: k[h["kisi"][1]] = "data:image/webp;base64," + base64.b64encode((gorsel.DEPO / h["kisi"][1]).read_bytes()).decode()
(P / "k.json").write_text(json.dumps(k), "utf-8")
(P / "haber.json").write_text(json.dumps(p, ensure_ascii=False), "utf-8")
print("hazır:", len(p["haberler"]), "konu")
