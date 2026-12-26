"""Seeing for ai-img-dedup: read images, match two of them (LoMa-B64, 2026) and compare them once they are lined up."""
import os
from pathlib import Path

import cv2
import numpy as np
import pillow_heif
from PIL import Image, ImageOps, UnidentifiedImageError

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = None
cv2.setNumThreads(1)  # the pools already use every core
SIDE = 1024  # the longest side of the copy that is embedded and matched
MATCH = 640  # and of the one LoMa sees


def load(path, side=None):
    """RGB pixels, upright, on white where transparent, at most `side` long."""
    im = Image.open(path)
    if side:
        im.draft("RGB", (side * 2, side * 2))
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
        im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
    elif im.mode.startswith("I;16") or im.mode == "I":
        im = Image.fromarray((np.asarray(im).astype(np.float32) / 257).clip(0, 255).astype(np.uint8))
    im = im.convert("RGB")
    if side and max(im.size) > side:
        im.thumbnail((side, side), Image.LANCZOS)
    return np.asarray(im)


def turned(a, k):
    """One of the 8 ways to lay an image: k % 4 quarter turns to the left, then mirrored from 4 on."""
    a = np.rot90(a, k % 4)
    return np.ascontiguousarray(a[:, ::-1] if k >= 4 else a)


def shrink(task):
    """Read one image and save the copy that everything but the final quality check works on. Gives its upright size and frame count."""
    path, out = task
    try:
        with Image.open(path) as im:
            w, h = im.size
            frames = getattr(im, "n_frames", 1)
            if im.getexif().get(274, 1) >= 5:  # a photo stored on its side
                w, h = h, w
        out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(load(path, SIDE)).save(out, "JPEG", quality=95, subsampling=0)
        return w, h, frames, None
    except UnidentifiedImageError:
        return 0, 0, 0, "not a readable image"
    except Exception as e:
        return 0, 0, 0, f"{type(e).__name__}: {e}"


