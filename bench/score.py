"""Score the vector spaces made by embed.py. python bench/score.py [name...]
Found: the threshold is set on the tuning half so that 99% of copies reach their original; everything shown is the other half.
Extra pairs: pairs of DIFFERENT pictures that pass the same threshold, per image (what a second step must throw out).
Alone: copies found if distance alone had to decide, allowing 1 wrong pair per 100,000 different pairs."""
import json, sys, zlib
from collections import defaultdict
from pathlib import Path
import numpy as np, torch
D = Path(__file__).parent; L = {r["file"]: r for r in map(json.loads, open(D / "data" / "labels.jsonl"))}

def score(z, key, show=False, third=False):
    R = [L[f] for f in z["files"]]; V = z[key]
    if third: on = [i for i, r in enumerate(R) if zlib.crc32(r["picture"].split("#")[0].encode()) % 3 == 0]; R, V = [R[i] for i in on], V[on]
    if "upright" in sys.argv: V = V[:, :1]
    E = torch.from_numpy(V).cuda().float()  # n, turns, dim
    pics = np.array([r["picture"].split("#")[0] for r in R]); ai = torch.tensor(["ai_of" in r for r in R]).cuda(); test = torch.tensor([r["split"] == "test" for r in R]).cuda()
    ids = torch.tensor(np.unique(pics, return_inverse=True)[1]).cuda(); orig = torch.tensor([r["variant"] == "original" for r in R]).cuda()
    S = torch.full((len(R), len(R)), -1., device="cuda")
    for k in range(E.shape[1]): S = torch.maximum(S, E[:, k] @ E[:, 0].T)
    if E.shape[1] > 1: S = torch.maximum(S, S.T)
    where = torch.zeros(int(ids.max()) + 1, dtype=torch.long, device="cuda"); where[ids[orig]] = orig.nonzero()[:, 0]
    pos = S[torch.arange(len(R)).cuda(), where[ids]]; copy = ~orig & ~ai
    other = (ids[:, None] != ids[None]) & ~ai[:, None] & ~ai[None]
    neg = torch.where(other, S, -1.); rank = (neg[:, :] > pos[:, None]).sum(1)
    t99 = pos[copy & ~test].quantile(.01); q = copy & test
    tn = neg[test][:, test]; no = other[test][:, test]
    line = lambda t: dict(found=(pos[q] >= t).float().mean().item(), extra=((tn >= t).sum() / test.sum()).item(), ai=(pos[ai & test] >= t).float().mean().item())
    v = tn[no]; t5 = v.topk(max(1, int(v.numel() * 1e-5))).values[-1]
    res = dict(first=(rank[q] == 0).float().mean().item(), top20=(rank[q] < 20).float().mean().item(), t=t99.item(), **line(t99), alone=line(t5)["found"], alone_ai=line(t5)["ai"])
    if show:
        g = defaultdict(list)
        for i in q.nonzero()[:, 0].tolist(): g[R[i]["variant"]].append(pos[i].item() >= t5.item())
        res["worst"] = {k: round(100 * float(np.mean(v))) for k, v in sorted(g.items(), key=lambda x: np.mean(x[1]))[:12]}
    return res

if __name__ == "__main__":
    files = sorted((D / "results" / "raw").glob("*.npz")); third = "third" in sys.argv; want = [a for a in sys.argv[1:] if a not in ("third", "upright")]
    print(f"{'model':28}{'dim':>6}{'ms/img':>8}{'1st':>7}{'top20':>7} |{'found':>7}{'extra':>8}{'AI in':>7} |{'alone':>7}{'AI in':>7}")
    for f in files:
        if want and f.stem not in want: continue
        z = np.load(f); info = json.loads(str(z["info"]))
        for key in [k for k in z.files if k not in ("info", "files")]:
            r = score(z, key, True, third); ms = info["gpu_ms"] * z[key].shape[1]
            print(f"{f.stem + ' ' + key:28}{z[key].shape[-1]:>6}{ms:>8.1f}{r['first']:>7.1%}{r['top20']:>7.1%} |{r['found']:>7.1%}{r['extra']:>8.1f}{r['ai']:>7.0%} |{r['alone']:>7.1%}{r['alone_ai']:>7.0%}")
            if want or key in ("v", "cls+mean"): print("    weakest alone:", r["worst"])
