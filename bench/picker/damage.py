"""Clean pieces of pictures and damaged copies of them, for the model that picks the better of two copies.
Training damage is made with Pillow and NumPy; the test uses ffmpeg, OpenCV and a codec training never sees."""
import io, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageFilter, ImageOps
sys.path.insert(0, str(Path(__file__).parent.parent)); import graphics
import pillow_heif; pillow_heif.register_heif_opener()
S = 640; L = Image.Resampling; Image.MAX_IMAGE_PIXELS = None; cv2.setNumThreads(1)

def save(im, fmt, **o):
    """What comes back from a file, and what the file says: size and JPG tables"""
    f = io.BytesIO(); im.save(f, fmt, **o); g = Image.open(io.BytesIO(f.getvalue())); q = getattr(g, "quantization", None)
    return g.convert("RGB"), dict(bytes=len(f.getvalue()), jpeg=fmt == "JPEG", tables=float(np.mean([np.mean(v) for v in q.values()])) if q else 0., camera=0)

def raw(im, r):  # an edited picture gets saved as something: PNG, a good JPG or BMP
    k = r.random(); return save(im, "PNG", compress_level=1) if k < .45 else save(im, "JPEG", quality=int(r.integers(90, 99)), subsampling=int(r.choice((0, 2)))) if k < .85 else save(im, "BMP")
