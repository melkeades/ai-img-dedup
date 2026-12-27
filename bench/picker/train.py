"""Train the picker on whole families of copies.
python bench/picker/train.py NAME SEED STEPS [without=smooth,blur] [from=NAME] [check]   ->  G:/ai-img-dedup-models/picker/NAME.pt"""
import copy, itertools, json, sys, time
from pathlib import Path
import numpy as np, torch
D = Path(__file__).parent; sys.path[:0] = [str(D)]; from model import F, Picker, better
from dataset import order
DATA, OUT = Path("G:/ai-img-dedup-models/datasets"), Path("G:/ai-img-dedup-models/picker"); dev = "cuda"
FAM, PAIRS = 20, 7  # families in a batch, comparisons in each
KEEPS = {"original", "jpg", "webp", "avif", "smaller", "enlarge", "blur", "smooth", "palette"}  # damage that only takes away: here "nearer to the original" means better

def load(names, where=dev):
    """pieces (families, places, copies, h, w, 3), the numbers of every pair, the families. With camera-like families too, each photo gives only one clean one"""
    rows, small, parts, had = [], [], [], set()
    for f in (f for name in names.split("+") for f in sorted((DATA / name).glob("families-*.json"))):
        q = json.load(open(f)); keep = []
        for i, x in enumerate(q):
            if "+" in names and x["kind"] == "png":
                if x["src"] in had: continue
                had.add(x["src"])
            keep.append(i)
        rows += [q[i] for i in keep]; small.append(np.load(f.parent / f.name.replace("families", "small").replace("json", "npy"))[keep]); parts.append((f.parent / f.name.replace("families", "pieces").replace("json", "npy"), np.array(keep)))
    P, at = None, 0
    for f, keep in parts:
        m = np.load(f, mmap_mode="r"); P = torch.empty((len(rows), *m.shape[1:]), dtype=torch.uint8, device=where) if P is None else P
        for i in range(0, len(m), 64): k = keep[(keep >= i) & (keep < i + 64)]; b = np.array(m[i:i + 64])[k - i]; P[at:at + len(b)] = torch.from_numpy(b).to(where); at += len(b)
    return P, torch.from_numpy(np.concatenate(small)).float().to(where), rows

def truth(P, rows, without=()):
    """For every pair of a family: 0 a is better, 1 b is better, 2 equal, -1 nobody can say. And whether it is known from how it was made."""
    N = P.shape[2]; ij = list(itertools.combinations(range(N), 2)); I, J = (torch.tensor(v, device=dev) for v in zip(*ij)); Y = np.full((len(rows), len(ij)), -1); how = np.zeros_like(Y)
    for n, r in enumerate(rows):
        past = []; [past.append({t[1]} | (past[t[0]] if t[0] >= 0 else set())) for t in r["tree"]]; K = order(r["tree"]); x = P[n].to(dev).float(); same = torch.stack([(x[:, i] - x[:, j]).abs().mean() for i, j in ij]).cpu().numpy() < .05
        d = x - x[:, :1]; e = (d ** 2).mean((0, 2, 3, 4)); g = ((d.diff(dim=2) ** 2).mean((0, 2, 3, 4)) + (d.diff(dim=3) ** 2).mean((0, 2, 3, 4))); e, g = ((10 * torch.log10(v + .02)).cpu().numpy() for v in (e, g))
        for m, (a, b) in enumerate(ij):
            if without and (past[a] | past[b]) & set(without): continue
            if same[m]: Y[n, m] = 2; how[n, m] = 1
            elif K[a, b] or K[b, a]: Y[n, m] = 0 if K[a, b] else 1; how[n, m] = 1
            elif (past[a] | past[b]) <= KEEPS and abs(e[a] - e[b]) > 3 and abs(g[a] - g[b]) > 3 and (e[a] < e[b]) == (g[a] < g[b]): Y[n, m] = int(e[a] > e[b])  # different damage, but one is clearly nearer to the original
    return torch.from_numpy(Y).to(dev), torch.from_numpy(how).to(dev), I, J

def nudge(x, share=.35):
    """Some copies redrawn a little off their own grid, as when the app lays copies on each other"""
    n, _, h, w = x.shape; r = lambda k: (torch.rand(n, device=dev) * 2 - 1) * k; z = 1 + r(.01); o = torch.zeros(n, device=dev); m = torch.stack([z, o, r(1.) / w, o, z, r(1.) / h], 1).view(n, 2, 3)
    y = F.grid_sample(x, F.affine_grid(m, x.shape, align_corners=False), mode="bicubic", padding_mode="reflection", align_corners=False).clamp(0, 255); return torch.where(torch.rand(n, device=dev)[:, None, None, None] < share, y, x)

