"""A folder of real files for the app: photos and graphics never trained on, each with 1 to 8 worse copies, always the user's case among them
(lossless original against its 10% JPG enlarged 10 times to BMP). python bench/picker/app_folder.py make FOLDER | scan FOLDER"""
import io, json, os, random, shutil, subprocess, sys, tempfile, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from PIL import Image, ImageFilter
D = Path(__file__).parent; sys.path[:0] = [str(D), str(D.parent), str(D.parents[1])]
import pillow_heif; pillow_heif.register_heif_opener()
L = Image.Resampling
def jpg(im, q, **o): f = io.BytesIO(); im.save(f, "JPEG", quality=q, **o); return Image.open(io.BytesIO(f.getvalue())).convert("RGB")
def size(im, k, how=L.LANCZOS): return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), how)
MAKE = {"your-case.bmp": lambda im, f: jpg(size(im, .1), 85).resize(im.size, L.BICUBIC).save(f), "your-case-bigger.bmp": lambda im, f: jpg(size(im, .1), 10).resize((im.width * 5 // 4, im.height * 5 // 4), L.BICUBIC).save(f), "half.jpg": lambda im, f: size(im, .5).save(f, quality=92), "third.png": lambda im, f: size(im, .33).save(f), "jpg75.jpg": lambda im, f: im.save(f, quality=75), "jpg30.jpg": lambda im, f: im.save(f, quality=30),
        "jpg25-as.png": lambda im, f: jpg(im, 25).save(f, compress_level=1), "jpg40-as-98.jpg": lambda im, f: jpg(im, 40).save(f, quality=98), "webp70.webp": lambda im, f: im.save(f, quality=70), "webp20-as.png": lambda im, f: (im.save(b := io.BytesIO(), "WEBP", quality=20), Image.open(b).convert("RGB").save(f, compress_level=1)), "avif40.avif": lambda im, f: im.save(f, quality=40, speed=8), "heic50.heic": lambda im, f: im.save(f, quality=50),
        "enlarged3.png": lambda im, f: size(im, 1 / 3).resize(im.size, L.LANCZOS).save(f, compress_level=1), "enlarged2-from-half.jpg": lambda im, f: size(size(im, .5), 3, L.BICUBIC).save(f, quality=95), "gif.gif": lambda im, f: im.quantize(256).save(f), "noise.png": None, "sharpened.jpg": lambda im, f: im.filter(ImageFilter.UnsharpMask(3, 200, 0)).save(f, quality=95), "blurred.png": lambda im, f: im.filter(ImageFilter.GaussianBlur(2.2)).save(f)}

def one(t):
    kind, src, n, names, out, ext = t; import damage, numpy as np
    if kind == "photo": im = Image.open(src).convert("RGB")
    elif kind == "svg": f = Path(tempfile.gettempdir()) / f"app-{n}.png"; subprocess.run(["resvg", "-w", "1600", src, str(f)], check=True, capture_output=True); a = Image.open(f).convert("RGBA"); im = Image.alpha_composite(Image.new("RGBA", a.size, "white"), a).convert("RGB"); f.unlink()
    else: im = damage.graphics.draw(*src)
    d = Path(out); o = f"{n:03} {kind} original.{ext}"; im.save(d / o, **({"lossless": True} if ext == "webp" else {"quality": 95, "subsampling": 0} if ext == "jpg" else {}))
    for k in names:
        f = d / f"{n:03} {kind} {k}"; damage.grain(im, 14, np.random.default_rng(n)).save(f, compress_level=1) if k == "noise.png" else MAKE[k](im, f)
    return len(names) + 1

if __name__ == "__main__":
    out = Path(sys.argv[2])
    if sys.argv[1] == "make":
        shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); r = random.Random(5); T = json.load(open("G:/ai-img-dedup-models/datasets/test.json")); pick = lambda k, n: [t[1] for t in T if t[0] == k][:n]; J = [("photo", p) for p in pick("png", 36)] + [("svg", p) for p in pick("svg", 8)] + [("drawn", (k, 990)) for k in ("logo", "icons", "chart", "text", "screen", "emoji")]
        plain = [k for k in MAKE if k.split(".")[0] not in ("noise", "sharpened", "blurred")]; jobs = []
        for n, (k, s) in enumerate(J): m = r.choice((1, 1, 2, 3, 4, 6, 8)); names = ["your-case.bmp"] if n % 2 == 0 else []; rest = [x for x in (MAKE if n % 3 == 0 else plain) if x not in names]; names += r.sample(rest, max(0, m - len(names))); jobs.append((k, s, n, names, str(out), "webp" if n % 2 == 0 else r.choice(("jpg", "png"))))
        with Pool(8) as pool: print(sum(pool.map(one, jobs, 1)), "files,", len(jobs), "pictures,", round(sum(f.stat().st_size for f in out.iterdir()) / 2**30, 1), "GB")
    else:
        os.environ["DEDUP_DATA"] = str(out.parent / f"{out.name}-db"); import app; app.make_db(); con = app.db(); size = Counter(f.name[:3] for f in out.iterdir() if f.is_file())
        for mlp in (False, True):
            app.save_settings({**app.DEFAULTS, "mlp": mlp}); app.job = {"stage": "list", "done": 0, "total": 0, "errors": [], "note": ""}; t = time.time(); app.scan(out, app.TYPES, True)
            if app.job["stage"] != "finished": sys.exit(str(app.job))
            g = app.group_list(con); C = Counter(); wrong = []; own = Counter()
            for x in g["groups"]:
                names = [g["images"][i]["rel"] for i in x["ids"]]; p = {n[:3] for n in names}; C["rows " + x["tab"]] += 1; C["different pictures in a row"] += len(p) > 1; best = next((n for n in names if "original" in n), None); C["copies in rows"] += len(names)
                if x["keep"]:
                    k = g["images"][x["keep"][0]]["rel"]; ok = k == best; C["pick " + ("right" if ok else "wrong" if best else "row without the original")] += 1; C[x["tab"] + (" right" if ok else " wrong" if best else "")] += 1
                    if any("your-case." in n for n in names) and best: own["right" if ok else "WRONG"] += 1
                    if best and not ok: wrong.append((x["tab"], round(x["sure"], 2), k, "of", len(names)))
                elif any("your-case." in n for n in names) and best and x["tab"] == "unsure": own["not picked"] += 1; wrong.append(("not picked", round(x["sure"], 2), names))
            print(f"\nMLP best pick {'ON' if mlp else 'OFF'}: {time.time() - t:.0f} s\n  ", dict(sorted(C.items())), "\n   your case:", dict(own)); [print("   ", w) for w in wrong[:12]]
