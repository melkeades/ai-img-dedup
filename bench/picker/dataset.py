"""The training set for the picker: families of copies. Each picture gives one original and copies made from it, and copies made
from those, so it is known which copy is better than which. Copies of a different size are laid on the grid of the biggest, as the app does.
"small" are the 24 numbers the app measures, for every pair, on each copy's own file. Training and limits use family(); the test uses other programs.
python bench/picker/dataset.py make OUT PART PARTS SOURCES.json [test] | check OUT [test]"""
import ctypes, json, os, subprocess, sys, time, tempfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from PIL import Image
D = Path(__file__).parent; sys.path[:0] = [str(D), str(D / "frozen")]; import damage as d
T, PIECES, SIZE = 160, 3, 8  # piece side, pieces a picture, copies in a family (the original is number 0)
LOSSY = ("jpg", "webp", "avif"); STRENGTH = {"jpg": (10, 90), "webp": (5, 90), "avif": (12, 78)}

def near(f):
    """The same photo in the folder PHOTOS, if there is one: a hard disk is far too slow for thousands of them in any order"""
    n = Path(os.environ.get("PHOTOS", "?")) / Path(f).name; return n if n.is_file() else f

def picture(src):
    """A clean piece of S x S. svg: a real drawing, drawn sharp at a random size on a plain ground."""
    kind, what, seed = src; r = np.random.default_rng(seed)
    if kind == "camera":  # like a full-size camera picture: softer for each pixel, with grain, saved by the camera
        im = Image.open(near(what)).convert("RGB"); f = float(r.uniform(1, 2.4)); n = min(round(d.S / f), *im.size); got = [im.crop((x, y, x + n, y + n)) for x, y in ((int(r.integers(0, im.width - n + 1)), int(r.integers(0, im.height - n + 1))) for _ in range(4))]
        a = np.asarray(max(got, key=lambda c: float(np.asarray(c.convert("L").resize((80, 80))).std())).resize((d.S, d.S), d.L.BICUBIC)).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), float(r.uniform(.3, 1.3))) if r.random() < .6 else a
        if r.random() < .8:  # grain: stronger in the shadows or even, finer or coarser, some of it in color
            g, h = (cv2.GaussianBlur(r.normal(0, 1, (d.S, d.S, c)).astype(np.float32), (0, 0), float(r.uniform(.35, .9))).reshape(d.S, d.S, c) for c in (1, 3)); g, h = g / g.std(), h / h.std(); k = float(np.exp(r.uniform(np.log(.7), np.log(11)))); a = a + k * (g + float(r.uniform(0, .7)) * h) * (1.3 - .8 * a.mean(2, keepdims=True) / 255 if r.random() < .6 else 1)
        if r.random() < .4: a = a + float(r.uniform(.2, .9)) * (a - cv2.GaussianBlur(a, (0, 0), float(r.uniform(.7, 1.6))))
        im = Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)); return (d.save(im, "JPEG", quality=int(r.integers(82, 98)), subsampling=int(r.choice((0, 2, 2)))) if r.random() < .85 else d.save(im, "PNG", compress_level=1)), r
    if kind == "png":  # a photo from a lossless collection: at its own size, or at most halved, so its natural grain stays
        im = Image.open(near(what)).convert("RGB"); k = 1. if r.random() < .5 else float(r.uniform(.5, 1)); k = max(k, (d.S + 1) / min(im.size)); im = im.resize((round(im.width * k), round(im.height * k)), d.L.LANCZOS) if k != 1 else im
        got = [im.crop((x, y, x + d.S, y + d.S)) for x, y in ((int(r.integers(0, im.width - d.S + 1)), int(r.integers(0, im.height - d.S + 1))) for _ in range(5))]
        im = max(got, key=lambda c: float(np.abs(np.diff(np.asarray(c.convert("L").resize((160, 160))).astype(float))).mean())); return (d.save(im, "JPEG", quality=int(r.integers(94, 99)), subsampling=0) if r.random() < .5 else d.save(im, "PNG", compress_level=1)), r
    if kind != "svg": return d.clean(kind, what, seed)
    w = int(r.integers(d.S, 2200)); f = Path(tempfile.gettempdir()) / f"picker-{seed}.png"
    try:
        subprocess.run(["resvg", "-w", str(w), what, str(f)], check=True, capture_output=True, timeout=20); im = Image.open(f).convert("RGBA")
    finally: f.unlink(missing_ok=True)
    if min(im.size) < d.S: k = Image.new("RGBA", (max(d.S, im.width), max(d.S, im.height)), (0, 0, 0, 0)); k.paste(im, ((k.width - im.width) // 2, (k.height - im.height) // 2)); im = k
    ground = "white" if r.random() < .75 else tuple(int(v) for v in r.integers(0, 256, 3)); im = Image.alpha_composite(Image.new("RGBA", im.size, ground), im).convert("RGB"); best = (-1, None)
    for _ in range(8):
        x, y = (int(r.integers(0, n - d.S + 1)) for n in im.size); c = im.crop((x, y, x + d.S, y + d.S)); e = float(np.asarray(c.convert("L").resize((80, 80))).std())
        if e > best[0]: best = (e, c)
    if best[0] < 4: raise ValueError("nothing to see")
    return (d.save(best[1], "PNG") if r.random() < .5 else d.save(best[1], "WEBP", lossless=True)), r

def step(im, op, r):
    """One more damage: the pixels on the grid of the original, the file itself (its own pixels and what it says), and how strong it was where that can be compared"""
    if op in LOSSY:
        q = int(r.integers(*STRENGTH[op])); x, i = d.save(im, "JPEG", quality=q, subsampling=int(r.choice((0, 2, 2)))) if op == "jpg" else d.save(im, "WEBP", quality=q) if op == "webp" else d.save(im, "AVIF", quality=q, speed=9); return x, (x, i), 100 - q
    if op == "smaller": f = float(np.exp(r.uniform(np.log(1.25), np.log(8)))); return *shrunk(im.resize((round(d.S / f),) * 2, d.L.LANCZOS), int(r.integers(70, 96)) if r.random() < .6 else None), f
    x, i = d.hurt(im, op, r); return x, (x, i), None

def shrunk(s, q):
    """A really smaller file, a thumbnail or a web size. The app enlarges it only to compare."""
    s, i = d.save(s, "JPEG", quality=q) if q else d.save(s, "PNG", compress_level=1); return Image.fromarray(cv2.resize(np.asarray(s), (d.S, d.S), interpolation=cv2.INTER_CUBIC)), (s, i)

def pieces(a, n, r):
    """n places with something to see, not on top of each other"""
    g = a.astype(np.float32).mean(2); at = []; places = [tuple(int(v) for v in r.integers(0, d.S - T + 1, 2)) for _ in range(80)]; look = {p: float(g[p[0]:p[0] + T, p[1]:p[1] + T].std()) for p in places}
    if max(look.values()) < 3: return None
    for y, x in [*(p for p in places if look[p] > 3), max(look, key=look.get)]:
        if len(at) < n and all(abs(y - v) + abs(x - u) > T // 2 for v, u in at): at.append((y, x))
    return (at * n)[:n]

def finish(src, V, files, tree, n, r):
    a = np.stack([np.asarray(v) for v in V]); at = pieces(a[0], n, r)
    if not at: return None
    cut = np.stack([a[:, y:y + T, x:x + T] for y, x in at]); moved = [round(float(np.abs(a[0].astype(int) - v).mean()), 3) for v in a]
    return dict(kind=src[0], src=str(src[1]), tree=tree, moved=moved, bytes=[i["bytes"] for _, i in files], side=[f.width for f, _ in files]), cut, [(np.asarray(f), i) for f, i in files]

def family(src):
    try: (im, info), r = picture(src)
    except Exception: return None
    V, files, tree = [im], [(im, info)], [(-1, "original", None)]
    for n in range(1, SIZE):
        up = 0 if n == 1 or r.random() < .55 else int(r.integers(1, n)); op = str(r.choice(("smaller", *d.OPS, *LOSSY))); x, f, s = step(V[up], op, r)
        if op in ("enlarge", "smaller") and r.random() < .35: x, f, s = step(x, "jpg", r)[:2] + (None,)  # saved again at the bigger size
        V.append(x); files.append(f); tree.append((up, op, s))
    return finish(src, V, files, tree, PIECES, r)

def tested(src):
    """The original and every copy other programs make of it: all worse than the original"""
    try: (im, info), r = picture(src)
    except Exception: return None
    V, files, tree = [im], [(im, info)], [(-1, "original", None)]; add = lambda n, x, f: (V.append(x), files.append(f), tree.append((0, n, None)))
    for _, n, x, i in d.test_copies(im): add(n, x, (x, i))
    for n, k, q in (("half size", 2, None), ("a quarter of the size, JPG 80", 4, 80)): add(n, *shrunk(d.ff(im, f"scale={d.S // k}:{d.S // k}:flags=area", d.S // k, d.S // k), q))
    return finish(src, V, files, tree, 9, r)

def order(tree):
    """known[a][b]: 1 if a is known to be better than b. One made from the other, or both from the same one by the same damage, one more strongly."""
    n = len(tree); K = np.zeros((n, n), bool)
    for b in range(n):
        a = tree[b][0]
        while a >= 0: K[a, b] = True; a = tree[a][0]
    for a in range(n):
        for b in range(n):
            (u, p, s), (v, q, t) = tree[a], tree[b]
            if a != b and u == v and p == q and s is not None and t is not None and (t - s > 12 if p in LOSSY else t / s > 1.3): K[a, b] = True
    return K | (K[:, :, None] & K[None]).any(1)  # better than something better than b

def make(out, part, parts, sources, how=""):
    import quality; net = quality.Measurer(); J = json.load(open(sources))[int(part)::int(parts)]; out = Path(out); out.mkdir(parents=True, exist_ok=True); cuts, rows, small, t0 = None, [], [], time.time()
    if sys.platform == "win32": ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)  # low priority, also for the workers
    with Pool(6) as pool:
        for n, got in enumerate(pool.imap_unordered(tested if how else family, J, 2), 1):
            if got:
                row, cut, files = got; boxes = quality.spots(files[0][0]); m = [net(f, np.eye(3), boxes, d.S, d.S) for f in files]; N = len(m)
                cuts = np.lib.format.open_memmap(out / f"pieces-{part}.npy", "w+", np.uint8, (len(J), *cut.shape)) if cuts is None else cuts; cuts[len(rows)] = cut; rows.append(row);  # straight to disk; skipped pictures leave empty places at the end
                small.append(np.stack([quality.pair(m[i], m[j]) for i in range(N) for j in range(i + 1, N)]))
            if n % 200 == 0: print(n, "of", len(J), round(time.time() - t0), "s", flush=True)
    cuts.flush(); np.save(out / f"small-{part}.npy", np.stack(small)); json.dump(rows, open(out / f"families-{part}.json", "w")); print(len(rows), "families,", len(J) - len(rows), "skipped", round(time.time() - t0), "s")

def check(out, how=""):
    out = Path(out); R = []; size = pairs = same = 0; ops, srcs = Counter(), Counter()
    for f in sorted(out.glob("families-*.json")):
        q = json.load(open(f)); p, x = (np.load(out / f.name.replace("families", k).replace("json", "npy"), mmap_mode="r") for k in ("pieces", "small")); N = p.shape[2]
        assert len(p) >= len(q) == len(x) and p.shape[3:] == (T, T, 3) and x.shape[1:] == (N * (N - 1) // 2, 24) and np.isfinite(x).all(), (p.shape, x.shape); size += p[0].nbytes * len(q); R += q
        for k in range(0, len(q), max(1, len(q) // 40)): assert all(np.abs(p[k, :, v].astype(int) - p[k, :, 0]).mean() < .02 for v in range(N) if q[k]["moved"][v] == 0) and p[k].std() > 1  # the pieces belong to their family
    for r in R:
        K = order(r["tree"]); assert not (K & K.T).any() and not K.diagonal().any() and K[0, 1:].all(); pairs += int(K.sum()); same += sum(v < .05 for v in r["moved"][1:]); ops.update(t[1] for t in r["tree"][1:]); srcs[r["src"]] += 1
    N = len(R[0]["tree"]); print(f"{out.name}: {len(R)} families of {N} from {len(srcs)} pictures {dict(Counter(r['kind'] for r in R))}, {size / 2**30:.1f} GB, {pairs} pairs with a known better one ({pairs / len(R):.0f} of {N * (N - 1) // 2} a family); {same} copies equal to their original; original is the biggest file in {np.mean([np.argmax(r['bytes']) == 0 for r in R]):.0%}\n  ", dict(ops.most_common()))

if __name__ == "__main__": {"make": make, "check": check}[sys.argv[1]](*sys.argv[2:])
