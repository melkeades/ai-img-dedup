"""Scores traps.py with the rule of test 1, unchanged."""
import json, sys
from pathlib import Path
import numpy as np
R = json.loads((Path(__file__).parent / "results/raw/traps.json").read_text()); CLOSE, STRICT, WORSE = 12.5, 2., 1.5
says = lambda g, b, c: 1 if g <= c and b >= WORSE * max(g, .5) else -1 if b <= c and g >= WORSE * max(b, .5) else 0
print(f"{'better file kept / WRONG file kept / no answer':44}{'graphics':>18}{'photos':>18}{'strict rule, all':>20}   leftover: right way, wrong way")
for t in dict.fromkeys(r["trap"] for r in R):
    q = [r for r in R if r["trap"] == t]; f = lambda z, c: "/".join(f"{np.mean([says(r['good'][0], r['bad'][0], c) == s for r in z]):4.0%}" for s in (1, -1, 0))
    print(f"  {t:42}{f([r for r in q if r['kind'] == 'graphic'], CLOSE):>18}{f([r for r in q if r['kind'] == 'photo'], CLOSE):>18}{f(q, STRICT):>20}   {np.median([r['good'][0] for r in q]):6.1f} {np.median([r['bad'][0] for r in q]):6.1f}")
z = [r for r in R if r["want"] is not None]
for n, c in (("loose rule", CLOSE), ("strict rule", STRICT)): v = [says(r["good"][0], r["bad"][0], c) for r in z]; print(n, f"over {len(z)} pairs with a known better file: right {np.mean(np.array(v) == 1):.0%}, WRONG {np.mean(np.array(v) == -1):.0%} ({v.count(-1)}), no answer {np.mean(np.array(v) == 0):.0%}")
