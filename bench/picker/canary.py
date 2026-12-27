"""Does a tiny network that sees both copies beat the MLP on 24 measured numbers? Same pictures for both.
python bench/picker/canary.py make train 0 3 (part 0 of 3; also make test 0 1) | train     TRIAL_PHOTOS: the folder with the 60 JPG photos"""
import json, os, pickle, random, sys, time, warnings
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np
D = Path(__file__).parent; sys.path[:0] = [str(D), str(D / "frozen")]; import damage
OUT = Path(os.environ.get("PICKER_OUT", D.parent / "data/picker")); SRC = Path(os.environ.get("TRIAL_PHOTOS", "photos")); T = 160; warnings.filterwarnings("ignore")
UNSEEN = ("screen", "emoji")

def jobs():
    P = sorted(str(p) for p in SRC.glob("*.jpg")); random.Random(5).shuffle(P); tr, te = P[:42], P[42:]; K = [k for k in damage.graphics.KINDS if k not in UNSEEN]
    J = [("photo", p, 1000 * i + n, False) for i, p in enumerate(tr) for n in range(12)] + [("g", (k, 100 + n), 7_000_000 + 1000 * i + n, False) for i, k in enumerate(K) for n in range(65)]
    E = [("photo", p, 5_000_000 + 1000 * i + n, True) for i, p in enumerate(te) for n in range(6)] + [("g", (k, 900 + n), 9_000_000 + 1000 * i + n, True) for i, k in enumerate(K) for n in range(8)] + [("g", (k, 900 + n), 9_500_000 + 1000 * i + n, True) for i, k in enumerate(UNSEEN) for n in range(20)]
    random.Random(1).shuffle(J); return J, E

def job(t):
    kind, V, P = damage.make(t); r = np.random.default_rng(t[2] + 1); n = 9 if t[3] else 4; at = [tuple(int(v) for v in r.integers(0, damage.S - T + 1, 2)) for _ in range(n)]
    if t[3]: at = [(int(y * (damage.S - T) / 2) + 3 * (y < 2), int(x * (damage.S - T) / 2) + 5 * (x < 2)) for y in range(3) for x in range(3)]
    return kind, [v for v, _ in V], [i for _, i in V], P, np.stack([np.stack([v[y:y + T, x:x + T] for v, _ in V]) for y, x in at])

def make(name, part, parts):
    import quality; net = quality.Measurer(); OUT.mkdir(parents=True, exist_ok=True)
    for J in [jobs()[name == "test"][int(part)::int(parts)]]:
        tiles, pairs, X, base, t0 = [], [], [], 0, time.time()
        with Pool(5) as pool:
            for n, (kind, V, info, P, cut) in enumerate(pool.imap_unordered(job, J, 1), 1):
                boxes = quality.spots(V[0]); m = [net((v, i), np.eye(3), boxes, damage.S, damage.S) for v, i in zip(V, info)]
                for a, b, g, w in P:
                    if np.abs(V[a].astype(int) - V[b]).mean() < .05: continue  # nothing happened: the two are equal
                    f = quality.pair(m[a], m[b]); pairs.append((n - 1, a, b, kind, g, w, info[a]["bytes"], info[b]["bytes"])); X.append(f)
                tiles.append(cut)
                if n % 100 == 0: print(name, n, len(J), round(time.time() - t0), "s", flush=True)
        pickle.dump((tiles, pairs, np.array(X)), open(OUT / f"{name}-{part}.pkl", "wb"), protocol=4); print(name, len(tiles), "pictures", len(pairs), "pairs", round(sum(t.nbytes for t in tiles) / 2**30, 1), "GB", round(time.time() - t0), "s", flush=True)

def load(name):
    tiles, pairs, X = [], [], []
    for f in sorted(OUT.glob(f"{name}-*.pkl")): t, p, x = pickle.load(open(f, "rb")); pairs += [(q[0] + len(tiles), *q[1:]) for q in p]; tiles += t; X.append(x)
    return tiles, pairs, np.concatenate(X)

