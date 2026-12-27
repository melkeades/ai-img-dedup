"""Whole groups: of 2, 3, 5, 10 or 20 copies, is the best one picked? Every copy against every other, then the copy whose worst comparison is strongest.
python bench/picker/groups.py compare 0 2 (part 0 of 2) | score   (after canary.py train 0 and 1)"""
import json, pickle, sys, time
from multiprocessing import Pool
import numpy as np
import canary as c
# the same damage from weak to strong, for groups without the original
LADDERS = [["enlarged 2x", "enlarged 4x", "10% JPG, enlarged 10x to BMP"], ["JPG 80", "JPG 30", "JPG 25 hidden in PNG"], ["WebP 60", "WebP 25 hidden in PNG"], ["noise 6", "noise 20"], ["sharpened", "sharpened hard"], ["GIF 256", "32 colors, dithered"]]

def compare(part, parts):
    import torch, quality; from torch import nn; dev = "cuda"; nets = [c.network().to(dev).eval() for _ in range(2)]; [n.load_state_dict(torch.load(c.OUT / f)) for n, f in zip(nets, ("canary.pt", "canary-1.pt"))]; s = torch.load(c.OUT / "mlp.pt", weights_only=False); k, sgn = s["k"], torch.tensor(s["sgn"]).to(dev); mlps = []
    for w in s["nets"]: m = nn.Sequential(nn.Linear(len(k), 96), nn.ReLU(), nn.Linear(96, 96), nn.ReLU(), nn.Linear(96, 1)).to(dev); m.load_state_dict(w); mlps.append(m.eval())
    meter = quality.Measurer(); R = []; t0 = time.time(); spent = pairs = 0; J = c.jobs()[1][int(part)::int(parts)]
    with Pool(10) as pool, torch.no_grad():
        for n, (kind, V, info, P, cut) in enumerate(pool.imap_unordered(c.job, J, 1), 1):
            N = len(V); ij = [(i, j) for i in range(N) for j in range(i + 1, N)]; I, Jx = (torch.tensor(v, device=dev) for v in zip(*ij)); boxes = quality.spots(V[0]); m = [meter((v, i), np.eye(3), boxes, c.damage.S, c.damage.S) for v, i in zip(V, info)]
            z = torch.tensor(np.clip(np.array([quality.pair(m[i], m[j]) for i, j in ij]) / k, -8, 8)).float().to(dev); a = (sum(q(z) - q(z * sgn) for q in mlps)[:, 0] / 4).cpu().numpy(); torch.cuda.synchronize(); w = time.time(); b = torch.zeros(2, len(ij), device=dev)
            with torch.autocast(dev, torch.bfloat16):
                for tile in cut:  # each copy is looked at once, however many it is compared with
                    for o, net in zip(b, nets): e = net.look(torch.from_numpy(tile).to(dev).permute(0, 3, 1, 2)); o += torch.cat([(net.half(e[x], e[y]) - net.half(e[y], e[x])).float() for x, y in zip(I.split(48), Jx.split(48))]) / len(cut)
            b = b.cpu().numpy(); spent += (time.time() - w) / 2; pairs += len(ij); S = np.zeros((3, N, N))
            
            for (i, j), *v in zip(ij, a, *b): S[:, i, j] = v; S[:, j, i] = -np.array(v)
            R.append((kind, ["original"] + [p[3] for p in P], [i["bytes"] for i in info], [float(np.abs(V[0].astype(int) - v).mean()) for v in V], S))
            if n % 50 == 0: print(n, len(J), round(time.time() - t0), "s", flush=True)
    print(f"{spent / pairs * 1000:.2f} ms a comparison (9 pieces), {spent / len(R) * 1000:.0f} ms for a group of 20"); pickle.dump(R, open(c.OUT / f"groups-{part}.pkl", "wb"))

def score():
    R = [x for f in sorted(c.OUT.glob("groups-*.pkl")) for x in pickle.load(open(f, "rb"))]; r = np.random.default_rng(0); T = {}
    for kind, names, size, moved, S in R:
        g = "photos" if kind == "photo" else "unseen graphics" if kind.split(":")[1] in c.UNSEEN else "graphics"; alive = [i for i in range(1, len(names)) if moved[i] >= .05]  # untouched copies are equal to the original
        def ask(group, members):
            m = np.array(members)[r.permutation(len(members))]; best = members[0]; got = [m[np.argmax([size[i] for i in m])] == best]
            for s in S: q = s[np.ix_(m, m)].copy(); np.fill_diagonal(q, np.inf); got.append(m[q.min(1).argmax()] == best); clear = (q.min(1) > 0).any()
            for t in (group, f"{group} | {g}"): T.setdefault(t, []).append((*got, clear))
        for n in (2, 3, 5, 10):
            for _ in range(10): ask(f"{n} copies, original among them", [0, *r.choice(alive, n - 1, replace=False)])
        ask("all 20 copies", [0, *alive])
        for L in LADDERS:
            m = [names.index(x) for x in L if names.index(x) in alive]
            if len(m) > 1: ask("no original, same damage", m); ask(f"no original, same damage: {L[0]} is best", m)
    print(f"{'best copy picked':62}{'groups':>7}{'biggest file':>14}{'MLP':>8}{'pixels, 1st':>13}{'pixels, 2nd':>13}{'one beats all':>15}")
    for t in sorted(T, key=lambda t: ("|" in t, t.startswith("no"), int(t.split()[0]) if t[0].isdigit() else 99, t)): v = np.mean(T[t], 0); print(f"{t:62}{len(T[t]):>7}{v[0]:>14.1%}{v[1]:>8.1%}{v[2]:>13.1%}{v[3]:>13.1%}{v[4]:>15.1%}")

if __name__ == "__main__":
    compare(*sys.argv[2:]) if sys.argv[1] == "compare" else score()
