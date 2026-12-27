"""Keep the pieces of whole files whose copies differ only in quality, to try things on quickly. python files_cut.py tune|test COPIES OUT.pkl"""
import json, pickle, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
D = Path(__file__).parent.parent; sys.path[:0] = [str(D), str(D.parent)]
import picker, quality, vision
if __name__ == "__main__":
    split, many, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; meas = pickle.load(open(D / "results/raw/measured.pkl", "rb")); G = {}; OK = {"blur", "noise", "denoise", "sharpen", "rot90", "mirror", "flip"}
    for f in meas: G.setdefault(L[f]["picture"], []).append(f) if L[f]["split"] == split and L[f]["area"] == 1 and set(L[f]["edits"]) <= OK else None
    p = picker.Picker(file=str(D / "data/early-picker.npz")); r = random.Random(3); R = []; t0 = time.time()
    with ThreadPoolExecutor(12) as th:
        for pic, fs in sorted(G.items()):
            first = [f for f in fs if L[f]["variant"] == "original"]; g = first + r.sample([f for f in fs if f not in first], min(many, len(fs)) - len(first)); m = [meas[f] for f in g]; X = list(th.map(lambda f: vision.load(D / "data" / f), g)); O = np.vstack([m[0]["M"], [0, 0, 1]]); a = vision.load(D / "data" / g[0], 1024); inv = np.linalg.inv(O)
            boxes = [(*(O @ (x + w / 2, y + h / 2, 1))[:2] - (w / 2, h / 2), w, h) for x, y, w, h in quality.spots(a)]; plan = p.plan([(x.shape[1], x.shape[0]) for x in X], [x["M"] for x in m], 1, 1, boxes); C = {(i, j): quality.pair(m[i], m[j]) for i in range(len(g)) for j in range(i + 1, len(g))}
            R.append(dict(picture=pic, plan=plan, pieces=[p.cut(x, q["M"], plan) for x, q in zip(X, m)], clues=C, good=quality.at_least_as_good(m)[0], lab=[{k: L[f][k] for k in ("variant", "scale", "q", "area", "edits")} for f in g], size=[x.shape[:2] for x in X]))
    pickle.dump(R, open(out, "wb"), protocol=4); print(len(R), "pictures", sum(len(x["pieces"]) for x in R), "files", round(time.time() - t0), "s; loosely placed:", sum(q[2] for x in R for q in x["pieces"]))
