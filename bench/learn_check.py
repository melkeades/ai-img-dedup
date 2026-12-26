"""Learn, on the tuning half, when two lined-up images are the same picture; score on the other half. Writes check.npz (used by the app)."""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np, torch
from torch import nn
D = Path(__file__).parent; sys.path.insert(0, str(D.parent))
from vision import clues

if __name__ == "__main__":
    L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; Z = [np.load(D / "results/raw/pairs.npz")]; fs = Z[0]["files"]
    X, kind, a, b = (np.concatenate([z[k] for z in Z]) for k in ("X", "kind", "a", "b"))
    split = np.array([L[str(fs[i])]["split"] == "test" or L[str(fs[j])]["split"] == "test" for i, j in zip(a, b)]); both = np.array([L[str(fs[i])]["split"] == L[str(fs[j])]["split"] for i, j in zip(a, b)])
    F = clues(X); real = np.isin(kind, ("copy", "copies")); y = np.where(real, 0, np.where(kind == "ai", 1, 2)); keep = ~((kind == "copies") & (X[:, 1] < 12))  # two crops that share nothing are no fault
    go = X[:, 1] > 0; tr, te = ~split & keep & go, split & both & keep; mu, sd = F[tr].mean(0), F[tr].std(0) + 1e-6; T = lambda v: torch.from_numpy(v).cuda(); f = T(np.clip((F - mu) / sd, -8, 8)).float(); Y = T(y).long(); w = torch.tensor([1., 2.5, 1.]).cuda()
    nets = []
    for s in range(4):
        torch.manual_seed(s); n = nn.Sequential(nn.Linear(F.shape[1], 48), nn.ReLU(), nn.Linear(48, 48), nn.ReLU(), nn.Linear(48, 3)).cuda(); o = torch.optim.AdamW(n.parameters(), 3e-3, weight_decay=1e-2); I = T(np.flatnonzero(tr))
        for _ in range(2000): i = I[torch.randint(len(I), (1024,), device="cuda")]; l = nn.functional.cross_entropy(n(f[i]), Y[i], weight=w, label_smoothing=.01); o.zero_grad(); l.backward(); o.step()
        nets.append(n)
    with torch.no_grad(): P = sum(n(f).softmax(1) for n in nets).cpu().numpy() / 4
    P[~go] = 0, 0, 1  # did not line up: the program stops there
    np.savez(D.parent / "check.npz", mu=mu, sd=sd, **{f"{i}_{k}": v.cpu().numpy() for i, n in enumerate(nets) for k, v in n.state_dict().items()})
    v = np.array([L[str(fs[i])].get("variant") for i in a]); print("test pairs", Counter(kind[te]))
    for t in (.3, .5, .7, .8, .9, .95): r = P[:, 0] >= t; print(f"same picture if >= {t}: " + "  ".join(f"{k} {r[te & (kind == k)].mean():.2%}" for k in ("copy", "copies", "wrong", "ai")), " AI by step:", {s: f"{r[te & (v == 'ai_' + str(s))].mean():.0%}" for s in (1, 3, 6, 9)})
    d = P[:, 0]; twins = np.array([str(fs[i]).startswith("images/s401478484") for i in a]); print(f"without the photo that repeats its own cars: wrong {(d[te & (kind == 'wrong') & ~twins] >= .5).mean():.2%}")
    r = P[:, 0] >= .5; print("missed copies:", Counter(v[te & (kind == "copy") & ~r]).most_common(12)); print("AI taken for copies, compared with:", Counter(L[str(fs[j])]["variant"] for j in b[te & (kind == "ai") & r]).most_common(12))
    print("wrong ones let in:", [(str(fs[a[i]])[7:], str(fs[b[i]])[7:], round(float(P[i, 0]), 2)) for i in np.flatnonzero(te & (kind == "wrong") & r)][:8])
