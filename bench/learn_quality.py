"""Learn, on the tuning half, which clues say that one copy is better; score whole groups on the other half.
python bench/learn_quality.py   ->  best.npz (the learned weights the app uses)"""
import json, pickle, re, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np, torch
from torch import nn
D = Path(__file__).parent; sys.path.insert(0, str(D.parent))
sys.path.insert(0, str(D)); from quality import NAMES
from clues import FREE, pairs_of, truth
class Net(nn.Module):
    def __init__(s, n, h=96): super().__init__(); s.f = nn.Sequential(nn.Linear(n, h), nn.ReLU(), nn.Linear(h, h), nn.ReLU(), nn.Linear(h, 4)); s.register_buffer("k", torch.ones(n))
    def forward(s, x): return s.f((x / s.k).clamp(-6, 6))

FLIP = [1, 0, 2, 3]; EVEN = [NAMES.index("huegap")]
def flip(x): y = -x; y[:, EVEN] = x[:, EVEN]; return y
def probs(nets, x):
    x = torch.from_numpy(x).cuda() if isinstance(x, np.ndarray) else x
    with torch.no_grad(): return sum((n(x).softmax(1) + n(flip(x)).softmax(1)[:, FLIP]) / 2 for n in nets) / len(nets)

def train(X, Y, W, seed, steps=1500):
    torch.manual_seed(seed); X, Y = torch.from_numpy(X).cuda(), torch.from_numpy(Y).long().cuda(); net = Net(X.shape[1]).cuda(); net.k[:] = X.std(0).clamp(min=1e-3)
    X, Y = torch.cat([X, flip(X)]), torch.cat([Y, torch.tensor(FLIP).cuda()[Y]]); W = torch.from_numpy(np.concatenate([W, W])).cuda().float(); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=2e-2)
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, 4e-3, steps)
    for _ in range(steps):
        i = torch.multinomial(W, 4096, replacement=True); loss = nn.functional.cross_entropy(net(X[i] + torch.randn_like(X[i]) * .05 * net.k), Y[i], label_smoothing=.02); opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    return net.eval()

PLAIN = re.compile("original|resize|thumb|jpeg|webp|avif|heic|resaved|upscaled|rot_")  # what most copies in a real folder are

def groups(G, L, n, rng, whole=.6, plain=.6):
    """Made-up groups like a real folder has: 2 to 5 copies, most of them only resized or saved again, often with the untouched original among them."""
    P = list(G)
    for _ in range(n):
        fs = G[P[rng.integers(len(P))]]; k = int(rng.choice([2, 2, 2, 3, 3, 4, 5])); p = np.array([1. if PLAIN.match(L[f]["variant"]) else 0. for f in fs]); p = plain * p / p.sum() + (1 - plain) * (1 - p) / (1 - p).sum(); g = list(rng.choice(fs, k, replace=False, p=p)); o = next((f for f in fs if L[f]["variant"] == "original"), None)
        if o and rng.random() < whole and o not in g: g[0] = o
        yield g

