"""Which copy is the best one? Every copy in a group is measured on the SAME spots of the picture, at its own full
resolution, so a bigger file or more pixels only count if they hold more of the picture."""
import warnings
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from vision import Small, load

warnings.filterwarnings("ignore", "Mean of empty|All-NaN|Degrees of freedom")  # a copy may show none of the spots
SPOTS = 40  # places looked at in each group
FREQ = np.geomspace(6, 3000, 29)  # detail sizes: waves across the width of the reference picture
MID = np.sqrt(FREQ[1:] * FREQ[:-1])


def spots(ref, n=SPOTS, cell=1 / 14):
    """Boxes (x, y, w, h, as shares) in the reference with the most to see, spread out, and some flat ones for noise."""
    H, W = ref.shape[:2]
    g = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY).astype(np.float32)
    w = max(cell, 24 / W); h = min(.5, w * W / H)
    xs, ys = np.arange(0, 1 - w + 1e-9, w / 2), np.arange(0, 1 - h + 1e-9, h / 2)
    got = [(float(np.abs(cv2.Laplacian(g[int(y * H):int((y + h) * H), int(x * W):int((x + w) * W)], cv2.CV_32F)).mean()), x, y) for y in ys for x in xs]
    got.sort(reverse=True); out = []
    for s, x, y in got:
        if all(abs(x - a) >= w * .99 or abs(y - b) >= h * .99 for a, b, *_ in out):
            out.append((x, y, w, h))
            if len(out) >= n:
                break
    return out


def read(path):
    """A whole image and what its file says. Decoding is the only part left to the CPU."""
    path = Path(path); a = load(path); a = a if a.flags.writeable else a.copy()
    with Image.open(path) as im:
        q = getattr(im, "quantization", None) or {}; exif = im.getexif(); fmt = im.format
    return a, dict(tables=float(np.mean([np.mean(v) for v in q.values()])) if q else 0., jpeg=fmt == "JPEG", camera=int(271 in exif or 272 in exif), bytes=path.stat().st_size)


