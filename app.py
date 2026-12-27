"""ai-img-dedup: pick a folder, find the copies of each picture, keep the best one. Run: start.bat"""
import csv, io, json, os, re, shutil, sqlite3, subprocess, sys, threading, time, webbrowser
from collections import OrderedDict, defaultdict, deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import datetime
from itertools import islice
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from multiprocessing import freeze_support
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).parent
DATA = Path(os.environ.get("DEDUP_DATA", HERE / "data"))
SETTINGS = DATA / "settings.json"  # only what differs from the defaults
DEFAULTS = {"folder": "_img-dedup", "job": "YYYY-MO-DD-HH-MM", "sure": 90, "near": 16, "models": os.environ.get("DEDUP_MODELS", r"G:\ai-img-dedup-models"), "gpu": 0, "mlp": True}
RANGES = {"sure": (80, 99), "near": (4, 64), "gpu": (0, 15)}
WORDS = {"sure": "The percentage for a sure copy", "near": "The number of neighbours", "gpu": "The graphics card"}
STAMP = re.compile(r"(?<![A-Za-z])(?:YYYY|MO|DD|HH|MM|SS)+(?![A-Za-z])")


def folder_name(pattern):
    now, parts = datetime.now(), {"YYYY": "%Y", "MO": "%m", "DD": "%d", "HH": "%H", "MM": "%M", "SS": "%S"}
    return STAMP.sub(lambda m: re.sub("YYYY|MO|DD|HH|MM|SS", lambda t: now.strftime(parts[t[0]]), m[0]), pattern)


def check_settings(new):
    out = {}
    for key, default in DEFAULTS.items():
        v = new.get(key, default)
        if key in RANGES:
            low, high = RANGES[key]
            try:
                v = int(float(v))
            except (TypeError, ValueError):
                raise ValueError(f"{WORDS[key]} must be a number") from None
            if not low <= v <= high:
                raise ValueError(f"{WORDS[key]} must be from {low} to {high}")
        elif isinstance(default, bool):
            v = v if isinstance(v, bool) else str(v).strip().lower() in ("1", "true", "on", "yes")
        else:
            v = str(v).strip().strip('"')
        out[key] = v
    for key in ("folder", "job"):
        if not out[key] or re.search(r'[<>:"/\\|?*\x00-\x1f]|[. ]$', out[key]):
            raise ValueError('A folder name cannot be empty, end in a dot or space, or have any of < > : " / \\ | ? *')
    return out


def load_settings():
    try:
        return check_settings(json.loads(SETTINGS.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, AttributeError):
        return dict(DEFAULTS)


def save_settings(new):
    new = check_settings(new)
    if not Path(new["models"]).is_dir():
        raise ValueError(f"The LoMa folder is not there: {new['models']}")
    SETTINGS.write_text(json.dumps({k: v for k, v in new.items() if v != DEFAULTS[k]}, ensure_ascii=False, indent=2), encoding="utf-8")


START = load_settings(); MODELS = Path(START["models"])  # these two only change with a restart: the models folder and the graphics card
os.environ.setdefault("CUDA_DEVICE_ORDER", "PCI_BUS_ID")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", str(START["gpu"]))  # 0 is the 5090, by PCI order (as in nvidia-smi)
if MODELS.is_dir():
    os.environ.setdefault("TORCH_HOME", str(MODELS / "torch"))  # LoMa; DINOv3 is where Hugging Face keeps its models (HF_HOME)
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_k, "1")  # or each of the worker processes reserves memory for 32 threads

import numpy as np

import picker, quality, vision

