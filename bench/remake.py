"""Test 1 of reports/Image copy quality open gaps.md: can the better copy be told by trying to make each copy from the other?
The damage is made with ffmpeg; the remaking uses OpenCV and never has the exact method or JPG quality.
python bench/remake.py [out.json]"""
import io, json, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageOps
D = Path(__file__).parent; sys.path.insert(0, str(D)); import graphics
cv2.setNumThreads(1); Image.MAX_IMAGE_PIXELS = None; W, H = 1200, 800
WAYS = (("area", "bicubic"), ("lanczos", "lanczos"), ("bilinear", "bilinear"))  # how ffmpeg shrinks, then enlarges
FACTORS = (4, 10); SAVED = (None, 90, 50)
TRY_F = (1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15); TRY_UP = {"cubic": cv2.INTER_CUBIC, "linear": cv2.INTER_LINEAR}; TRY_Q = (95, 80, 60, 35)

def ff(a, w, h, flags):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", "-vf", f"scale={w}:{h}:flags={flags}+accurate_rnd+full_chroma_int", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=a.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3)

def damage(a, f, way, q):
    s = ff(a, W // f, H // f, way[0])
    if q: b = io.BytesIO(); Image.fromarray(s).save(b, "JPEG", quality=q); s = np.asarray(Image.open(b).convert("RGB"))
    return ff(s, W, H, way[1])

def miss(x, y):
    """How far x is from y: overall, and in the worst of the 32 px tiles, in brightness levels"""
    d = cv2.boxFilter(((x.astype(np.float32) - y) ** 2).mean(2), -1, (32, 32), borderType=cv2.BORDER_REPLICATE)[16::32, 16::32]
    return float(d.mean() ** .5), float(d.max() ** .5)

def remake(x, y):
    """The closest anything simple gets from x to y: leave it, shrink and enlarge, with or without a JPG save in between"""
    got = [(*miss(x, y), "nothing")]; tries = []
    for f in TRY_F:
        s = cv2.resize(x, (max(8, round(W / f)), max(8, round(H / f))), interpolation=cv2.INTER_AREA)
        for n, i in TRY_UP.items(): tries.append((*miss(cv2.resize(s, (W, H), interpolation=i), y), f, n, s))
    tries.sort(key=lambda t: t[0]); got += [(*t[:2], f"{t[2]}x {t[3]}") for t in tries[:1]]
    for *_, f, n, s in tries[:2]:
        for q in TRY_Q: j = cv2.imdecode(cv2.imencode(".jpg", s, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1); got.append((*miss(cv2.resize(j, (W, H), interpolation=TRY_UP[n]), y), f"{f}x {n} JPG {q}"))
    return min(got, key=lambda t: t[0])

def job(t):
    kind, n, half = t
    if kind == "photo":
        im = ImageOps.exif_transpose(Image.open(n)).convert("RGB"); k = max(2000 / max(im.size), W / im.width, H / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS) if k < 1 else im
    else: im = graphics.draw(kind, n)
    x, y = (im.width - W) // 2, (im.height - H) // 2; a = np.asarray(im.crop((x, y, x + W, y + H))); out = []
    for f in FACTORS:
        for way in WAYS:
            for q in SAVED:
                b = damage(a, f, way, q); t0 = time.perf_counter(); g, r = remake(a, b), remake(b, a)
                out.append(dict(kind="photo" if kind == "photo" else "graphic", name=f"{kind} {Path(n).stem if kind == 'photo' else n}", half=half, f=f, way=way[1], q=q, good=g, bad=r, s=time.perf_counter() - t0))
    return out

if __name__ == "__main__":
    P = sorted(p for p in (D / "data/images").glob("*/original.jpg") if "_t" not in p.parent.name); P = [p for p in P if min(Image.open(p).size) >= 900][:20]
    J = [("photo", str(p), i % 2) for i, p in enumerate(P)] + [(k, n, n) for k in graphics.KINDS for n in (0, 1)]; R = []; t = time.time()
    with Pool(14) as pool:
        for o in pool.imap_unordered(job, J, 1): R += o; print(len(R), "of", len(J) * 18, round(time.time() - t), "s", file=sys.stderr, flush=True)
    Path(sys.argv[1] if len(sys.argv) > 1 else D / "results/raw/remake.json").write_text(json.dumps(R)); print("done", len(R), "pairs in", round(time.time() - t), "s; median", round(float(np.median([r["s"] for r in R])), 2), "s a pair")
