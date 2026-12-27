"""The final test: python bench/picker/final.py run NAME[,NAME] PART PARTS SET | score NAME[,NAME] [test|test-camera]
run scores every pair of copies of every picture; score makes whole groups of them."""
import json, pickle, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
D = Path(__file__).parent; sys.path[:0] = [str(D)]; OUT = Path("G:/ai-img-dedup-models/picker"); DATA = Path("G:/ai-img-dedup-models/datasets"); EDIT = ("noise", "sharpen", "denois", "blur", "smooth"); TODAY = D / "frozen/today.npz"; OFF = [18, 20, 21, 2, 3, 4, 5]  # the numbers the app switches off (picker.OFF)

def run(names, part, parts, which="test"):
    import torch; from model import Picker, better, swapped; from train import dev, nudge, F; nets = []
    for n in names.split(","): net = Picker().to(dev).eval().to(memory_format=torch.channels_last); net.load_state_dict(torch.load(OUT / f"{n}.pt")); nets.append(net)
    z = np.load(TODAY); app = [tuple(torch.from_numpy(z[f"{i}_{k}"]).to(dev) for k in ("k", "f.0.weight", "f.0.bias", "f.2.weight", "f.2.bias", "f.4.weight", "f.4.bias")) for i in range(4)]; files = sorted((DATA / which).glob("families-*.json")); R = []; t0 = time.time(); spent = done = 0
    def now(x):  # the picker in the app today, on the same numbers
        def f(x): return sum(((torch.relu(torch.relu((x / k).clamp(-6, 6) @ a.T + b) @ c.T + d)) @ e.T + g).softmax(1) for k, a, b, c, d, e, g in app) / 4
        p = (f(x) + f(swapped(x))[:, [1, 0, 2, 3]]) / 2; return torch.log((p[:, 0] + p[:, 2] + 1e-6) / (p[:, 1] + p[:, 2] + 1e-6))
    def moved(x, s): n, _, h, w = x.shape; m = torch.tensor([[1, 0, s * 1. / w], [0, 1, s * 1. / h]], device=dev).expand(n, 2, 3); return F.grid_sample(x.float(), F.affine_grid(m, x.shape, align_corners=False), mode="bicubic", padding_mode="reflection", align_corners=False).clamp(0, 255)
    with torch.no_grad(), torch.autocast(dev, torch.bfloat16):
        for f in files:
            q = json.load(open(f)); P, X = (np.load(f.parent / f.name.replace("families", k).replace("json", "npy"), mmap_mode="r") for k in ("pieces", "small")); N = P.shape[2]; I, J = np.triu_indices(N, 1); I, J = (torch.from_numpy(v).to(dev) for v in (I, J))
            for i in range(int(part), len(q), int(parts)):
                x = torch.from_numpy(np.array(X[i])).float().to(dev); x0 = x; x = x.clone(); x[:, OFF] = 0; p = torch.from_numpy(np.array(P[i])).to(dev).permute(0, 1, 4, 2, 3); torch.cuda.synchronize(); w = time.time(); S = []
                for net in nets:
                    s = 0
                    for tile in p: e = net.look(tile); s = s + torch.cat([better(net.compare(e[a], e[b], n)) for a, b, n in zip(I.split(96), J.split(96), x.split(96))])
                    S.append(s / len(p))
                torch.cuda.synchronize(); spent += time.time() - w; done += 1; M = np.zeros((len(S) + 1, N, N), np.float32); shift = None
                for k, s in enumerate([*S, now(x0)]): s = s.float().cpu().numpy(); M[k][I.cpu(), J.cpu()] = s; M[k][J.cpu(), I.cpu()] = -s
                if which.startswith("test"):  # the original against each copy, with one of the two moved half a pixel: [original moved, copy moved]
                    o = torch.zeros(N - 1, dtype=torch.long, device=dev); n = x[:N - 1]; shift = np.zeros((2, N - 1), np.float32)
                    for net in nets:
                        for tile in p[:4]: e, m = net.look(tile), net.look(moved(tile, 1)); shift += np.stack([better(net.compare(u[o], v[1:], n)).float().cpu().numpy() for u, v in ((m, e), (e, m))]) / 4 / len(nets)
                R.append(dict(kind=q[i]["kind"], src=q[i]["src"], tree=q[i]["tree"], moved=q[i]["moved"], bytes=q[i]["bytes"], side=q[i]["side"], S=M, shift=shift))
    pickle.dump(R, open(OUT / f"{which}-{names.replace(',', '+')}-{part}.pkl", "wb")); print(which, part, len(R), "pictures", f"{time.time() - t0:.0f} s; {spent / done / len(nets) * 1000:.0f} ms a network for a group of {N} ({N * (N - 1) // 2} comparisons)", flush=True)

def load(which, names): return [r for f in sorted(OUT.glob(f"{which}-{names.replace(',', '+')}-[0-9].pkl")) for r in pickle.load(open(f, "rb"))]

def pick(S, m):
    """The copy whose worst comparison is strongest, and how strong that is"""
    s = S[np.ix_(m, m)].copy(); np.fill_diagonal(s, np.inf); v = s.min(1); return int(v.argmax()), float(v.max())

