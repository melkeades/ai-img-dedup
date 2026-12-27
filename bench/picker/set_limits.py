"""The limit for Sure, from pictures that are neither trained on nor in the final test, in the form the app uses: python bench/picker/set_limits.py NAME,NAME"""
import pickle, sys, numpy as np; from pathlib import Path
D = Path(__file__).parent.parent; sys.path[:0] = [str(D / "picker"), str(D), str(D.parent)]; import final, picker; from clues import truth; from dataset import order
r = np.random.default_rng(0); C = {}
def add(name, S, K, times):
    n = len(S)
    for z in (3, 5, 8):
        for _ in range(times): m = r.choice(n, min(z, n), replace=False); m = m if 0 in m or r.random() < .15 else np.r_[0, m[1:]]; b, v = final.pick(S, m); C.setdefault(name, []).append((v, not K[m, m[b]].any()))
for w in ("limits", "limits-camera"):
    for q in final.load(w, sys.argv[1]): same = np.array(q["moved"]) < .05; add(w, q["S"][:-1].mean(0), order(q["tree"]) & ~(same[:, None] & same[None]), 20)
p = picker.Picker()
for q in pickle.load(open(D / "data/cut-tune.pkl", "rb")): n = len(q["lab"]); add("whole files", p(q["pieces"], q["plan"], q["clues"])[0], np.array([[i != j and truth(q["lab"][i], q["lab"][j]) == 0 for j in range(n)] for i in range(n)]), 30)
for k, c in C.items():
    c = np.array(sorted(c, reverse=True), float); acc = np.cumsum(c[:, 1]) / np.arange(1, len(c) + 1); print(f"{k:16}{len(c):6} groups, {c[:, 1].mean():.1%} right | " + ", ".join(f"Sure right {w:.1%}: above {c[np.flatnonzero(acc >= w)[-1], 0]:.2f} ({np.flatnonzero(acc >= w)[-1] / len(c):.0%} of groups)" if (acc >= w).any() else f"{w:.1%}: never" for w in (.99, .995, .998)))
