# ai-img-dedup

Find the copies of each picture in a folder and keep the best one. Double-click `start.bat`.

1. Choose a folder, the image types and whether to include subfolders.
2. The images are read, placed in a vector space and saved in a database (`data/`). Scanning the same folder again only reads what changed.
3. Review three tabs of rows. Click an image to keep it or not; you can keep several in a row. **⤢** opens it full size, and the arrow keys swap the copies in place.
   - **Can't decide**: nothing is selected, the likeliest best copy comes first. Rows with nothing selected are left alone.
   - **Sure**: the best copy is selected.
   - **Likely**: the best copy is selected, but look first.
4. **Process** moves everything that is not selected into `Duplicates-<date>` inside the scanned folder, keeping the subfolders. Nothing is deleted. `report.csv` and `report.json` in there say where each image was and where its origin is.

Copies means: resized, compressed, converted, cropped, mirrored, turned, recoloured, black and white, bordered, captioned, or several of these. Different photos of one subject, burst shots and AI edits are not copies.

## How it works

| Step | With | Why |
|---|---|---|
| Vector space | DINOv3 Large (2025), 8 vectors per image: turned and mirrored | the original was among the 20 nearest pictures 99.9% of the time |
| Check the close pairs | LoMa-B64 (2026) lines the two up, then the overlap is compared | distance alone also lets in 80% of AI edits |
| Best copy | the same spots of every copy, at full resolution: real detail, compression, colour, clipping, what was cropped | file size and pixel count can lie |

`vision.py` has the first two, `quality.py` the third, `app.py` the rest. `check.npz` and `best.npz` are two small decisions trained on the test set by `bench/learn_check.py` and `bench/learn_quality.py`.

Everything heavy runs on GPU 0 with PyTorch; the CPU decodes the image files. On scans of more than about 500 images Triton makes the matcher 1.6 times as fast; the first such scan spends half a minute compiling.

Models are read from `G:\ai-img-dedup-models` (change it with the `DEDUP_MODELS` variable) or downloaded on first use.

## Test results

The test set is made from 60 photos: 120 pictures with 56 damaged or edited copies each, plus AI edits. Settings were tuned on half of the photos and everything below is measured on the other half.

**Embedding models** (a third of the pictures; "nearest" is how often the original is nearer than every other picture)

| Model | Nearest | In the nearest 20 | GPU time per image |
|---|---|---|---|
| **DINOv3 Large, 8 orientations** | **98.9%** | **99.9%** | 11 ms |
| DINOv3 Large, upright only | 96.4% | 99.9% | 1.4 ms |
| Qwen3-VL-Embedding 2B | 94.3% | 98.5% | 27 ms |
| Qwen3-VL-Embedding 8B | 93.1% | 98.9% | 60 ms (4090) |
| embeddinggemma-2 | 92.0% | 96.3% | 24 ms |
| SigLIP 2 So400m | 88.3% | 98.7% | 7 ms (4090) |
| Perception Encoder Large | 86.5% | 99.1% | 5 ms (4090) |

**Choosing the best copy** (6,000 made-up groups of 2 to 5 copies)

| Method | Right when one is clearly best | Would remove a strictly better copy |
|---|---|---|
| **This program** | **96%** | **3.5%**, and 1.3% of the picks it makes itself |
| Biggest file | 88% | 9% |
| Most pixels | 87% | 11% |
| Q-ReAlign Mini (2026 quality model) | 64% | 24% |

**The whole program** on four made-up folders (577 images, 0 to 4 copies of each picture, 28 AI edits mixed in)

- 355 of 356 copies found.
- 51 rows in Sure, 55 in Likely, 51 in Can't decide. None of the 106 selected images had a strictly better copy in its row.
- Different pictures were mixed in 3 rows, 2 in Can't decide and 1 in Likely, all from one 3D render that repeats the same cars.
- 7 of the 28 AI edits landed in a row: 6 in Can't decide, 1 in Likely, none in Sure.

**Speed** (960 images of up to 9 megapixels, 118 groups, RTX 5090): 1 min 45 s once the GPU is warm: reading 15 s, vectors 17 s, close pairs 39 s, best copy 32 s. The very first scan took 3 min, as it loads the models and compiles.

## Limits

- A first-generation AI edit is nearly identical to its source, and some still land in a row. Most go to Can't decide.
- Crops of plain wall or sky have nothing to line up and can be missed.
- If a copy was only mirrored, turned or slightly recoloured, nothing in it says which one came first, so expect those in Can't decide.

To repeat the tests: `bench/make_dataset.py`, `thumbs.py`, `embed.py`, `score.py`, `pairs.py`, `learn_check.py`, `measure.py`, `clues.py`, `learn_quality.py`, `e2e.py`.
