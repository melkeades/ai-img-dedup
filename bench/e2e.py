"""The app's own scan on made-up folders of unseen photos, checked against the labels. Run with the app's Python:
.venv/Scripts/python bench/e2e.py [folders]"""
import json, os, random, shutil, sys, time
from collections import Counter, defaultdict
from pathlib import Path
D = Path(__file__).resolve().parent; W = D / "data" / "e2e"; os.environ["DEDUP_DATA"] = str(W / "db"); sys.path[:0] = [str(D), str(D.parent)]
import app
from clues import truth

def folder(n, by):
    """Every unseen photo with 0 to 5 copies, mostly resized or saved again; every third with two AI edits of it."""
    rng = random.Random(100 + n); d = W / f"f{n}"; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True); names = {}
    for p, rs in sorted(by.items()):
        v = [r for r in rs if "ai_of" not in r and r["variant"] != "original"]; plain = [r for r in v if not r["edits"] and r["area"] == 1]; edited = [r for r in v if r not in plain]
        pick = [r for r in rs if r["variant"] == "original" and rng.random() < .75]
        for _ in range(rng.choice([0, 1, 1, 2, 3, 4])): r = rng.choice(plain if rng.random() < .6 else edited); pick += [r] if r not in pick else []
        if rng.random() < .34: pick += rng.sample([r for r in rs if "ai_of" in r] or [None], 1) if any("ai_of" in r for r in rs) else []
        for r in pick: f = d / rng.choice("abc") / f"{len(names):05}{Path(r['file']).suffix}"; f.parent.mkdir(exist_ok=True); os.link(D / "data" / r["file"], f); names[os.path.normpath(f).lower()] = r
    return d, names

if __name__ == "__main__":
    by = defaultdict(list); T = Counter(); t = time.time(); shutil.rmtree(W, ignore_errors=True)
    for r in map(json.loads, open(D / "data/labels.jsonl")):
        if r["split"] == "test": by[r["picture"].split("#")[0]].append(r)
    app.make_db(); con = app.db(); why = []
    for n in range(int(sys.argv[1]) if len(sys.argv) > 1 else 4):
        d, names = folder(n, by); app.job = {"stage": "list", "done": 0, "total": 0, "errors": [], "note": ""}; app.scan(d, app.TYPES, True)
        if app.job["stage"] != "finished": sys.exit(str(app.job))
        path = {r["id"]: names[r["path"].lower()] for r in con.execute("SELECT * FROM files") if r["path"].lower() in names}; got = app.group_list(con)["groups"]; T["images"] += len(names)
        size = Counter(r["picture"] for r in names.values()); T["copies to find"] += sum(c - 1 for c in size.values()); T["AI edits"] += sum("ai_of" in r for r in names.values())
        for g in got:
            rs = [path[i] for i in g["ids"]]; c = Counter(r["picture"] for r in rs); main = c.most_common(1)[0]; T["copies found"] += sum(v - 1 for v in c.values()); T["groups " + g["tab"]] += 1
            ai = [r for r in rs if "ai_of" in r]; T["AI edits in a group"] += len(ai); mixed = len({r["picture"].split("#")[0] for r in rs}) > 1; T["groups mixing different photos"] += mixed; T["groups with an AI edit, " + g["tab"]] += bool(ai)
            if mixed: why.append(("mixed", g["tab"], [(r["picture"], r["variant"]) for r in rs]))
            if g["keep"]:
                k = path[g["keep"][0]]; o = [r for r in rs if r is not k and r["picture"] == k["picture"]] if "ai_of" not in k else []
                bad = [r["variant"] for r in o if truth(k, r) == 1]; T[g["tab"] + ": removes a strictly better copy"] += bool(bad); T[g["tab"] + ": keeps an AI edit"] += "ai_of" in k; T[g["tab"] + ": clearly right"] += bool(o) and all(truth(k, r) in (0, 2) for r in o)
                if bad: why.append(("worse kept", g["tab"], round(g["sure"], 2), k["variant"], "over", bad))
        lost = defaultdict(list)
        ing = {i: g["id"] for g in got for i in g["ids"]}
        for i, r in path.items():
            if "ai_of" not in r and size[r["picture"]] > 1 and i not in ing: lost["alone"].append(r["variant"])
        if lost: why.append(("not found", dict(lost)))
    for k in sorted(T): print(f"{k:55}{T[k]:6}")
    print(f"copies found {T['copies found'] / T['copies to find']:.1%}; {time.time() - t:.0f} s"); [print(" ", w) for w in why[:40]]
