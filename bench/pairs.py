"""Run the close-pair check on true copies, the nearest wrong pictures and the AI edits.
python bench/pairs.py 0 2, then 1 2 (the matching points, can run on two GPUs), then compare 1 (or 10: only every tenth pair)"""
import json, sys, time
from collections import OrderedDict
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).parent.parent))
from vision import CLUES, Comparer, Matcher, fit, fitted, read_gray, turn_matrix, turned
D = Path(__file__).parent
thumb = lambda f: str(D / "data" / "thumbs" / (f.replace("/", "__") + ".jpg"))
read = lambda f: cv2.imread(thumb(f))[..., ::-1]

def plan(R, E):
    import torch
    rng = np.random.default_rng(0); G = torch.from_numpy(E).cuda().float(); G = torch.nn.functional.normalize(torch.cat([G], -1), dim=-1)
    S = torch.stack([G[:, k] @ G[:, 0].T for k in range(8)]); top = S.max(0).values
    pic = np.array([r["picture"].split("#")[0] for r in R]); ai = np.array(["ai_of" in r for r in R]); orig = {r["picture"]: i for i, r in enumerate(R) if r["variant"] == "original"}
    ids = torch.tensor(np.unique(pic, return_inverse=True)[1]).cuda(); P = []
    for i, r in enumerate(R):  # i is turned to lie like j
        if ai[i]:
            same = np.flatnonzero((pic == pic[i]) & ~ai); P += [(i, j, "ai") for j in [orig[pic[i]], *rng.choice(same, 5, replace=False)]]
        elif r["variant"] != "original":
            P.append((i, orig[pic[i]], "copy"))
            if rng.random() < .5: P.append((i, int(rng.choice(np.flatnonzero((pic == pic[i]) & ~ai))), "copies"))
    neg = torch.where((ids[:, None] != ids[None]) , top, -1.); near = neg.topk(8, 1).indices.cpu().numpy()
    for i in range(len(R)): P.append((i, int(near[i, rng.integers(0, 8)] if i % 2 else near[i, 0]), "wrong"))
    P = [p for p in P if p[0] != p[1]]; a, b = (torch.tensor([p[n] for p in P]).cuda() for n in (0, 1))
    ks = S[:, a, b].topk(2, 0).indices.cpu().numpy(); sim = top[a, b].cpu().numpy()
    return [(i, j, kind, int(ks[0, n]), int(ks[1, n]), float(sim[n])) for n, (i, j, kind) in enumerate(P)]

if __name__ == "__main__":
    import pickle; part, of = sys.argv[1:3]
    if part != "compare":
        part, of = int(part), int(of); z = np.load(D / "results/raw/dinov3_l_256_all8.npz"); L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}
        files = [str(f) for f in z["files"]]; R = [L[f] for f in files]; P = plan(R, z["cls+mean"]); P = [p for p in P if int.from_bytes(R[p[1]]["picture"].split("#")[0].encode()[-6:], "big") % of == part]
        print(len(P), "pairs", {k: sum(p[2] == k for p in P) for k in ("copy", "copies", "wrong", "ai")}, flush=True)
        m = Matcher(); t0 = time.time(); pts = {}; need = sorted({(p[0], p[3]) for p in P} | {(p[1], 0) for p in P})
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(12) as th:
            for n in range(0, len(need), 8):
                q = need[n:n + 8]; ka, d = m.points_of(list(th.map(lambda x: fitted(turned(read(files[x[0]]), x[1])), q)))
                for x, u, v in zip(q, ka, d): pts[x] = (u, v.half())
        import torch; t1 = time.time(); print(f"points: {len(need)} in {t1 - t0:.0f} s", flush=True); jobs = []
        for n in range(0, len(P), 32):
            q = P[n:n + 32]; A = [pts[p[0], p[3]] for p in q]; B = [pts[p[1], 0] for p in q]
            for p, (pa, pb, s) in zip(q, m.match(*(torch.stack([x[c].float() for x in X]) for X in (A, B) for c in (0, 1)))): jobs.append((files[p[0]], files[p[1]], p[3], pa, pb))
        t2 = time.time(); print(f"matched in {t2 - t1:.0f} s", flush=True)
        pickle.dump((files, P, jobs), open(D / f"results/raw/points_{part}.pkl", "wb")); sys.exit()
    t2 = time.time(); every = int(of); P, jobs = [], []
    for f in sorted((D / "results/raw").glob("points_*.pkl")): files, p, j = pickle.load(open(f, "rb")); P += p[::every]; jobs += j[::every]
    look = Comparer(); from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(12) as th:
        used = sorted({f for j in jobs for f in j[:2]}); pic = dict(zip(used, map(look.load, th.map(lambda f: read_gray(thumb(f)), used)))); print(len(used), "pictures on the GPU", round(time.time() - t2), "s", flush=True)
        def lined(j): (wa, ha), (wb, hb) = pic[j[0]][1:], pic[j[1]][1:]; return fit(j[4], j[3], (wb, hb), (ha, wa) if j[2] % 2 else (wa, ha))
        fits = list(th.map(lined, jobs)); print("fitted", round(time.time() - t2), "s", flush=True)
    X = np.zeros((len(jobs), len(CLUES) + 1), np.float32); X[:, -1] = [p[5] for p in P]; M = np.zeros((len(jobs), 3, 3)); go = [n for n, f in enumerate(fits) if f]
    for s in range(0, len(go), 32):
        part = go[s:s + 32]; seen, maps = look([pic[jobs[n][1]] for n in part], [pic[jobs[n][0]] for n in part], [fits[n][1] @ turn_matrix(jobs[n][2]) for n in part])
        for n, c, m in zip(part, seen, maps): X[n, :-1] = [{**fits[n][0], **c}[k] for k in CLUES]; M[n] = m
    print(f"{len(jobs)} pairs, {len(go)} of them compared, in {time.time() - t2:.0f} s", flush=True)  # a pair that does not line up stays all 0
    np.savez(D / "results/raw/pairs.npz", X=X, M=M, a=np.array([p[0] for p in P]), b=np.array([p[1] for p in P]), kind=np.array([p[2] for p in P]), files=np.array(files))