def grain(im, s, r, fine=1):
    a = np.asarray(im).astype(np.float32); n = r.normal(0, 1, (a.shape[0] // fine + 1, a.shape[1] // fine + 1, 1 if r.random() < .4 else 3)).astype(np.float32)
    if fine > 1: n = cv2.resize(n, (n.shape[1] * fine, n.shape[0] * fine), interpolation=cv2.INTER_CUBIC); n = n[..., None] if n.ndim == 2 else n
    return Image.fromarray(np.clip(a + n[:a.shape[0], :a.shape[1]] * s + .5, 0, 255).astype(np.uint8))
def resized(im, f, down, up, q=None): s = im.resize((max(8, round(im.width / f)),) * 2, down); s = save(s, "JPEG", quality=q)[0] if q else s; return s.resize(im.size, up)

OPS = ("jpg", "webp", "avif", "enlarge", "enlarge", "palette", "noise", "sharpen", "blur", "smooth", "smooth")
def hurt(im, op, r):
    if op == "jpg": return save(im, "JPEG", quality=int(r.integers(8, 88)), subsampling=int(r.choice((0, 2, 2))))
    if op == "webp": return save(im, "WEBP", quality=int(r.integers(5, 88)))
    if op == "avif": return save(im, "AVIF", quality=int(r.integers(10, 75)), speed=9)
    if op == "enlarge": return raw(resized(im, float(np.exp(r.uniform(np.log(1.4), np.log(12)))), r.choice((L.LANCZOS, L.BICUBIC, L.BOX, L.BILINEAR)), r.choice((L.BICUBIC, L.LANCZOS, L.BILINEAR, L.HAMMING)), int(r.integers(30, 95)) if r.random() < .5 else None), r)
    if op == "palette":
        n = int(2 ** r.uniform(2, 8)); p = im.quantize(n); p = im.quantize(palette=p, dither=Image.Dither.FLOYDSTEINBERG) if r.random() < .5 else p; return save(p, "PNG")
    if op == "noise": return raw(grain(im, float(np.exp(r.uniform(np.log(2), np.log(28)))), r, int(r.choice((1, 1, 2)))), r)
    if op == "sharpen": return raw(im.filter(ImageFilter.UnsharpMask(float(r.uniform(.8, 9)), int(r.integers(60, 300)), 0)), r)
    if op == "smooth":  # denoised by averaging what looks alike, or by a median: other tools than in the test
        a = np.asarray(im); k = r.random()
        if k > .5: h = float(np.exp(r.uniform(np.log(3), np.log(16)))); return raw(Image.fromarray(cv2.fastNlMeansDenoisingColored(a, None, h, h, 5, 11)), r)
        for _ in range(int(r.integers(1, 3))): a = cv2.medianBlur(a, int(r.choice((3, 5)))) if k < .3 else cv2.bilateralFilter(a, int(r.integers(5, 12)), float(r.uniform(12, 60)), float(r.uniform(1.5, 6)))
        return raw(Image.fromarray(a), r)
    return raw(im.filter(ImageFilter.GaussianBlur(float(r.uniform(.7, 5)))), r)

def ff(im, f, w=S, h=S, two=False):
    a = np.asarray(im); p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{a.shape[1]}x{a.shape[0]}", "-i", "-", "-filter_complex" if two else "-vf", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=a.tobytes(), capture_output=True, check=True)
    return Image.fromarray(np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3))
def ffsize(im, f, down, up, q=None): s = ff(im, f"scale={S // f}:{S // f}:flags={down}", S // f, S // f); s = save(s, "JPEG", quality=q)[0] if q else s; return ff(s, f"scale={S}:{S}:flags={up}")
def cvjpg(im, q): b = cv2.imencode(".jpg", np.asarray(im)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])[1]; g = Image.open(io.BytesIO(b.tobytes())); t = g.quantization; return g.convert("RGB"), dict(bytes=len(b), jpeg=True, tables=float(np.mean([np.mean(v) for v in t.values()])), camera=0)

def test_copies(im):
    png = lambda x: save(x, "PNG", compress_level=1); r = np.random.default_rng(3)
    yield "your case", "10% JPG, enlarged 10x to BMP", *save(ffsize(im, 10, "area", "bicubic", 85), "BMP")
    yield "enlarged", "enlarged 4x", *png(ffsize(im, 4, "bicubic", "spline")); yield "enlarged", "enlarged 2x", *png(ffsize(im, 2, "lanczos", "bicublin")); yield "enlarged", "enlarged 5x from JPG, saved as JPG", *save(ffsize(im, 5, "bilinear", "lanczos", 60), "JPEG", quality=90)
    yield "compressed", "JPG 80", *cvjpg(im, 80); yield "compressed", "JPG 30", *cvjpg(im, 30); yield "compressed", "JPG 25 hidden in PNG", *png(cvjpg(im, 25)[0]); yield "compressed", "JPG 40 saved again as JPG 95", *save(cvjpg(im, 40)[0], "JPEG", quality=95)
    yield "compressed", "WebP 60", *save(im, "WEBP", quality=60); yield "compressed", "WebP 25 hidden in PNG", *png(save(im, "WEBP", quality=25)[0]); yield "compressed", "HEIC 40 (never trained on)", *save(im, "HEIF", quality=40)
    yield "palette", "GIF 256", *png(ff(im, "split[a][b];[a]palettegen=reserve_transparent=0[p];[b][p]paletteuse=dither=none", two=True)); yield "palette", "32 colors, dithered", *png(ff(im, "split[a][b];[a]palettegen=max_colors=32:reserve_transparent=0[p];[b][p]paletteuse=dither=sierra2_4a", two=True))
    yield "noise or sharpening", "noise 6", *png(grain(im, 6, r)); yield "noise or sharpening", "noise 20", *png(grain(im, 20, r)); yield "noise or sharpening", "sharpened", *png(ff(im, "unsharp=5:5:1.2")); yield "noise or sharpening", "sharpened hard", *png(ff(im, "unsharp=13:13:2.2"))
    yield "blur or denoise", "blurred", *png(ff(im, "gblur=sigma=1.6")); yield "blur or denoise", "denoised hard", *png(ff(im, "nlmeans=s=8:p=5:r=11")); yield "blur or denoise", "denoised, 2nd tool (never trained on)", *png(ff(im, "hqdn3d=12:9:0:0")); yield "blur or denoise", "denoised, wavelets (never trained on)", *png(ff(im, "vaguedenoiser=threshold=9:method=garrote:nsteps=5"))

def clean(kind, src, seed):
    """A clean piece. Photos are JPGs themselves, so they are shrunk at least by half first, which removes their own traces."""
    r = np.random.default_rng(seed)
    if kind == "photo":
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB"); lo = (S + 8) / min(im.size); k = float(r.uniform(min(.5, max(lo, .16)), .5)); k = max(k, lo); im = im.resize((round(im.width * k), round(im.height * k)), L.LANCZOS)
    else: im = graphics.draw(*src); k = float(r.uniform(.55, 1)); im = im.resize((round(im.width * k), round(im.height * k)), L.LANCZOS)
    best = None
    for _ in range(6):  # of a few places, one with something to see
        x, y = (int(r.integers(0, n - S + 1)) for n in im.size); c = im.crop((x, y, x + S, y + S)); e = float(np.abs(np.diff(np.asarray(c.convert("L").resize((160, 160))).astype(float))).mean()); best = max(best or (e, 0, c), (e, r.random(), c), key=lambda t: t[0])
    c = best[2]; return (save(c, "JPEG", quality=int(r.integers(94, 99)), subsampling=0) if kind == "photo" and r.random() < .7 else save(c, "PNG", compress_level=1) if kind == "photo" else save(c, "WEBP", lossless=True)), r

def make(t):
    """All versions of one piece, and which is known to be better than which"""
    kind, src, seed, test = t; (im, info), r = clean(kind, src, seed); V, P = [(im, info)], []
    if test:
        for g, n, x, i in test_copies(im): V.append((x, i)); P.append((0, len(V) - 1, g, n))
    else:
        for _ in range(5):
            op = str(r.choice(OPS)); V.append(hurt(im, op, r)); a = len(V) - 1; P.append((0, a, "", op))
            if r.random() < .7:  # the same copy, hurt once more
                op2 = str(r.choice(("jpg", "webp", "avif") if op in ("noise", "sharpen", "blur", "smooth") else ("jpg", "webp", "avif", "enlarge", "palette"))); V.append(hurt(V[a][0], op2, r)); P += [(a, len(V) - 1, "", op2), (0, len(V) - 1, "", op2)]
    return kind if kind == "photo" else f"graphic:{src[0]}", [(np.asarray(v), i) for v, i in V], P
