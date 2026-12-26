"""Build the synthetic test set: 40 whole photos + tiles of the other 20, each with ~48 damaged or edited copies.

Tiles of one photo never overlap, so they are "same subject, same light, different picture": the hard case for telling
real duplicates from look-alikes. AI edits of the whole photos are added as pictures that must NOT be matched.
Every row of labels.jsonl says exactly what was done to the file.

python bench/make_dataset.py <photos folder> <AI edits folder> [out]"""
import io, json, random, shutil, sys, zlib
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import pillow_heif
from graphics import KINDS, UNSEEN, draw
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
WORK = 3600  # the longest side the copies are made from


def opened(p):
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")


def scaled(im, k, how=Image.LANCZOS):
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), how)


def jpeg(im, q, sub=2):
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, subsampling=sub); return Image.open(io.BytesIO(b.getvalue())).convert("RGB")


def arr(im): return np.asarray(im).astype(np.float32) / 255
def pic(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def hue(im, deg, sat=1.0):
    h = cv2.cvtColor(arr(im), cv2.COLOR_RGB2HSV)
    h[..., 0] = (h[..., 0] + deg) % 360; h[..., 1] = np.clip(h[..., 1] * sat, 0, 1)
    return pic(cv2.cvtColor(h, cv2.COLOR_HSV2RGB))


def levels(im, lo=0., hi=1., gamma=1., olo=0., ohi=1.):
    return pic(olo + (ohi - olo) * np.clip((arr(im) - lo) / (hi - lo), 0, 1) ** gamma)


def tint(im, rgb): return pic(arr(im) * np.array(rgb, np.float32))
def bw(im): return im.convert("L").convert("RGB")


def sepia(im):
    return pic(arr(im) @ np.array([[.393, .349, .272], [.769, .686, .534], [.189, .168, .131]], np.float32))


def crop(im, area, rng, at=None):
    k = area ** .5; ar = rng.uniform(.85, 1.18)
    w, h = min(1, k * ar), min(1, k / ar)
    x, y = at or (rng.uniform(0, 1 - w), rng.uniform(0, 1 - h))
    x, y = min(x, 1 - w), min(y, 1 - h)
    W, H = im.size
    return im.crop((round(x * W), round(y * H), round((x + w) * W), round((y + h) * H))), w * h


def rotate(im, deg, inside):
    out = im.rotate(deg, Image.BICUBIC, expand=not inside, fillcolor=(0, 0, 0))
    if inside:  # the largest upright box without empty corners
        a, (w, h) = abs(np.deg2rad(deg)), im.size
        s, c = np.sin(a), np.cos(a)
        k = min(w / (w * c + h * s), h / (w * s + h * c))
        cw, ch = w * k, h * k
        out = out.crop((round((w - cw) / 2), round((h - ch) / 2), round((w + cw) / 2), round((h + ch) / 2)))
        return out, k * k
    return out, 1


def watermark(im):
    im = im.copy(); layer = Image.new("RGBA", im.size); d = ImageDraw.Draw(layer)
    f = ImageFont.truetype("arial.ttf", max(12, im.width // 9))
    for y in range(0, im.height, max(1, im.height // 3)):
        d.text((im.width * .08, y + im.height * .08), "SAMPLE PHOTO", font=f, fill=(255, 255, 255, 105))
    im.paste(layer, (0, 0), layer); return im


def caption(im):
    bar = max(24, im.height // 6); out = Image.new("RGB", (im.width, im.height + bar), "white"); out.paste(im, (0, bar))
    ImageDraw.Draw(out).text((im.width * .03, bar * .2), "when the weekend finally starts", font=ImageFont.truetype("arialbd.ttf", max(10, int(bar * .4))), fill="black")
    return out


def border(im, k=.08, color=(255, 255, 255)):
    b = round(max(im.size) * k); return ImageOps.expand(im, b, color)


def screenshot(im):
    s = im.copy(); s.thumbnail((900, 700)); W = Image.new("RGB", (1280, 800), (32, 33, 36))
    d = ImageDraw.Draw(W); d.rectangle((0, 0, 1280, 60), fill=(53, 54, 58)); d.rounded_rectangle((180, 14, 1000, 46), 16, fill=(32, 33, 36))
    d.text((200, 20), "https://example.com/gallery/photo", font=ImageFont.truetype("arial.ttf", 17), fill=(200, 200, 200))
    W.paste(s, ((1280 - s.width) // 2, 60 + (740 - s.height) // 2)); return W


def noise(im, sigma, rng):
    n = np.random.default_rng(rng.randrange(2**31)).normal(0, sigma, (im.height, im.width, 3)).astype(np.float32); return pic(arr(im) + n)


def variants(im, rng, k0):
    """name, image, format, save options, and what is lost: scale (real detail per side), q (compression, 100 none),
    area (part of the picture left), edits (what else was changed)."""
    J = lambda q, **o: ("jpg", dict(quality=q, **o))
    hi = J(94, subsampling=0)
    def v(name, im, fmt=hi, scale=1., q=94, area=1., edits=(), **more):
        return name, im, *fmt, dict(scale=scale * k0, q=q, area=area, edits=list(edits), **more)
    # size
    yield v("resize_75", scaled(im, .75), scale=.75)
    yield v("resize_50", scaled(im, .5), scale=.5)
    yield v("resize_25", scaled(im, .25), J(90), scale=.25, q=90)
    t = 320 / max(im.size); yield v("thumb_320", scaled(im, t), J(85), scale=t, q=85)
    # compression and formats
    for q in (75, 40, 15, 6): yield v(f"jpeg_{q}", im, J(q), q=q)
    yield v("webp_85", im, ("webp", dict(quality=85)), q=88); yield v("webp_20", im, ("webp", dict(quality=20)), q=35)
    yield v("avif_60", im, ("avif", dict(quality=60, speed=8)), q=85); yield v("avif_20", im, ("avif", dict(quality=20, speed=8)), q=30)
    yield v("heic_60", im, ("heic", dict(quality=60)), q=80)
    yield v("webp_lossless", scaled(im, .5), ("webp", dict(lossless=True, quality=20, method=1)), scale=.5, q=100)
    a = im
    for q in (60, 45, 55): a = jpeg(scaled(scaled(a, .9), 1 / .9), q)
    yield v("resaved_3x", a, J(70), scale=.85, q=38)
    # big files that are bad inside
    yield v("upscaled_from_40", scaled(scaled(im, .4), 2.5, Image.BICUBIC), J(98, subsampling=0), scale=.4, q=94, fake="size")
    yield v("upscaled_from_20", scaled(scaled(im, .2), 6, Image.BICUBIC), J(95), scale=.2, q=94, fake="size")
    yield v("jpeg12_as_png", scaled(jpeg(im, 12), 1), ("png", dict(compress_level=3)), q=12, fake="bytes")
    yield v("jpeg20_as_q98", jpeg(im, 20), J(98, subsampling=0), q=20, fake="bytes")
    # detail
    yield v("sharpened", im.filter(ImageFilter.UnsharpMask(2, 160, 2)), edits=["sharpen"])
    yield v("blurred", im.filter(ImageFilter.GaussianBlur(max(im.size) / 900)), scale=.35, edits=["blur"])
    yield v("denoised", pic(cv2.bilateralFilter(arr(im), 9, .12, 5)), edits=["denoise"])
    yield v("noisy", noise(im, .05, rng), J(92), edits=["noise"])
    # colour and levels
    s = rng.choice((-1, 1))
    for n, x in {"hue_25": hue(im, 25 * s), "hue_120": hue(im, 120 * s), "saturated": hue(im, 0, 1.7), "faded": hue(levels(im, olo=.16, ohi=.9), 0, .6),
                 "warm": tint(im, (1.12, 1, .8)), "cool": tint(im, (.82, .97, 1.15)), "sepia": sepia(im), "bw": bw(im),
                 "dark": levels(im, gamma=1.9), "bright": levels(im, gamma=.5), "contrast": levels(im, .14, .84)}.items():
        yield v(n, x, edits=[n])
    # geometry
    for ar in (.9, .7, .45, .25):
        x, a = crop(im, ar, rng); yield v(f"crop_{int(ar * 100)}", x, area=a)
    yield v("mirror", ImageOps.mirror(im), edits=["mirror"]); yield v("flip", ImageOps.flip(im), edits=["flip"])
    for d in (90, 180, 270): yield v(f"rot_{d}", im.rotate(d, expand=True), edits=["rot90"])
    x, a = rotate(im, 3 * s, True); yield v("tilt_3", x, area=a, edits=["tilt"])
    x, a = rotate(im, 14 * s, False); yield v("tilt_14_corners", x, edits=["tilt"])
    yield v("stretched", im.resize((round(im.width * 1.22), im.height), Image.LANCZOS), edits=["stretch"])
    # additions
    yield v("border", border(im), edits=["border"]); yield v("caption", caption(im), edits=["caption"])
    yield v("watermark", watermark(im), edits=["watermark"])
    s_ = min(1, 900 / im.width, 700 / im.height); yield v("screenshot", screenshot(im), J(85), scale=s_, q=85, edits=["screenshot"])
    # several at once
    colours = [("hue", lambda x: hue(x, rng.choice((-60, -30, 30, 60)))), ("bw", bw), ("sepia", sepia), ("contrast", lambda x: levels(x, .1, .88)),
               ("dark", lambda x: levels(x, gamma=1.6)), ("faded", lambda x: hue(levels(x, olo=.12, ohi=.92), 0, .7))]
    for i in range(6):
        x, area, ed = im, 1., []
        if i % 2 or rng.random() < .5: x, area = crop(x, rng.uniform(.35, .85), rng)
        if i in (1, 3, 5): x = ImageOps.mirror(x); ed.append("mirror")
        if i in (2, 3): x = x.rotate(rng.choice((90, 180, 270)), expand=True); ed.append("rot90")
        if i == 4: x, a = rotate(x, rng.uniform(2, 7), True); area *= a; ed.append("tilt")
        n, f = rng.choice(colours); x = f(x); ed.append(n)
        k = rng.uniform(.2, .6); x = scaled(x, k); q = rng.choice((25, 40, 60))
        if i == 5: x = watermark(x); ed.append("watermark")
        yield v(f"combo_{i}", x, J(q), scale=k, q=q, area=area, edits=ed)


def tenth(im, k0, ext):
    """A tenth of the size as JPG, then enlarged ten times into a lossless file: bigger in every sense, and far worse."""
    for q in (90, 10):
        x = jpeg(scaled(im, .1), q).resize(im.size, Image.BICUBIC); yield f"tenth_q{q}_up", x, ext, {}, dict(scale=.1 * k0, q=q, area=1., edits=[], fake="size")


def add_tenth(task):
    """Those two, for the pictures made before they were thought of."""
    f, pid, split, out = task; full = opened(Path(out) / f); k0 = min(1, WORK / max(full.size)); rows = []
    for name, x, ext, opt, truth in tenth(scaled(full, k0) if k0 < 1 else full, k0, "png"):
        g = Path(f).parent / f"{name}.{ext}"; x.save(Path(out) / g, compress_level=1); rows.append(dict(file=g.as_posix(), picture=pid, split=split, variant=name, **truth))
    return rows


def build(task):
    src, box, pid, split, out, ai = task
    cv2.setNumThreads(1)
    rng = random.Random(zlib.crc32(pid.encode())); rows = []; d = Path(out) / "images" / pid; d.mkdir(parents=True, exist_ok=True)
    drawn = src.startswith("graphic:"); full = draw(*src.split(":")[1:]) if drawn else opened(src)
    def row(f, name, **k): rows.append(dict(file=f.relative_to(out).as_posix(), picture=pid, split=split, variant=name, **k))
    if drawn: f = d / "original.webp"; full.save(f, lossless=True)
    elif box: full = full.crop(box); f = d / "original.jpg"; full.save(f, quality=95, subsampling=0)
    else: f = d / ("original" + Path(src).suffix.lower()); shutil.copyfile(src, f)
    row(f, "original", scale=1., q=100 if drawn else 96, area=1., edits=[])
    k0 = min(1, WORK / max(full.size)); im = scaled(full, k0) if k0 < 1 else full
    for name, x, ext, opt, truth in (*variants(im, rng, k0), *tenth(im, k0, "bmp" if drawn else "png")):
        f = d / f"{name}.{ext}"; x.save(f, **opt); row(f, name, **truth)
    for n in (1, 3, 6, 9) if ai else ():
        g = Path(ai) / f"{n}.webp"
        if g.exists():
            f = Path(out) / "ai-edits" / f"{pid}__{n}.webp"; f.parent.mkdir(exist_ok=True); shutil.copyfile(g, f)
            rows.append(dict(file=f.relative_to(out).as_posix(), picture=f"{pid}#ai{n}", split=split, variant=f"ai_{n}", ai_of=pid))
    return rows


def tiles(src):
    im = opened(src); w, h = im.width // 2, im.height // 2; s = im.convert("L")
    boxes = [(x * w, y * h, (x + 1) * w, (y + 1) * h) for y in (0, 1) for x in (0, 1)]
    def busy(b):  # a share of the tile must have some texture
        a = np.asarray(s.crop(b).resize((256, 256), Image.BOX)).astype(np.float32); return float((np.hypot(*np.gradient(a)) > 3).mean())
    return src, w * h, [(b, busy(b)) for b in boxes]


if __name__ == "__main__":
    photos, edits = Path(sys.argv[1]), Path(sys.argv[2]); out = Path(sys.argv[3] if len(sys.argv) > 3 else Path(__file__).parent / "data")
    out.mkdir(parents=True, exist_ok=True); labels = out / "labels.jsonl"
    done = {json.loads(l)["picture"] for l in open(labels)} if labels.exists() else set()  # a stopped build goes on from here
    src = sorted(str(p) for p in photos.iterdir() if p.suffix.lower() in (".jpg", ".png", ".webp"))
    with Pool(16) as pool:
        info = pool.map(tiles, src, 1)
        cut = sorted((x for x in info if min(b for _, b in x[2]) > .15), key=lambda x: -min(b for _, b in x[2]))[:20]
        cut = {x[0]: x[2] for x in cut}; jobs = []
        for i, s in enumerate(src):
            split = "tune" if i % 2 else "test"; stem = Path(s).stem.replace("shutterstock_", "s")[:14]
            if s in cut: jobs += [(s, b, f"{stem}_t{n}", split, str(out), None) for n, (b, _) in enumerate(cut[s])]
            else: jobs.append((s, None, stem, split, str(out), str(edits / Path(s).stem)))
        print(len(cut), "photos cut into tiles;", len(jobs), "pictures", flush=True)
        jobs += [(f"graphic:{k}:{n}", None, f"{k}_{n}", "test" if n % 2 or k in UNSEEN else "tune", str(out), None) for k in KINDS for n in range(6)]
        jobs = [j for j in jobs if j[2] not in done]
        rows = [json.loads(l) for l in open(labels)] if done else []; have = {r["picture"] for r in rows if r["variant"] == "tenth_q10_up"}; old = [(r["file"], r["picture"], r["split"], str(out)) for r in rows if r["variant"] == "original" and r["picture"] not in have]
        with open(labels, "a") as f:
            for rows in pool.imap_unordered(add_tenth, old, 1): f.write("".join(json.dumps(r) + "\n" for r in rows)); f.flush()
            for n, rows in enumerate(pool.imap_unordered(build, jobs, 1), 1):
                f.write("".join(json.dumps(r) + "\n" for r in rows)); f.flush(); print(f"{n}/{len(jobs)}", flush=True)
