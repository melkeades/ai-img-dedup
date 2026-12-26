# Small networks that see fine image damage

Written 2026-12-26. Sources were read as full text (PDF text, model cards, benchmark files) unless marked `[abstract]` or `[page summary]`.

**How to read the numbers**
- *Accuracy* = share of right answers. Two-class guessing gives 50%.
- *Rank agreement* = SROCC: how well a score orders pictures the way people do (1 = perfect, 0 = none).
- *wAUC* = the hidden-message detection contest's score. 1 = perfect. Higher is better.
- *FLOPs* here count multiplications for one picture.
- Rows marked "matched by counting" come from tables whose text came out shifted; I matched values to rows by order.

**Weights rule.** Each network below is marked:
- **SCRATCH** = the design is old. Usable only if we train it from random weights.
- **NEW WEIGHTS** = pretrained weights released after 26 December 2023.
- **BARRED** = the published result depended on older pretrained weights. The result still teaches something, but we cannot copy the recipe.

**Why hidden-message detection (steganalysis) appears so often.** It is the field with the most careful tests of small networks on faint pixel-level traces. Its signal is much fainter than saving at JPEG 80 or enlarging. Treat it as evidence about design, not as an accuracy forecast.

---

## 1. Input: what should the network look at?

### Takeaway
Use full-resolution crops, never a shrunken whole picture. Published accuracy falls gently from 256 to 64 pixels when the damage is easy, and steeply when it was saved again. Show the network both copies, with their difference made explicit. No paper found tests this exact task (two damaged copies, no original).

### Cited Findings

**Full resolution against a shrunken picture**