def limits(names):
    """From the limits pictures: how strong a pick must be so that at most 1 in 100 (Sure) or 1 in 20 (Likely) is wrong"""
    from dataset import order; r = np.random.default_rng(0); C = []
    for q in load("limits", names) + load("limits-camera", names):
        S = q["S"][:-1].mean(0); K = order(q["tree"]); N = len(S); same = np.array(q["moved"]) < .05
        for _ in range(60):
            m = r.choice(N, int(r.choice((2, 2, 3, 4, 5, 8))), replace=False); m = m if 0 in m or r.random() < .4 else np.r_[0, m[1:]]; b, v = pick(S, m); b = m[b]; C.append((v, not any(K[a, b] and not (same[a] and same[b]) for a in m)))
    C = np.array(sorted(C, reverse=True), float); acc = np.cumsum(C[:, 1]) / np.arange(1, len(C) + 1); out = [float(C[np.flatnonzero(acc >= a)[-1], 0]) if (acc[200:] >= a).any() else float("inf") for a in (.995, .95)]; return out, len(C), float(C[:, 1].mean())

def score(names, which="test"):
    R = load(which, names); (sure, likely), n, base = limits(names); print(f"{len(R)} test pictures, {sum(r['kind'] in ('png', 'camera') for r in R)} photos ({which}). Limits from {n} other groups ({base:.1%} right without a limit): Sure above {sure:.2f}, Likely above {likely:.2f}\n")
    label = [t[1] for t in R[0]["tree"]]; edited = np.array([any(e in l for e in EDIT) for l in label]); r = np.random.default_rng(1)
    for title, sel in (("PHOTOS", lambda k: k in ("png", "camera")), ("GRAPHICS", lambda k: k not in ("png", "camera"))):
        Q = [q for q in R if sel(q["kind"])]
        if not Q: continue
        print(f"=== {title} ({len(Q)} pictures)\n{'the original against one copy':42}{'biggest file':>13}{'app today':>11}{'network 1':>11}{'network 2':>11}{'both':>8}")
        def line(name, on):
            v = [(q["bytes"][0] > q["bytes"][j], q["S"][-1][0, j] > 0, q["S"][0][0, j] > 0, q["S"][-2][0, j] > 0, q["S"][:-1, 0, j].mean() > 0) for q in Q for j in on if q["moved"][j] >= .05]; print(f"{name:42}" + "".join(f"{x:>{w}.1%}" for x, w in zip(np.mean(v, 0), (13, 11, 11, 11, 8))))
        line("all", range(1, len(label))); line("saved again, resized, fewer colors", np.flatnonzero(~edited)[1:]); line("edited", np.flatnonzero(edited)); [line("   " + label[j], [j]) for j in range(1, len(label))]
        for t, on in (("saved again or resized", ~edited), ("edited", edited)): v = np.array([[x > 0 for x in q["shift"][:, j - 1]] for q in Q for j in np.flatnonzero(on) if j and q["moved"][j] >= .05]); print(f"moved half a pixel, {t}: original moved {v[:, 0].mean():.1%}, copy moved {v[:, 1].mean():.1%}")
        for t, plain in (("GROUPS, only saved again, resized or fewer colors", True), ("GROUPS, edited copies too", False)):
            print(f"{t:52}{'biggest':>9}{'app today':>11}{'new':>8} |{'Sure':>7}{'right':>8}{'Likely':>8}{'right':>8}{'Cannot decide':>15}")
            for size in (2, 3, 5, 10, 20):
                o = []
                for q in Q:
                    al = [j for j in range(1, len(label)) if q["moved"][j] >= .05 and not (plain and edited[j])]
                    if len(al) < size - 1: continue
                    for _ in range(12): m = np.r_[0, r.choice(al, size - 1, replace=False)]; b, v = pick(q["S"][:-1].mean(0), m); o.append((np.argmax(np.array(q["bytes"])[m]) == 0, pick(q["S"][-1], m)[0] == 0, b == 0, v))
                if not o: continue
                o = np.array(o, float); s = o[:, 3] >= sure; l = (o[:, 3] >= likely) & ~s; f = lambda on: f"{o[on, 2].mean():8.1%}" if on.any() else f"{'-':>8}"; print(f"   {size:>2} copies{'':40}{o[:, 0].mean():>9.1%}{o[:, 1].mean():>11.1%}{o[:, 2].mean():>8.1%} |{s.mean():>7.0%}{f(s)}{l.mean():>8.0%}{f(l)}{(~s & ~l).mean():>15.0%}")
        bad = {q["src"] for q in Q for _ in range(40) for m in [np.r_[0, r.choice([j for j in range(1, len(label)) if q["moved"][j] >= .05 and not edited[j]], 4)]] for b, v in [pick(q["S"][:-1].mean(0), np.unique(m))] if b and v >= sure}; print(f"pictures with a wrong Sure among saved again or resized copies: {len(bad)} of {len(Q)}\n")

if __name__ == "__main__": {"run": run, "score": score}[sys.argv[1]](*sys.argv[2:])
