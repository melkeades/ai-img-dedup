"""Odd files through the app's own scan with the toggle on: python bench/picker/odd.py FOLDER"""
import os, shutil, sys, time
from pathlib import Path
if __name__ == "__main__":
    out = Path(sys.argv[1]); shutil.rmtree(out, ignore_errors=True); shutil.rmtree(f"{out}-db", ignore_errors=True); out.mkdir(parents=True); os.environ["DEDUP_DATA"] = f"{out}-db"; sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1]), str(Path(__file__).parents[2])]
    import json, numpy as np; from PIL import Image, ImageFilter, ImageOps; import damage, app; from app_folder import jpg, size, L
    T = [t[1] for t in json.load(open("G:/ai-img-dedup-models/datasets/test.json")) if t[0] == "png"][100:110]; P = lambda n: Image.open(T[n]).convert("RGB"); s = lambda im, n, **k: im.save(out / n, **k)
    icon = damage.graphics.draw("emoji", 990).resize((120, 84), L.LANCZOS); s(icon, "tiny a.png"); s(icon, "tiny b.jpg", quality=20); s(size(icon, .5).resize(icon.size, L.BICUBIC), "tiny c.bmp")
    g = P(0).convert("L"); s(g, "grey a.png"); s(g, "grey b.jpg", quality=30); s(size(g, .2).resize(g.size, L.BICUBIC), "grey c.bmp")
    a = P(1).convert("RGBA"); a.putalpha(Image.fromarray((np.hypot(*np.meshgrid(np.linspace(-1, 1, a.width), np.linspace(-1, 1, a.height))) < 1).astype(np.uint8) * 255)); s(a, "alpha a.png"); b = Image.alpha_composite(Image.new("RGBA", a.size, "white"), a).convert("RGB"); s(b, "alpha b.jpg", quality=35); s(b, "alpha c.webp", quality=25)
    t = P(2); s(t, "turned a.png"); s(jpg(t, 30).rotate(90, expand=True), "turned b.png"); s(ImageOps.mirror(jpg(t, 20)), "turned c.png"); e = Image.Exif(); e[274] = 6; t.rotate(90, expand=True).save(out / "turned d.jpg", quality=40, exif=e)
    c = P(3); s(c, "crop a.png"); s(jpg(c, 25).crop((200, 150, c.width - 300, c.height - 200)), "crop b.png"); s(c.crop((200, 150, c.width - 300, c.height - 200)), "crop c.png")
    s(P(4), "same a.png"); s(P(4), "same b.png"); s(P(4), "same c.webp", lossless=True)
    m = size(P(5), .5); s(m, "many original.png"); [s(size(m, .3 + .005 * q), f"many {q:03}.jpg", quality=20 + q // 2) for q in range(130)]
    (out / "broken.jpg").write_bytes((out / "grey b.jpg").read_bytes()[:3000]); s(P(6), "alone.png")
    app.make_db(); con = app.db(); app.job = {"stage": "list", "done": 0, "total": 0, "errors": [], "note": ""}; t0 = time.time(); app.scan(out, app.TYPES, True); print(app.job["stage"], app.job["errors"], round(time.time() - t0), "s")
    d = app.group_list(con)
    for x in d["groups"]: n = [d["images"][i]["rel"] for i in x["ids"]]; print(f"{x['tab']:7} {x['sure']:.2f}  keeps {[d['images'][i]['rel'] for i in x['keep']]}  of {len(n)}: {n[:5]}")