| Test | Shrunken | Full resolution or crops | Source |
|---|---|---|---|
| Edited-photo detection, 6 test sets, average AUC | 0.546 (Xception, whole picture resized) | 0.661 (same network on patches); 0.824 (full picture, full resolution, trained end to end) | [Marra et al. 2019, Table IV](https://arxiv.org/pdf/1909.06751) |
| Quality of 4K photos, average of three agreement scores | 0.444 at 224x224; 0.582 at 476x307 | 0.710 at 1271x820; 0.715 at 1907x1231 | [MobileIQA 2024, Table 5](https://arxiv.org/pdf/2409.01212) |

- The gain in MobileIQA flattens above about 1271x820. That measures general photo quality, not codec traces. — [same, section 4.6](https://arxiv.org/pdf/2409.01212)
- A November 2026 study says it directly: "Resizing the whole image destroys compression traces, so they cannot be learned, whereas crops at native resolution preserve them." The task was detecting AI pictures, where the authors saw this as a harmful shortcut. For us it is the wanted signal. — [Xu et al. 2026, section E.3](https://arxiv.org/pdf/2611.22650)

**Patch size**

| Task | 256x256 | 128x128 | 64x64 | Source |
|---|---|---|---|---|
| Enlarged 1.1–2x, then JPEG 50–100 | 99.07% | 97.06% | 92.49% | [Cao et al. 2019, Table 1](https://arxiv.org/pdf/1901.04637) |
| Shrunk to 0.5–0.9x, then JPEG 50–100 | 98.45% | 95.47% | 88.46% | same |
| Same two tasks, older network (Bayar and Stamm) | 97.29 / 97.24% | 95.19 / 91.93% | 88.19 / 80.03% | same |
| Name the edit out of 6 (blur, noise, median, resize, JPEG 70, none), 1.2M training patches | 99.93% | 99.61% | 99.36% | [Bayar and Stamm 2018, Table XVI](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf) |
| JPEG 55 then JPEG 75, same grid | 98.2% | – | 92.5% | [Barni et al. 2017, Table 3](https://arxiv.org/pdf/1708.00930) |
| JPEG 85 then JPEG 75, shifted grid | 77.6% | – | 67.4% | [same, Table 4](https://arxiv.org/pdf/1708.00930) |

- With a wider set of factors (0.5–2x in steps of 0.01, any quality 50–100) the 64x64 network fell to 89% for enlarging and 77% for shrinking. At 96x96 it was 92% and 83%. — [Cao et al. 2019, Table 5](https://arxiv.org/pdf/1901.04637)

**How many patches**
- With 32x32 patches and a known original, agreement with people stops improving at about 32 patches with learned weighting, and at about 16 with plain averaging. — [Bosse et al. 2016, section IV-F](https://arxiv.org/pdf/1612.01697)
- Without an original, it keeps improving as patches are added. — [same](https://arxiv.org/pdf/1612.01697)
- Letting the network weight its patches helped where damage was uneven or unusual: overall 0.940 against 0.859 on TID2013. — [same, Table I, matched by counting](https://arxiv.org/pdf/1612.01697)

**How to show two copies**

| Design | Result | Source |
|---|---|---|
| Two shared branches, join the two feature lists | linear correlation 0.893 / 0.958 (plain / weighted averaging) | [Bosse et al., Table VIII, TID2013](https://arxiv.org/pdf/1612.01697) |
| Two shared branches, **subtract** the feature lists | 0.908 / 0.962 | same |
| Two shared branches, join both lists **and** their difference | 0.908 / 0.965 | same |
| Both patches **stacked** as channels from the first layer | 5.63% error | [Zagoruyko and Komodakis 2015, Table 1](https://arxiv.org/pdf/1504.03641) |
| Two shared branches (same layers) | 10.07% error | same |
| Two separate branches | 9.62% error | same |
| Stacked, plus a second stream for the patch centre | 4.19% error (best) | same |

- In the second study the stacked network learned first filters that were negatives of each other: it taught itself to subtract. — [same, Fig. 6 and text](https://arxiv.org/pdf/1504.03641)
- Limits: the first study compares a damaged picture with a **known original**. The second decides whether two patches show the same 3D point, not which is better.

**Colour, residuals and block frequencies**
- **Colour or residual:** on edited photos, average AUC was 0.739 for RGB, 0.791 for a learned noise residual, 0.769 for both in one network, and 0.824 for fusing the two networks' outputs. RGB alone won on one set (0.958 against 0.874) and lost badly on another (0.596 against 0.924). — [Marra et al., Table IV](https://arxiv.org/pdf/1909.06751)
- **Block-frequency histograms against pixels, for JPEG saved twice.** — [Barni et al., sections 5.1–5.2](https://arxiv.org/pdf/1708.00930)
  - Histograms were best when the 8x8 grid is aligned.
  - They were poor when the grid is shifted.
  - They "completely fail" when the first quality was higher than the second and unseen in training.
  - Pixel networks were weaker at their best but steadier.
  - Combining both added up to 2 points.
- **WebP then JPEG:** a network fed both 4x4/8x8 frequency histograms and high-pass residuals reached 94.2% on 128x128 pictures. — [Li et al. 2024](https://doi.org/10.1109/tcsvt.2024.3431669) `[abstract]`
- **Unrounded pixel values:** decoding JPEG without rounding to whole numbers helped hidden-message detection. This does not apply once a file was saved as PNG or BMP. — [Yousfi et al. 2020, section IV-B](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf)

**Grid position of the crops**
- Camera identification: all networks scored above 88%, **except** when trained on crops aligned to the JPEG grid and tested on random crops; there none passed 71%. — [Mandelli et al. 2020, section V](https://arxiv.org/pdf/2009.12088)

### Inferences
- **Crop size:** 128 or 256 pixels at original scale. 64 is a fallback for small pictures.
- **Input per crop:** copy A, copy B, and the signed difference A–B. Stacking lets the first layer see exact pixel differences. A shared branch adds a view of each copy alone. The evidence supports either; it does not settle which is better for us.
- **Swap test:** the answer for (B, A) must be the exact opposite of (A, B). This can be built in by computing the network both ways and subtracting. This is reasoning, no paper was found.
- **A difference picture alone is not enough.** It shows where the copies differ, not which one is damaged.
- **Which crops:** where the two copies differ most, plus some random ones. Averaging over flat areas would dilute the evidence. Untested.
- **Train with random crop offsets.** Aligned-only training is the one arrangement that clearly broke.
- Copies of different size must be brought to one size first. That resize leaves its own trace on one copy only. The network could learn "which file was resized by our app" instead of damage. Resizing both copies in training, in both directions, is the obvious guard.

### Gaps
- No paper compares RGB with YCbCr alone for our damage types with everything else equal.
- No paper tests stacked against shared branches for "which of two damaged copies is better".
- The histogram-against-pixel comparison is mostly in charts, so exact values are not quoted.

---

## 2. Network design: what matters, and how small can it be?

### Takeaway
The best-supported rule: **do not shrink the picture in the first layers.** After that, size hardly matters. Networks of 0.2–0.8 million parameters matched one of 4 million. The price is computing cost, because early layers work on full-size data.

### Cited Findings

**Early shrinking**

| Network | Change | Before | After | Cost | Source |
|---|---|---|---|---|---|
| EfficientNet-B0, 4.0M | first stride removed | 0.9260 | 0.9284 | 2.15 → 8.31 billion | [Yousfi et al. 2021, Table 1](https://par.nsf.gov/servlets/purl/10301784) |
| same | first two strides removed | 0.9260 | 0.9355 | → 30.73 billion | same |
| same | four full-size ResNet blocks inserted early | 0.9260 | 0.9362 | → 18.31 billion | [same, Table 4](https://par.nsf.gov/servlets/purl/10301784) |
| SE-ResNet-18, 11.3M | stride and pooling removed | 0.8766 | 0.9423 | 9.53 → 144.89 billion | [same, Table 2](https://par.nsf.gov/servlets/purl/10301784) |
| MixNet-S | first stride 2 → 1 | 0.9213 | 0.9353 | not given | [Yousfi et al. 2020, Table III](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf) |
| MixNet-S | averaging layer added early | 0.9213 | 0.8046 | not given | same |

All results in this table are **BARRED** as recipes (old ImageNet weights). Values are wAUC.

- Same finding elsewhere: removing early shrinking gave about +15 points of accuracy on pictures from unseen AI generators. — [Gragnaniello et al. 2021, section 4](https://arxiv.org/pdf/2104.02617) **BARRED**
- An early **averaging** layer is worse than a stride because it wipes out fine detail. — [Yousfi et al. 2020, section IV-C](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf)
- With 64 and 128 pixel patches, stride 1 beat stride 2 in the second layer (97.80 against 97.33%; 98.48 against 98.25%). At 256 pixels stride 2 won (99.26 against 98.93%). — [Bayar and Stamm, Table XV](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf) **SCRATCH**

**First filters: free, fixed or constrained**
(A "constrained" filter must predict the centre pixel from its neighbours, so it outputs only the prediction error.)

| First layer | One edit, 6 choices | Order of several edits, then JPEG 90 |
|---|---|---|
| Constrained, learned | 99.26% | **92.90%** |
| Ordinary | 98.36% | 84.10% |
| Fixed high-pass | 98.95% | 80.63% |

— [Bayar and Stamm, Tables X and XI](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf) **SCRATCH**

- Three constrained 5x5 filters were enough: 99.26%, against 97–99.1% for other counts. — [same, Table XII](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf)
- Two trivial fixed filters (difference to the right neighbour, difference to the one below) beat both fancier filters and none for resize detection. — [Cao et al. 2019, section 3.8.1](https://arxiv.org/pdf/1901.04637) **SCRATCH**
- That network beat the constrained one on every patch size (table in section 1).

**How small**

| Network | Parameters | Faint message, bitmap (accuracy) | Message in JPEG, 4 classes (accuracy / wAUC) | Billion FLOPs, 512x512 |
|---|---|---|---|---|
| EfficientNet-B0, first stride removed | 4,012,672 | 89.8% | 82.6% / 0.917 | 8.02 |
| … 8 late blocks cut | 418,744 | **90.7%** | 82.4% / 0.914 | 3.71 |
| … 10 cut | 212,944 | 89.9% | not reported | 3.04 |
| … 12 cut | 93,324 | 86.9% | 78.1% / 0.851 | 2.80 |
| MobileNetV2, first stride removed | 2,228,996 | 88.8% | 80.5% / 0.896 | 6.26 |
| … 8 cut | 274,692 | 88.7% | 79.9% / 0.890 | 3.29 |
| LWENet (purpose-built, fixed filters) | 381,386 | 89.3% | 79.5% / 0.889 | 18.79 |

— [Hong et al. 2023, Tables 1 and 4](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10522667/)

- **Important catch:** the cut-down networks started from old ImageNet weights (**BARRED**). EfficientNet-B0 from random weights **did not converge** on that 10,000-photo set. — [same, Hyperparameters](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10522667/)
- The purpose-built small networks, LWENet included, failed to converge on the harder half-strength setting. — [same, Table 2](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10522667/)
- Quality scoring with a known original, trained from scratch (linear correlation; the last pair is rank agreement): 5.2M against 0.79M parameters gave 0.984 against 0.980 (LIVE), 0.953 against 0.949 (TID2013), and 0.927 against 0.911 on a data set never seen in training. — [Bosse et al., section V](https://arxiv.org/pdf/1612.01697) **SCRATCH**
- A detector of enlarging traces inside AI pictures uses 1.44M parameters. Its input is just differences between pixels in each 2x2 cell. — [Tan et al. 2024, implementation details](https://arxiv.org/pdf/2312.10461) **SCRATCH**
- A network with one layer of four 5x5 filters and one of 81 tiny filters reached 97.8% on 1.01x resizing and 92.1% on JPEG 90, at 128x128. — [Cozzolino et al. 2017, Table II](https://arxiv.org/pdf/1703.04615) **SCRATCH**, but it starts from hand-designed filters.
- Counter-evidence: in the hidden-message contest bigger was generally better, from about 0.92 near 5M to 0.9385 at the largest. — [Yousfi et al. 2020, Fig. 1 and Table II](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf)

**From scratch against pretrained**

| Finding | Source |
|---|---|
| Pretrained beat a purpose-built scratch network (0.932–0.9385 against 0.9227) with 75,000 cover photos. | [Yousfi et al. 2020, Tables I–II](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf) |
| With twice as many photos per quality level the two were about equal. The authors say the pretraining benefit shrinks with more data. | [same, section IV-D](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf) |
| Naming the codec, 800 training photos: ResNet-18 from scratch was "significantly reduced" against fine-tuned. The authors blame a network too large for so little data. | [Hafner et al. 2024, section 4](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648) |
| Full-size layers can be added when fine-tuning. Repeating ImageNet training with them gave no real gain (0.9339 against 0.9331). | [Yousfi et al. 2021, Table 5](https://par.nsf.gov/servlets/purl/10301784) |

- More data helps: with 100,000 patches of 64x64 the constrained network already exceeded 99.18%, rising to 99.36% with 1.2 million. — [Bayar and Stamm, section V-H](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf)

### Inferences
- **Suggested first network:** 0.3–1.5M parameters, trained from scratch.
  - Three to eight first filters constrained or plain neighbour differences, next to ordinary ones, so flat colour levels stay visible.
  - Four or so blocks at full size, then shrinking, then an average over positions.
- **Scratch training is realistic here,** unlike in the studies where it failed. Damage can be generated without limit from clean pictures, so labels are free and exact.
- **Compute, not parameter count, is the real budget.** Cutting 90% of parameters only halved the FLOPs, because full-size early layers dominate.
- Batch size and starting rate matter. Several scratch failures above were failures to converge, not weak results.

### Gaps
- No size-against-accuracy curve was found for resize, WebP, AVIF or palette damage. The curves are for hidden messages and human quality scores.
- No published small network covers all the listed damage types together.

---

## 3. Hand-measured numbers against a network that sees pixels

### Takeaway
Head-to-head results are mixed, and the pattern is consistent. Hand-measured numbers match networks on easy damage and win with little data. Networks win on mild damage and large data. **Neither is protected against a new kind of picture**, so changing to a network will not by itself cure the failure on flat graphics.

### Cited Findings

**Damage detection on 128x128 photo patches, cameras not seen in training** — [Cozzolino et al. 2017, Table II](https://arxiv.org/pdf/1703.04615)

| Damage | Hand-made (+ SVM), 21,600 patches | Constrained network, 21,600 | Hand-made, 460,800 | Constrained network, 460,800 | Best small network, 460,800 |
|---|---|---|---|---|---|
| JPEG 70 | 99.99 | 96.04 | 99.99 | 99.43 | 99.94 |
| JPEG 80 | 99.73 | 77.01 | 99.94 | 98.12 | 99.86 |
| JPEG 90 | 90.86 | 63.77 | 90.90 | 79.69 | **94.59** |
| Resize 1.5x | 99.99 | 99.22 | 99.87 | 99.72 | 100.00 |
| Resize 1.01x | 96.01 | 80.51 | 95.11 | 98.44 | 97.20 |
| Blur 0.5 | 87.10 | 83.10 | 87.55 | 94.57 | **96.56** |
| Noise 0.25 | 85.06 | 51.83 | 84.01 | 80.28 | **90.79** |

- The "best small network" starts as an exact copy of the hand-made measurements and is then fine-tuned. — [same, section III](https://arxiv.org/pdf/1703.04615)
- Hand-made measurements gained nothing from 20 times more data. The networks did. — [same, section IV](https://arxiv.org/pdf/1703.04615)
- The hand-made set is small: two tables of 81 counts each, built from one simple edge filter, then a linear classifier. That makes it a fair relative of a few dozen measured numbers. — [same, section II](https://arxiv.org/pdf/1703.04615)

**Other head-to-heads**

| Task | Hand-made | Network | Source |
|---|---|---|---|
| Name the edit, strong settings, 256x256 | 99.63% | 99.66% | [Bayar and Stamm, section V-E](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf) |
| Real-world phone photos, rank agreement | 0.682 (FRIQUEE) | 0.671 (scratch network) | [Bosse et al., Table III](https://arxiv.org/pdf/1612.01697) |
| Lab damage, known original (TID2013) | 0.907 | 0.940 | [same, Table I, matched by counting](https://arxiv.org/pdf/1612.01697) |
| Which super-resolution network made this picture, sibling models | 62.2% | 98.6% | [Vonderfecht and Liu 2022, Table 4](https://arxiv.org/pdf/2410.21653) |

**Boosted trees against networks** (rank agreement; [GreenBIQA 2022, Tables 2–3](https://arxiv.org/pdf/2206.14400), matched by counting)

| Method | Size | CSIQ, all | CSIQ, JPEG only | Real phone photos | KonIQ-10k |
|---|---|---|---|---|---|
| XGBoost on block-frequency and pixel-statistics features | 1.9 MB | 0.925 | **0.971** | 0.673 | 0.812 |
| Scratch network (WaDIQaM) | 25.2 MB | 0.955 | 0.863 | 0.671 | 0.797 |
| Pretrained network (HyperIQA) | 104.7 MB | 0.923 | 0.934 | 0.859 | 0.906 |

- Its features come from data without labels, so they are not purely hand-measured. It runs at 43 pictures per second on a processor alone. — [same, section 4.6](https://arxiv.org/pdf/2206.14400)

**Very light compression damage, known original.** Rank agreement for differences people can barely see (five codecs, only five source photos). — [Mohammadi et al. 2025, Table 2](https://arxiv.org/pdf/2509.13150)

| Formula-based | | Network-based | |
|---|---|---|---|
| MS-SSIM | 0.873 | PieAPP | 0.807 |
| CVVDP | 0.867 | LPIPS | 0.604 |
| SSIMULACRA2 | 0.857 | DISTS | 0.017 |

**Combining both**
- One team in the 2020 hidden-message contest stacked CatBoost or XGBoost on top of network outputs and hand-made features. — [Yousfi et al. 2020, section V](https://janbutora.github.io/assets/pdfs/Alaska-2-Revised.pdf)
- Swapping a network's last layer for a tree model changed almost nothing with enough data (99.36 against 99.43% at 64x64). — [Bayar and Stamm, Table XVI](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf)

### Inferences
- **Keep the 24 numbers and add the network's output to them.** This is cheap, and at least one contest team worked this way.
- **Test the fair alternative first:** retrain the existing MLP with flat graphics included. If that fixes most errors, a pixel network only needs to cover mild damage.
- Expect the network's advantage at the mild end (JPEG 90, light blur, tiny noise), not on strong damage.
- General "looks similar" networks such as LPIPS and DISTS are poor at almost invisible damage. They are also **BARRED** (old weights).

### Gaps
- No published comparison was found between a few dozen hand-measured numbers with a small MLP and a pixel network, on the same pairs, for "which copy is better".

---

## 4. Logos, icons, charts, text and screenshots

### Takeaway
Networks trained on photos lose much of their skill on screen content: in the cleanest test, rank agreement was 0.44, against 0.77 once unlabelled screen pictures were used in training. The cure is training on such pictures. No published small network for codec or resize damage on logos or icons was found.

### Cited Findings

**Photos → screenshots**

| Trained on → tested on | Rank agreement | Source |
|---|---|---|
| Photos → screenshots, same codec (HEVC), no adaptation | 0.437 | [Chen et al. 2020, Table VIII](https://arxiv.org/pdf/2008.08561) |
| … with unlabelled screenshots added in training | 0.773 | same |
| Rendered pictures → screenshots, no adaptation / with | 0.567 / 0.778 | same |
| Screenshots → rendered pictures, no adaptation / with | 0.677 / 0.821 | same |
| Photos (TID2013) → SIQAD screenshots: earlier networks | 0.07–0.53 | [same, Table III](https://arxiv.org/pdf/2008.08561) |
| … the paper's own small network with adaptation | 0.697 | same |
| Photo statistics (BRISQUE) → SCID screenshots | 0.070 | [Electronics 2026](https://www.mdpi.com/2079-9292/15/16/3725) `[page summary]` |

- The adaptation method trains on **pairs** ("which of these two is better") because order carries over between picture types better than absolute scores do. — [same paper, abstract and conclusions](https://arxiv.org/pdf/2008.08561)

**Screenshots → other screenshots** (rank agreement, [Chen et al. 2022, Table II](https://arxiv.org/pdf/2209.05321))

| Method | SIQAD → SCID | SCID → SIQAD |
|---|---|---|
| Scratch network, plain averaging (DIQaM-NR) | 0.715 | 0.751 |
| Scratch network, weighted averaging (WaDIQaM-NR) | 0.568 | 0.757 |
| BRISQUE, retrained on screenshots | 0.453 | 0.704 |
| Best in table | 0.767 | 0.801 |

- Trained and tested inside SIQAD, the same scratch networks reach 0.834–0.854. — [same, Table VI](https://arxiv.org/pdf/2209.05321)
- **Conflict:** BRISQUE on SCID is 0.070 in one paper and 0.58 when retrained on SCID in the other. The first is described as photo-trained. Both can be true.

**Rendered graphics**
- Faults in video-game frames: logistic regression beat a small network "in most" tasks. — [Davarmanesh et al. 2020, section 4](https://arxiv.org/pdf/2011.15103)
- The test was not fair: the network had two convolution layers, saw resized frames, and was not tuned. — [same](https://arxiv.org/pdf/2011.15103)
- Their combined system fell from 84% on known games to 69% on unseen ones. — [same, abstract](https://arxiv.org/pdf/2011.15103)

**AI enlarging on graphics-like scenes**
- A super-resolution detector accepted all 10 real videos in a benchmark that contains text, QR codes and test charts. An older resize network got 0.375 there. — [Meshchaninov et al. 2022, Table II](https://arxiv.org/pdf/2205.10406)
- Detection per scene ranged from about 0.50 to 0.97. — [same, matched by counting](https://arxiv.org/pdf/2205.10406)

### Inferences
- The MLP's failure on flat graphics is the expected result of never seeing them. A photo-trained network would very likely fail too.
- Report accuracy **separately** for photos, flat graphics, text and screenshots, icons, line art. One average would hide this failure again.
- Icons under 64 pixels cannot fill a crop. Pad by repeating edges and include padded examples in training, or route them to the hand-measured path.
- Large flat areas hold no evidence. Crops in graphics should be chosen on edges.

### Gaps
- No accuracy figures for JPEG, WebP, AVIF or resize detection on logos, icons or charts.
- SCID includes colour reduction with dithering, but I found no per-damage network result for it that I could read reliably.
- Human quality scores are not the same question as "which copy lost data".

---

## 5. Generalisation: how badly do they fail, and what helps?

### Takeaway
Failure outside the training range is severe, often close to guessing. The best-proven cure is training across the full range of strengths. Unseen codecs from a related family are partly recognised; unseen AI enlargers of a new type are not.

### Cited Findings

**How badly**

| Change between training and use | Result | Source |
|---|---|---|
| Codec naming, trained at one file size, tested at a very different one | below 20% (guessing is 10%) | [Hafner et al. 2024, Fig. 4](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648) |
| Double JPEG trained for last quality 85, tested at 90 | 50–72% (from 92–99%) | [Barni et al., Table 3](https://arxiv.org/pdf/1708.00930) |
| Double JPEG, light 3x3 blur in between | 62% | [same, section 6](https://arxiv.org/pdf/1708.00930) |
| Double JPEG, resize in between | about 30% | same |
| Camera naming, no JPEG in training, JPEG in the test | below 20%; above 85% once trained with JPEG 50 | [Mandelli et al., section V](https://arxiv.org/pdf/2009.12088) |
| Enlarging 1.5x then JPEG 65, new photo collection | 99.46 → 80.40% | [Cao et al. 2019, Table 6](https://arxiv.org/pdf/1901.04637) |
| Enlarging 1.1–2x, mixed quality, new collection | 99.07 → 85.25% | same |
| Shrinking, then a mean filter and JPEG | 98.45 → 73.88% | [same, Tables 1 and 3](https://arxiv.org/pdf/1901.04637) |
| Two chained edits, strengths just outside the trained range | 95.13 → about 86% | [Liao et al. 2020, section IV-C](https://msf-hnu.github.io/resource/Robust_Detection_of_Image_Operator_Chain_With_Two-Stream_Convolutional_Neural_Network.pdf) |
| Quality score trained on 4–5 damage types, tested on 24 | rank agreement below 0.5 for every method | [Bosse et al., Table VI](https://arxiv.org/pdf/1612.01697) |
| Naming the scale factor of a super-resolution network, trained only on GAN-type models, tested on plain ones | 51.5% (guessing 50%) | [Vonderfecht and Liu, Table 5](https://arxiv.org/pdf/2410.21653) |
| … same, only the architecture is new | 94–99% | same |

- Encouraging counter-example: with 1.2 million training patches, a new set of 34 camera models cost under one point (99.93 → 99.27%). The edits themselves were identical and strong. — [Bayar and Stamm, Table XVI](https://misl.ece.drexel.edu/wp-content/uploads/2018/04/BayarStammTIFS01.pdf)

**Codecs**
- Ten codecs, ResNet-18, 512x512, trained on all file sizes: near 100% at strong compression, "slightly beyond 85%" at the lightest. — [Hafner et al., abstract and section 4](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648) **BARRED** (old ImageNet weights)
- It has no "never compressed" class, so it does not answer our question directly. — [same, section 3](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648)
- Codecs never seen: a large pretrained model given only lossless, JPEG and WebP examples placed AVIF 85% and HEIC 86% with WebP, JPEG 2000 67% with WebP, and JPEG XL about half and half. — [Xu et al. 2026, Table S19](https://arxiv.org/pdf/2611.22650)

**What helps**
- **A range of strengths.** Mixing five file sizes "significantly" improved codec naming. Sizes left out still dropped. — [Hafner et al., Fig. 5](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648)
- **Dense steps inside the range.** Trained at 1.5, 1.6, 1.7 and 1.8x, a network handled random factors in between at 95.13%. — [Liao et al., section IV-C](https://msf-hnu.github.io/resource/Robust_Detection_of_Image_Operator_Chain_With_Two-Stream_Convolutional_Neural_Network.pdf)
- **Include strong JPEG.** Training with low quality covered all test qualities evenly. Training with quality 99 was like not doing it. — [Mandelli et al., section V](https://arxiv.org/pdf/2009.12088)
- **Remove accidental clues.** Many AI-picture data sets had JPEG on one side only. Equalising format and size raised accuracy on unseen generators by more than 11 points. — [Grommelt et al. 2024, abstract](https://arxiv.org/pdf/2403.17608)
- The same effect in 2026: matching JPEG settings across both classes halved the dependence on file format (18.2 → 8.9 points). — [Xu et al., section E.3](https://arxiv.org/pdf/2611.22650)
- **Two views.** Pixels plus a hand-designed transform beat pixels alone by 15.2 points for blur followed by a median filter. — [Liao et al., Table III text](https://msf-hnu.github.io/resource/Robust_Detection_of_Image_Operator_Chain_With_Two-Stream_Convolutional_Neural_Network.pdf)

**Conflicting evidence on augmentation**
- For super-resolution detection, adding blur, JPEG or noise in training did not help or hurt slightly (92.4% without; 91.4–92.3% with). Blanking out random squares helped (95.1%). — [Meshchaninov et al., Table IV](https://arxiv.org/pdf/2205.10406)
- The authors' reason: such changes alter the very traces being looked for. — [same, section III-F](https://arxiv.org/pdf/2205.10406)

### Inferences
- **For us, blur or JPEG is not harmless variety. It is the label.** Any extra damage must go to both copies, or the answer must be recomputed.
- **Hold out whole families, not random pictures:** one encoder program, one enlarging method, one AI enlarger, one strength band, one type of graphics. Random splits would show the 99% figures and hide the 50% ones.
- **Encoders:** use several programs per format, with different speed settings and colour subsampling. Expect some carry-over from WebP to AVIF and HEIC, but train on all of them since we can.
- **Chains matter most.** The user's logo case (shrunk, JPEG, enlarged 10x, BMP) is a chain, and chains are where published accuracy falls furthest.
- **Accidental clues to block:** which copy was resized by our own loader, colour profile handling, picture position in the pair, and one side always being a PNG.
- **Test-time checks (reasoning, not published for this task):** swap the copies and require the opposite answer; use several crops and require agreement; answer "cannot decide" when they disagree.

### Gaps
- No study was found on unseen enlarging methods alone (for example Lanczos held out, trained on bilinear and bicubic).
- No published figure for palette reduction or dithering as an unseen damage type.
- No measured benefit of swap or agreement checks was found.

---

## 6. Pretrained small backbones that meet the date rule

### Takeaway
MobileNetV4 small and ConvNeXt "zepto" are the best fits: 2–4M parameters, Apache licence, 2024 weights. DINOv3 has the best evidence of keeping useful pixel-level clues, but that evidence is for ViT models of 21M and up. No small backbone from 2024–2026 was found with a direct test on compression or resize damage.

### Cited Findings

**Candidates.** Dates are when the weights appeared on Hugging Face, or the project's creation date where stated. Accuracy is ImageNet top-1 from the [timm results file](https://github.com/huggingface/pytorch-image-models/blob/main/results/results-imagenet.csv).

| Model | Parameters | Released | Licence | ImageNet | Shrinks at the first layer? |
|---|---|---|---|---|---|
| [MobileNetV4 conv small](https://huggingface.co/timm/mobilenetv4_conv_small.e2400_r224_in1k) | 3.8M | Jun 2024 | Apache 2.0 | 73.8% | yes |
| [MobileNetV4 conv small 0.5](https://huggingface.co/timm/mobilenetv4_conv_small_050.e3000_r224_in1k) | 2.2M | Sep 2024 | Apache 2.0 | 64.8% | yes |
| [MobileNetV4 conv medium](https://huggingface.co/timm/mobilenetv4_conv_medium.e500_r256_in1k) | 9.7M | Jun 2024 | Apache 2.0 | 79.9% | yes |
| [ConvNeXt zepto](https://huggingface.co/timm/convnext_zepto_rms.ra4_e3600_r224_in1k) | 2.2M | Sep 2024 | Apache 2.0 | 72.8% | yes |
| [test_convnext](https://huggingface.co/timm/test_convnext.r160_in1k) (made for software tests) | 0.27M | Sep 2024 | Apache 2.0 | 47.8% | yes |
| [StarNet s1](https://huggingface.co/timm/starnet_s1.in1k) | 2.9M | [project Feb 2024](https://github.com/ma-xu/Rewrite-the-Stars) | Apache 2.0 | 73.5% | yes |
| [SHViT s1](https://huggingface.co/timm/shvit_s1.in1k) | 6.3M | [project Mar 2024](https://github.com/ysj9909/SHViT) | MIT | 72.8% | yes |
| [MambaOut femto](https://huggingface.co/timm/mambaout_femto.in1k) | 7.3M | Oct 2024 | Apache 2.0 | 78.9% | yes |
| [CSATv2](https://huggingface.co/timm/csatv2.r512_in1k), **takes block frequencies as input** | 11.1M | Dec 2025 | card tag Apache 2.0, card text "unknown" | 80.0% at 512 | yes, by a frequency transform |
| [DINOv3 ViT-S/16](https://huggingface.co/facebook/dinov3-vits16-pretrain-lvd1689m) | 21.6M | Aug 2025 | DINOv3 licence | – | yes, 16x16 blocks |
| [DINOv3 ConvNeXt tiny](https://huggingface.co/facebook/dinov3-convnext-tiny-pretrain-lvd1689m) | 27.8M | Aug 2025 | DINOv3 licence | – | yes, 4x4 blocks |
| [EUPE ViT-T](https://huggingface.co/facebook/EUPE-ViT-T), [ConvNeXt-T](https://huggingface.co/facebook/EUPE-ConvNeXt-T) | ConvNeXt-T 27.8M | Mar 2026 | **non-commercial research only** | – | yes |

The "shrinks" column is from my knowledge of the designs, not from the cards.

- The MobileNetV4 card says it was trained on ImageNet-1k by timm's author and names no teacher network. The official Google weights were unreleased at that time. — [card](https://huggingface.co/timm/mobilenetv4_conv_small.e2400_r224_in1k)
- The DINOv3 licence grants use, change and redistribution, bans military and similar uses, and requires passing the licence on. — [licence, section 1](https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md)
- DINOv3's small models are distilled from its own 7-billion-parameter model. — [DINOv3 paper](https://arxiv.org/pdf/2508.10104)

**Barred by date, although often recommended**
- [ConvNeXt atto](https://huggingface.co/timm/convnext_atto.d2_in1k) (Dec 2022) and [RepViT m0.9](https://huggingface.co/timm/repvit_m0_9.dist_300e_in1k) (Oct 2023).
- ImageNet weights of EfficientNet, ResNet, MobileNetV2 and V3.
- **LAR-IQA and MobileIQA (2024 quality networks).** The papers are new, but they build on [MobileNetV3](https://arxiv.org/pdf/2408.17057) and [older mobile networks](https://arxiv.org/pdf/2409.01212). The base network breaks the rule.

**Do any keep low-level detail?**

| Evidence | Direction | Source |
|---|---|---|
| DINOv3 with small added trainable parts (LoRA) finds edited regions: 0.704 F1 (ViT-S), 0.764 (ViT-B), 0.847 (ViT-L), against 0.677 for the best earlier specialised method (17.0 points below the best) | for | [Yu et al. 2026, Table 1 and abstract](https://arxiv.org/pdf/2604.16083) |
| Full fine-tuning was worse than LoRA at every size, and collapsed with little data | caution | [same, sections 4.2–4.4](https://arxiv.org/pdf/2604.16083) |
| Its scores fall fast with blur: ViT-S 0.787 → 0.253 at the strongest blur | mixed | [same, Table 4](https://arxiv.org/pdf/2604.16083) |
| Quality scoring, seven sets, average rank agreement: SigLIP2 0.850, CLIP 0.833, DINOv3 0.815, ResNet-152 0.546 (large models, 512-pixel resized input) | weak for DINOv3 | [2025 comparison, Table 1](https://arxiv.org/pdf/2509.17374) |
| Unchanged ImageNet features of ResNet-18 grouped pictures by content, not by codec | against | [Hafner et al., Fig. 3](https://web.archive.org/web/20250130060752/https://dl.acm.org/doi/pdf/10.1145/3658664.3659648) |
| Unchanged features of a large 2025-type model told JPEG 75 from WebP 80 about 99% of the time | for | [Xu et al. 2026, Table S19](https://arxiv.org/pdf/2611.22650) |

- For general quality scores, small convolutional networks beat small transformer hybrids when trained on one set and tested on another: MobileNetV3 0.68, MobileNetV2 0.66, MobileCLIP-S2 0.65, MobileViT-S 0.59. The authors blame limited data. — [LAR-IQA, Table 4](https://arxiv.org/pdf/2408.17057)
- In the 2024 challenge on 4K photos, a 3.2M-parameter MobileNetV3 baseline scored 0.746 rank agreement; the 82.9M winner 0.846. — [AIM 2024 report, Tables 1 and 4](https://arxiv.org/pdf/2409.16271)

### Inferences
- **Pretraining on object recognition teaches a network to ignore the damage we want to see.** The evidence above shows it still helps as a starting point when data is short, if the whole network is retrained and early shrinking is removed.
- **Our data is not short,** so scratch training should come first. A MobileNetV4-small start with the first stride removed is the natural second candidate. That exact combination is untested in print.
- DINOv3 small has 5–50 times the parameters needed and cuts the picture into 16-pixel blocks at once. Use it only if a small network fails on content-dependent cases such as AI enlarging.
- CSATv2's frequency input sounds suitable, but its purpose is to **discard** detail for speed, according to its [card](https://huggingface.co/timm/csatv2.r512_in1k). Its transform is not tied to our damage.

### Gaps
- SHViT also has variants trained with an older teacher network ([paper](https://arxiv.org/pdf/2401.16456)). I did not confirm which variant the timm weights are.
- Whether any DINOv3 training step used pre-2023 weights (for example to select pictures) was not checked. Ask before using it if the rule covers that.
- Release dates of StarNet and SHViT weights are inferred from project creation, not from a dated file.

---

## 7. Speed on a desktop graphics card

### Takeaway
Every candidate is fast enough. Published throughput is tens of thousands of small crops per second. Removing early shrinking costs about four times more per stride. Opening and decoding files will probably take longer than the network.

### Cited Findings

Pictures per second, best case (mixed precision, very large batches): [RTX 4090 file](https://github.com/huggingface/pytorch-image-models/blob/main/results/benchmark-infer-amp-nhwc-pt240-cu124-rtx4090.csv), [RTX 5090 file](https://github.com/huggingface/pytorch-image-models/blob/main/results/benchmark-infer-amp-nchw-pt291-cu130-5090.csv)

| Model | Parameters | Input | RTX 4090 | RTX 5090 |
|---|---|---|---|---|
| test_convnext | 0.27M | 160 | not in file | 90,160 |
| MobileNetV4 conv small | 3.77M | 224 | 45,334 | 43,921 |
| MobileNetV4 conv small | 3.77M | 256 | 32,871 | 34,793 |
| ConvNeXt zepto | 2.16M | 224 | not in file | 22,044 |
| StarNet s1 | 2.87M | 224 | not in file | 16,439 |
| ResNet-18 | 11.69M | 224 | 18,247 | 19,879 |
| MobileNetV4 conv medium | 9.72M | 256 | 10,509 | 12,221 |
| ViT-S/16 (DINOv3 version) | 21.6M | 256 | not in file | 4,738 |
| ConvNeXt tiny | 28.6M | 224 | 4,845 | 5,940 |
| CSATv2 | 11.1M | 512 | not in file | 4,152 |

- The two files use different software versions and memory layouts, so compare models inside one column only.
- Removing one stride raised EfficientNet-B0 from 2.15 to 8.31 billion FLOPs, and training memory from 3.4 to 10.2 GB. — [Yousfi et al. 2021, Table 1](https://par.nsf.gov/servlets/purl/10301784)

### Inferences (my arithmetic, not measurements)
- A 12-megapixel picture holds about 183 crops of 256x256. MobileNetV4 small on an RTX 5090 would need about 5 ms per copy at the best-case rate.
- With the first stride removed, about 20 ms per copy. Choosing 32 crops instead of all brings it to about 4 ms.
- Real speed will be lower: small batches, copying data to the card, and file decoding are not counted.

### Gaps
- No published speeds were found for the damage-specific networks (constrained, resize or LWENet designs) on a modern card.
- The user's card is not known to me, so no estimate for it is given.

---

## 8. Putting it together (reasoning, for the engineer)

### Takeaway
Build a small network from scratch first, trained on generated damage with flat graphics included from day one. Combine it with the existing 24 numbers.

### Cited Findings
Each choice rests on evidence from the sections above.

| Choice | Recommendation | Strength of evidence |
|---|---|---|
| Resolution | original scale, crops | strong, several fields |
| Early layers | no shrinking for the first blocks | strong, mostly from hidden-message detection |
| Crop size | 128–256 | strong for resize and JPEG on photos |
| Two copies | both plus their difference | moderate; neighbouring tasks only |
| First filters | some constrained or neighbour differences | moderate; two studies |
| Size | 0.3–1.5M parameters | moderate; none for our exact damage list |
| Start | from scratch, large generated data | moderate; scratch failed on small data sets |
| Graphics | include in training, report separately | strong that it is needed |
| Hand-measured numbers | keep and combine | moderate |

### Inferences
**Suggested comparison, in this order**
1. Existing MLP retrained with flat graphics. This is the baseline to beat.
2. Scratch network of about 0.5M parameters.
3. The same network plus the 24 numbers.
4. MobileNetV4 small (2024 weights), first stride removed, everything retrained.

**Stop rule:** if 2 and 3 do not beat 1 on held-out encoders, enlargers and picture types, the problem is the data or the labels, not the network.

**What no network can settle:** if A is a clean small original and B an AI enlargement of it, "better" depends on what the user wants. The earlier report's advice to ask the user still holds.

### Gaps
- No paper found reports accuracy for picking the better of two copies. All percentages above are for neighbouring tasks and must not be quoted as expected accuracy for the app.