def network():
    import torch; from torch import nn
    class Net(nn.Module):
        """Scores (a, b): above 0 means a is better. Shared eyes at full detail, then both copies and their difference together; b against a gives exactly the opposite."""
        def __init__(s):
            super().__init__(); c = lambda i, o, g=1: nn.Sequential(nn.Conv2d(i, o, 3, padding=1, groups=g, bias=False), nn.BatchNorm2d(o), nn.SiLU())
            s.eyes = nn.Sequential(c(6, 24), c(24, 24), c(24, 32)); s.mix = nn.Sequential(nn.AvgPool2d(2), c(96, 64), c(64, 64), nn.AvgPool2d(2), c(64, 96), c(96, 96), nn.AvgPool2d(2), c(96, 128), c(128, 128)); s.say = nn.Sequential(nn.Linear(256, 64), nn.SiLU(), nn.Dropout(.1), nn.Linear(64, 1))
        def look(s, x): x = x.float() / 127.5 - 1; return s.eyes(torch.cat([x, 4 * (x - nn.functional.avg_pool2d(x, 5, 1, 2, count_include_pad=False))], 1))
        def half(s, p, q): h = s.mix(torch.cat([p, q, p - q], 1)); return s.say(torch.cat([h.mean((2, 3)), h.amax((2, 3))], 1))[:, 0]
        def forward(s, a, b):  # everything in one batch: with better and worse copies in separate ones, BatchNorm gives the answer away
            p, q = s.look(torch.cat([a, b])).chunk(2); u, v = s.half(torch.cat([p, q]), torch.cat([q, p])).chunk(2); return u - v
    return Net()

def nudge(x, on):
    """Some of the pictures redrawn a little off their own grid (part of a pixel, zoomed by up to 1%), as when the app lays copies on each other"""
    import torch; F = torch.nn.functional; n, _, h, w = x.shape; r = lambda k: (torch.rand(n, device=x.device) * 2 - 1) * k; z = 1 + r(.01); o = torch.zeros(n, device=x.device); m = torch.stack([z, o, r(1.) / w, o, z, r(1.) / h], 1).view(n, 2, 3)
    y = F.grid_sample(x.float(), F.affine_grid(m, x.shape, align_corners=False), mode="bicubic", padding_mode="reflection", align_corners=False).clamp(0, 255); return torch.where(on[:, None, None, None], y, x.float())