@torch.no_grad()
def right(net, P, X, Y, how, I, J, clean):
    """Share of right answers on families kept out of the training: known from how they were made, and by nearness"""
    net.eval(); ok = {0: [], 1: []}; camera = []
    for n in range(len(P)):
        with torch.autocast(dev, torch.bfloat16): l = sum(net.compare((e := net.look(p.permute(0, 3, 1, 2)))[I], e[J], X[n]).float() for p in P[n])
        for k in ok: on = (Y[n] >= 0) & (Y[n] < 2) & (how[n] == k); ok[k].append(((better(l) > 0) == (Y[n] == 0))[on])
        if n >= clean: camera.append(ok[1][-1])
    return [torch.cat(v).float().mean().item() for v in (ok[1], ok[0], camera)]

def main(name, seed, steps, *more):
    without = next((m[8:].split(",") for m in more if m.startswith("without=")), ()); check = "check" in more; start = next((m[5:] for m in more if m.startswith("from=")), None); steps = 60 if check else int(steps); t0 = time.time(); OUT.mkdir(exist_ok=True); torch.manual_seed(int(seed)); print(torch.cuda.get_device_name(), "without" if without else "", *without)
    P, X, rows = load("train+train-camera"); Y, how, I, J = truth(P, rows, without); Pv, Xv, rv = load("limits+limits-camera"); Yv = truth(Pv, rv); print(f"loaded {tuple(P.shape)} in {time.time() - t0:.0f} s; pairs known {(how > 0).sum().item()}, by nearness {((Y >= 0) & (how == 0)).sum().item()}, equal {(Y == 2).sum().item()}, left out {(Y < 0).sum().item()}", flush=True)
    W = (Y >= 0).float() * torch.where(how > 0, 1., .5) * torch.where(I[None] == 0, 1.6, 1.); fit = torch.nonzero(W.sum(1) > 0)[:, 0]
    net = Picker().to(dev).to(memory_format=torch.channels_last); net.k[:] = X.flatten(0, 1).std(0).clamp(min=1e-3); net.load_state_dict(torch.load(OUT / f"{start}.pt")) if start else None; mean = copy.deepcopy(net).eval(); print(f"{sum(p.numel() for p in net.parameters()) / 1e6:.2f} million parameters")
    rate = 2e-3 if start else 3e-3; op = torch.optim.AdamW(net.parameters(), rate, weight_decay=1e-2); sch = torch.optim.lr_scheduler.OneCycleLR(op, rate, steps, pct_start=.1); t0 = time.time(); run = torch.zeros((), device=dev); net.train(); N = P.shape[2]
    for i in range(1, steps + 1):
        f = fit[torch.randint(len(fit), (FAM,), device=dev)]; c = torch.randint(P.shape[1], (FAM,), device=dev); x = P[f, c].flatten(0, 1).permute(0, 3, 1, 2).float(); r, m = torch.randint(4, (1,)).item(), torch.rand(1).item() < .5
        x = torch.rot90(x, r, (2, 3)); x = x.flip(3) if m else x; x = nudge(x); pick = torch.multinomial(W[f], PAIRS, replacement=True); row = torch.arange(FAM, device=dev)[:, None]; a, b = I[pick], J[pick]; y, z = Y[f[:, None], pick].flatten(), X[f[:, None], pick].flatten(0, 1)
        z = z * (torch.rand(len(z), 1, device=dev) > .35)  # sometimes without the numbers, so it does not lean on them
        with torch.autocast(dev, torch.bfloat16): e = net.look(x); l = net.compare(e[(row * N + a).flatten()], e[(row * N + b).flatten()], z)
        l = F.cross_entropy(l.float(), y, label_smoothing=.02); op.zero_grad(); l.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.); op.step(); sch.step(); run += l.detach()
        with torch.no_grad():
            d = min(.999, i / (i + 50))
            for u, v in zip(mean.state_dict().values(), net.state_dict().values()): u.lerp_(v, 1 - d) if u.is_floating_point() else u.copy_(v)
        if check and i == 10: torch.cuda.synchronize(); w = time.time()
        if i % (steps // 20 if not check else 60) == 0:
            if check: torch.cuda.synchronize(); print(f"{(time.time() - w) / 50 * 1000:.0f} ms a step; most memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB used, {torch.cuda.max_memory_reserved() / 2**30:.1f} GB taken")
            u, v, w2 = right(mean, Pv, Xv, *Yv, sum(x["kind"] != "camera" for x in rv)); print(f"{i} loss {run.item() / (steps // 20 if not check else 60):.3f} | kept-out pictures: {u:.2%} right, by nearness {v:.2%}, camera-like {w2:.2%} | {time.time() - t0:.0f} s", flush=True); run.zero_(); None if check else torch.save(mean.state_dict(), OUT / f"{name}.pt")
    if check: x = torch.randint(0, 255, (4, 3, 160, 160), device=dev); q = mean.look(x); z = Xv[0, :2]; from model import swapped; print("swap swaps the answer exactly:", torch.allclose(mean.compare(q[:2], q[2:], z), mean.compare(q[2:], q[:2], swapped(z))[:, [1, 0, 2]], atol=1e-4))

if __name__ == "__main__": main(*sys.argv[1:])
