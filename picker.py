"""MLP best pick: a small network that looks at the same places of two copies at full detail, together with the numbers from
quality.py, and says which is better. It knows damage (compression, enlarging, blur, noise, sharpening, fewer colours). Copies
that are cropped or recoloured are left to quality.at_least_as_good. Trained by bench/picker/."""
from pathlib import Path

import numpy as np

import quality

FILE = Path(__file__).parent / "picker.npz"
TILE, PLACES, FEWEST = 160, 9, 3  # side of a piece in pixels, pieces looked at, and how many two copies must share
APART, HUES, AREA, STRETCH = 8, 3, .02, .04  # broad colours, tint, share of the picture and stretching two copies may differ in and still differ only in quality
NEAR = 14  # how far (in pixels of the biggest copy) a cropped copy may lie from where the match put it
MORE, LESS, HUE = (quality.NAMES.index(k) for k in ("more", "less", "huegap"))
OFF = [quality.NAMES.index(k) for k in ("camera", "more", "less", "low", "midband", "high", "highest")]  # the first three never varied in training, the others mean something else on a big photo than on the small training pieces
TONE, GRAY = quality.NAMES.index("tone"), quality.NAMES.index("colourless")


def network(torch):
    nn, F = torch.nn, torch.nn.functional

    class Picker(nn.Module):
        """Swapping the copies swaps the answer exactly, because both ways round are always worked out and added."""
        def __init__(s):
            super().__init__(); c = lambda i, o: nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.SiLU())
            s.eyes = nn.Sequential(c(6, 24), c(24, 24), c(24, 32)); s.mix = nn.Sequential(nn.AvgPool2d(2), c(96, 64), c(64, 64), nn.AvgPool2d(2), c(64, 96), c(96, 96), nn.AvgPool2d(2), c(96, 128), c(128, 128))
            s.read = nn.Sequential(nn.Linear(24, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU()); s.say = nn.Sequential(nn.Linear(256 + 64, 96), nn.SiLU(), nn.Dropout(.1), nn.Linear(96, 3)); s.register_buffer("k", torch.ones(24))

        def look(s, x):
            """(n, 3, h, w), 0 to 255. Once for each copy, however many it is compared with."""
            x = x.float() / 127.5 - 1; return s.eyes(torch.cat([x, 4 * (x - F.avg_pool2d(x, 5, 1, 2, count_include_pad=False))], 1).contiguous(memory_format=torch.channels_last))

        def compare(s, p, q, x, y):
            """p, q from look(); x, y: the numbers of a against b and of b against a. Gives (n, 3): a better, b better, equal."""
            h = s.mix(torch.cat([torch.cat([p, q, p - q], 1), torch.cat([q, p, q - p], 1)])); r = s.read((torch.cat([x, y]) / s.k).clamp(-6, 6)); u, v = s.say(torch.cat([h.mean((2, 3)), h.amax((2, 3)), r], 1)).chunk(2)
            return (u + v[:, [1, 0, 2]]) / 2
    return Picker()


def turned_only(T):
    """The nearest way an image can lie (turned or mirrored, showing all of it) if T is one of them but for a small error, or None."""
    R = np.round(T[:2, :2])
    if abs(abs(np.linalg.det(R)) - 1) > .01 or np.abs(T[:2, :2] - R).max() > .012:
        return None
    S = np.eye(3); S[:2, :2] = R; S[:2, 2] = .5 - R @ (.5, .5); return S if np.abs(S[:2, 2] - T[:2, 2]).max() < .012 else None


class Picker:
    def __init__(self, device="cuda", file=FILE):
        import torch
        self.t, self.F, self.device = torch, torch.nn.functional, torch.device(device); z = np.load(file); self.nets = []
        for n in range(int(z["nets"])):
            net = network(torch).to(self.device).eval(); net.load_state_dict({k[len(f"{n}_"):]: torch.from_numpy(z[k]) for k in z.files if k.startswith(f"{n}_")}); self.nets.append(net.to(memory_format=torch.channels_last))
        self.slope, self.middle = float(z["slope"]), float(z["middle"])

    @staticmethod
    def plan(sizes, maps, ref_w, ref_h, boxes):
        """Where to look in a group: the biggest copy's own pixels are the grid, so that one is never redrawn. sizes: (w, h) of every copy; maps: copy to reference."""
        density = [w * h / max(1e-9, abs(np.linalg.det(np.asarray(M)[:2, :2]))) for (w, h), M in zip(sizes, maps)]; o = int(np.argmax(density)); W, H = sizes[o]; O = np.vstack([np.asarray(maps[o])[:2], [0, 0, 1]]); back = np.linalg.inv(O); at = []
        if W < TILE or H < TILE:
            return None
        for x, y, w, h in boxes:  # the busiest places first
            u, v = (back @ (x + w / 2, y + h / 2, 1))[:2] * (W, H) - TILE / 2
            if -TILE / 2 <= u <= W - TILE / 2 and -TILE / 2 <= v <= H - TILE / 2:
                p = int(np.clip(round(u), 0, W - TILE)), int(np.clip(round(v), 0, H - TILE))
                if all(abs(p[0] - a) >= TILE * .7 or abs(p[1] - b) >= TILE * .7 for a, b in at):
                    at.append(p)
        return dict(owner=o, size=(W, H), map=O, at=at[:PLACES], ref=(ref_w, ref_h)) if at else None

    def cut(self, pixels, M, plan):
        """The pieces of one copy on the plan's grid, which of them it shows, and whether they still have to be lined up (then they are NEAR wider on every side)."""
        t, S = self.t, TILE; H, W = pixels.shape[:2]; oW, oH = plan["size"]; T = np.linalg.inv(np.vstack([np.asarray(M)[:2], [0, 0, 1]])) @ plan["map"]; exact = turned_only(T); T = T if exact is None else exact; e = 0 if exact is not None else NEAR
        A = np.diag([W, H, 1.]) @ T @ np.diag([1 / oW, 1 / oH, 1.]); side = S + 2 * e; out = np.zeros((len(plan["at"]), side, side, 3), np.uint8); on = np.zeros(len(plan["at"]), bool)  # A: from the grid's pixels to this copy's
        k = np.round(A[:2, :2]).astype(int); whole = exact is not None and np.abs(A[:2, :2] - k).max() < 1e-9 and (np.abs(k).sum(1) == 1).all()
        for n, (x, y) in enumerate(plan["at"]):
            c = np.array([[u, v, 1] for u in (x - e, x + S + e) for v in (y - e, y + S + e)]) @ A[:2].T; lo, hi = c.min(0), c.max(0); inner = np.array([[u, v, 1] for u in (x, x + S) for v in (y, y + S)]) @ A[:2].T
            if (inner < -.01).any() or (inner > (W + .01, H + .01)).any():
                continue
            on[n] = True; r = 0 if whole else 4; a, b = np.maximum(0, np.floor(lo + 1e-6).astype(int) - r), np.minimum((W, H), np.ceil(hi - 1e-6).astype(int) + r); part = pixels[a[1]:b[1], a[0]:b[0]]
            if whole:  # as many pixels as the grid: its own, only turned
                q = part if k[0, 0] else part.transpose(1, 0, 2); q = q[:, ::-1] if (k[0, 0] or k[1, 0]) < 0 else q; out[n] = q[::-1] if (k[1, 1] or k[0, 1]) < 0 else q; continue
            with t.inference_mode():
                g = t.from_numpy(np.ascontiguousarray(part)).to(self.device).permute(2, 0, 1)[None].float(); m = np.arange(side) + .5; px, py = m[None, :] + x - e, m[:, None] + y - e; h, w = g.shape[2:]
                u, v = (A[i, 0] * px + A[i, 1] * py + A[i, 2] - a[i] for i in (0, 1)); at = t.from_numpy(np.stack([2 * u / w - 1, 2 * v / h - 1], -1).astype(np.float32)).to(self.device)[None]
                out[n] = self.F.grid_sample(g, at, mode="bicubic", padding_mode="border", align_corners=False).clamp(0, 255).round().byte()[0].permute(1, 2, 0).cpu().numpy()
        return out, on, e > 0

    def line_up(self, a, b):
        """The part of b (wider pieces) that lies best on a: (n, 3, S, S) each. Only whole pixels, so nothing gets softer."""
        t, F = self.t, self.F; f = lambda v: (lambda g: g - F.avg_pool2d(g, 9, 1, 4, count_include_pad=False))(v.float().mean(1, keepdim=True)); p, q = f(a), f(b); n, _, h, w = q.shape; S = a.shape[-1]
        with t.autocast(self.device.type, enabled=False):
            c = F.conv2d(q.view(1, n, h, w), p, groups=n)[0]; e = F.avg_pool2d(q.float() ** 2, S, 1)[:, 0] * S * S; best = (c / (e + 1).sqrt()).flatten(1).argmax(1); m = c.shape[-1]
        return t.stack([b[i, :, y:y + S, x:x + S] for i, (y, x) in enumerate((divmod(int(k), m)) for k in best)])

    def __call__(self, pieces, plan, clues):
        """pieces: from cut() for every copy; clues[i, j] = quality.pair(i, j) for i < j. n x n tables: how much i is better than j, how surely they are equal, which pairs share enough places, and how far their broad colours are apart (0 to 255)."""
        t = self.t; n = len(pieces); score, equal, seen, apart = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n), bool), np.full((n, n), 255.); o = plan["owner"]; on = np.stack([p[1] for p in pieces])
        with t.inference_mode(), t.autocast(self.device.type, t.bfloat16):
            put = lambda v: t.from_numpy(np.ascontiguousarray(v)).to(self.device).permute(0, 3, 1, 2); base = put(pieces[o][0]); X = [put(p[0]) for p in pieces]; X = [self.line_up(base, x) if p[2] else x for x, p in zip(X, pieces)]
            ask = [(i, j, k) for i in range(n) for j in range(i + 1, n) for k in np.flatnonzero(on[i] & on[j]) if (on[i] & on[j]).sum() >= FEWEST]
            if not ask:
                return score, equal, seen, apart
            def numbers(i, j):
                x = clues[i, j].copy(); x[OFF] = 0; y = -x; y[HUE] = x[HUE]; return x, y
            N = {q: numbers(*q) for q in {(i, j) for i, j, _ in ask}}; L = t.zeros(len(ask), 3, device=self.device)
            for net in self.nets:
                E = t.stack([net.look(x) for x in X])
                for m in range(0, len(ask), 96):
                    q = ask[m:m + 96]; i, j, k = (t.tensor(v, device=self.device) for v in zip(*q)); x, y = (t.from_numpy(np.stack([N[a, b][s] for a, b, _ in q])).float().to(self.device) for s in (0, 1)); L[m:m + 96] += net.compare(E[i, k], E[j, k], x, y).float() / len(self.nets)
            B = t.stack([self.F.avg_pool2d(x.float(), 20) for x in X]); i, j, k = (t.tensor(q, device=self.device) for q in zip(*ask)); far = t.cat([(B[a, c] - B[b, c]).square().mean((1, 2, 3)).sqrt() for a, b, c in zip(i.split(4096), j.split(4096), k.split(4096))]).cpu().numpy()
            v = (t.logsumexp(L[:, [0, 2]], 1) - t.logsumexp(L[:, [1, 2]], 1)).cpu().numpy(); e = L.softmax(1)[:, 2].cpu().numpy()
        for (i, j), g in ((q, [r for r, a in enumerate(ask) if a[:2] == q]) for q in N):
            score[i, j] = v[g].mean(); score[j, i] = -score[i, j]; equal[i, j] = equal[j, i] = e[g].mean(); seen[i, j] = seen[j, i] = True; apart[i, j] = apart[j, i] = np.median(far[g])
        return score, equal, seen, apart

    def judge(self, measured, pieces, plan):
        """What overrule() needs, for a whole group: how surely i is at least as good as j, how surely they are equal, and for which pairs the network may say so."""
        n = len(pieces); many = max(FEWEST, PLACES * 150 // max(150, n * (n - 1) // 2))  # fewer places in very big groups
        if n > 200:
            return None
        plan = dict(plan, at=plan["at"][:many]); pieces = [(p[:many], on[:many], loose) for p, on, loose in pieces]; clues = {(i, j): quality.pair(measured[i], measured[j]) for i in range(n) for j in range(i + 1, n)}
        plan["owner"] = next(i for i, m in enumerate(measured) if np.array_equal(np.asarray(m["M"])[:2], plan["map"][:2]) and (m["w"], m["h"]) == plan["size"])
        flat = [np.log(np.divide(*(np.linalg.norm(np.asarray(m["M"])[:2, k] * plan["ref"]) / m["wh"[k]] for k in (0, 1)))) for m in measured]  # how far a copy was squeezed or stretched: 0 is not at all
        score, equal, may, apart = self(pieces, plan, clues)
        for (i, j), x in clues.items():
            area = not (pieces[i][2] or pieces[j][2]) or max(x[MORE], -x[LESS]) < AREA  # both show the whole picture, or as much of it: the measured share is off by a percent or two
            may[i, j] = may[j, i] = may[i, j] and area and apart[i, j] < APART and abs(x[HUE]) < HUES and equal[i, j] < .5 and abs(flat[i] - flat[j]) < STRETCH
        return self.chance(score), equal, may

    def chance(self, score):
        """The score on the scale of quality.at_least_as_good: the limits of the Sure and Likely tabs then mean what they say."""
        return 1 / (1 + np.exp(-np.clip(self.slope * (score - self.middle), -40, 40)))


def overrule(measured, good, equal):
    """Put the network's answers into the tables of quality.at_least_as_good, for the pairs that differ only in quality."""
    at = [m.get("picker") for m in measured]
    for i, a in enumerate(at):
        for j, b in enumerate(at):
            if i != j and a and b and a[0] is b[0] and a[0][2][a[1], b[1]]:
                good[i, j], equal[i, j] = a[0][0][a[1], b[1]], a[0][1][a[1], b[1]]
