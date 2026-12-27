"""Take a spread of real drawings out of one svg-stack file: python take_svgs.py FILE.parquet FOLDER COUNT"""
import random, re, sys, xml.etree.ElementTree as X
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
file, out, n = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]); t = pq.read_table(file); names, code = t.column("Filename"), t.column("Svg"); order = list(range(len(names))); random.Random(7).shuffle(order); got = []; why = Counter()
for i in order:
    s = code[i].as_py()
    if not 1200 < len(s) < 150_000: why["too simple or too long"] += 1; continue
    if re.search(r"<image|<script|<foreignObject|<!ENTITY|@import|file:|url\(\s*['\"]?\s*(?!#)", s, re.I) or re.search(r"href\s*=\s*['\"](?!#)", s): why["points outside itself"] += 1; continue  # nothing that loads other files
    colors = len(set(c.lower() for c in re.findall(r"#[0-9a-f]{3,6}\b", s, re.I)))
    if colors < 2 and sum(c < 2 for *_, c in got) > n * .25: why["one color, enough of those"] += 1; continue
    got.append((i, s, colors)); (out / f"{len(got):04d}.svg").write_text(s, encoding="utf-8")
    if len(got) == n: break
print(len(names), "in the file; took", len(got), "of", sum(why.values()) + len(got), dict(why), "| with 4 or more colors:", sum(c > 3 for *_, c in got))