class Measurer:
    def __init__(self, device="cuda"):
        import torch
        self.t, self.F, self.device = torch, torch.nn.functional, torch.device(device); T = lambda v: torch.tensor(v, device=self.device, dtype=torch.float32)
        self.luma = T([.299, .587, .114]); self.soft = np.exp(-np.arange(-4, 5) ** 2 / (2 * 1.2 ** 2)); self.soft /= self.soft.sum()
        self.xyz = T([[.412453, .357580, .180423], [.212671, .715160, .072169], [.019334, .119193, .950227]]) / T([.950456, 1, 1.088754])[:, None]; self.freq = T(FREQ)

    def blur(self, g):
        """A slight blur, by adding shifted copies: unlike a convolution it needs no setup for each new size."""
        n, h, w = g.shape; g = self.F.pad(g[:, None], (4,) * 4, mode="reflect")[:, 0]
        g = sum(float(k) * g[:, i:i + h] for i, k in enumerate(self.soft)); return sum(float(k) * g[:, :, i:i + w] for i, k in enumerate(self.soft))

    def lab(self, p):
        """sRGB (0 to 1, last axis) to CIELAB."""
        t = self.t; p = t.where(p > .04045, ((p + .055) / 1.055) ** 2.4, p / 12.92) @ self.xyz.T; f = t.where(p > .008856, p.clamp(min=1e-6) ** (1 / 3), 7.787 * p + 16 / 116)
        return 116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])

    def spectrum(self, g, px_per_ref):
        """Energy per detail size of each patch, in dB. Sizes the patches have no pixels for stay empty."""
        t = self.t; n, h, w = g.shape; win = lambda k: t.hann_window(k, False, device=self.device); g = (g - g.mean((1, 2), keepdim=True)) * win(h)[:, None] * win(w)
        N = next((k for k in (32, 64, 128, 256, 384, 512, 768, 1024, 1536, 2048) if k >= max(h, w)), max(h, w))  # few sizes: the GPU gets ready for each one
        e = t.fft.rfft2(g, s=(N, N)).abs().square().flatten(1) / (h * w); f = t.hypot(t.fft.fftfreq(N, device=self.device)[:, None], t.fft.rfftfreq(N, device=self.device)[None]).flatten() * px_per_ref  # waves across the reference width
        at = t.bucketize(f, self.freq, right=True); size = len(FREQ) + 1; count = t.bincount(at, minlength=size)[1:-1]; s = t.zeros(n, size, device=self.device).index_add_(1, at, e)[:, 1:-1]
        out = (10 * t.log10(s / count + 1e-3)).cpu().numpy(); out[:, (count.cpu().numpy() * (h * w / N ** 2) < 3) | (MID > px_per_ref * .5)] = np.nan
        return out

    def blocks(self, g):
        """How visible the 8 x 8 grid of JPEG is, at whatever offset the grid sits: 0 is not at all."""
        t = self.t; out = 0.
        for d in (g.diff(dim=2).abs().mean(1), g.diff(dim=1).abs().mean(2)):
            n = d.shape[1] // 8 * 8
            if n >= 32:
                m = d[:, :n].view(len(d), -1, 8).mean(1).sort(1).values; rest = m[:, :7]
                out = out + ((m[:, 7] + .05) / (rest.mean(1) + .05)).log() - ((rest[:, 6] + .05) / (rest.mean(1) + .05)).log()
        return out / 2

    def __call__(self, image, M, boxes, ref_w, ref_h):
        """image: from read(). M maps this image (0 to 1) onto the reference (0 to 1)."""
        t, F = self.t, self.F; pixels, about = image; H, W = pixels.shape[:2]; M = np.asarray(M)[:2]; Mi = np.linalg.inv(np.vstack([M, [0, 0, 1]]))[:2]
        size = abs(np.linalg.det(M[:, :2]))  # the share of the reference this image spans, over its edges too
        px = (W * H / (size * ref_w * ref_h)) ** .5 * ref_w  # this image's pixels across the reference width
        n = len(boxes); out = dict(spec=np.full((n, len(MID)), np.nan), hue=np.full((n, 2), np.nan), **{k: np.full(n, np.nan) for k in ("block", "noise", "chroma", "light", "sharp")})
        with t.inference_mode():
            a = t.from_numpy(np.ascontiguousarray(pixels)).to(self.device)
            c = np.array([[[x, y, 1], [x + w, y, 1], [x, y + h, 1], [x + w, y + h, 1]] for x, y, w, h in boxes]) @ Mi.T * (W, H); lo, hi = c.min(1), c.max(1)
            w, h = np.maximum(1, np.round((hi - lo).mean(0))).astype(int) if n else (0, 0); at = np.round((lo + hi - (w, h)) / 2).astype(int); on = np.flatnonzero((lo > -2).all(1) & (hi < (W + 2, H + 2)).all(1))
            if len(on) and 10 <= w <= W and 10 <= h <= H:
                at = np.clip(at, 0, (W - w, H - h)); p = t.stack([a[at[i, 1]:at[i, 1] + h, at[i, 0]:at[i, 0] + w] for i in on]).float(); g = p @ self.luma; L, A, B = self.lab(p / 255)
                mean = lambda v: v.mean((1, 2)); spread = lambda v: v.std((1, 2), correction=0); q = g.diff(n=2, dim=1).diff(n=2, dim=2).abs().flatten(1); soft = self.blur(g)
                got = dict(block=self.blocks(g) * t.ones(len(on), device=self.device), noise=q.kthvalue(max(1, round(.2 * (q.shape[1] - 1)) + 1), 1).values, chroma=mean(t.hypot(A, B)), light=spread(L), sharp=(g - soft).abs().amax((1, 2)) / (spread(g) + 2))
                v = t.stack([*got.values(), mean(A), mean(B)]).cpu().numpy(); out["hue"][on] = v[-2:].T; out["spec"][on] = self.spectrum(g, px)
                for k, r in zip(got, v): out[k][on] = r
            s = a[::max(1, H // 700), ::max(1, W // 700)].reshape(-1, 3); hist = t.stack([t.bincount(s[:, k].long(), minlength=256) for k in range(3)]).double() / len(s); s = s.float(); r, b = s[:, 0] - s[:, 1], s[:, 2] - s[:, 1]
            k = max(2, min(H, W) // 60); flat = t.stack([v.reshape(-1, 3).float().std(0, correction=0).amax() for v in (a[:k], a[-k:], a[:, :k], a[:, -k:])]) < 2.5
            hist = hist.cpu().numpy(); gray, tone, flat = t.stack([r.abs().mean() + b.abs().mean(), t.maximum(r.std(correction=0), b.std(correction=0)), flat.sum().float()]).cpu().tolist()
        mid = hist[1][8:248]; used = np.flatnonzero(mid > 0); gaps = float((mid[used[0]:used[-1] + 1] == 0).mean()) if len(used) > 30 else 0.
        return dict(w=W, h=H, px=px, span=size, **out, clip0=float(hist[:, :2].sum(1).mean()), clip1=float(hist[:, 254:].sum(1).mean()), gaps=gaps, gray=gray, tone=tone, flat=int(flat), M=M, **about)


def real(m, on):
    """The finest detail the copy really holds, in waves across the reference: where its energy falls away from the slope every photo has."""
    s = np.nanmean(m["spec"][on], 0) if on.any() else np.full(len(MID), np.nan)
    ok = np.isfinite(s)
    if ok.sum() < 6:
        return s, m["px"] / 2
    w = s + 20 * np.log10(MID)  # photos fall by about this much, so what is left is level until the detail ends
    base = np.nanmedian(w[ok][2:max(6, ok.sum() // 2)]); low = np.flatnonzero(ok & (w < base - 14))
    low = [i for i in low if i > 4]
    return s, float(min(MID[low[0]] if low else 1e9, m["px"] / 2))


def shape(M):
    return (M[:, :2] @ np.array([[0, 1, 1, 0], [0, 0, 1, 1]], float) + M[:, 2:]).T.astype(np.float32)


NAMES = ["real", "pixels", "low", "midband", "high", "highest", "blocks", "noise", "sharp", "colour", "colourless", "tone", "contrast", "clip0", "clip1", "gaps", "flat",
         "tables", "camera", "bytes", "more", "less", "huegap", "finest"]


def pair(a, b):
    """What speaks for a over b, one number per clue; turning the pair round flips every sign (except how far the colours are apart)."""
    on = np.isfinite(a["block"]) & np.isfinite(b["block"])
    sa, ra = real(a, on); sb, rb = real(b, on)
    both = np.isfinite(sa) & np.isfinite(sb); k = np.flatnonzero(both); d = np.where(both, sa - sb, 0)
    d = d - (np.median(d[k[1:6]]) if len(k) > 6 else 0)  # contrast changes lift all sizes alike
    band = lambda lo, hi: float(np.mean(d[k[int(len(k) * lo):max(int(len(k) * lo) + 1, int(len(k) * hi))]])) if len(k) else 0.
    m = lambda key: float(np.nanmean(a[key][on]) - np.nanmean(b[key][on])) if on.any() else 0.
    lr = lambda x, y, e: float(np.log((x + e) / (y + e)))
    A, B = shape(a["M"]), shape(b["M"]); aa, ab = cv2.contourArea(A), cv2.contourArea(B)
    inter = min(aa, ab) if np.abs(A - B).max() < .005 else cv2.intersectConvexConvex(A, B)[0]  # OpenCV gets nearly identical shapes wrong, now and then completely
    hue = float(np.linalg.norm(np.nanmean(a["hue"][on] - b["hue"][on], 0))) if on.any() else 0.
    f = [lr(ra, rb, 1), lr(a["px"], b["px"], 1), band(.2, .45), band(.45, .7), band(.7, .88), band(.88, 1), m("block"), m("noise"), m("sharp"), m("chroma"),
         float((a["tone"] < 1.5) - (b["tone"] < 1.5)) * -1, lr(a["tone"], b["tone"], 2), m("light"), a["clip0"] - b["clip0"], a["clip1"] - b["clip1"], a["gaps"] - b["gaps"], a["flat"] - b["flat"],
         a["tables"] - b["tables"] if a["jpeg"] and b["jpeg"] else 0., a["camera"] - b["camera"], lr(a["bytes"], b["bytes"], 1),
         (aa - inter) / max(aa, 1e-6), -(ab - inter) / max(ab, 1e-6), hue, lr(np.nanmax(np.where(np.isfinite(sa), MID, 0)), np.nanmax(np.where(np.isfinite(sb), MID, 0)), 1)]
    return np.nan_to_num(np.array(f, np.float32), nan=0., posinf=20, neginf=-20)


def swapped(x):
    """The clues of pair(b, a), from those of pair(a, b). What a shows more of is what b shows less of: a plain minus would mix those two up."""
    y = -x; more, less, hue = (NAMES.index(k) for k in ("more", "less", "huegap")); y[:, more], y[:, less], y[:, hue] = -x[:, less], -x[:, more], x[:, hue]
    return y


def at_least_as_good(measured):
    """n x n: how sure it is that copy i is at least as good as copy j. And how sure that the two are equally good."""
    if not hasattr(at_least_as_good, "net"):
        at_least_as_good.net = Small(Path(__file__).parent / "best.npz")
    net = at_least_as_good.net; n = len(measured); ij = [(i, j) for i in range(n) for j in range(i + 1, n)]
    x = np.stack([pair(measured[i], measured[j]) for i, j in ij]); y = swapped(x)
    p, q = (np.stack([net(np.clip(v / net.z[f"{k}_k"], -6, 6), "f.", k) for k in range(net.n)]).mean(0) for v in (x, y))
    p = (p + q[:, [1, 0, 2, 3]]) / 2; good, same = np.ones((n, n)), np.zeros((n, n))
    for (i, j), v in zip(ij, p):
        good[i, j], good[j, i] = v[0] + v[2], v[1] + v[2]; same[i, j] = same[j, i] = v[2]
    return good, same


# ---------------------------------------------------------------- enlarged copies: big files with little in them

def looks_enlarged(m):
    """Whether a copy holds much less detail than its pixels could: a quick first look."""
    return m["px"] / 2 >= 1.6 * real(m, np.isfinite(m["block"]))[1]


LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
CHROMA = [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99] + [99] * 32
SHRINKS, JPGS = (1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 15), (95, 80, 60, 35)


class Enlarged:
    """Tells, on the GPU, whether one copy is only a shrunk and enlarged version of another."""
    def __init__(self, device="cuda"):
        import torch
        self.t, self.F, self.device = torch, torch.nn.functional, torch.device(device); T = lambda v: torch.tensor(np.asarray(v), device=self.device, dtype=torch.float32)
        self.kept = {}; k, n = np.mgrid[:8, :8]; self.dct = T(np.cos((2 * n + 1) * k * np.pi / 16) * np.where(k, .5, 8 ** -.5)); self.ycc = T([[.299, .587, .114], [-.168736, -.331264, .5], [.5, -.418688, -.081312]]); self.rgb = T([[1, 0, 1.402], [1, -.344136, -.714136], [1, 1.772, 0]])
        scale = [5000 // q if q < 50 else 200 - 2 * q for q in JPGS]; self.steps = [T([np.clip((np.array(v) * k + 50) // 100, 1, 255) for k in scale]).view(-1, 1, 1, 8, 8) for v in (LUMA, CHROMA)]

    def level(self, z):
        return z.round().clamp(0, 255)

    def share(self, n, m, lo, hi):
        """How much each of n pixels gives to pixels lo to hi, when they are averaged down to m. And which of the n those need."""
        t = self.t; k = n / m; a, b = int(lo * k), min(n, int(np.ceil(hi * k - 1e-9))); at = t.arange(lo, hi, device=self.device, dtype=t.float64)[:, None] * k; p = t.arange(a, b, device=self.device, dtype=t.float64)
        return ((t.minimum(at + k, p + 1) - t.maximum(at, p)).clamp(min=0) / k).float(), a, b

    def shrink(self, z, h, w):
        for k in ((z.shape[-2], h), (z.shape[-1], w)):  # most windows are the same size, so these are kept
            if k not in self.kept:
                self.kept.update({k: self.share(*k, 0, k[1])[0]})
        z = self.level(self.kept[z.shape[-2], h] @ z @ self.kept[z.shape[-1], w].T)
        if len(self.kept) > 500:
            self.kept.clear()
        return z

    def enlarge(self, z, size, kind):
        return self.level(self.F.interpolate(z, size, mode=kind, align_corners=False))

    def saved(self, c, step):
        """One colour plane after JPG's rounding, at every quality."""
        q, _, h, w = c.shape; b = c.view(q, h // 8, 8, w // 8, 8).transpose(2, 3) - 128; f = self.dct @ b @ self.dct.T
        return self.level((self.dct.T @ ((f / step).round() * step) @ self.dct).transpose(2, 3).reshape(-1, 1, h, w) + 128)

    def jpg(self, z):
        """One picture (1 x 3 x h x w) after a JPG save at each quality in JPGS, colours at half size as usual."""
        F = self.F; h, w = z.shape[-2:]; y = F.pad(self.t.einsum("ij,njhw->nihw", self.ycc, z), (0, -w % 16, 0, -h % 16), mode="replicate"); y = self.level(y + self.t.tensor([0., 128, 128], device=self.device).view(1, 3, 1, 1))
        lum = self.saved(y[:, :1], self.steps[0]); c = [F.interpolate(self.saved(self.level(F.avg_pool2d(y[:, i:i + 1], 2)), self.steps[1]), scale_factor=2, mode="bilinear", align_corners=False) - 128 for i in (1, 2)]
        return self.level(self.t.einsum("ij,njhw->nihw", self.rgb, self.t.cat([lum, *c], 1)))[..., :h, :w]

    def closest(self, x, y):
        """How near x can be brought to y (in brightness levels) by shrinking and enlarging it, with or without a JPG save, and the shrink that took."""
        h, w = y.shape[-2:]; miss = lambda z: (z - y).square().mean((1, 2, 3)).sqrt(); kinds = ("bicubic", "bilinear")
        small = [self.shrink(x, max(8, round(h / f)), max(8, round(w / f))) for f in SHRINKS]
        got = self.t.cat([miss(x), miss(self.jpg(x)), *(miss(self.enlarge(s, (h, w), k)) for s in small for k in kinds)]).tolist(); n = 1 + len(JPGS)
        tries = sorted((v, i // 2, kinds[i % 2]) for i, v in enumerate(got[n:])); best = [(min(got[:n]), 1.), (tries[0][0], SHRINKS[tries[0][1]])]
        more = self.t.stack([miss(self.enlarge(self.jpg(small[i]), (h, w), k)).amin() for _, i, k in tries[:2]]).tolist()
        return min(best + [(v, SHRINKS[i]) for v, (_, i, _) in zip(more, tries)])

    def lay(self, pixels, P, w, h):
        """The part of a picture seen in a window of w x h pixels. P maps the picture (0 to 1) onto the window."""
        t = self.t; H, W = pixels.shape[:2]; s = abs(np.linalg.det(P[:, :2] / (W, H))) ** .5; w2, h2 = (max(1, round(W * s)), max(1, round(H * s))) if s < .9 else (W, H)
        back = np.linalg.inv(np.vstack([P, [0, 0, 1]]))[:2] * [[w2], [h2]]; c = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ back.T  # window pixels to pixels of the picture
        lo = np.clip(np.floor(c.min(0)) - 3, 0, (w2 - 1, h2 - 1)).astype(int); hi = np.clip(np.ceil(c.max(0)) + 3, lo + 1, (w2, h2)).astype(int); up = lambda z: t.from_numpy(np.ascontiguousarray(z)).to(self.device).permute(2, 0, 1)[None].float()
        if s < .9:
            (a, x0, x1), (b, y0, y1) = self.share(W, w2, lo[0], hi[0]), self.share(H, h2, lo[1], hi[1]); z = self.level(b @ up(pixels[y0:y1, x0:x1]) @ a.T)
        else:
            z = up(pixels[lo[1]:hi[1], lo[0]:hi[0]])
        x, y = (t.arange(k, device=self.device, dtype=t.float32) + .5 for k in (w, h)); size = hi - lo
        grid = t.stack([(float(back[i, 0]) * x[None] + float(back[i, 1]) * y[:, None] + float(back[i, 2] - lo[i])) * (2 / size[i]) - 1 for i in (0, 1)], -1)
        return self.level(self.F.grid_sample(z, grid[None], mode="bicubic", padding_mode="border", align_corners=False))

    def __call__(self, a, b, ref):
        """Whether b is what is left of a after shrinking it at least 3 times and enlarging it again. a, b: (pixels, measured); ref: the small reference picture.
        Shrinking a must give b, and nothing simple may bring b back to a. Right on 99% of such copies and wrong on none (the pictures of bench/limits.py),
        but heavy noise or sharpening on a soft picture can fool it, so it only suggests."""
        rh, rw = ref.shape[:2]; (pa, ma), (pb, mb) = a, b; cw = min(max(ma["px"], mb["px"]), 1500 * rw / max(rw, rh)); ch = cw * rh / rw
        back = [np.linalg.inv(np.vstack([m["M"][:2], [0, 0, 1]])) for m in (ma, mb)]; e = np.abs(cv2.Laplacian(cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY), cv2.CV_32F)); at = None
        for k in (1, .66, .45):  # the busiest part that both copies show
            w, h = min(900, cw) * k, min(600, ch) * k; best = -1
            for y in np.linspace(0, 1 - h / ch, 6):
                for x in np.linspace(0, 1 - w / cw, 6):
                    c = np.array([[x, y, 1], [x + w / cw, y, 1], [x, y + h / ch, 1], [x + w / cw, y + h / ch, 1]])
                    if all((-.004 <= (c @ B.T)[:, :2]).all() and ((c @ B.T)[:, :2] <= 1.004).all() for B in back):
                        v = float(e[int(y * rh):int((y + h / ch) * rh) + 1, int(x * rw):int((x + w / cw) * rw) + 1].sum())
                        if v > best: best, at = v, (x * cw, y * ch, int(w), int(h))
            if at: break
        if not at or min(at[2:]) < 100:
            return False
        with self.t.inference_mode():
            x, y = (self.lay(p, np.diag([cw, ch]) @ m["M"][:2] - [[0, 0, at[0]], [0, 0, at[1]]], *at[2:]) for p, m in (a, b)); left, f = self.closest(x, y)
            if left > 25 or f < 3 or mb["px"] < 2 * cw / f:
                return False
            return self.closest(y, x)[0] >= (1.5 * max(left, .5) if left <= 12.5 else 3 * left)
