"""What speaks for one copy over the other, for every two copies of a test picture (no torch here: many processes run this).
python bench/clues.py   ->  results/raw/clues.pkl"""
import json, pickle, sys, time, warnings
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np
D = Path(__file__).parent; sys.path.insert(0, str(D.parent)); warnings.filterwarnings("ignore", "Mean of empty|All-NaN|Degrees of freedom")
from quality import pair
FREE = {"mirror", "flip", "rot90"}

def truth(a, b):
    """0: a is better, 1: b is better, 2: as good as each other, 3: each has something the other lacks."""
    def ge(x, y): return x["scale"] >= y["scale"] * .93 and x["q"] >= y["q"] - 6 and x["area"] >= y["area"] - .02 and set(x["edits"]) <= set(y["edits"])
    def gt(x, y): return x["scale"] >= y["scale"] * 1.12 or x["q"] >= y["q"] + 10 or x["area"] >= y["area"] + .05 or bool(set(y["edits"]) - set(x["edits"]) - FREE)
    if ge(a, b) and gt(a, b): return 0
    if ge(b, a) and gt(b, a): return 1
    return 2 if ge(a, b) and ge(b, a) else 3

def pairs_of(L, X, split):
    G = defaultdict(list)
    for f in X:
        if L[f]["split"] == split: G[L[f]["picture"]].append(f)
    return G

def _pic(t):
    fs, meas, lab = t; F, Y, I = [], [], []
    for i in range(len(fs)):
        for j in range(i + 1, len(fs)): F.append(pair(meas[i], meas[j])); Y.append(truth(lab[i], lab[j])); I.append((fs[i], fs[j]))
    return np.array(F), np.array(Y), I

if __name__ == "__main__":
    L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; meas = pickle.load(open(D / "results/raw/measured.pkl", "rb")); t = time.time(); out = {}
    lab = {f: {k: L[f][k] for k in ("scale", "q", "area", "edits")} for f in meas}
    with Pool(16) as pool:
        for s in ("tune", "test"): out[s] = pool.map(_pic, [(fs, [meas[f] for f in fs], [lab[f] for f in fs]) for fs in pairs_of(L, meas, s).values()], 1)
    pickle.dump(out, open(D / "results/raw/clues.pkl", "wb")); print("clues in", round(time.time() - t), "s")
