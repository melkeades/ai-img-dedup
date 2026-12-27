"""The picker on whole files, as the app uses it, with the real alignments. python bench/picker/files.py PICKER.npz tune|test COPIES OUT.pkl [PART PARTS]"""
import json, pickle, random, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
D = Path(__file__).parent.parent; sys.path[:0] = [str(D), str(D.parent)]
import picker, quality, vision
from clues import truth

if __name__ == "__main__":
    file, split, many, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; L = {r["file"]: r for r in map(json.loads, open(D / "data/labels.jsonl"))}; meas = pickle.load(open(D / "results/raw/measured.pkl", "rb")); G = {}
    for f in meas: G.setdefault(L[f]["picture"], []).append(f) if L[f]["split"] == split else None
    p = picker.Picker(file=file); r = random.Random(3); R = []; t0 = time.time(); spent = 0
    with ThreadPoolExecutor(12) as th:
        for pic, fs in sorted(G.items())[int(sys.argv[5]) if len(sys.argv) > 5 else 0::int(sys.argv[6]) if len(sys.argv) > 6 else 1]:
            full = [f for f in fs if np.abs(meas[f]["M"] - np.eye(3)[:2]).max() < 1e-6]; ref = full[0] if full else next(f for f in fs if "original" in L[f]["variant"]); a = vision.load(D / "data" / ref, 1024); boxes = quality.spots(a)
            first = [f for f in fs if L[f]["variant"] == "original"]; g = first + r.sample([f for f in fs if f not in first], min(many, len(fs)) - len(first)); m = [meas[f] for f in g]; X = list(th.map(lambda f: vision.load(D / "data" / f), g)); t = time.time()
            plan = p.plan([(x.shape[1], x.shape[0]) for x in X], [x["M"] for x in m], a.shape[1], a.shape[0], boxes); C = {(i, j): quality.pair(m[i], m[j]) for i in range(len(g)) for j in range(i + 1, len(g))}
            S = p([p.cut(x, q["M"], plan) for x, q in zip(X, m)], plan, C) if plan else [np.zeros((len(g),) * 2)] * 3 + [np.full((len(g),) * 2, 255.)]; spent += time.time() - t; good, same = quality.at_least_as_good(m)
            R.append(dict(picture=pic, files=g, lab=[{k: L[f][k] for k in ("variant", "scale", "q", "area", "edits")} for f in g], score=S[0], equal=S[1], seen=S[2], apart=S[3], good=good, same=same, clues=C, places=len(plan["at"]) if plan else 0, bytes=[x["bytes"] for x in m], px=[x["px"] for x in m]))
    pickle.dump(R, open(out, "wb")); print(split, len(R), "pictures,", sum(len(x["files"]) for x in R), "files", round(time.time() - t0), "s, picking", round(spent / len(R), 2), "s a group of", many)
