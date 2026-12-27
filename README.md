# ai-img-dedup

Find the copies of each picture in a folder and keep the best one. Double-click `start.bat`.

1. Choose a folder, the image types and whether to include subfolders.
2. The images are read, placed in a vector space and saved in a database (`data/`). Scanning the same folder again only reads what changed.
3. Review the tabs of rows, the largest image first. Click the image to keep; the rest of its row is moved. Ctrl+click opens it full size, and the arrow keys swap the copies in place.
   - **Can't decide**: nothing is selected. Rows with nothing selected are left alone.
   - **Maybe not copies**: two images that look alike but may be different, such as an edited version. Never moved unless you pick one.
   - **Sure**: the best copy is selected.
   - **Likely**: the best copy is selected, but look first.
4. **Process** moves everything that is not selected into `_img-dedup\<date and time>` inside the scanned folder, keeping the subfolders. Nothing is deleted. `report.csv` and `report.json` in there say where each image was and where its origin is.
5. The first screen lists every job, and scans not processed yet. Open a job to see what was removed, with the paths, and to **put images back**; a file that is already there is never overwritten.

**Settings** has the folder names, how sure a copy must be, **MLP best pick** (on by default), the LoMa folder and the graphics card.

Copies means: resized, compressed, converted, cropped, mirrored, turned, recoloured, black and white, bordered, captioned, or several of these. Different photos of one subject, burst shots and AI edits are not copies.

## How it works

| Step | With | Why |
|---|---|---|
| Vector space | DINOv3 Large (2025), 8 vectors per image: turned and mirrored; the GPU compares every image with every other one | the original was among the 20 nearest pictures 99.9% of the time |
| Check the close pairs | LoMa-B64 (2026) lines the two up, then the overlap is compared | distance alone also lets in 80% of AI edits |
| Is it surely a copy? | every image against the one its row keeps: LoMa again, and the strongest small difference between the two | one spot drawn in or redrawn makes it another picture |
| Best copy | the same spots of every copy, at full resolution: real detail, compression, colour, clipping, what was cropped | file size and pixel count can lie |
| MLP best pick | a small network of our own (0.5 million parameters, two of them averaged) looks at 9 places of every two copies in full detail | a picture enlarged from a bad JPG is bigger in every way, but not better |

`vision.py` has the comparing, `quality.py` and `picker.py` the best copy, `app.py` the rest. The database, the history and the settings are in `data/`. `check.npz` and `best.npz` are two small decisions trained on the test set by `bench/learn_check.py` and `bench/learn_quality.py`; `picker.npz` is the network behind MLP best pick, trained by `bench/picker/`.

Everything heavy runs on GPU 0 with PyTorch; the CPU decodes the image files. On scans of more than about 500 images Triton makes the matcher 1.6 times as fast; the first such scan spends half a minute compiling.

DINOv3 is in the usual Hugging Face folder (`HF_HOME`), LoMa in `G:\ai-img-dedup-models` (change it in Settings). Both are downloaded on first use if missing.

## The database

One SQLite file, `data/dedup.sqlite`, has everything: the files, their vectors, the scans and the history. For a search the app loads all vectors and the GPU compares every image with every other one, so no copy is missed by a shortcut.

**Why no vector database.** Qdrant 1.21.0 was tried (commit `fd28461`) and taken out again. It found exactly the same pairs, but was slower and bigger, because it is a program of its own and every vector has to be sent to the app. It uses a GPU only to build its index, never to search. Measured on the same vectors (RTX 5090, median of 3 loads):

| | SQLite, 1,000 images | Qdrant, 1,000 | SQLite, 7,000 | Qdrant, 7,000 |
|---|---|---|---|---|
| Load | **0.02 s** | 0.45 s | **0.14 s** | 2.1 s |
| Save | **0.11 s** | 0.68 s | **0.81 s** | 4.2 s |
| Start | **none** | 2.3 s | **none** | 0.8 s |
| On disk | **16 MB** | 106 MB | **115 MB** | 241 MB |
| GPU search | 0.1 s | 0.1 s | 0.35 s | 0.35 s |

With 100,000 made-up images SQLite loads in 1.9 s (1.6 GB) and the GPU search takes 4.4 s. The search grows with the square of the number of images, so 2 million would take about half an hour; from there on a vector database that searches by itself may be worth another look, at the price of missing some copies.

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
| **This program** | **96%** | **3.7%**, and 1.4% of the picks it makes itself |
| Biggest file | 88% | 9% |
| Most pixels | 87% | 11% |
| Q-ReAlign Mini (2026 quality model) | 64% | 24% |

**MLP best pick** (final test: 349 photos never used before, 23 worse copies of each, most of them made with other programs than in the training)

| Groups of photo copies | Biggest file | Switched off | Switched on | "Sure" picks right |
|---|---|---|---|---|
| 2 copies, saved again or resized | 72% | 82% | **99.8%** | 99.9% |
| 10 copies, saved again or resized | 22% | 23% | **99.2%** | 99.9% |
| 10 copies, some also sharpened, blurred, noisy or denoised | 4% | 23% | **96.1%** | 100% |
| The same with grainy, soft originals like full-size camera photos | 1% | 10% | **85.1%** | 99.2% |

- The original against its own 10% JPG enlarged ten times to BMP: right on all 452 clean pictures, wrong on 1 of 349 grainy ones.
- It decides only between copies that show the same area in the same colours. Cropped, stretched and recoloured copies are still judged by the measured numbers, as with the switch off.
- On the older test set, which the numbers were trained for, both are equally good.
- Weakest: grainy originals against lightly blurred copies (60% of pairs right), and strong denoising of drawings (88%).
- [docs/MLP best pick.md](docs/MLP%20best%20pick.md) describes the dataset, the training, what failed and what worked.
- `bench/picker/PASS.md` has the rules it had to pass, written before the results.

**The whole program** on eight made-up folders (634 copies to find, AI edits mixed in). The limits were chosen with some of the same photos, so expect a little worse on others.

| | Switched off | Switched on |
|---|---|---|
| "Sure" rows with clearly the best copy picked | 95 | **137** |
| "Sure" rows with a worse copy picked | 0 | 0 |
| "Likely" rows with clearly the best copy picked | 80 | 48 |
| "Likely" rows with a worse copy picked | 3 | 5 |
| Rows left in Can't decide | 45 | 32 |

- No AI edit was ever picked to be kept.
- 614 of the 634 copies were found, some of them shown in Maybe not copies; 20 were missed.

**Speed** before the last check was added (960 images of up to 9 megapixels, 118 groups, RTX 5090): 1 min 45 s once the GPU is warm: reading 15 s, vectors 17 s, close pairs 39 s, best copy 32 s. The very first scan took 3 min, as it loads the models and compiles.

## Limits

- The small pictures the page shows take about 227 KB per image: 23 GB for 100,000 images, in `data/`.
- All vectors are in memory at once, 16 KB per image. That is fine for 100,000 images (1.6 GB) but not for 2 million (32 GB), which would have to be read in parts.
- Recoloured, captioned, framed and watermarked copies mostly land in Maybe not copies: the program cannot know whether they are wanted.
- Crops of plain wall or sky have nothing to line up and can be missed.
- If a copy was only mirrored, turned or slightly recoloured, nothing in it says which one came first, so expect those in Can't decide.

To repeat the tests: `bench/make_dataset.py`, `thumbs.py`, `embed.py`, `score.py`, `pairs.py`, `learn_check.py`, `measure.py`, `clues.py`, `learn_quality.py`, `e2e.py`.
