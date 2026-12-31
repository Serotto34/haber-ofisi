"""Denetçi: her turda taramayı kontrol eden, bozulanı kendi onaran görevli. Kurala göre çalışır, yapay zekâ kullanmaz.
1. Tur başında bozuk önbellek dosyasını bulur, son sağlam kopyayla değiştirir.
2. Her bölümü ayrı çalıştırır: hata olursa sağlam kopyaya dönüp yeniden dener, üç tur üst üste olmazsa o bölümü sıfırdan kurar.
3. Yayından önce sayfa verisini yoklar: eksik görseli ayıklar, bozuk dosyayı son sağlam yayındakiyle değiştirir.
Sonuç durum.json'a yazılır, sitede Ayarlar kutusunda görünür. `python denetci.py test` kendini dener."""
import json, os, shutil, sys, threading, time
from pathlib import Path

V = Path(__file__).parent / "veri"
DISI = {"gorsel", "yayin", "onizleme", "saglam", "karantina", "tm"}      # görseller ve hazır paketler: bozulursa silinir, yeniden iner
# üç tur üst üste bozulan bölümde kenara alınacak dosyalar. fotmob ve kariyer günlerce birikir, onlar silinmez
ONBELLEK = {"tara": ["pano.json", "makaleler.json"], "x": ["x.json"], "transfer": ["transfer"], "ucak": ["ucak.json"], "mac": ["mac.json"], "yatay": ["uzun.json"], "kupa": ["kupa"]}


def _yaz(self, metin, encoding=None, errors=None, newline=None):
    """Yarım dosya kalmasın: önce yan dosyaya yazılır, bitince yerine geçer."""
    g = self.with_name(f"{self.name}.{threading.get_ident()}.gecici")
    with open(g, "w", encoding=encoding, errors=errors, newline=newline) as f: n = f.write(metin)
    os.replace(g, self); return n


Path.write_text = _yaz      # bütün bölümler aynı yoldan yazar, tek yerde düzelir


def saglam_mi(f):
    try: json.loads(f.read_text("utf-8")); return True
    except (ValueError, OSError): return False


def _kopyalanir(b): return b.parts[0] not in DISI and (b.parts[0] != "kariyer" or b.name in ("durum.json", "dizin.json"))


class Denetci:
    def __init__(self, v=V, bekle=4):
        self.v, self.s, self.bekle, self.onarim, self.bolum = v, v / "saglam", bekle, [], {}
        v.mkdir(exist_ok=True)
        d = v / "denetci.json"; self.eski = json.loads(d.read_text("utf-8")) if d.exists() and saglam_mi(d) else {}

    def not_al(self, m): self.onarim.append(m); print("onarım:", m)

    def geri(self, f, neden):
        b = f.relative_to(self.v); k = self.s / b
        if k.exists() and saglam_mi(k): f.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(k, f); self.not_al(f"{b.as_posix()}: {neden}, son sağlam kopya geri kondu")
        else: f.unlink(missing_ok=True); self.not_al(f"{b.as_posix()}: {neden}, silindi, yeniden kurulacak")

    def basla(self):
        for f in self.v.rglob("*.gecici"): f.unlink(missing_ok=True)
        for f in self.v.rglob("*.json"):
            if f.relative_to(self.v).parts[0] not in ("saglam", "karantina") and not saglam_mi(f): self.geri(f, "dosya bozuk")
        for f in (self.v / "gorsel").glob("*.webp"):
            with open(f, "rb") as g: bas = g.read(12)
            if bas[:4] != b"RIFF" or bas[8:] != b"WEBP": f.unlink(); self.not_al(f"gorsel/{f.name}: bozuk görsel silindi")

    def calis(self, ad, is_):
        """Bölümü çalıştırır, True ya da False döner; hata dışarı sızmaz."""
        bas, onceki = time.time(), self.eski.get("bolum", {}).get(ad, {}).get("ust", 0); hata = ""
        for deneme in (0, 1):
            t = time.time()
            try: is_(); break
            except (Exception, SystemExit) as x: hata = f"{type(x).__name__}: {x}"[:160]; print(ad, "hata:", hata)
            if deneme:
                self.eskiye(ad, t, "bölüm hata verdi"); self.bolum[ad] = {"ok": False, "hata": hata, "ust": onceki + 1, "sn": round(time.time() - bas)}; return False
            if onceki >= 2 and ad in ONBELLEK: self.karantina(ad)
            else: self.eskiye(ad, t, "bölüm hata verdi")
            time.sleep(self.bekle)
        if hata: self.not_al(f"{ad}: ikinci denemede düzeldi ({hata})")
        self.bolum[ad] = {"ok": True, "ust": 0, "sn": round(time.time() - bas)}; return True

    def eskiye(self, ad, t, neden):
        """Bu bölümün yarım bıraktığı dosyalar son sağlam haline döner."""
        for a in ONBELLEK.get(ad, []):
            for f in ([self.v / a] if a.endswith(".json") else (self.v / a).rglob("*.json")):
                if (self.s / f.relative_to(self.v)).exists() and (not f.exists() or f.stat().st_mtime >= t - 1): self.geri(f, neden)

    def karantina(self, ad):
        q = self.v / "karantina" / ad; shutil.rmtree(q, ignore_errors=True); q.mkdir(parents=True)      # yalnız son bozuk hali incelemek için kalır
        for a in ONBELLEK[ad]:
            for k in (self.v / a, self.s / a):
                if k.exists(): shutil.move(k, q / (("saglam-" if self.s in k.parents else "") + Path(a).name))
        self.not_al(f"{ad}: üç tur üst üste hata verdi, önbelleği kenara alındı ve sıfırdan kuruldu")

    def yayin(self, p):
        """Yayın klasörü: bozuk json ya son yayındaki sağlam haline döner ya çıkar; dosyası olmayan görsel haberden ayıklanır."""
        y = self.s / "_yayin"; y.mkdir(parents=True, exist_ok=True)
        for f in p.glob("*.json"):
            if saglam_mi(f): continue
            if (k := y / f.name).exists(): shutil.copy2(k, f); self.not_al(f"yayın/{f.name}: bozuktu, önceki yayındaki hali kondu")
            else: f.unlink(); self.not_al(f"yayın/{f.name}: bozuktu, çıkarıldı")
        for ad in ("haber.json", "x.json"):
            f = p / ad
            if not f.exists(): continue
            d = json.loads(f.read_text("utf-8")); n = 0
            for h in d.get("haberler", []):
                if h.get("pk") and not (p / "g" / f"{h['id']}.webp").exists(): h["pk"] = ""; n += 1
                if (h.get("kisi") or ["", ""])[1] and not (p / "g" / f"{h['kisi'][1].removesuffix('.webp')}.webp").exists(): h["kisi"] = [h["kisi"][0], ""]; n += 1
            if n: f.write_text(json.dumps(d, ensure_ascii=False), "utf-8"); self.not_al(f"yayın/{ad}: dosyası olmayan {n} görsel ayıklandı")
        for f in p.glob("*.json"): shutil.copy2(f, y / f.name)

    def bitir(self, p=None):
        """Sağlam kopyaları tazeler, durumu yazar."""
        bozuk = {a for ad, b in self.bolum.items() if not b["ok"] for a in ONBELLEK.get(ad, [])}
        for f in self.v.rglob("*.json"):
            b = f.relative_to(self.v); k = self.s / b
            if not _kopyalanir(b) or b.name == "denetci.json" or b.parts[0] in bozuk or (k.exists() and k.stat().st_mtime >= f.stat().st_mtime): continue
            if saglam_mi(f): k.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, k)
        t = int(time.time()); gec = [{"t": t, "m": m} for m in self.onarim[:20]] + [g for g in self.eski.get("gecmis", []) if t - g["t"] < 7 * 86400]
        d = {"t": t, "ok": all(b["ok"] for b in self.bolum.values()), "bolum": self.bolum, "gecmis": gec[:40]}
        (self.v / "denetci.json").write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        if p and p.exists(): (p / "durum.json").write_text(json.dumps(d, ensure_ascii=False), "utf-8")
        print("denetçi:", "sorun yok" if d["ok"] else "sorunlu bölüm: " + ", ".join(a for a, b in self.bolum.items() if not b["ok"]), f"({len(self.onarim)} onarım)")
        return d


