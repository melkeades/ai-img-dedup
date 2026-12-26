"""The two limits found after test 2, on pictures and damage not used before. Fixed before the first run:
decide only if one file is remade from the other to within 12.5 levels, the reverse is at least 1.5 times worse,
1) that took a shrink of at least 3 times, and 2) the losing file has at least twice the pixels across that this leaves it.
python bench/limits.py prepare, then python bench/limits.py, then python bench/limits.py score"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageOps
D = Path(__file__).parent; sys.path.insert(0, str(D)); import graphics, traps as X; from traps import W, H, via, vf, grain
T = D / "data/limits"; OUT = D / "results/raw/limits.json"; LEAST, FAKE = 3, 2

def pil(a, f, down, up, q=None):
    s = Image.fromarray(a).resize((round(W / f), round(H / f)), down); s = Image.fromarray(via(np.asarray(s), "JPEG", quality=q)) if q else s; return np.asarray(s.resize((W, H), up))
def ffm(a, f, down, up, q=None): w, h = round(W / f), round(H / f); s = vf(a, f"scale={w}:{h}:flags={down}+accurate_rnd", w, h); s = via(s, "JPEG", quality=q) if q else s; return vf(s, f"scale={W}:{H}:flags={up}+accurate_rnd")

def pairs(a, ai):
    """group, name, better file, worse file, pixels across of each file as stored"""
    L = Image.Resampling; e = "enlarged"
    yield e, "enlarged 10x from JPG 75 (your case)", a, pil(a, 10, L.LANCZOS, L.BICUBIC, 75), W, W
    yield e, "enlarged 5x", a, pil(a, 5, L.BOX, L.LANCZOS), W, W; yield e, "enlarged 4x from JPG 60", a, ffm(a, 4, "bicubic", "spline", 60), W, W
    yield e, "enlarged 8x", a, ffm(a, 8, "bilinear", "bicublin"), W, W; yield e, "enlarged 6x, saved as JPG 80", a, via(pil(a, 6, L.HAMMING, L.BICUBIC), "JPEG", quality=80), W, W
    yield "mild", "enlarged 2x", a, pil(a, 2, L.LANCZOS, L.BICUBIC), W, W; yield "mild", "enlarged 3x", a, pil(a, 3, L.LANCZOS, L.BICUBIC), W, W
    t = "trap"; yield t, "noise 12", a, grain(a, 12, 7), W, W; yield t, "noise 25", a, grain(a, 25, 8), W, W; yield t, "sharpened hard", a, vf(a, "unsharp=9:9:3"), W, W
    yield t, "sharpened, wide", a, np.asarray(Image.fromarray(a).filter(ImageFilter.UnsharpMask(8, 150, 0))), W, W; yield t, "8 colors, dithered", a, X.palette(a, 8, "floyd_steinberg"), W, W; yield t, "JPG 10", a, via(a, "JPEG", quality=10), W, W
    if ai is not None:
        s = pil(a, 4, L.LANCZOS, L.BICUBIC); yield "AI", "small original, AI copy", s, ai, W // 4, W; yield "AI, both same size", "plain enlargement, AI enlargement", s, ai, W, W
    yield "thumbnail", "original, its small thumbnail", a, pil(a, 4, L.LANCZOS, L.BICUBIC), W, W // 4

def job(t):
    n, k = t; f = T / f"{n}_ai.png"; a = np.asarray(Image.open(T / f"{n}_a.png").convert("RGB")); ai = np.asarray(Image.open(f).convert("RGB")) if f.exists() else None
    return [dict(kind=k, name=n, group=g, trap=w, px=(p, q), good=X.remake(x, y), bad=X.remake(y, x)) for g, w, x, y, p, q in pairs(a, ai)]

def prepare():
    import torch; from spandrel import ModelLoader; T.mkdir(parents=True, exist_ok=True); m = ModelLoader().load_from_file("H:/cg-git/ComfyUI/models/upscale_models/4xNomos8k_atd_jpg.safetensors").cuda().eval()
    A = sorted((D / "data/images").glob("*/original.jpg")); big = lambda p: min(Image.open(p).size) >= 900; P = [p for p in A if "_t" not in p.parent.name and big(p)][30:]; tiles = {}
    for p in A:
        if "_t" in p.parent.name and big(p): tiles.setdefault(p.parent.name.rsplit("_t", 1)[0], p)  # one piece of each photo that was cut up
    P = (P + list(tiles.values()))[:30]; todo = []
    for i, p in enumerate(P): im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); k = max(1500 / max(im.size), W / im.width, H / im.height); todo.append((f"photo{i:02}", im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS) if k < 1 else im))
    todo += [(f"graphic-{k}{n}", graphics.draw(k, n)) for n in (3, 4, 5) for k in graphics.KINDS]
    for i, (n, im) in enumerate(todo):
        x, y = (im.width - W) // 2, (im.height - H) // 2; c = im.crop((x, y, x + W, y + H)); c.save(T / f"{n}_a.png")
        if i % 2 == 0:
            s = np.asarray(c.resize((W // 4, H // 4), Image.LANCZOS))
            with torch.inference_mode(): o = m(torch.from_numpy(s.copy()).cuda().permute(2, 0, 1)[None].float() / 255)[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy()
            Image.fromarray((o * 255 + .5).astype(np.uint8)).save(T / f"{n}_ai.png")
    print(sum(n.startswith("photo") for n, _ in todo), "photos,", sum(n.startswith("graphic") for n, _ in todo), "graphics")

def says(r, second=True):
    g, b = r["good"], r["bad"]; fac = lambda s: float(s.split("x")[0]) if "x " in s else 1.
    for sign, p, q, px in ((1, g, b, r["px"][1]), (-1, b, g, r["px"][0])):  # p: how the loser was remade; px: the loser's own pixels across
        if p[0] <= 12.5 and q[0] >= 1.5 * max(p[0], .5) and fac(p[2]) >= LEAST and (not second or px >= FAKE * W / fac(p[2])): return sign
    return 0

def score():
    R = json.loads(OUT.read_text()); print(f"{'right / WRONG / no answer':44}{'graphics':>18}{'photos':>18}{'limit 1 only, all':>20}")
    for t in dict.fromkeys(r["trap"] for r in R):
        q = [r for r in R if r["trap"] == t]; f = lambda z, s: "/".join(f"{np.mean([says(r, s) == v for r in z]):4.0%}" for v in (1, -1, 0)) if z else "-"
        print(f"  {t:42}{f([r for r in q if r['kind'] == 'graphic'], True):>18}{f([r for r in q if r['kind'] == 'photo'], True):>18}{f(q, False):>20}")
    for g in dict.fromkeys(r["group"] for r in R): v = [says(r) for r in R if r["group"] == g]; print(f"{g:20} {len(v):4} pairs: right {v.count(1) / len(v):4.0%}  WRONG {v.count(-1):3}  no answer {v.count(0) / len(v):4.0%}")
    for r in R:
        if says(r) == -1 and not r["group"].startswith("AI"): print("   wrong:", r["name"], r["trap"], [round(v, 1) if isinstance(v, float) else v for v in r["good"]], [round(v, 1) if isinstance(v, float) else v for v in r["bad"]])

if __name__ == "__main__":
    if "prepare" in sys.argv: prepare(); sys.exit()
    if "score" in sys.argv: score(); sys.exit()
    J = [(p.name[:-6], "graphic" if p.name.startswith("graphic") else "photo") for p in sorted(T.glob("*_a.png"))]; R = []; t = time.time()
    with Pool(14) as pool:
        for o in pool.imap_unordered(job, J, 1): R += o; print(len(R), round(time.time() - t), file=sys.stderr, flush=True)
    OUT.write_text(json.dumps(R)); print("done", len(R), "pairs in", round(time.time() - t), "s")
