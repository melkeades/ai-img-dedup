"""Try ways of using the network on the kept pieces. python files_try.py PICKER.npz CUT.pkl"""
import pickle, sys, numpy as np
from collections import defaultdict
from pathlib import Path
D = Path(__file__).parent.parent; sys.path[:0] = [str(D), str(D.parent)]; import picker, quality; from clues import truth
R = pickle.load(open(sys.argv[2], "rb")); p = picker.Picker(file=sys.argv[1]); N = quality.NAMES; ways = {"with the numbers": [], "without": N, "without real,finest,bytes,pixels": ["real", "finest", "bytes", "pixels"], "without band numbers": ["low", "midband", "high", "highest"]}
res = {}
for w, off in ways.items():
    picker.OFF = [N.index(k) for k in {"camera", "more", "less", *off}]; T = defaultdict(list); bad = defaultdict(int)
    for q in R:
        S, _, on, _ = p(q["pieces"], q["plan"], q["clues"])
        for (i, j) in q["clues"]:
            a, b = q["lab"][i], q["lab"][j]; t = truth(a, b)
            if t > 1 or not on[i, j]: continue
            g, l = (a, b) if t == 0 else (b, a); k = "+".join(sorted(set(l["edits"]) - {"rot90", "mirror", "flip"})) or "plain"; ok = (S[i, j] > 0) == (t == 0); T[k].append((ok, (q["good"][i, j] > q["good"][j, i]) == (t == 0)))
            if not ok and k == "plain": bad[f"{g['variant']} < {l['variant']}"] += 1
    print(f"{w:36}", {k: f"{np.mean([x[0] for x in v]):.1%} (today {np.mean([x[1] for x in v]):.1%}, {len(v)})" for k, v in sorted(T.items(), key=lambda t: -len(t[1]))[:5]}); print("     lost:", sorted(bad.items(), key=lambda t: -t[1])[:16])