if __name__ == "__main__":
    L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; meas = pickle.load(open(D / "results/raw/measured.pkl", "rb")); t = time.time()
    tune, test = pairs_of(L, meas, "tune"), pairs_of(L, meas, "test"); lab = {f: {k: L[f][k] for k in ("scale", "q", "area", "edits")} for f in meas}
    Z = pickle.load(open(D / "results/raw/clues.pkl", "rb")); A, B = Z["tune"], Z["test"]
    X, Y = np.concatenate([a[0] for a in A]), np.concatenate([a[1] for a in A]); Xt, Yt = np.concatenate([b[0] for b in B]), np.concatenate([b[1] for b in B]); It = {p: n for n, p in enumerate(p for b in B for p in b[2])}
    print(f"{len(X)} tuning pairs, {len(Xt)} test pairs, {time.time() - t:.0f} s;  a/b/equal/each: {np.bincount(Yt, minlength=4) / len(Yt)}")
    I = [p for a in A for p in a[2]]; plain = np.array([(PLAIN.match(L[a]["variant"]) is not None) + (PLAIN.match(L[b]["variant"]) is not None) for a, b in I])
    whole = np.array(["original" in (L[a]["variant"], L[b]["variant"]) for a, b in I]); W = np.array([.4, 1.4, 4.])[plain] * np.where(whole, 8, 1)
    for c, share in (((0, 1), .7), ((2,), .06), ((3,), .24)): on = np.isin(Y, c); W[on] *= share / W[on].sum()
    nets = [train(X, Y, W, s) for s in range(4)]; P = probs(nets, Xt).cpu().numpy(); print(f"trained in {time.time() - t:.0f} s; pair verdict right: {(P.argmax(1) == Yt).mean():.1%}")
    np.savez(D.parent / "best.npz", names=np.array(NAMES), **{f"{i}_{k}": v.cpu().numpy() for i, n in enumerate(nets) for k, v in n.state_dict().items()})
    def p_ge(a, b):  # how sure it is that a is at least as good as b
        if (a, b) in It: p = P[It[a, b]]; return p[0] + p[2]
        p = P[It[b, a]]; return p[1] + p[2]
    rng = np.random.default_rng(5); S = [g for g in groups(test, L, 6000, rng)]; q = D / "results/raw/qrealign.json"; Q = json.loads(q.read_text()) if q.exists() else None
    rows = []
    for g in S:
        T = {(f, o): truth(lab[f], lab[o]) for f in g for o in g if o != f}; ok = [f for f in g if all(T[f, o] in (0, 2) for o in g if o != f)]; sure = {f: min(p_ge(f, o) for o in g if o != f) for f in g}
        best = max(sure, key=sure.get); worse = lambda f: any(T[f, o] == 1 for o in g if o != f)
        others = [max(g, key=lambda f: meas[f]["bytes"]), max(g, key=lambda f: meas[f]["w"] * meas[f]["h"]), max(g, key=lambda f: Q.get(f, 0)) if Q else g[0]]
        rows.append((bool(ok), best in ok, sure[best], *(x in ok for x in others), worse(best), *(worse(x) for x in others)))
    R = np.array(rows, float); has = R[:, 0] == 1; print(f"{len(R)} test groups; a clear best exists in {has.mean():.0%}")
    for n, name in enumerate(("ours", "biggest file", "most pixels", "Q-ReAlign 2026")): c = [1, 3, 4, 5][n]; print(f"  {name:15} right pick when there is one {R[has, c].mean():6.1%}   would remove a strictly better copy {R[:, 6 + n].mean():6.1%}")
    for th in (.4, .5, .6, .7, .8, .9, .95): on = R[:, 2] >= th; print(f"  sure >= {th}: {on.mean():4.0%} of groups, right {R[on, 1].mean():6.1%}, removes a strictly better copy {R[on, 6].mean():5.1%}; of the rest {has[~on].mean():.0%} had a clear best")
    bad = defaultdict(int); Yp = P.argmax(1); inv = {n: p for p, n in It.items()}
    for n in np.flatnonzero((np.minimum(Yp, 2) != np.minimum(Yt, 2)) & (P.max(1) > .85) & (Yt != 3)): a, b = inv[n]; bad[f"{L[a]['variant']} / {L[b]['variant']}: said {'a b equal each'.split()[Yp[n]]}, is {'a b equal each'.split()[Yt[n]]}"] += 1
    for k, v in sorted(bad.items(), key=lambda x: -x[1])[:14]: print("  sure but wrong:", v, k)
    imp = probs(nets, Xt).cpu().numpy(); base = (imp.argmax(1) == Yt).mean(); r = np.random.default_rng(0)
    d = {}
    for n, name in enumerate(NAMES): Z = Xt.copy(); Z[:, n] = Z[r.permutation(len(Z)), n]; d[name] = base - (probs(nets, Z).cpu().numpy().argmax(1) == Yt).mean()
    print("what matters most:", ", ".join(f"{k} {v:.1%}" for k, v in sorted(d.items(), key=lambda x: -x[1])))
