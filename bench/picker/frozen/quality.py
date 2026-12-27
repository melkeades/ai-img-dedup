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
    A, B = shape(a["M"]), shape(b["M"]); inter = cv2.intersectConvexConvex(A, B)[0]; aa, ab = cv2.contourArea(A), cv2.contourArea(B)
    hue = float(np.linalg.norm(np.nanmean(a["hue"][on] - b["hue"][on], 0))) if on.any() else 0.
    f = [lr(ra, rb, 1), lr(a["px"], b["px"], 1), band(.2, .45), band(.45, .7), band(.7, .88), band(.88, 1), m("block"), m("noise"), m("sharp"), m("chroma"),
         float((a["tone"] < 1.5) - (b["tone"] < 1.5)) * -1, lr(a["tone"], b["tone"], 2), m("light"), a["clip0"] - b["clip0"], a["clip1"] - b["clip1"], a["gaps"] - b["gaps"], a["flat"] - b["flat"],
         a["tables"] - b["tables"] if a["jpeg"] and b["jpeg"] else 0., a["camera"] - b["camera"], lr(a["bytes"], b["bytes"], 1),
         (aa - inter) / max(aa, 1e-6), -(ab - inter) / max(ab, 1e-6), hue, lr(np.nanmax(np.where(np.isfinite(sa), MID, 0)), np.nanmax(np.where(np.isfinite(sb), MID, 0)), 1)]
    return np.nan_to_num(np.array(f, np.float32), nan=0., posinf=20, neginf=-20)


def at_least_as_good(measured):
    """n x n: how sure it is that copy i is at least as good as copy j. And how sure that the two are equally good."""
    if not hasattr(at_least_as_good, "net"):
        at_least_as_good.net = Small(Path(__file__).parent / "best.npz")
    net = at_least_as_good.net; n = len(measured); ij = [(i, j) for i in range(n) for j in range(i + 1, n)]
    x = np.stack([pair(measured[i], measured[j]) for i, j in ij]); y = -x; e = NAMES.index("huegap"); y[:, e] = x[:, e]
    p, q = (np.stack([net(np.clip(v / net.z[f"{k}_k"], -6, 6), "f.", k) for k in range(net.n)]).mean(0) for v in (x, y))
    p = (p + q[:, [1, 0, 2, 3]]) / 2; good, same = np.ones((n, n)), np.zeros((n, n))
    for (i, j), v in zip(ij, p):
        good[i, j], good[j, i] = v[0] + v[2], v[1] + v[2]; same[i, j] = same[j, i] = v[2]
    return good, same
