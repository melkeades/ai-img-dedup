"""One 1024 px copy of every test image, so that all models read the same pixels. python bench/thumbs.py"""
import sys
from multiprocessing import Pool
from pathlib import Path
import pillow_heif
from PIL import Image, ImageOps
pillow_heif.register_heif_opener(); Image.MAX_IMAGE_PIXELS = None
D = Path(__file__).parent / "data"

def one(p):
    out = D / "thumbs" / (p.relative_to(D).as_posix().replace("/", "__") + ".jpg")
    if out.exists(): return
    im = Image.open(p); im.draft("RGB", (2048, 2048)); im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((1024, 1024), Image.LANCZOS)
    im.save(out, quality=95, subsampling=0)

if __name__ == "__main__":
    (D / "thumbs").mkdir(exist_ok=True)
    files = [p for d in ("images", "ai-edits") for p in (D / d).rglob("*.*")]
    with Pool(32) as pool: pool.map(one, files, 8)
    print(len(files), "thumbs")