def train(seed="0"):
    import torch; from torch import nn; tag = "" if seed == "0" else "-" + seed; dev = "cuda"; F = nn.functional; print(torch.cuda.get_device_name())
    (tr, pt, Xt), (te, pe, Xe) = (load(n) for n in ("train", "test"))
    # --- the MLP on 24 numbers, retrained with graphics
    import quality; sgn = -np.ones(Xt.shape[1], np.float32); sgn[quality.NAMES.index("huegap")] = 1; k = Xt.std(0) + 1e-3; x = torch.tensor(np.clip(Xt / k, -8, 8)).float().to(dev); s = torch.tensor(sgn).to(dev); mlps = []
    for i in range(4):
        torch.manual_seed(i); m = nn.Sequential(nn.Linear(x.shape[1], 96), nn.ReLU(), nn.Linear(96, 96), nn.ReLU(), nn.Linear(96, 1)).to(dev); o = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=2e-2)
        for _ in range(2500): b = x[torch.randint(len(x), (2048,), device=dev)]; l = F.softplus(-(m(b) - m(b * s))).mean(); o.zero_grad(); l.backward(); o.step()
        mlps.append(m.eval())
    torch.save(dict(k=k, sgn=sgn, nets=[m.state_dict() for m in mlps]), OUT / f"mlp{tag}.pt")
    with torch.no_grad(): z = torch.tensor(np.clip(Xe / k, -8, 8)).float().to(dev); mlp = sum(m(z) - m(z * s) for m in mlps)[:, 0].cpu().numpy() / 4
    # --- the network that sees the pixels
    torch.manual_seed(int(seed)); net = network().to(dev).to(memory_format=torch.channels_last); print(f"{sum(p.numel() for p in net.parameters()) / 1e6:.2f} million parameters")
    off = np.cumsum([0] + [t.shape[1] for t in tr]); pool = torch.from_numpy(np.concatenate([t.transpose(1, 0, 2, 3, 4) for t in tr])).to(dev); keep = len(tr) - 64; held = [p for p in pt if p[0] >= keep]; pt = [p for p in pt if p[0] < keep]; A = torch.tensor([off[p[0]] + p[1] for p in pt], device=dev); B = torch.tensor([off[p[0]] + p[2] for p in pt], device=dev); BS, STEPS = 96, 6000
    op = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-2); sch = torch.optim.lr_scheduler.OneCycleLR(op, 3e-3, STEPS); t0 = time.time(); run = 0.
    for i in range(1, STEPS + 1):
        j = torch.randint(len(A), (BS,), device=dev); c = torch.randint(4, (BS,), device=dev); a, b = (pool[q[j], c].permute(0, 3, 1, 2) for q in (A, B)); r = int(torch.randint(4, (1,))); a, b = (torch.rot90(v, r, (2, 3)) for v in (a, b)); a, b = ((v.flip(3) for v in (a, b)) if torch.rand(1) < .5 else (a, b))
        f = torch.rand(BS, device=dev) < .5; w = f[:, None, None, None]; a, b = torch.where(w, b, a), torch.where(w, a, b); f = 1 - 2 * f.float(); u = torch.rand(BS, device=dev); a, b = nudge(a, u < .3), nudge(b, u > .7)  # at most one of the two is moved, whichever is better
        with torch.autocast(dev, torch.bfloat16): out = net(a.contiguous(memory_format=torch.channels_last), b.contiguous(memory_format=torch.channels_last))
        l = F.softplus(-out.float() * f).mean(); op.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); op.step(); sch.step(); run += l.item() if i % 20 == 0 else 0
        if i == 20: print(f"memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
        if i % 1000 == 0:
            net.eval(); ok = []
            with torch.no_grad(), torch.autocast(dev, torch.bfloat16):
                for h in range(0, len(held), 192): ok.append(net(*(torch.from_numpy(np.stack([tr[p[0]][0, p[z]] for p in held[h:h + 192]])).to(dev).permute(0, 3, 1, 2) for z in (1, 2))) > 0)
            net.train(); print(i, f"loss {run / 50:.3f}, on held-back training pictures {torch.cat(ok).float().mean():.1%}", round(time.time() - t0), "s", flush=True); run = 0.
    net.eval(); cnn = []; w = time.time()
    with torch.no_grad(), torch.autocast(dev, torch.bfloat16):
        for n, a, b, *_ in pe: v = torch.from_numpy(te[n][:, [a, b]]).to(dev).permute(1, 0, 4, 2, 3); cnn.append(net(v[0], v[1]).float().mean().item())
    print(f"{(time.time() - w) / len(pe) * 1000:.1f} ms a pair (9 pieces)"); torch.save(net.state_dict(), OUT / f"canary{tag}.pt"); size = [p[6] / p[7] - 1 for p in pe]; json.dump([(*p, float(m), c, z) for p, m, c, z in zip(pe, mlp, cnn, size)], open(OUT / f"canary{tag}.json", "w")); score(tag)

def score(tag=""):
    R = json.load(open(OUT / f"canary{tag}.json")); col = {"biggest file": 10, "MLP, retrained": 8, "sees pixels": 9}; f = lambda q: "".join(f"{np.mean([r[c] > 0 for r in q]):>16.1%}" if q else f"{'-':>16}" for c in col.values()); g = lambda k: "photos" if k == "photo" else "unseen graphics" if k.split(":")[1] in UNSEEN else "graphics"
    print(f"{'right picks':40}{'pairs':>6}" + "".join(f"{c:>16}" for c in col)); show = lambda n, q: print(f"{n:40}{len(q):>6}{f(q)}")
    show("ALL", R); [show("  " + k, [r for r in R if g(r[3]) == k]) for k in ("photos", "graphics", "unseen graphics")]
    for G in dict.fromkeys(r[4] for r in R):
        show(G.upper(), [r for r in R if r[4] == G]); [show("    " + n, [r for r in R if r[5] == n]) for n in dict.fromkeys(r[5] for r in R if r[4] == G)]

if __name__ == "__main__": {"make": make, "train": train, "score": score}[sys.argv[1]](*sys.argv[2:])
