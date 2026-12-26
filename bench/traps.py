"""Test 2 of reports/Image copy quality open gaps.md: does remaking each copy from the other pick the damaged one with confidence?
python bench/traps.py prepare   (the pictures and their AI enlargements, needs spandrel)
python bench/traps.py           (the pairs; the rule is the one test 1 ended with, unchanged)"""
import io, json, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
D = Path(__file__).parent; sys.path.insert(0, str(D)); import graphics, remake as R1
W, H = 900, 600; R1.W, R1.H = W, H; T = D / "data/traps"; cv2.setNumThreads(1)
CLOSE, STRICT, WORSE = 12.5, 2., 1.5  # test 1: how close the remake must be (loose, strict), and how much worse the other direction

def vf(a, f, w=W, h=H, two=False):
    n = "-filter_complex" if two else "-vf"
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", n, f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=a.tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3)
def via(a, fmt, **o): f = io.BytesIO(); Image.fromarray(a).save(f, fmt, **o); return np.asarray(Image.open(f).convert("RGB"))
def grain(a, s, seed=1): return np.clip(a + np.random.default_rng(seed).normal(0, s, a.shape) + .5, 0, 255).astype(np.uint8)
def palette(a, n, d): return vf(a, f"split[a][b];[a]palettegen=max_colors={n}:reserve_transparent=0[p];[b][p]paletteuse=dither={d}", two=True)
def caption(a): im = Image.fromarray(a.copy()); d = ImageDraw.Draw(im); d.rectangle((0, H - 90, W, H), fill="white"); d.text((30, H - 78), "when the weekend finally starts", font=ImageFont.truetype("arialbd.ttf", 44), fill="black"); return np.asarray(im)

def traps(a, ai):
    """name, the better file, the worse file, whether an answer for the better one is expected at all"""
    up4 = R1.damage(a, 4, ("lanczos", "bicubic"), None); g = grain(a, 4)
    yield "light noise added", a, grain(a, 3), 1; yield "strong noise added", a, grain(a, 8), 1
    yield "grainy original, denoised copy", g, vf(g, "nlmeans=s=6:p=5:r=11"), 1; yield "denoised", a, vf(a, "nlmeans=s=5:p=5:r=11"), 1
    yield "sharpened", a, vf(a, "unsharp=5:5:1.0"), 1; yield "sharpened a lot", a, vf(a, "unsharp=7:7:2.5"), 1; yield "blurred", a, vf(a, "gblur=sigma=1.5"), 1
    yield "GIF, 256 colors", a, palette(a, 256, "none"), 1; yield "GIF, dithered", a, palette(a, 256, "sierra2_4a"), 1; yield "16 colors, dithered", a, palette(a, 16, "bayer"), 1
    yield "JPG 85", a, via(a, "JPEG", quality=85), 1; yield "JPG 40", a, via(a, "JPEG", quality=40), 1; yield "WebP 80", a, via(a, "WEBP", quality=80), 1; yield "WebP 30", a, via(a, "WEBP", quality=30), 1; yield "AVIF 45", a, via(a, "AVIF", quality=45), 1
    yield "enlarged 4x, then sharpened", a, vf(up4, "unsharp=5:5:1.5"), 1; yield "enlarged 4x, then noise", a, grain(up4, 5), 1; yield "caption added", a, caption(a), 1
    yield "true large picture, AI copy", a, ai, 1
    small = vf(a, f"scale={W // 4}:{H // 4}:flags=lanczos+accurate_rnd", W // 4, H // 4); yield "true small picture, AI copy", vf(small, f"scale={W}:{H}:flags=bicubic+accurate_rnd"), ai, 0
    yield "both damaged: enlarged 4x / JPG 30", up4, via(a, "JPEG", quality=30), None; yield "both damaged: noise / JPG 40", grain(a, 6), via(a, "JPEG", quality=40), None

def remake(x, y):
    """remake.py's tries, plus a plain JPG save and fewer colors"""
    got = [R1.remake(x, y)]
    for q in R1.TRY_Q: got.append((*R1.miss(cv2.imdecode(cv2.imencode(".jpg", x, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1), y), f"JPG {q}"))
    for n in (256, 64, 16): got.append((*R1.miss(np.asarray(Image.fromarray(x).quantize(n, dither=Image.Dither.NONE).convert("RGB")), y), f"{n} colors"))
    return min(got, key=lambda t: t[0])

def job(t):
    n, k = t; a, ai = (np.asarray(Image.open(T / f"{n}_{s}.png").convert("RGB")) for s in ("a", "ai")); return [dict(kind=k, name=n, trap=w, want=e, good=remake(x, y), bad=remake(y, x)) for w, x, y, e in traps(a, ai)]

def prepare():
    import torch; from spandrel import ModelLoader; T.mkdir(parents=True, exist_ok=True)
    m = ModelLoader().load_from_file("H:/cg-git/ComfyUI/models/upscale_models/4xNomos8k_atd_jpg.safetensors").cuda().eval(); todo = []
    P = sorted(p for p in (D / "data/images").glob("*/original.jpg") if "_t" not in p.parent.name); P = [p for p in P if min(Image.open(p).size) >= 900][20:30]
    for i, p in enumerate(P): im = ImageOps.exif_transpose(Image.open(p)).convert("RGB"); k = max(1500 / max(im.size), W / im.width, H / im.height); todo.append((f"photo{i}", im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS) if k < 1 else im))
    todo += [(f"graphic-{k}", graphics.draw(k, 2)) for k in graphics.KINDS]
    for n, im in todo:
        x, y = (im.width - W) // 2, (im.height - H) // 2; a = np.asarray(im.crop((x, y, x + W, y + H))); s = vf(a, f"scale={W // 4}:{H // 4}:flags=lanczos+accurate_rnd", W // 4, H // 4)
        with torch.inference_mode(): o = m(torch.from_numpy(s.copy()).cuda().permute(2, 0, 1)[None].float() / 255)[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy()
        Image.fromarray(a).save(T / f"{n}_a.png"); Image.fromarray((o * 255 + .5).astype(np.uint8)).save(T / f"{n}_ai.png")
    print(len(todo), "pictures with AI enlargements")

if __name__ == "__main__":
    if "prepare" in sys.argv: prepare(); sys.exit()
    J = [(p.name[:-6], "graphic" if p.name.startswith("graphic") else "photo") for p in sorted(T.glob("*_a.png"))]; R = []; t = time.time()
    with Pool(14) as pool:
        for o in pool.imap_unordered(job, J, 1): R += o; print(len(R), round(time.time() - t), file=sys.stderr, flush=True)
    (D / "results/raw/traps.json").write_text(json.dumps(R)); print("done", len(R), "pairs in", round(time.time() - t), "s")