def test():
    import tempfile
    def patla(): raise RuntimeError("deneme")
    with tempfile.TemporaryDirectory() as k:
        v = Path(k) / "veri"; yeni = lambda: Denetci(v, 0); oku = lambda f: json.loads((v / f).read_text("utf-8"))
        a = yeni(); a.basla(); assert a.calis("mac", lambda: (v / "mac.json").write_text('{"n":1}', "utf-8")) and a.bitir()["ok"]
        (v / "mac.json").write_text('{"n":', "utf-8"); (v / "lig-a.json").write_text("", "utf-8"); (v / "gorsel").mkdir(); (v / "gorsel/a.webp").write_bytes(b"bozuk")
        a = yeni(); a.basla(); assert oku("mac.json") == {"n": 1} and not (v / "lig-a.json").exists() and not (v / "gorsel/a.webp").exists() and len(a.onarim) == 3
        # yarım bırakıp çöken bölüm: dosyası eski haline döner, öbür bölümler etkilenmez
        def yarim(): (v / "mac.json").write_text('{"n":9}', "utf-8"); sys.exit("yarım")
        assert not a.calis("mac", yarim) and oku("mac.json") == {"n": 1} and a.calis("x", lambda: None) and not a.bitir()["ok"]
        # geçici hata ikinci denemede düzelir
        say = []; a = yeni(); assert a.calis("yatay", lambda: say.append(1) or (len(say) == 1 and patla())) and len(say) == 2; a.calis("mac", yarim); a.bitir()
        # önbelleğin içeriği bozuksa (json sağlam): üçüncü turda kenara alınır ve bölüm kendi kendine düzelir
        def zehir():
            if (v / "mac.json").exists(): patla()
            (v / "mac.json").write_text('{"n":2}', "utf-8")
        a = yeni(); assert a.calis("mac", zehir) and oku("mac.json") == {"n": 2} and a.bitir()["ok"] and (v / "karantina/mac/mac.json").exists()
        p = Path(k) / "public"; (p / "g").mkdir(parents=True); (p / "g/b.webp").write_bytes(b"1")
        (p / "haber.json").write_text(json.dumps({"haberler": [{"id": "a", "pk": "h0", "kisi": ["K", "yok.webp"]}, {"id": "b", "pk": "h0", "kisi": ["", ""]}]}), "utf-8"); (p / "mac.json").write_text("[1]", "utf-8")
        a = yeni(); a.yayin(p); h = json.loads((p / "haber.json").read_text("utf-8"))["haberler"]; assert [x["pk"] for x in h] == ["", "h0"] and h[0]["kisi"] == ["K", ""]
        (p / "mac.json").write_text("[1", "utf-8"); a.yayin(p); assert json.loads((p / "mac.json").read_text("utf-8")) == [1]
    print("denetçi testi tamam")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); test()