PORT = int(os.environ.get("DEDUP_PORT", 8299))
COMPILED = DATA / "compiled"; os.environ.setdefault("TORCHINDUCTOR_CACHE_DIR", str(COMPILED))
PAGE = HERE / "index.html"
NO_WINDOW = 0x08000000
TYPES = ["jpg", "jpeg", "png", "webp", "avif", "heic", "heif", "gif", "bmp", "tif", "tiff", "jfif", "ico"]
MARK, OLD = ".img-dedup", "Duplicates-"  # a file in the folder this program moves images to, so it is never scanned again; and what such folders were called before
LEAST = .6  # how near two images must be to be compared (1 is the same)
SAME = .5  # two images may be one picture. Only one that is surely a copy (see Settings) of the image that is kept may ever be moved without asking
SPOT = 1.  # the strongest small difference (vision.Different) a sure copy may have
CERTAIN = .95  # two images linked this surely are not compared again
SURE, LIKELY = .85, .4  # how sure the pick is: the Sure tab, the Likely tab, below that none is picked
WORKERS = max(2, min(20, (os.cpu_count() or 8) * 5 // 8))
DECODERS = 16  # images decoded at once for the final comparison, on the CPU; everything after that is on the GPU
KEEP = 2 << 30  # bytes of a group's pixels kept from measuring to choosing; beyond that a copy is read again

job = {"stage": "idle"}
job_lock = threading.Lock()
cancel = threading.Event()
RUNNING = ("list", "read", "vectors", "near", "match", "best", "check", "stopping")


class Stopped(Exception):
    pass


# ---------------------------------------------------------------- the database

def db():
    con = sqlite3.connect(DATA / "dedup.sqlite", timeout=60, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL"); con.execute("PRAGMA synchronous=NORMAL"); con.execute("PRAGMA foreign_keys=ON")
    return con


def many(con, sql, rows):
    con.execute("BEGIN"); con.executemany(sql, rows); con.execute("COMMIT")


def make_db():
    DATA.mkdir(parents=True, exist_ok=True)
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY, path TEXT UNIQUE COLLATE NOCASE, size INTEGER, mtime INTEGER, w INTEGER, h INTEGER, frames INTEGER, error TEXT);
    CREATE TABLE IF NOT EXISTS vectors(file INTEGER REFERENCES files(id) ON DELETE CASCADE, model TEXT, v BLOB, PRIMARY KEY(file, model));
    CREATE TABLE IF NOT EXISTS scans(id INTEGER PRIMARY KEY, folder TEXT, made TEXT, state TEXT, errors TEXT);
    CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY, scan INTEGER REFERENCES scans(id) ON DELETE CASCADE, tab TEXT, sure REAL, done INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS members(grp INTEGER REFERENCES groups(id) ON DELETE CASCADE, file INTEGER REFERENCES files(id), place INTEGER, keep INTEGER, PRIMARY KEY(grp, file));
    CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, scan INTEGER, made TEXT, folder TEXT, report TEXT);
    """)
    con.close()


def small(i):
    return DATA / "thumbs" / str(i // 1000) / f"{i}.jpg"


# ---------------------------------------------------------------- the scan

def find(folder, exts, deep):
    """The images, each once: links and second names of one file are not copies."""
    exts = {"." + e for e in exts}; out, seen, todo = [], set(), [str(folder)]
    while todo:
        try:
            at = todo.pop(); entries = list(os.scandir(at))
        except OSError:
            continue  # no permission
        if at != str(folder) and any(e.name == MARK for e in entries):
            continue  # images removed by an earlier job
        for e in entries:
            try:
                if e.is_symlink() or e.is_junction():
                    continue
                if e.is_dir():
                    if deep and not (e.name.startswith(OLD) and os.path.exists(os.path.join(e.path, "report.json"))):
                        todo.append(e.path)
                elif os.path.splitext(e.name)[1].lower() in exts:
                    s = os.stat(e.path)  # the scandir one has no file number on Windows
                    if (s.st_dev, s.st_ino) not in seen and s.st_size:
                        seen.add((s.st_dev, s.st_ino)); out.append((os.path.normpath(e.path), s.st_size, s.st_mtime_ns))
            except OSError:
                continue
        if cancel.is_set():
            raise Stopped
    return sorted(out, key=lambda x: x[0].lower())


def stage(name, total=0, note=""):
    if cancel.is_set():
        raise Stopped
    job.update(stage=name, done=0, total=total, note=note)


def step(n=1):
    if cancel.is_set():
        raise Stopped
    job["done"] += n


def read_images(con, pool, found):
    have = {r["path"].lower(): r for r in con.execute("SELECT * FROM files")}; ids, new = {}, []
    for path, size, mtime in found:
        r = have.get(path.lower())
        if r and r["size"] == size and r["mtime"] == mtime and (r["error"] or small(r["id"]).exists()):
            if not r["error"]:
                ids[path] = r["id"]
            else:
                job["errors"].append(f"{path}: {r['error']}")
        else:
            new.append((path, size, mtime))
    stage("read", len(found)); job["done"] = len(found) - len(new)
    for s in range(0, len(new), 256):
        part = new[s:s + 256]
        con.execute("BEGIN")
        for path, size, mtime in part:
            con.execute("DELETE FROM vectors WHERE file=(SELECT id FROM files WHERE path=?)", (path,))
            con.execute("INSERT INTO files(path,size,mtime) VALUES(?,?,-1) ON CONFLICT(path) DO UPDATE SET size=excluded.size, mtime=-1", (path, size))  # -1: not read to the end yet
        con.execute("COMMIT")
        fid = [con.execute("SELECT id FROM files WHERE path=?", (p[0],)).fetchone()[0] for p in part]; rows = []
        for (path, size, mtime), i, (w, h, frames, err) in zip(part, fid, pool.map(vision.shrink, [(p[0], str(small(i))) for p, i in zip(part, fid)], chunksize=2)):
            rows.append((mtime, w, h, frames, err, i)); step()
            if err:
                job["errors"].append(f"{path}: {err}")
            else:
                ids[path] = i
        many(con, "UPDATE files SET mtime=?, w=?, h=?, frames=?, error=? WHERE id=?", rows)
    return [ids[p] for p, *_ in found if p in ids]


def vectors(con, ids):
    name = f"{vision.Embedder.name}@{vision.Embedder.size}"; V = np.zeros((len(ids), 8, vision.Embedder.dim), np.int8); at = {i: n for n, i in enumerate(ids)}; todo = set(ids)
    for r in con.execute("SELECT file, v FROM vectors WHERE model=?", (name,)):
        if r["file"] in at:
            V[at[r["file"]]] = np.frombuffer(r["v"], np.int8).reshape(8, -1); todo.discard(r["file"])
    stage("vectors", len(ids), "Loading the model…" if todo else ""); job["done"] = len(ids) - len(todo)
    if todo:
        net = vision.Embedder(); job["note"] = ""; todo = sorted(todo); size = 32
        with ThreadPoolExecutor(12) as th:
            ready = lambda i: net.prepare(vision.read_small(small(i)))
            ahead = [th.submit(lambda q: [ready(i) for i in q], todo[s:s + size]) for s in range(0, len(todo), size)]
            try:
                for n, f in enumerate(ahead):
                    q = todo[n * size:(n + 1) * size]; v = net.vectors(f.result()); ahead[n] = None
                    for i, x in zip(q, v):
                        V[at[i]] = x
                    many(con, "INSERT OR REPLACE INTO vectors VALUES(?,?,?)", [(i, name, x.tobytes()) for i, x in zip(q, v)]); step(len(q))
            finally:
                th.shutdown(cancel_futures=True)
    return V


class Sets:
    """Which images are already known to belong together."""
    def __init__(self):
        self.up = {}

    def root(self, x):
        while self.up.setdefault(x, x) != x:
            self.up[x] = self.up[self.up[x]]; x = self.up[x]
        return x


def match(ids, near, shape, gpu, known, every=False):
    """The close pairs that really are one picture: (i, j, how sure, map from i to j). The nearest pairs go first, and two
    images that are already surely linked, also through others, are not checked again, unless `every` pair is asked for. known: gets the verdict on each pair looked at."""
    import torch
    net, look = gpu
    near.sort(key=lambda p: -p[3]); pictures = OrderedDict(); pts, edges, linked, uses, compared = {}, [], Sets(), defaultdict(int), 0
    for i, j, k, _ in near:
        uses[i, k] += 1; uses[j, 0] += 1
    ready = COMPILED.is_dir() and any(f.is_file() for f in COMPILED.rglob("*"))  # Triton's kernels are kept there after the first time
    if len(uses) > 1000:  # sets of points to find: below this getting ready takes longer than it saves
        job["note"] = "Preparing the GPU…" if ready else "Preparing the GPU, only this first time…"; net.compile(); job["note"] = ""
    keep = (lambda v: v) if len(uses) < 60000 else (lambda v: v.cpu())  # about 140 KB each

    def done_with(p):
        for x in ((p[0], p[2]), (p[1], 0)):
            uses[x] -= 1
            if not uses[x]:
                pts.pop(x, None)
        step()

    def picture(x):
        """A small gray copy on the GPU, 1 MB; the last few thousand stay there."""
        if x not in pictures:
            pictures[x] = look.load(vision.read_gray(small(ids[x])))
            if len(pictures) > 4000:
                pictures.popitem(last=False)
        pictures.move_to_end(x)
        return pictures[x]

    def lined_up(p):
        """turned(i, k) laid on j, from their points."""
        i, j, k, near, pa, pb = p; w, h = shape[ids[i]]; a = shape[ids[j]]; f = vision.fit(pb, pa, a, (h, w) if k % 2 else (w, h))
        if not f and near >= .75 and abs(np.log(a[0] * h / (a[1] * w))) < .03:  # blurred graphics have no points to match: try them laid straight on
            f = dict(points=len(pa), inliers=0, share=0., err=3.), np.linalg.inv(vision.turn_matrix(k))
        return f

    with ThreadPoolExecutor(12) as th:
        while near:
            wave, later, maybe = [], [], Sets()  # maybe: linked if every pair of this wave turns out to be a copy
            for n, p in enumerate(near):
                if len(wave) == 1024:
                    later += near[n:]; break
                a, b = linked.root(p[0]), linked.root(p[1])
                if every:
                    wave.append(p)
                elif a == b:
                    done_with(p)
                elif maybe.root(a) == maybe.root(b):
                    later.append(p)  # needed only if one of the others fails
                else:
                    maybe.up[maybe.root(a)] = maybe.root(b); wave.append(p)
            near = later
            todo = []
            for n in range(0, len(wave), 64):
                part = wave[n:n + 64]; need = [x for x in dict.fromkeys([(i, k) for i, _, k, _ in part] + [(j, 0) for _, j, _, _ in part]) if x not in pts]
                for m in range(0, len(need), net.batch):
                    q = need[m:m + net.batch]; k, d = net.points_of(list(th.map(lambda x: vision.fitted(vision.turned(vision.read_small(small(ids[x[0]])), x[1])), q)))
                    for x, u, v in zip(q, k, d):
                        pts[x] = keep(u), keep(v.half())
                A, B = [pts[i, k] for i, _, k, _ in part], [pts[j, 0] for _, j, _, _ in part]
                for p, (pa, pb, _) in zip(part, net.match(*(torch.stack([x[c].to(net.device).float() for x in X]) for X in (A, B) for c in (0, 1)))):
                    todo.append((*p, pa, pb)) if len(pa) >= 10 or p[3] >= .75 else done_with(p)
                if cancel.is_set():
                    raise Stopped
            fits = []
            for p, f in zip(todo, th.map(lined_up, todo, chunksize=8)):
                fits.append((p, *f)) if f else done_with(p)
            compared += len(fits)
            for n in range(0, len(fits), 32):
                part = fits[n:n + 32]; seen, maps = look([picture(p[1]) for p, *_ in part], [picture(p[0]) for p, *_ in part], [M @ vision.turn_matrix(p[2]) for p, _, M in part])
                sures = vision.same_picture([[{**f, **c}[k] for k in vision.CLUES] + [p[3]] for (p, f, _), c in zip(part, seen)])
                for (p, f, _), M, sure, c in zip(part, maps, sures, seen):
                    done_with(p)
                    alike = c["ncc"] >= .9 and c["ncc_lo"] >= .9 and c["bad"] <= .02  # the same everywhere, but for the finest detail
                    if alike and abs(c["e1"]) >= .4:  # which one copy has lost: enlarged or blurred. A redrawn picture has as much of it, only different
                        sure = max(sure, .92)
                    elif not f["inliers"]:
                        sure = .9 if alike else 0.
                    known[p[0], p[1]] = float(sure), M
                    if sure >= SAME:
                        edges.append((p[0], p[1], float(sure), M))
                    if sure >= CERTAIN:
                        linked.up[linked.root(p[0])] = linked.root(p[1])
    print(f"{compared} pairs compared", flush=True)
    return edges


def groups_of(edges):
    """Images joined by the surest links, each group with its weakest needed link and where every copy lies on one of them."""
    sets = Sets(); up, root = sets.up, sets.root
    tree = defaultdict(list); weakest = {}
    for i, j, p, M in sorted(edges, key=lambda e: -e[2]):
        a, b = root(i), root(j)
        if a != b:
            up[a] = b; weakest[b] = min(p, weakest.get(a, 1), weakest.get(b, 1)); tree[i].append((j, M)); tree[j].append((i, np.linalg.inv(M)))
    out = defaultdict(list)
    for x in list(up):
        out[root(x)].append(x)
    for r, members in out.items():
        lay, todo = {members[0]: np.eye(3)}, [members[0]]  # maps every copy onto the first one
        while todo:
            x = todo.pop()
            for y, M in tree[x]:
                if y not in lay:
                    lay[y] = lay[x] @ np.linalg.inv(M); todo.append(y)
        ref = max(members, key=lambda x: abs(np.linalg.det(lay[x][:2, :2])))  # the one that shows the most
        back = np.linalg.inv(lay[ref])
        yield weakest[r], ref, {x: back @ lay[x] for x in members}


def ahead(th, fn, items, most):
    """Results in order from the threads, never more than `most` of them waiting in memory."""
    items, waiting = iter(items), deque()
    while True:
        waiting.extend(th.submit(fn, x) for x in islice(items, most - len(waiting)))
        if not waiting:
            return
        yield waiting.popleft().result()


def measure_groups(G, ids, row, mlp=False):
    """Every copy of every group, measured at full resolution (None if it cannot be), with its pixels while they fit in KEEP, and the group's small reference picture.
    With mlp, every measurement also carries what the picker says of the whole group: its tables, and this copy's place in them."""
    net = quality.Measurer() if G else None; best = picker.Picker() if G and mlp and picker.FILE.is_file() else None

    def ready(x):
        try:
            return quality.read(row[ids[x]]["path"])
        except Exception:
            return None
    with ThreadPoolExecutor(DECODERS) as th:
        images = ahead(th, ready, (x for _, _, lay in G for x in lay), DECODERS * 2); refs = ahead(th, lambda g: vision.read_small(small(ids[g[1]])), G, 8)
        for (_, _, lay), a in zip(G, refs):
            boxes = quality.spots(a); out = []; pixels = []; room = KEEP; cuts = []; plan = best and best.plan([(row[ids[x]]["w"], row[ids[x]]["h"]) for x in lay], list(lay.values()), a.shape[1], a.shape[0], boxes)
            for M in lay.values():
                image = next(images); step(); out.append(net(image, M, boxes, a.shape[1], a.shape[0]) if image else None)
                cuts.append(best.cut(image[0], M, plan) if plan and image else None)
                room -= image[0].nbytes if image else 0; pixels.append(image[0] if image and room > 0 else None)
            if plan:
                on = [i for i, m in enumerate(out) if m and cuts[i]]; table = best.judge([out[i] for i in on], [cuts[i] for i in on], plan) if len(on) > 1 and plan["owner"] in on else None
                for n, i in enumerate(on):
                    out[i]["picker"] = (table, n) if table else None
            yield out, pixels, a


def choose(measured, info, pixels, ref, enlarged):
    """Tab, how sure, order (best first), which to keep, and which were only enlarged from the first, for one group. pixels: the copies as already read; ref: its small reference picture; enlarged: a quality.Enlarged."""
    n = len(measured); proven = []
    if n == 1 or any(m is None for m in measured):
        return "unsure", 0., list(range(n)), [], []
    good, equal = quality.at_least_as_good(measured); np.fill_diagonal(good, 1); picker.overrule(measured, good, equal)
    big = [i for i in range(n) if quality.looks_enlarged(measured[i])]; rest = [i for i in range(n) if i not in big]
    if big and rest:  # is one of the others what these were enlarged from?
        whole = lambda i: (vision.load(info[i]["path"]) if pixels[i] is None else pixels[i], measured[i])
        top = max(rest, key=lambda i: good[i, rest].min()); a = whole(top); proven = [i for i in big if enlarged(a, whole(i), ref)]
        for i in proven:
            good[top, i] = max(good[top, i], .8); good[i, top] = min(good[i, top], .05); equal[top, i] = equal[i, top] = 0
    sure = good.min(1); order = sorted(range(n), key=lambda i: -sure[i]); best = order[0]
    ties = [i for i in range(n) if i == best or (equal[best, i] > .5 and sure[i] > sure[best] - .1)]
    if len(ties) > 1:  # equally good: the oldest file is the likelier original
        best = min(ties, key=lambda i: (info[i]["mtime"], len(info[i]["path"]))); order.remove(best); order.insert(0, best)
    s = float(sure[best]); proven = proven if proven and top == best else []
    if s < LIKELY or len({i["frames"] for i in info}) > 1:  # a still picture is no copy of an animation
        return "unsure", s, order, [], proven
    return "sure" if s >= SURE else "likely", s, order, [best], proven


def settle(G, ids, row, V, shape, gpu, known, surest, mlp=False):
    """The rows to show: (tab, how sure, [(image, keep)]). Every image is compared directly with the one its row would keep. One that is not surely a copy of it
    leaves the row and is shown in the "doubt" tab, next to that one and with nothing selected, so it is never moved unasked."""
    enlarged, spot = quality.Enlarged(), vision.Different(); out, heads, todo = [], defaultdict(list), []
    pick = lambda members, m, pixels, ref: choose([m[x] for x in members], [row[ids[x]] for x in members], pixels, ref, enlarged)
    for n, ((_, _, lay), (measured, pixels, ref)) in enumerate(zip(G, measure_groups(G, ids, row, mlp))):
        members = list(lay); m = dict(zip(members, measured)); todo.append((n, members, lay, m, ref, pick(members, m, pixels, ref)))
    stage("check", sum(len(t[1]) - 1 for t in todo))

    def pair(x, head, lay):
        """The pair as match() wants it: which way x must be turned to lie like the head, and how near they are then."""
        L = (np.linalg.inv(lay[head]) @ lay[x])[:2, :2]; fit = lambda k: (lambda A: (A[0, 0] + A[1, 1]) / np.abs(A).sum())(L @ np.linalg.inv(vision.turn_matrix(k)[:2, :2])); k = max(range(8), key=fit)
        a, b = V[x, k].astype(np.float32), V[head, 0].astype(np.float32); return x, head, k, float(a @ b / max(1e-6, np.linalg.norm(a) * np.linalg.norm(b)))
    with ThreadPoolExecutor(DECODERS) as th:
        while todo:
            ask = [(x, members[p[2][0]], lay) for _, members, lay, _, _, p in todo for x in members if x != members[p[2][0]]]
            new = [pair(x, h, lay) for x, h, lay in ask if (x, h) not in known and (h, x) not in known]; job["total"] = max(job["total"], job["done"] + len(new) + len(ask))
            if new:
                match(ids, new, shape, gpu, known, every=True)

            def verdict(x, head):
                s, M = known[x, head] if (x, head) in known else (lambda v: (v[0], np.linalg.inv(v[1])))(known[head, x]) if (head, x) in known else (0., None)
                return s, M, *(vision.read_small(small(ids[i])) if s >= surest else None for i in (head, x))
            surely = {}
            for (x, h, _), (s, M, a, b) in zip(ask, ahead(th, lambda q: verdict(*q[:2]), ask, 64)):
                surely[x, h] = s >= surest and spot(a, b, M) <= SPOT; step()
            later = []
            for n, members, lay, m, ref, (tab, s, order, keep, proven) in todo:
                order = [members[i] for i in order]; head = order[0]; made = {members[i] for i in proven}; ok = [x for x in order[1:] if x in made or surely[x, head]]; rest = [x for x in order[1:] if x not in ok]; heads[n].append(head)
                if ok:
                    if rest:  # the ones that left no longer count against the pick
                        few = [head, *ok]; t2, s2, o2, k2, _ = pick(few, m, [None] * len(few), ref)
                        if o2[0] == 0: tab, s, keep = t2, s2, k2
                    out.append((tab, s, [(ids[x], bool(keep) and x == head) for x in (head, *ok)]))
                if rest:  # they may be copies of each other
                    later.append((n, rest, lay, m, ref, pick(rest, m, [None] * len(rest), ref)))
            todo = later
    link = lambda x, y: known.get((x, y), known.get((y, x), (0.,)))[0]
    out += [("doubt", 0., [(ids[max(h[:n], key=lambda y: link(x, y))], False), (ids[x], False)]) for h in heads.values() for n, x in enumerate(h) if n]  # two at a time, each next to the one it is likeliest a copy of
    return out


def scan(folder, exts, deep):
    con = db(); pool = None
    try:
        cfg = load_settings(); t0 = time.time(); found = find(folder, exts, deep)
        if not found:
            raise ValueError("No images of these types in that folder")
        pool = ProcessPoolExecutor(WORKERS); ids = read_images(con, pool, found); pool.shutdown(); pool = None; t1 = time.time(); V = vectors(con, ids); t2 = time.time()
        shape = {r["id"]: (r["w"], r["h"]) for r in con.execute("SELECT id, w, h FROM files WHERE error IS NULL")}
        stage("near", len(ids)); near = vision.neighbours(V, cfg["near"], LEAST, done=step) if len(ids) > 1 else []; close = len(near); stage("match", close, "Loading the model…" if near else ""); known = {}
        gpu = (vision.Matcher(), vision.Comparer()) if near else None; job["note"] = ""; edges = match(ids, near, shape, gpu, known) if near else []; t3 = time.time()
        G = list(groups_of(edges)); row = {r["id"]: r for r in con.execute("SELECT * FROM files")}
        stage("best", sum(len(m) for _, _, m in G)); result = settle(G, ids, row, V, shape, gpu, known, cfg["sure"] / 100, cfg["mlp"]) if G else []
        result.sort(key=lambda g: row[g[2][0][0]]["path"].lower())
        con.execute("BEGIN"); con.execute("DELETE FROM scans WHERE folder=?", (str(folder),))
        sid = con.execute("INSERT INTO scans(folder,made,state,errors) VALUES(?,?,'finished',?)", (str(folder), datetime.now().isoformat(timespec="seconds"), json.dumps(job["errors"]))).lastrowid
        for tab, sure, members in result:
            g = con.execute("INSERT INTO groups(scan,tab,sure) VALUES(?,?,?)", (sid, tab, sure)).lastrowid
            con.executemany("INSERT INTO members VALUES(?,?,?,?)", [(g, i, n, int(k)) for n, (i, k) in enumerate(members)])
        con.execute("COMMIT")
        print(f"{len(ids)} images, {close} close pairs, {len(G)} groups: read {t1 - t0:.0f} s, vectors {t2 - t1:.0f} s, pairs {t3 - t2:.0f} s, best copy {time.time() - t3:.0f} s", flush=True)
        job.update(stage="finished", scan=sid)
    except Stopped:
        job.update(stage="stopped")
    except Exception as e:
        import traceback; traceback.print_exc()
        job["errors"].insert(0, str(e) or type(e).__name__); job.update(stage="failed")
    finally:
        if pool:
            pool.shutdown(wait=False, cancel_futures=True)
        con.close()
        if "torch" in sys.modules:
            import gc, torch
            gc.collect(); torch.cuda.empty_cache()


# ---------------------------------------------------------------- the review

def current(con):
    r = con.execute("SELECT * FROM scans WHERE id=?", (job.get("scan", 0),)).fetchone()
    if not r:
        raise ValueError("There is no finished scan")
    return r


def group_list(con):
    s = current(con); images, groups = {}, []
    rows = con.execute("SELECT g.id g, g.tab, g.sure, m.keep, f.* FROM groups g JOIN members m ON m.grp=g.id JOIN files f ON f.id=m.file WHERE g.scan=? AND NOT g.done ORDER BY g.id, m.place", (s["id"],))
    for r in rows:
        if not groups or groups[-1]["id"] != r["g"]:
            groups.append({"id": r["g"], "tab": r["tab"], "sure": r["sure"], "ids": [], "keep": []})
        groups[-1]["ids"].append(r["id"]); images[r["id"]] = {"rel": os.path.relpath(r["path"], s["folder"]), "w": r["w"], "h": r["h"], "bytes": r["size"]}
        if r["keep"]:
            groups[-1]["keep"].append(r["id"])
    return {"groups": groups, "images": images, "errors": [e.replace(s["folder"].rstrip("\\") + "\\", "", 1) for e in json.loads(s["errors"] or "[]")]}


def set_keep(con, group, keep):
    con.execute("UPDATE members SET keep=(file IN (SELECT value FROM json_each(?))) WHERE grp=?", (json.dumps([int(i) for i in keep]), int(group)))


def unchanged(r):
    try:
        s = os.stat(r["path"])
        return s.st_size == r["size"] and s.st_mtime_ns == r["mtime"]
    except OSError:
        return False


def process(con, choice):
    """Move every image that was not selected, in the rows where something was. Nothing is deleted or overwritten."""
    s = current(con); root = Path(s["folder"]); plan, failed, finished = [], [], []; held = {int(i) for k in choice.values() for i in k[:1]}  # kept in one row is kept in all
    for g in group_list(con)["groups"]:
        keep = {int(i) for i in choice.get(str(g["id"]), [])[:1]}  # one image stays
        if not keep & set(g["ids"]):
            continue
        rows = [con.execute("SELECT * FROM files WHERE id=?", (i,)).fetchone() for i in g["ids"]]
        origin = next((r for r in rows if r["id"] in keep and unchanged(r)), None)  # they come best first
        out = [r for r in rows if r["id"] not in held]
        if not origin:
            failed += [{"path": r["path"], "why": "the image to keep has changed or is gone, so nothing in this row was moved"} for r in out]
            continue
        finished.append(g["id"]); held |= {r["id"] for r in out}; plan += [(r, origin, g) for r in out]
    if not plan:
        raise ValueError(failed[0]["path"] + ": " + failed[0]["why"] if failed else "Nothing to move")
    cfg = load_settings(); main = root / cfg["folder"]; main.mkdir(exist_ok=True); (main / MARK).write_text("ai-img-dedup puts the images it removes in this folder, one folder per job, and does not scan it.\n", encoding="utf-8")
    base = main / folder_name(cfg["job"]); folder, n = base, 2
    while folder.exists():
        folder, n = base.with_name(f"{base.name}-{n}"), n + 1
    folder.mkdir(); moved = []
    report = {"scanned": str(root), "folder": str(folder), "made": datetime.now().isoformat(timespec="seconds"), "files": [str(folder / "report.csv"), str(folder / "report.json")], "moved": moved, "failed": failed}

    def write():
        write_report(report)
    write()  # first, so a folder that cannot be written to stops this before anything moves
    try:
        for n, (r, o, g) in enumerate(plan):
            to = folder / os.path.relpath(r["path"], root)
            try:
                if not unchanged(r):
                    raise OSError("it has changed or is gone since the scan")
                to.parent.mkdir(parents=True, exist_ok=True)
                if to.exists():
                    raise OSError("there is already a file at its new place")
                shutil.move(r["path"], to)
            except OSError as e:
                failed.append({"path": r["path"], "why": str(e)}); continue
            moved.append({"id": r["id"], "row": g["id"], "tab": g["tab"], "from": r["path"], "to": str(to), "w": r["w"], "h": r["h"], "bytes": r["size"], "origin": o["path"], "origin_id": o["id"], "origin_w": o["w"], "origin_h": o["h"], "origin_bytes": o["size"]})
            now_at(con, r["id"], str(to))
            if n % 200 == 199:
                write()
    finally:
        write()
    con.executemany("UPDATE groups SET done=1 WHERE id=?", [(g,) for g in finished])
    n = con.execute("INSERT INTO reports(scan,made,folder,report) VALUES(?,?,?,?)", (s["id"], report["made"], str(folder), json.dumps(report, ensure_ascii=False))).lastrowid
    pics = DATA / "history" / str(n); pics.mkdir(parents=True, exist_ok=True)  # the small pictures stay as they were, whatever happens to the files
    for i in {m[k] for m in moved for k in ("id", "origin_id")}:
        shutil.copyfile(small(i), pics / f"{i}.jpg")
    return {"id": n}


def write_report(report):
    folder = Path(report["folder"]); (folder / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / "report.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["removed", "moved to", "origin (kept)", "removed size", "origin size", "removed bytes", "origin bytes", "put back"])
        w.writerows([m["from"], m["to"], m["origin"], f"{m['w']}x{m['h']}", f"{m['origin_w']}x{m['origin_h']}", m["bytes"], m["origin_bytes"], m.get("back", "")] for m in report["moved"])


def now_at(con, i, path):
    con.execute("DELETE FROM files WHERE path=? AND id<>? AND id NOT IN (SELECT file FROM members)", (path, i)); con.execute("UPDATE OR IGNORE files SET path=? WHERE id=?", (path, i))


# ---------------------------------------------------------------- the history

def history(con):
    """Every job, newest first, and the scans that still have rows to look at."""
    jobs = []
    for r in con.execute("SELECT * FROM reports ORDER BY id DESC"):
        p = json.loads(r["report"]); m = p["moved"]; jobs.append({"id": r["id"], "folder": p["scanned"], "made": r["made"], "moved": len(m), "bytes": sum(x["bytes"] for x in m), "back": sum("back" in x for x in m), "there": os.path.isdir(p["folder"])})
    left = [dict(r) for r in con.execute("SELECT s.id, s.folder, s.made, COUNT(*) rows FROM scans s JOIN groups g ON g.scan=s.id AND NOT g.done GROUP BY s.id ORDER BY s.id DESC")]
    return {"jobs": jobs, "open": left}


def past(con, i):
    r = con.execute("SELECT * FROM reports WHERE id=?", (int(i),)).fetchone()
    if not r:
        raise ValueError("That job is not in the history")
    return json.loads(r["report"])


def job_rows(con, i):
    """One job as rows, like the review. state: moved, back (where it was again) or gone."""
    p = past(con, i); rows, images = {}, {}
    for m in p["moved"]:
        row = rows.setdefault(m.get("row", m["origin_id"]), {"tab": m.get("tab", "sure"), "ids": [m["origin_id"]], "keep": [m["origin_id"]]}); row["ids"].append(m["id"])
        images[m["origin_id"]] = {"path": m["origin"], "w": m["origin_w"], "h": m["origin_h"], "bytes": m["origin_bytes"], "state": "kept"}
        images[m["id"]] = {"path": m["from"], "w": m["w"], "h": m["h"], "bytes": m["bytes"], "state": "back" if "back" in m else "moved" if os.path.isfile(m["to"]) else "gone"}
    return {"id": int(i), "scanned": p["scanned"], "folder": p["folder"], "made": p["made"], "there": os.path.isdir(p["folder"]), "failed": p["failed"], "groups": list(rows.values()), "images": images}


def job_file(con, i, image):
    for m in past(con, i)["moved"]:
        if m["id"] == image:
            return m["from"] if "back" in m else m["to"]
        if m["origin_id"] == image:
            return m["origin"]
    raise ValueError("That image is not in this job")


def put_back(con, i, images):
    """Moves removed images to where they were. Nothing is overwritten."""
    p = past(con, i); failed = []; done = 0
    try:
        for m in p["moved"]:
            if "back" in m or (images is not None and m["id"] not in images):
                continue
            try:
                if not os.path.isfile(m["to"]):
                    raise OSError("it is no longer in the job's folder")
                if os.path.lexists(m["from"]):
                    raise OSError("there is another file at its old place")
                os.makedirs(os.path.dirname(m["from"]), exist_ok=True); shutil.move(m["to"], m["from"])
            except OSError as e:
                failed.append({"path": m["from"], "why": str(e)}); continue
            m["back"] = datetime.now().isoformat(timespec="seconds"); done += 1; now_at(con, m["id"], m["from"])
    finally:
        con.execute("UPDATE reports SET report=? WHERE id=?", (json.dumps(p, ensure_ascii=False), int(i)))
        if os.path.isdir(p["folder"]):
            write_report(p)
    return {"done": done, "failed": failed}


def full(path):
    """The image itself, or a copy the browser can show."""
    kinds = {".jpg": "jpeg", ".jpeg": "jpeg", ".jfif": "jpeg", ".png": "png", ".webp": "webp", ".avif": "avif", ".gif": "gif", ".bmp": "bmp"}
    kind = kinds.get(Path(path).suffix.lower())
    if kind:
        return Path(path).read_bytes(), "image/" + kind
    buf = io.BytesIO(); vision.Image.fromarray(vision.load(path)).save(buf, "PNG", compress_level=1)
    return buf.getvalue(), "image/png"


# ---------------------------------------------------------------- the page

PICK = """import os, sys, tkinter as t, tkinter.filedialog as f
r = t.Tk(); r.withdraw(); r.attributes('-topmost', 1)
at = sys.argv[1] if os.path.isdir(sys.argv[1]) else None
got = f.askdirectory(parent=r, initialdir=at)
sys.stdout.buffer.write((os.path.normpath(got) if got else '').encode())"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, data, kind="application/json", code=200, cache="no-store"):
        data = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(data))), ("Cache-Control", cache), ("X-Content-Type-Options", "nosniff")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        """Only this page: other sites open in the browser must not reach local files."""
        own = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in own and (not origin or urlparse(origin).netloc in own) and self.headers.get("Sec-Fetch-Site", "same-origin") in ("same-origin", "none")

    def handle_one(self, fn):
        con = None
        try:
            if not self.allowed():
                return self.send({"error": "refused"}, code=403)
            con = db(); fn(con)
        except ConnectionError:
            pass
        except Exception as e:
            self.send({"error": str(e) or type(e).__name__}, code=400)
        finally:
            if con:
                con.close()

    def do_GET(self):
        self.handle_one(self.get)

    def do_POST(self):
        self.handle_one(self.post)

    def get(self, con):
        url = urlparse(self.path); q = parse_qs(url.query)
        if url.path == "/":
            self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/job":
            self.send({**job, "types": TYPES})
        elif url.path == "/groups":
            self.send(group_list(con))
        elif url.path == "/settings":
            self.send({"now": load_settings(), "defaults": DEFAULTS, "running": START})
        elif url.path == "/history":
            self.send(history(con))
        elif url.path == "/past":
            self.send(job_rows(con, q["job"][0]))
        elif url.path == "/thumb" and "job" in q:
            self.send((DATA / "history" / str(int(q["job"][0])) / f"{int(q['id'][0])}.jpg").read_bytes(), "image/jpeg")
        elif url.path == "/full" and "job" in q:
            self.send(*full(job_file(con, q["job"][0], int(q["id"][0]))))
        elif url.path == "/thumb":
            self.send(small(int(q["id"][0])).read_bytes(), "image/jpeg")
        elif url.path == "/full":
            self.send(*full(con.execute("SELECT path FROM files WHERE id=?", (int(q["id"][0]),)).fetchone()[0]))
        else:
            self.send({"error": "not found"}, code=404)

    def post(self, con):
        global job
        a = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if self.path == "/pick":
            r = subprocess.run([sys.executable, "-c", PICK, str(a.get("at", ""))], capture_output=True, creationflags=NO_WINDOW)
            self.send({"path": r.stdout.decode()})
        elif self.path == "/scan":
            path = a["path"].strip().strip('"'); folder = Path(os.path.abspath(path)); exts = [e for e in a["exts"] if e in TYPES]
            if not path or not folder.is_dir():
                raise ValueError("That folder does not exist")
            if not exts:
                raise ValueError("Choose at least one image type")
            with job_lock:
                if job["stage"] in RUNNING:
                    raise ValueError("Already running")
                cancel.clear(); job = {"stage": "list", "done": 0, "total": 0, "errors": [], "note": ""}
                threading.Thread(target=scan, args=(folder, exts, bool(a.get("deep", True))), daemon=True).start()
            self.send({})
        elif self.path == "/stop":
            cancel.set(); job["note"] = "Stopping…"; self.send({})
        elif self.path == "/keep":
            set_keep(con, a["group"], a["keep"]); self.send({})
        elif self.path == "/process":
            with job_lock:
                if job["stage"] != "finished":
                    raise ValueError("There is no finished scan")
                self.send(process(con, a["keep"]))
        elif self.path == "/open":
            with job_lock:
                if job["stage"] in RUNNING:
                    raise ValueError("A scan is running")
                if not con.execute("SELECT 1 FROM scans WHERE id=?", (int(a["scan"]),)).fetchone():
                    raise ValueError("That scan is no longer there")
                job = {"stage": "finished", "scan": int(a["scan"]), "errors": []}
            self.send({})
        elif self.path == "/back":
            with job_lock:
                if job["stage"] in RUNNING:
                    raise ValueError("Wait until the scan has finished")
                self.send(put_back(con, a["job"], a.get("images")))
        elif self.path == "/settings":
            save_settings(a); self.send({})
        elif self.path == "/show":
            os.startfile(past(con, a["job"])["folder"]); self.send({})
        else:
            self.send({"error": "not found"}, code=404)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # or Windows lets a second copy share the port, and either one answers


def start_server():
    """On the first free port, so a second copy does not mix with the first."""
    global PORT
    for PORT in range(PORT, PORT + 20):
        try:
            return Server(("127.0.0.1", PORT), Handler)
        except OSError:
            pass
    sys.exit("No free port")


if __name__ == "__main__":
    freeze_support()
    make_db()
    server = start_server()
    print(f"ai-img-dedup: http://127.0.0.1:{PORT}  (close this window to quit)", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
