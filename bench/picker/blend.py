"""How much of the older picker to add, and the limits for Sure and Likely. Chosen on the limits pictures and the tuning half of the whole files; the rest only reports."""
import pickle, sys, numpy as np; from pathlib import Path
D = Path(__file__).parent.parent; sys.path[:0] = [str(D / "picker"), str(D), str(D.parent)]; import final, picker, quality; from clues import truth; from dataset import order
names = sys.argv[1]; r = np.random.default_rng(0); N = quality.NAMES; picker.OFF = [N.index(k) for k in ("camera", "more", "less", "low", "midband", "high", "highest")]
def pieces(which):
    for q in final.load(which, names):
        K = order(q["tree"]); same = np.array(q["moved"]) < .05; K = K & ~(same[:, None] & same[None]); yield q["S"][:-1].mean(0), q["S"][-1], K, q["kind"] in ("png", "camera"), 0
def files(half):
    p = picker.Picker(file=f"bench/data/v2-picker.npz")
    for q in pickle.load(open(f"bench/data/cut-{half}.pkl", "rb")): S = p(q["pieces"], q["plan"], q["clues"])[0]; g = q["good"]; n = len(g); yield S, np.log((g + 1e-6) / (g.T + 1e-6)), np.array([[i != j and truth(q["lab"][i], q["lab"][j]) == 0 for j in range(n)] for i in range(n)]), True, 0
def groups(sets, sizes, times, keep=.85):
    G = []
    for s in sets:
        for A, B, K, photo, o in s:
            n = len(A)
            for z in sizes:
                for _ in range(times): m = r.choice(n, min(z, n), replace=False); m = m if o in m or r.random() > keep else np.r_[o, m[1:]]; i = np.ix_(m, m); G.append((A[i], B[i], K[i], photo, z))
    return G
def picks(G, a, cap=4):
    out = []
    for A, B, K, *_ in G: s = A + a * np.clip(B, -cap, cap); np.fill_diagonal(s, np.inf); v = s.min(1); b = v.argmax(); out.append((v[b], not K[:, b].any()))
    return np.array(out, float)
choose = {"limits, clean": groups([pieces("limits")], (3, 5, 8), 6), "limits, camera": groups([pieces("limits-camera")], (3, 5, 8), 6), "whole files, tuning half": groups([files("tune")], (3, 5, 8), 10)}
report = {"whole files, unseen half": groups([files("test")], (2, 3, 5, 10), 20), "final, clean": groups([pieces("test")], (2, 3, 5, 10), 6), **({"final, camera": groups([pieces("test-camera")], (2, 3, 5, 10), 6)} if final.load("test-camera", names) else {})}
for a in (0, .15, .3, .6, 1):
    C = {k: picks(G, a) for k, G in choose.items()}; lim = []
    for want in (.995, .97):  # the strictest of the three
        t = []
        for c in C.values(): c = c[np.argsort(-c[:, 0])]; acc = np.cumsum(c[:, 1]) / np.arange(1, len(c) + 1); ok = np.flatnonzero(acc[60:] >= want); t.append(c[ok[-1] + 60, 0] if len(ok) else np.inf)
        lim.append(max(0, max(t)))
    sure, likely = lim; print(f"\nadding {a} of the older picker: Sure above {sure:.2f}, Likely above {likely:.2f}    (chosen on: " + ", ".join(f"{k} {c[:, 1].mean():.1%}" for k, c in C.items()) + ")")
    for k, G in report.items(): c = picks(G, a); s = c[:, 0] >= sure; l = (c[:, 0] >= likely) & ~s; f = lambda on: f"{c[on, 1].mean():.1%}" if on.any() else "-"; print(f"   {k:26} right {c[:, 1].mean():6.1%} | Sure {s.mean():4.0%}, right {f(s)} | Likely {l.mean():4.0%}, right {f(l)} | cannot decide {(~s & ~l).mean():4.0%}")
