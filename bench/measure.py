"""Measure every copy of every test picture at full resolution (needs pairs.py's results). python bench/measure.py"""
import json, pickle, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
D = Path(__file__).parent; sys.path.insert(0, str(D.parent))
from vision import load
from quality import Measurer, read, spots

if __name__ == "__main__":
    L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; G = {}
    z = np.load(D / "results/raw/pairs.npz"); f = z["files"]
    for i in np.flatnonzero((z["kind"] == "copy") & (z["X"][:, 1] >= 12)):  # the others did not line up
        r = L[str(f[z["a"][i]])]; G.setdefault(r["picture"], {str(f[z["b"][i]]): np.eye(3)})[r["file"]] = z["M"][i]
    rng = random.Random(1); jobs = []
    for pic, g in G.items():  # the reference is any whole copy: in real use nobody says which one is the original
        full = [f for f in g if L[f]["area"] == 1 and L[f]["scale"] > .1]; r = rng.choice(full); jobs.append((pic, (r, g[r]), list(g.items())))
    t = time.time(); out = {}; net = Measurer(); todo = [(pic, *x) for pic, ref, g in jobs for x in g]; look = {}
    for pic, (f, M), _ in jobs: a = load(D / "data" / f, 1024); look[pic] = spots(a), a.shape[1], a.shape[0], np.linalg.inv(M)
    with ThreadPoolExecutor(16) as th:
        for n in range(0, len(todo), 32):
            for (pic, f, M), x in zip(todo[n:n + 32], th.map(lambda q: read(D / "data" / q[1]), todo[n:n + 32])): b, w, h, Ri = look[pic]; out[f] = net(x, Ri @ M, b, w, h)
            if n % 1600 == 0: print(n, len(todo), round(time.time() - t), flush=True)
    pickle.dump(out, open(D / "results/raw/measured.pkl", "wb")); print(len(out), "measured in", round(time.time() - t), "s")