def read_small(path):
    return cv2.cvtColor(cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


# ---------------------------------------------------------------- the vector space

class Embedder:
    """DINOv3 (Meta, 2025). Each image becomes 8 vectors, one for each way it can lie, so turned and mirrored copies land together."""
    name, size, dim = "timm/vit_large_patch16_dinov3.lvd1689m", 256, 2048

    def __init__(self, device="cuda"):
        import timm, torch
        self.torch, self.device = torch, device
        self.net = timm.create_model("hf-hub:" + self.name, pretrained=True, num_classes=0, img_size=self.size).to(device, torch.bfloat16).eval()
        c = self.net.pretrained_cfg
        self.mean, self.std = (torch.tensor(c[k], device=device).view(1, 3, 1, 1) for k in ("mean", "std"))

    def prepare(self, a):
        return cv2.resize(a, (self.size, self.size), interpolation=cv2.INTER_AREA)

    def vectors(self, prepared):
        """Images from prepare() to (n, 8, dim) in int8."""
        t, F = self.torch, self.torch.nn.functional
        with t.inference_mode():
            x = t.from_numpy(np.stack(prepared)).to(self.device).permute(0, 3, 1, 2).float() / 255
            r = [t.rot90(x, k, (2, 3)) for k in range(4)]
            x = t.stack(r + [v.flip(3) for v in r], 1).flatten(0, 1)
            f = t.cat([self.net.forward_features(((b - self.mean) / self.std).to(t.bfloat16)) for b in x.split(128)]).float()
            v = t.cat([F.normalize(f[:, 0], dim=1), F.normalize(f[:, self.net.num_prefix_tokens:].mean(1), dim=1)], 1)
            v = v / v.abs().amax(1, keepdim=True) * 127
            return v.round().to(t.int8).view(len(prepared), 8, -1).cpu().numpy()


def neighbours(V, near=16, least=.6, device="cuda", step=256, done=lambda n: None):
    """The nearest images of every image, by brute force on the GPU. V: (n, 8, dim) int8. Gives (i, j, k, similarity): turned(i, k) lies like j."""
    import torch
    F = torch.nn.functional; n = len(V); out = {}
    with torch.inference_mode():
        up = F.normalize(torch.from_numpy(V[:, 0]).to(device).float(), dim=1).half()
        for s in range(0, n, step):
            q = F.normalize(torch.from_numpy(V[s:s + step]).to(device).float(), dim=2).half(); m = len(q)
            S = (q.flatten(0, 1) @ up.T).float().view(m, 8, n); best, k = S.max(1); k[S[:, 0] >= best - .02] = 0  # upright, unless turning it is clearly nearer
            best[torch.arange(m), torch.arange(s, s + m)] = -1
            v, j = best.topk(min(near, n - 1) if n > 1 else 0, 1); kk = k.gather(1, j); on = v >= least
            for i, b, c, d in zip((on.nonzero()[:, 0] + s).tolist(), j[on].tolist(), kk[on].tolist(), v[on].tolist()):
                if (b, i) not in out or out[b, i][1] < d:
                    out.pop((b, i), None); out[i, b] = (c, d)
            done(m)
    return [(i, j, k, d) for (i, j), (k, d) in out.items()]


# ---------------------------------------------------------------- matching points

class Matcher:
    batch = 8  # always this many at once: the GPU needs seconds to get ready for each new batch size

    def __init__(self, device="cuda", points=1024):
        import torch
        from dataclasses import replace
        import loma.descriptor.dedode, loma.detector.dad, loma.loma as L
        self.torch, self.points = torch, points
        for m in (loma.descriptor.dedode, loma.detector.dad, L):
            m.device = torch.device(device)
        self.device = torch.device(device)
        self.net = L.LoMa(L.LoMaB64(num_keypoints=points))

    def compile(self):
        """Triton kernels for the slow part: 1.6 times as fast, for half a minute the first time and 3 s after that."""
        d, e = self.net._detector, self.net._descriptor; plain = d.forward_impl, e.forward
        try:
            import triton
            d.forward_impl, e.forward = self.torch.compile(d.forward_impl), self.torch.compile(e.forward)
            self.points_of([np.zeros((MATCH, MATCH, 3), np.uint8)])
        except Exception as x:
            print(f"without Triton: {type(x).__name__}: {str(x)[:200]}", flush=True); d.forward_impl, e.forward = plain

    def points_of(self, images):
        """Points and what they look like, for up to `batch` images from fitted()."""
        t, n = self.torch, len(images)
        with t.inference_mode():
            x = t.from_numpy(np.stack([*images, *[images[0]] * (self.batch - n)])).to(self.device).permute(0, 3, 1, 2).float() / 255
            k = self.net._detector.detect({"image": x}, num_keypoints=self.points)["keypoints"]
            d = self.net._descriptor.describe_keypoints(x, k)["descriptions"]
        return k[:n].float(), d[:n].float()

    def match(self, ka, da, kb, db, least=.1):
        """For each pair in the batch: matching points of a and b, 0 to 1 across each image, and their scores."""
        from loma.loma import filter_matches
        t = self.torch
        with t.inference_mode():
            m, _, s, _ = filter_matches(self.net(ka, kb, da, db)["scores"].float(), least)
            m, s, ka, kb = m.cpu().numpy(), s.cpu().numpy(), ka.cpu().numpy(), kb.cpu().numpy()
        out = []
        for i in range(len(m)):
            on = m[i] >= 0
            out.append(((ka[i][on] + 1) / 2, (kb[i][m[i][on]] + 1) / 2, s[i][on]))
        return out


def fitted(a, side=MATCH):
    """Resized for the matcher: a square, since a batch needs one shape. Points come back as shares of each side."""
    return cv2.resize(a, (side, side), interpolation=cv2.INTER_AREA if max(a.shape[:2]) > side else cv2.INTER_LINEAR)


# ---------------------------------------------------------------- is b a copy of a?

def fit(pa, pb, shape_a, shape_b):
    """The flat move (shift, scale, turn, stretch, slant) that lays b on a, from their matching points, in shares of each side.
    Copies differ by nothing else. None if too few points agree. Shapes are (width, height)."""
    if len(pa) < 10:
        return None
    sa, sb = (np.array(s) * 640 / max(s) for s in (shape_a, shape_b)); qa, qb = pa * sa, pb * sb
    M, on = cv2.estimateAffine2D(qb.astype(np.float32), qa.astype(np.float32), method=cv2.USAC_MAGSAC, ransacReprojThreshold=2.5, maxIters=3000, confidence=.9999)
    if M is None:
        return None
    on = on[:, 0] > 0; s = np.linalg.svd(M[:, :2], compute_uv=False)
    if on.sum() < 10 or s[1] <= 0 or s[0] / s[1] > 2.2 or not .02 < s[0] < 50:
        return None
    err = float(np.median(np.linalg.norm(qb[on] @ M[:, :2].T + M[:, 2] - qa[on], axis=1)))
    return dict(points=len(pa), inliers=int(on.sum()), share=float(on.mean()), err=err), np.vstack([M @ np.diag([*sb, 1.]) / sa[:, None], [0, 0, 1]])


class Comparer:
    """Looks at many lined-up pairs at once on the GPU: how alike they are, and whether their finest details sit in the same places."""
    side, store, block = 896, 1024, 64
    found = ("overlap", "ncc", "ncc_lo", "bad", "f1", "f2", "f3", "e1", "e2", "e3", "drift", "drift_hi", "agree", "blocks")

    def __init__(self, device="cuda"):
        import torch
        self.t, self.F, self.device = torch, torch.nn.functional, torch.device(device)
        g = lambda sigma, r: torch.softmax(-torch.arange(-r, r + 1, device=self.device).float() ** 2 / (2 * sigma ** 2), 0)
        self.k6, self.k12, self.k20 = g(.6, 2), g(1.2, 3), g(2., 6); w = torch.hann_window(self.block, False, device=self.device); self.window = (w[:, None] * w[None]).sqrt()

    def load(self, g):
        """A gray image as stored on the GPU: a square, its edge pixels repeated to the right and below."""
        h, w = g.shape
        return self.t.from_numpy(cv2.copyMakeBorder(g, 0, self.store - h, 0, self.store - w, cv2.BORDER_REPLICATE)).to(self.device, non_blocking=True), w, h

    def blur(self, x, k):
        r = len(k) // 2; F = self.F
        return F.conv2d(F.conv2d(F.pad(x, (r, r, r, r), mode="replicate"), k.view(1, 1, 1, -1)), k.view(1, 1, -1, 1))

    def box(self, x, n):
        return self.F.avg_pool2d(self.F.pad(x, (n // 2,) * 4, mode="replicate"), n, 1)

    def shrink_mask(self, m, n):
        return -self.F.max_pool2d(-m, n, 1, n // 2)

    def lay(self, mips, M, size, canvas):
        """The images as seen from the canvas. M: canvas shares to image shares. Smaller mips stand in where an image is much larger."""
        t, F, n = self.t, self.F, self.side; at = (t.arange(n, device=self.device) + .5)
        x, y = at[None] / canvas[:, :1], at[None] / canvas[:, 1:]; ones = t.ones_like
        u = M[:, 0, 0, None, None] * x[:, None] + M[:, 0, 1, None, None] * y[:, :, None] + M[:, 0, 2, None, None]
        v = M[:, 1, 0, None, None] * x[:, None] + M[:, 1, 1, None, None] * y[:, :, None] + M[:, 1, 2, None, None]
        mask = ((u >= 0) & (u <= 1) & (v >= 0) & (v <= 1) & (x[:, None] <= 1) & (y[:, :, None] <= 1)).float()[:, None]
        grid = t.stack([u.clamp(-.05, 1.05) * size[:, 0, None, None], v.clamp(-.05, 1.05) * size[:, 1, None, None]], -1) * 2 / self.store - 1
        step = ((M[:, 0, 0] * M[:, 1, 1] - M[:, 0, 1] * M[:, 1, 0]).abs() * size.prod(1) / canvas.prod(1)).sqrt(); level = step.log2().clamp(0, len(mips) - 1.001)
        out = t.zeros(len(M), 1, n, n, device=self.device)
        for i, m in enumerate(mips):
            w = (1 - (level - i).abs()).clamp(min=0); on = w > 0
            if on.any():
                out[on] += w[on].view(-1, 1, 1, 1) * F.grid_sample(m[on], grid[on], mode="bicubic", padding_mode="border", align_corners=False)
        return out, mask

    def ncc(self, a, b, mask, n):
        """How alike the two are around every pixel, whatever their brightness and contrast; the spread of each there; where that counts."""
        ma, mb = self.box(a, n), self.box(b, n); va, vb = (self.box(a * a, n) - ma * ma).clamp(min=0), (self.box(b * b, n) - mb * mb).clamp(min=0)
        both = (va * vb).sqrt(); return (self.box(a * b, n) - ma * mb) / both.clamp(min=.03), va, vb, both, self.shrink_mask(mask, n)

    def shifts(self, a, b, mask, most):
        """Where the most textured blocks are (n, most, 2), how far each sits from its twin in pixels, and how clear that is (0 where there is none)."""
        t, F, s, N = self.t, self.F, self.block, self.side; hp = lambda x: x - self.box(x, 15); a, b = hp(a), hp(b); step = s * 3 // 4
        e = t.minimum(F.avg_pool2d(a * a, s, step), F.avg_pool2d(b * b, s, step)) * (F.avg_pool2d(mask, s, step) > .999); n, _, r, c = e.shape
        v, i = e.flatten(1).topk(most, 1); y, x = i // c * step, i % c * step; o = t.arange(s, device=self.device)
        j = ((y[..., None, None] + o[:, None]) * N + x[..., None, None] + o).flatten(1); cut = lambda z: z.flatten(1).gather(1, j).view(n, most, s, s) * self.window
        f = t.fft.rfft2(cut(b)) * t.fft.rfft2(cut(a)).conj(); q = t.fft.fftshift(t.fft.irfft2(f / f.abs().clamp(min=1e-6), s=(s, s)), dim=(-2, -1)); p = q.flatten(2).argmax(2)
        d = t.arange(-2, 3, device=self.device); py, px = (p // s)[..., None] + d, (p % s)[..., None] + d; ok = ((py >= 0) & (py < s))[..., None] & ((px >= 0) & (px < s))[..., None, :]
        near = q.flatten(2).gather(2, (py.clamp(0, s - 1)[..., None] * s + px.clamp(0, s - 1)[..., None, :]).flatten(2)).view(n, most, 5, 5) * ok; total = near.sum((2, 3)); safe = total.clamp(min=1e-4)
        S = t.stack([(near.sum(2) * px).sum(2) / safe - s // 2, (near.sum(3) * py).sum(2) / safe - s // 2], -1); clear = total * ((v > 2) & (total > .12) & (S.abs().amax(2) < 8))
        return t.stack([x, y], -1) + s / 2, S, clear

    def middle(self, x, on, q):
        """A quantile of each row, over the places that count."""
        t = self.t; v = t.where(on, x, t.inf).sort(1).values; n = on.sum(1)
        return v.gather(1, ((n - 1).clamp(min=0) * q).round().long()[:, None])[:, 0], n

    def __call__(self, A, B, maps):
        """A, B: images from load(). maps: b's shares to a's. Gives a list of dicts, and the maps made exact."""
        t, F = self.t, self.F
        with t.inference_mode():
            sa, sb = (t.tensor([x[1:] for x in X], device=self.device).float() for X in (A, B)); canvas = sa * (self.side / sa.amax(1, keepdim=True)).clamp(max=1); canvas = canvas.round()
            def mips(X):
                m = [t.stack([x[0] for x in X])[:, None].float()]
                for _ in range(4): m.append(F.avg_pool2d(m[-1], 2))
                return m
            ma, mb = mips(A), mips(B); M = t.from_numpy(np.stack(maps)).to(self.device).double(); n = len(A); eye = t.eye(3, device=self.device).expand(n, 3, 3)
            a, _ = self.lay(ma, eye, sa, canvas); inv = lambda M: t.linalg.inv(M).float(); b, mask = self.lay(mb, inv(M), sb, canvas); area = canvas.prod(1); out = {"overlap": mask.sum((1, 2, 3)) / area}
            one = t.ones(n, device=self.device); out |= dict(drift=one * 5, drift_hi=one * 5, agree=one * 0, blocks=one * 0)
            for again in (True, False):  # the first look corrects the fit, the second one measures what is left
                P, S, R = self.shifts(a, b, mask, 40 if again else 80); on = R > 0; many = on.sum(1) >= 8; G = t.cat([P / self.side, t.ones_like(P[..., :1])], 2).double(); w = R.double()
                for _ in range(4):
                    W = (w ** 2)[..., None]; N = G.mT @ (G * W) + 1e-9 * eye; C = t.linalg.solve(N, G.mT @ (S.double() * W)); left = (S - G @ C).norm(dim=2)
                    w = R / (1 + (left / (self.middle(left, on, .5)[0][:, None].clamp(max=1e3) + .03)) ** 2)
                if again:  # a point at x on the canvas shows b's x + shift, so b is sampled there instead
                    D = eye.double().clone(); D[:, 0, :] += t.stack([C[:, 0, 0] * canvas[:, 0] / self.side, C[:, 1, 0] * canvas[:, 1] / self.side, C[:, 2, 0]], 1) / canvas[:, :1]
                    D[:, 1, :] += t.stack([C[:, 0, 1] * canvas[:, 0] / self.side, C[:, 1, 1] * canvas[:, 1] / self.side, C[:, 2, 1]], 1) / canvas[:, 1:]
                    M = t.where(many[:, None, None], t.linalg.inv(D) @ M, M); b, mask = self.lay(mb, inv(M), sb, canvas)
                else:
                    left = left.float(); out["blocks"] = on.sum(1).float()
                    for k, v in (("drift", self.middle(left, on, .5)[0]), ("drift_hi", self.middle(left, on, .85)[0]), ("agree", self.middle(R, on, .5)[0])): out[k] = t.where(many, v, out[k])
            small = lambda x: F.avg_pool2d(self.blur(x, self.k20), 4); c, va, vb, both, m = self.ncc(small(a), small(b), self.shrink_mask(mask, 3)[:, :, 1::4, 1::4], 7); c, on = c.abs(), m > 0; w = both.sqrt() * on
            out["ncc"] = (c * w).sum((1, 2, 3)) / w.sum((1, 2, 3)).clamp(min=1); see = (on & (t.maximum(va, vb) > 16)).flatten(1); lo, count = self.middle(c.flatten(1), see, .2)
            out["ncc_lo"] = t.where(count > 20, lo, 0.); out["bad"] = t.where(count > 20, ((c.flatten(1) < .5) & see).sum(1) / count.clamp(min=1), 1.)
            for i in (1, 2, 3):  # detail by size, each half as fine: does it agree, and does one side have more of it?
                if i > 1: a, b, mask = F.avg_pool2d(self.blur(a, self.k6), 2), F.avg_pool2d(self.blur(b, self.k6), 2), mask[:, :, ::2, ::2]
                band = lambda x: self.blur(x, self.k6) - self.blur(x, self.k12); c, va, vb, both, m = self.ncc(band(a), band(b), mask, 13); on = m > 0; w = both.sqrt() * on; k = on.sum((1, 2, 3)).clamp(min=1); mean = lambda x: (x * on).sum((1, 2, 3)) / k
                out[f"f{i}"] = (c * w).sum((1, 2, 3)) / w.sum((1, 2, 3)).clamp(min=1); out[f"e{i}"] = .5 * ((mean(va) + .02) / (mean(vb) + .02)).log()
            v = t.nan_to_num(t.stack([out[k].float() for k in self.found], 1)).cpu().numpy(); return [dict(zip(self.found, map(float, r))) for r in v], M.cpu().numpy()


class Different:
    """The strongest small difference between two copies, on the GPU: something drawn in, taken out or redrawn. Damage from saving, resizing and
    recolouring is spread over the picture and stays low (0.3 to 1); a changed spot sticks out, however small."""
    def __init__(self, device="cuda"):
        import torch
        self.t, self.F, self.device = torch, torch.nn.functional, torch.device(device)

    def box(self, x, n):
        return self.F.avg_pool2d(self.F.pad(x, (n // 2,) * 4, mode="replicate"), n, 1)

    def __call__(self, a, b, M):
        """a, b: small colour pictures. M maps b (0 to 1) onto a. 99 if they share too little to tell."""
        t, F, box = self.t, self.F, self.box
        with t.inference_mode():
            up = lambda p: t.from_numpy(np.ascontiguousarray(p)).to(self.device).permute(2, 0, 1)[None].float(); a, b = up(a), up(b); (h, w), (H, W) = a.shape[-2:], b.shape[-2:]
            back = np.linalg.inv(M); s = (abs(np.linalg.det(back[:2, :2])) * W * H / (w * h)) ** .5  # b's pixels for each of a's
            if s > 1.3:
                b = F.interpolate(b, (max(8, round(H / s)), max(8, round(W / s))), mode="area")
            x, y = (t.arange(w, device=self.device) + .5) / w, (t.arange(h, device=self.device) + .5) / h; u, v = (float(r[0]) * x[None] + float(r[1]) * y[:, None] + float(r[2]) for r in back[:2])
            b = F.grid_sample(b, t.stack([u * 2 - 1, v * 2 - 1], -1)[None].float(), mode="bicubic", padding_mode="border", align_corners=False); mask = ((u > .004) & (u < .996) & (v > .004) & (v < .996))[None, None].float()
            edge = -F.max_pool2d(-mask, 9, 1, 4)
            if edge.sum() < 2000:
                return 99.
            n = 3 if s > .625 else 5 if s > .33 else 9; fine = lambda p: ((p - box(p * mask, 41) / box(mask, 41).clamp(min=.05)) * mask)  # without slow changes of light
            a, b = (fine(box(box(p, n), n)) for p in (a, b)); p, q = a[0].flatten(1), b[0].flatten(1); on = t.ones_like(p[0])
            for _ in range(3):  # how b's colours follow from a's, leaving out what does not fit
                g = t.cat([(p * on) @ p.T, (p * on) @ q.T], 1).double().cpu().numpy(); C = np.linalg.solve(g[:, :3] + np.eye(3) * (1 + 1e-4 * np.trace(g[:, :3])), g[:, 3:]).T
                left = q - t.from_numpy(C).float().to(self.device) @ p; r = left.abs().amax(0); on = (r < 4 * r.median() + 2).float()
            like = (q - left).view_as(b); d = box((left.view_as(b) * edge).abs().amax(1, keepdim=True), 3); busy = box((like * like).mean(1, keepdim=True), 21).clamp(min=0).sqrt()
            return float((d / (3 + .6 * busy + 3 * d[edge > 0].median()) * edge).flatten().topk(40).values[-1])


def read_gray(path):
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_GRAYSCALE)


def turn_matrix(k):
    """Where a point (0 to 1) of an image lands after turned(image, k)."""
    M = np.eye(3)
    for _ in range(k % 4):
        M = np.array([[0, 1, 0], [-1, 0, 1], [0, 0, 1.]]) @ M
    return np.array([[-1, 0, 1], [0, 1, 0], [0, 0, 1.]]) @ M if k >= 4 else M


# ---------------------------------------------------------------- small learned decisions (trained in bench/, run without torch)

class Small:
    """A few small networks whose answers are averaged."""
    def __init__(self, file):
        self.z = dict(np.load(file)); self.n = len({k.split("_")[0] for k in self.z if k[0].isdigit()})

    def __call__(self, x, prefix="", only=None):
        out, nets = 0, range(self.n) if only is None else [only]
        for i in nets:
            h = x
            for n, layer in enumerate((0, 2, 4)):
                h = h @ self.z[f"{i}_{prefix}{layer}.weight"].T + self.z[f"{i}_{prefix}{layer}.bias"]
                h = np.maximum(h, 0) if n < 2 else h
            e = np.exp(h - h.max(1, keepdims=True)); out = out + e / e.sum(1, keepdims=True) / len(nets)
        return out


CLUES = ("points", "inliers", "share", "err", "overlap", "ncc", "ncc_lo", "bad", "f1", "f2", "f3", "e1", "e2", "e3", "drift", "drift_hi", "agree", "blocks")


def clues(X):
    """What compare() found (CLUES, then the similarity), in the shape the same-picture decision was trained on."""
    d = dict(zip((*CLUES, "sim"), np.asarray(X, np.float32).T)); lost = lambda v: np.sqrt(np.clip(1 - v, 0, 2))
    return np.stack([np.log1p(d["points"]), np.log1p(d["inliers"]), d["share"], np.minimum(d["err"], 3), d["overlap"], lost(d["ncc"]), lost(d["ncc_lo"]), d["bad"], lost(d["f1"]), lost(d["f2"]), lost(d["f3"]),
                     *(np.abs(d[k]) for k in ("e1", "e2", "e3")), np.minimum(d["drift"], 3), np.minimum(d["drift_hi"], 3), d["agree"], np.log1p(d["blocks"]), d["sim"]], 1).astype(np.float32)


def same_picture(X):
    """How sure it is that each pair shows one picture, copied: not a look-alike and not an AI redraw."""
    if not hasattr(same_picture, "net"):
        same_picture.net = Small(Path(__file__).parent / "check.npz")
    net = same_picture.net
    return net(np.clip((clues(X) - net.z["mu"]) / net.z["sd"], -8, 8))[:, 0]
