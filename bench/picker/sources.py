"""Which picture goes where: training, limits (for Sure and Likely) or the final test. A picture, or one that looks the same, is never in two of them."""
import json, random
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
ROOT = Path("G:/ai-img-dedup-models/datasets"); KINDS = ("logo", "icons", "chart", "text", "map", "lines", "pattern", "gradient")

def tiny(p):
    g = cv2.resize(cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4), (24, 24), interpolation=cv2.INTER_AREA).astype(np.float32).ravel(); g -= g.mean(); return g / (np.linalg.norm(g) + 1e-6)

if __name__ == "__main__":
    flickr, div, val = (sorted(str(p).replace("\\", "/") for p in (ROOT / d).rglob("*.png")) for d in ("flickr2k/files", "div2k/train", "div2k/valid")); print(len(flickr), "Flickr2K,", len(div), "DIV2K,", len(val), "DIV2K validation"); r = random.Random(11); r.shuffle(flickr)
    where = {**{p: "test" for p in val + flickr[:250]}, **{p: "limits" for p in flickr[250:400]}, **{p: "train" for p in flickr[400:] + div}}; P = list(where)
    with Pool(16) as pool: V = np.stack(pool.map(tiny, P, 8))
    S = V @ V.T; np.fill_diagonal(S, 0); out = set(); rank = dict(train=0, limits=1, test=2)
    for i, j in np.argwhere(np.triu(S) > .96): out.add(P[i] if rank[where[P[i]]] <= rank[where[P[j]]] else P[j])  # of two that look the same, the training one goes
    print(len(out), "left out because another looks the same"); photos = {k: [p for p in P if where[p] == k and p not in out] for k in rank}
    svg = [f"{(ROOT / 'svg/files').as_posix()}/{i:04d}.svg" for i in range(1, 1001)]; n = [0]; seed = lambda: n.__setitem__(0, n[0] + 1) or n[0]
    J = dict(train=[("png", p, seed()) for p in photos["train"] for _ in range(2)] + [("svg", p, seed()) for p in svg[:820]] + [("g", (k, i), seed()) for k in KINDS for i in range(50)],
             limits=[("png", p, seed()) for p in photos["limits"]] + [("svg", p, seed()) for p in svg[820:865]], test=[("png", p, seed()) for p in photos["test"]] + [("svg", p, seed()) for p in svg[865:930]] + [("g", (k, 900 + i), seed()) for k in ("screen", "emoji") for i in range(20)])
    for k, v in J.items(): r.shuffle(v); json.dump(v, open(ROOT / f"{k}.json", "w")); print(k, len(v), dict(Counter(t[0] for t in v)))
