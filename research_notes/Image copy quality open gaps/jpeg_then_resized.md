# Pictures compressed as JPEG and then resized: undoing the resize and proving the JPEG past (no trained models)

Researched 2026-12-26. Builds on `jpeg_traces.md` and `enlarging_and_real_resolution.md` (folder "Which image copy is better"); nothing there is repeated unless corrected.

"QF" = JPEG quality number 1-100. "Step" = one number of the JPEG quantisation table. "Factor" = new size / old size. "FPR" = share of clean pictures wrongly flagged. "Undo" = go back to the size the picture had when it was a JPG. "Read from chart" = my reading of a figure.

**Short answer**
1. The missing full text (Bianchi and Piva 2012) is now read. The method is real, but its published limits are factors 0.6-1.4, bicubic only, photos only, 512x512 px. Its own factor finder cannot find anything above about 1.6x.
2. Closest published figure to "JPG, enlarge, save without loss" (last save at QF 99, factor 1.2, false alarms under 1%): **84-96% found when the factor is known, 40-82% when it must be guessed**.
3. **Nobody read here tested 10x.** The highest factors found were 3x (short one-dimensional signals, general filter) and 5x (synthetic one-dimensional signals, bilinear). Nothing on graphics, text or screenshots.
4. For large factors a better route exists than the 2012 one: solve the enlargement exactly instead of shrinking with an ordinary filter. Both halves are published separately: a rounding-interval test that proves or excludes an enlargement (Vigo group, 2012-2013), and exact reconstruction of JPEG data from decoded pixels, including undoing a smooth 2x enlargement of the colour channels (Lewis and Kuhn 2010). **I found no paper that joins them for a resized picture.**
5. My arithmetic (not published, not tested on pictures): at 10x with the right filter, 8-bit rounding disturbs the recovered small pixels by only about 0.03-0.14 grey level, so their integer values should come back almost always. At 2x they often do not.
6. JPEG then **shrink** is the hard order. The interval test cannot prove any shrink.

**What I read**

| Work | Status |
|---|---|
| Bianchi and Piva 2012 | Full, including figures |
| Kirchner and Gloe 2009 | Full, plus slides skimmed |
| Kirchner 2008 | Experiments, conclusion and timing appendix read; theory only skimmed |
| Vazquez-Padin et al. TIFS 2017 | Main sections and robustness tests; proofs skipped |
| Vazquez-Padin and Comesana 2012; same with Perez-Gonzalez 2013 (interval methods) | Nearly full |
| Bianchi, Piva, Perez-Gonzalez 2013 (best lattice test) | Model and result sections |
| Lewis thesis 2012, ch. 4 (exact JPEG recompression) | Relevant sections, plus the 2010 poster |
| Conotter et al. 2013 (JPEG then filter; trained classifier) | Skimmed |
| Iida and Kiya 2018 (matching resized JPEGs) | Most of the paper |
| IEEE Trans. Cybernetics 2021; ICIP 2020; WIFS 2018; Liu et al. 2020 (shrinking); Luo et al. 2021 (JPEG then enlarge) | **Abstract only** |
| Zhang et al. 2024 (Springer) | **Abstract only, and only through search results** |
| Dong and Wang 2016 | **No text found**; listing only |
| Niu and Chen 2026, "JPEG-scaling operation chain forensics" | **Title and reference list only** |

---

## 1. How exactly is the resize undone and the JPEG past proven?

### Takeaway
Guess the factor, scale back, run a block DCT, and test whether coefficients sit on multiples of a step. The 2012 paper uses an ordinary bicubic resize to go back and tests only the block averages (the DC coefficient). Later work supplies a stronger test and a stricter undo.

### Cited Findings

**Bianchi and Piva 2012** - all from the [archived open copy](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf) ([IEEE record](https://ieeexplore.ieee.org/document/6412637/))
- *Idea (Sec. II).* A decoded JPG block is a point of a 64-dimensional lattice plus rounding noise. If the enlarged picture lets you rebuild the smooth surface between pixels, sampling it at the old positions brings the lattice back. With an ideal filter this is exact for factors above 1. For factors below 1 it holds only if the picture had no detail beyond the new limit.
- *Finding the factor blind (Sec. III-A).*
  1. Second derivative `[-1/2, 1, -1/2]` along rows and columns.
  2. Average magnitude per column and per row: two one-dimensional signals.
  3. Fourier magnitude of each, divided by its median-filtered version (11-point window), then added together.
  4. Keep local peaks above 1.2 x median; refine the position from 3 neighbouring points.
  5. Factor = N / (8 x peak position), because old blocks now repeat every 8 x factor pixels.
- *Finding it from sizes.* Alternatively list the pairs of standard picture sizes that would give the observed size.
- *Undo (Sec. III-B).* Plain bicubic resize by 1/factor. No matrix inverse. The top-left pixel is assumed to stay in place, so cropping is not covered.
- *Lattice test (Sec. II-A, III-C).* For each of the 64 block offsets (i,j), take the histogram h of the DC coefficients. For each step Q compute `f(Q) = sum over k of h(k) * exp(-j*2*pi*k/Q)`. Divide |f| at one offset by the sum of |f| over all 64 offsets, giving M. Score = `min over Q and offsets of (-log M)`. Low = one offset stands out = JPEG past. The winning Q is the DC step, which gives the quality number.
- *Decision (Sec. III).* Run this for every candidate factor, keep the best score, compare with one threshold. The threshold is set empirically for under 1% FPR.
- *Known weakness (Sec. IV).* Steps that divide each other are confused: DC step 16 (QF 50) was mostly misread as 8. Step 13 (QF 60) was easy. The authors say themselves that this score may not be the best use of the lattice (Sec. V).

**Better scoring once a noise level is known: Bianchi, Piva, Perez-Gonzalez 2013** - [archived copy](https://web.archive.org/web/20210514082407/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_bianchi.pdf)
- Near-optimal likelihood ratio for "is this vector quantised on this lattice, given Gaussian noise of known covariance" (Eq. 9-10). For independent coefficients it is a product over frequencies of `1 + 2 * sum over n of exp(-2*pi^2*n^2*noise_variance/q^2) * cos(2*pi*n*c/q)`, with c the coefficient and q the step (rewritten in plain symbols).
- For small noise it reduces to the squared distance to the nearest lattice point, weighted by the noise (Eq. 12).
- Tested on shifted double JPEG only, **not on resized pictures**. The authors say other uses are "a natural extension".

**Proving the enlargement from rounding: interval method, 2012 and 2013** - [2012](https://web.archive.org/web/20200321114210/http://gpsc.uvigo.es/sites/default/files/publications/wifs2012_dvazquez_pcomesan.pdf), [2013](https://web.archive.org/web/20210511222649/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_dvazquez_pcomesan_fperez.pdf)
- Each saved pixel z must have come from a true value within half a grey level: `-1/2 < (row of resize matrix) * x - z <= 1/2`. All pixels together form a set of constraints on the small signal x. If no x satisfies all of them, that factor is **impossible**.
- 2012 version: bilinear only, walks along the signal and drops a candidate at the first contradiction. A wrong factor usually fails after few samples (Fig. 4).
- 2013 version: the filter weights are also unknown and are solved for at the same time. Start = resize back by 1/factor, fit the filter by least squares, then a local solver.
- The true factor is always accepted by construction. The authors call this perhaps the most valuable property (2013, Sec. IV-A).
- The authors deliberately **drop the fact that x must be whole numbers**, to keep the solver simple (2013, Sec. II-A).
- Both papers use one-dimensional signals. They call the two-dimensional version straightforward but do not test it.

**Exact JPEG reconstruction from decoded pixels: Lewis and Kuhn** - [thesis TR-813, ch. 4](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf), [poster](https://www.cl.cam.ac.uk/Research/Security/posters/2010-abl26-recompression.pdf)
- Undoes one specific decoder (IJG) step by step with sets of possible values: RGB to YCbCr, undo the smooth 2x colour enlargement, inverse DCT, then candidate tables, then candidate coefficient blocks. Repeats until nothing changes.
- **An empty set proves** the picture did not come out of that decoder unmodified (Sec. 4.4).
- The colour step is a published, working case of recovering small-image values behind a smooth enlargement with 8-bit rounding. Each small colour value takes part in up to 16 equations, and iteration recovers what rounding lost (poster).
- The [Levecque 2024 thesis](https://theses.hal.science/tel-05410654/document) (Sec. 3.4.3) links the two lines explicitly: JPEG block compatibility "as a problem of set-membership estimation", citing the 2013 resampling paper. It does not treat resized pictures.

**Peak-based detection: Kirchner and Gloe 2009** - [archived copy](https://web.archive.org/web/20210120165032/http://ws.binghamton.edu/kirchner/papers/2009_WIFS.pdf)
- Fixed 3x3 predictor, map `exp(-error^2)`, Fourier magnitude divided by a 7x7 median, local maxima only, remove peaks at multiples of 1/8, raise to power 4, sum the 4 strongest per radius. Score = maximum / median over radii beyond 1/8 (Sec. 4-5).
- Resized old blocks add their own peaks at (k/8)/factor (Sec. 3.2). This proves "resized after JPEG", not the quality.

**Eigenvalue method: Vazquez-Padin et al. 2017** - [archived copy](https://web.archive.org/web/20240424044017/https://gpsc.uvigo.es/sites/default/files/publications/TIFS17_resampling.pdf)
- Looks for an empty subspace holding only rounding noise. Finds enlargement only, says nothing about JPEG. Tested 1.05-2x.

**Abstract-only variants**
- [IEEE Trans. Cybernetics 2021](https://doi.org/10.1109/TCYB.2021.3069999): spectrum peaks give several candidate factors; the best is chosen by undoing each one and examining block DCT values.
- [ICIP 2020](https://doi.org/10.1109/ICIP40778.2020.9190913): Welch spectrum of the DC histogram after undoing; the peak position maps to the first QF.
- [Zhang et al. 2024](https://link.springer.com/article/10.1007/s11042-024-19376-5): likelihood per step on the undone picture, with a separate check for step 1 and a filter on AC frequencies.
- [Luo et al. 2021](https://doi.org/10.1016/j.image.2021.116223): **the chain closest to ours, JPEG then enlarge**. Uses a histogram of distances between spectral peaks, then checks the peak positions. No numbers visible.
- [Niu and Chen, April 2026](https://doi.org/10.1016/j.jvcir.2026.104767): by its title covers exactly "JPEG then scaling: detect the JPEG, estimate the factor". Its [Crossref record](https://api.crossref.org/works/10.1016%2FJ.JVCIR.2026.104767) has no abstract. **The most relevant paper still unread.**

### Inferences
- **The 2012 factor finder cannot see 10x.** Its settings keep only peaks between 5N/64 and N/4 (Sec. IV). With factor = N/(8 x peak) that means about 0.5x to 1.6x. At 10x the block peak sits at N/80, far below the cut.
- Kirchner and Gloe ignore all frequencies below 1/8. At 10x the block peaks are multiples of 1/80, so the strongest ones are thrown away. What remains are weak multiples and the 1/10 series from the enlargement itself.
- So at large factors take the factor from the enlargement traces or from the round-trip error, not from the 80-px grid. This agrees with the earlier notes.

### Gaps
- No published method combines exact filter inversion, integer rounding and the JPEG lattice test for a resized picture.
- The "Gaussian transformation" of Dong and Wang 2016 remains unexplained.

---

## 2. Accuracy by factor, quality and size

### Takeaway
On photos, JPEG then mild enlargement is found in 84-96% of cases when the factor is known and the final save is nearly lossless. Guessing the factor costs a lot. Everything was measured between 0.5x and 2x on photos.

### Cited Findings

**Bianchi and Piva 2012** (500 photos, 3 cameras; 512x512 analysed; MATLAB bicubic; FPR under 1%; [Tables I-III, Fig. 1-4](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf))

Factor 1.2, share found:

| First QF | Last QF 99, factor known | Last QF 99, factor guessed | Last QF 90, known | Last QF 90, guessed | Kirchner-Gloe, last QF 99 |
|---|---|---|---|---|---|
| 50 | 83.6% | 79.2% | 83.4% | 76.6% | 72.2% |
| 60 | 87.6% | 82.2% | 86.8% | 77.0% | 68.0% |
| 70 | 93.2% | 82.2% | 92.0% | 71.2% | 64.6% |
| 80 | 96.2% | 70.2% | 93.4% | 49.8% | 50.6% |
| 90 | 90.2% | 40.2% | 50.0% | 10.8% | 42.0% |

- "Known" means chosen from a list of ten factors. The exact-knowledge version was only slightly better (Fig. 1).
- Low first QF was harder than QF 80 in the last-QF-99 case, which the authors call surprising.
- By factor, last QF 90, averaged over first QF 50-90, read from Fig. 1:

| Factor | 0.6 | 0.7 | 0.8 | 0.9 | 1.1 | 1.2 | 1.3 | 1.4 |
|---|---|---|---|---|---|---|---|---|
| Known | 63% | 68% | 70% | 71% | 75% | 81% | 83% | 85% |
| Guessed | 17% | 18% | 13% | 20% | 36% | 57% | 45% | 59% |

- When detected, the first QF was right in roughly 82-99% of cases, depending on the QF. Mean factor error was about 0.006-0.026 when guessed (read from Fig. 4).
- With last QF 80 or below, reliable detection ends (Sec. IV).
- **Caution:** the clean set was single JPGs. Never-compressed pictures and enlarged-but-never-JPEG pictures were not tested as negatives. No lossless save was tested; QF 99 is the nearest stand-in.

**Kirchner and Gloe 2009** (200 photos; 512x512 region; bilinear; factors 0.5-2; FPR under 1%; [Table 1, Fig. 1](https://web.archive.org/web/20210120165032/http://ws.binghamton.edu/kirchner/papers/2009_WIFS.pdf)), factor 1.5:

| First QF | Last QF 70 | Last QF 80 | Last QF 90 | Last QF 95 | Last QF 100 |
|---|---|---|---|---|---|
| 40 | 99.5 | 99.0 | 100 | 100 | 99.5 |
| 70 | 86.0 | 99.5 | 100 | 100 | 100 |
| 80 | 24.0 | 91.5 | 100 | 100 | 100 |
| 90 | 5.5 | 25.5 | 99.5 | 100 | 100 |
| 95 | 7.0 | 11.5 | 87.5 | 100 | 100 |
| never JPEG | 5.0 | 10.5 | 52.5 | 98.5 | 100 |

- Bottom row: with a nearly lossless last save the enlargement is found **with or without** a JPEG past. That column does not prove JPEG.
- Exactly 2x was a problem because the peaks coincide with camera sensor patterns (footnote 3).
- **Conflict:** the 2012 paper measured this detector far lower at last QF 90 (0.8-35% at 1.2x, Table I). Factor, filter, data and thresholds differ.

**Vazquez-Padin et al. 2017** (JPEG, enlarge, JPEG at the same QF; 512x512; 1% FPR; [Table IV](https://web.archive.org/web/20240424044017/https://gpsc.uvigo.es/sites/default/files/publications/TIFS17_resampling.pdf)). Values are averages over all tested factors, 1.05-2x.

| Filter | QF 90 | QF 95 | QF 98 | QF 100 |
|---|---|---|---|---|
| Bilinear | 11.8% | 44.7% | 95.5% | 100% |
| Catmull-Rom | 9.1% | 39.7% | 93.0% | 100% |
| B-spline | 18.2% | 74.0% | 99.9% | 100% |
| Lanczos | 8.3% | 41.5% | 95.7% | 100% |

- At QF 100 it finds enlargement after an earlier JPEG in every tested case. So an earlier JPEG does not spoil enlargement detection; a later one does.

**Lattice test with known noise, 256x256, no resizing** ([Table I](https://web.archive.org/web/20210514082407/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_bianchi.pdf)): with a last QF of 96 or more, best-threshold accuracy was 96.8-99.8% over all first-QF groups from 50 to 95.

**Interval tests, 1-D signals**
- 2012, synthetic signals, 400 samples, factors 1.05-**5**: 5x needs very little signal variation to be right every time (variance 0.5), 2x needs about 50. **Larger factors are easier** ([Sec. IV-A](https://web.archive.org/web/20200321114210/http://gpsc.uvigo.es/sites/default/files/publications/wifs2012_dvazquez_pcomesan.pdf)).
- 2013, real audio at 1.1-2x with bilinear: the known-filter method "never fails with any of the considered parameters" (64-512 samples). The unknown-filter method is similar from 128 samples up ([Sec. IV-B](https://web.archive.org/web/20210511222649/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_dvazquez_pcomesan_fperez.pdf)).
- Limits: any candidate **shrink** is always "possible", since there are more unknowns than pixels. Some smaller factors are also accepted for a true larger one (for example 1.2 when the truth is 1.5), so take the largest accepted factor (Sec. IV-A).

**Exact JPEG reconstruction** (1,338 photos of 512x384, [Fig. 4.6 and Sec. 4.6](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf)): blocks recovered exactly 98.0% at QF 40, 96.2% at QF 75, 94.2% at QF 88, 67.9% at QF 90. Pixels at 0 or 255 hurt. 30 seconds to 30 minutes per image on a 2 GHz CPU.

**Cost**
- Kirchner 2008: 0.1 s per 512x512 picture versus 6-53 s for the older iterative method ([appendix](https://web.archive.org/web/20170706063020/http://ws.binghamton.edu/kirchner/papers/2008_MMSec.pdf)).
- Eigenvalue method: 0.0066 s per 32x32 block in MATLAB ([Sec. V-A](https://web.archive.org/web/20240424044017/https://gpsc.uvigo.es/sites/default/files/publications/TIFS17_resampling.pdf)).
- Bianchi and Piva give no timing. They call efficient estimation of the hidden parameters future work.

**Trained, comparison only:** the [2013 SVM paper](https://inria.hal.science/hal-01492837v1/file/978-3-642-40779-6_9_Chapter.pdf) targets resized double JPEG. More networks appeared in 2020-2024. None was found that covers large factors on graphics.

### Inferences
- **False alarms multiply with the search.** Every extra factor, filter and offset is another chance to pass by luck. Published thresholds cover their own candidate lists only. Either multiply an "expected false alarms" value (as in the IPOL step estimator) by the number of candidates tried, or fix factor and filter from the enlargement evidence first and run the JPEG test once.
- Few blocks: 1000 px enlarged from 100 px leaves about 12 x 12 = 144 blocks. The 2012 score uses only one number per block, so it may be weak there. Use several low AC frequencies too.

### Gaps
- Above 3x: only the synthetic 5x test. At 10x: nothing.
- Graphics, text, screenshots, pixel art: nothing.
- Figures from the 2018-2026 paywalled papers remain unread, including whether they used other factors.

---

## 3. How well can the small picture be recovered?

### Takeaway
With the right filter and no other processing, an enlargement can be undone almost perfectly, and **more** precisely at larger factors. A wrong filter changes contrast by a few percent in coarse detail and by 10-60% in fine detail. I found no published use of "the recovered pixels are whole numbers" as proof.

### Cited Findings
- The [JET guide](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/common/descaling/theory): ordinary enlarging is linear "when ignoring rounding and clipping", so with known parameters it can be undone by solving linear equations. For a perfectly descalable clip the re-enlarged result should match exactly; in practice small differences remain from quantisation and compression.
- It lists what must be right: size (possibly fractional), pixel-centre convention, filter, edge handling, shift, processing afterwards, colour space, order of the two passes when clipping occurs. It says finding the filter is often the hardest part.
- Wrong filter: the error curve still tends to spike at the right size. Signs of a wrong undo are higher-order halos or fuzzy lines in the small picture, **even when the re-enlarged picture matches closely** (same guide, "Evaluating Descales").
- Clipping: values cut off at the range limit "give wrong information"; a [descale proposal](https://github.com/Irrational-Encoding-Wizardry/descale/issues/11) adds a mask to ignore such pixels. The [solver](https://github.com/Irrational-Encoding-Wizardry/descale) itself is plain least squares.
- The 2013 interval paper recovers both the small signal and the filter. Filter error falls as the factor grows (tested to 3x), because larger factors are more redundant ([Fig. 3](https://web.archive.org/web/20210511222649/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_dvazquez_pcomesan_fperez.pdf)).
- In the 2012 bilinear case with corner-aligned sampling, some original samples are directly visible in the enlarged signal ([Sec. II](https://web.archive.org/web/20200321114210/http://gpsc.uvigo.es/sites/default/files/publications/wifs2012_dvazquez_pcomesan.pdf)).
- Real resizers differ:
  - Pillow writes an intermediate image between its two passes and rounds each pass to 8 bits for 8-bit pictures. Its anti-aliasing stretch is applied only when shrinking ([Resample.c](https://github.com/python-pillow/Pillow/blob/main/src/libImaging/Resample.c)).
  - OpenCV uses 11-bit weights for 8-bit pictures and a cubic with a = -0.75, not the more common -0.5 ([resize.cpp](https://github.com/opencv/opencv/blob/4.x/modules/imgproc/src/resize.cpp)).
- Filtering after JPEG does not destroy the lattice: the peaks move to a **scaled** multiple of the step, spread out by neighbouring coefficients. That is how [Conotter et al. 2013](https://web.archive.org/web/20241121090408/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_jpeg.pdf) read step and filter together (their final classifier is trained).

### Inferences: my arithmetic, not published, not tested on pictures
Assumptions: whole-number factor, centre-aligned, right filter, one rounding to 8 bits, rounding errors independent, no clipping. Typical error of a recovered small pixel in grey levels:

| Filter | 2x | 3x | 4x | 10x |
|---|---|---|---|---|
| Bilinear | 0.29 | 0.15 | 0.13 | **0.05** |
| Catmull-Rom (b=0, c=0.5) | 0.19 | 0.13 | 0.09 | **0.04** |
| Mitchell | 0.26 | 0.17 | 0.13 | **0.05** |
| Lanczos-3 | 0.17 | 0.11 | 0.09 | **0.03** |
| B-spline | 0.73 | 0.48 | 0.36 | **0.14** |

- A pixel rounds to the right integer if the error stays under 0.5. At 10x that is about 10 times the typical error for bilinear and 3.5 times for B-spline. So **exact recovery is plausible at 10x, frequent but imperfect at 3-4x, and unreliable at 2x** without using constraints.
- Independence fails in smooth, nearly flat areas, where rounding errors line up. Test those with intervals, not averages.
- **"Lands on whole numbers" is a natural extra proof** and needs no photo statistics: with the wrong size, filter or shift, recovered values fall anywhere between integers. It proves *enlarged from an 8-bit picture*, not *JPEG*. Flat areas pass trivially, so count only pixels beside changes.
- After that the JPEG test runs on the true decoded pixels, as if the small JPG had been opened directly. The high detection rates in the earlier notes should then apply, given enough non-flat blocks.

*Wrong filter.* Contrast of the recovered picture at DCT frequencies 1 to 7 along one axis, factor 10 (1.00 = correct):

| Really used -> undone with | 1 | 2 | 3 | 5 | 7 |
|---|---|---|---|---|---|
| Bilinear -> Catmull-Rom | 0.99 | 0.95 | 0.91 | 0.83 | 0.82 |
| Catmull-Rom -> Bilinear | 1.01 | 1.05 | 1.10 | 1.19 | 1.21 |
| Catmull-Rom -> Lanczos-3 | 1.00 | 0.99 | 0.97 | 0.89 | 0.94 |
| Lanczos-3 -> Catmull-Rom | 1.00 | 1.01 | 1.03 | 1.11 | 1.05 |
| Mitchell -> Bilinear | 1.00 | 1.02 | 1.03 | 1.03 | 0.96 |
| B-spline -> Bilinear | 0.99 | 0.95 | 0.89 | 0.69 | 0.45 |

- Averages and the lowest frequencies survive a wrong filter. This may be why the 2012 method works with DC values and a plain bicubic undo. The step still shows for small multiples; higher frequencies smear.
- A wrong filter also mixes neighbouring blocks, which this table does not show.
- **Plain shrinking is not an undo.** Averaging 10x10 blocks of a bilinear 10x enlargement keeps roughly 98% of the contrast at frequency 1 but only about 75% at frequency 4 (75% centre pixel plus 12.5% from each neighbour). Good enough to show lost resolution, poor for steps.
- Few filters are in common use, so trying about 8 filters x 2-3 alignments x 2-3 edge rules on a small textured patch is cheap. The re-enlarged error should drop to rounding level (about 0.3) for the right one.

### Gaps
- No published recovery error in grey levels by factor and filter was found, and nothing from the descale community that measures 8-bit rounding.
- The effect of double rounding, dithering, gamma-correct resizing or sharpening afterwards was not found measured. Any of them can break exact recovery.
- Not checked: how Windows Paint, Photoshop, GIMP or browsers align and round.

---

## 4. Which orders are recoverable?

### Takeaway
Enlarging after JPEG keeps the evidence. Shrinking after JPEG destroys part of it for good. Enlarging before JPEG is a different, easier JPEG question and a harder enlargement question.

### Cited Findings
- **JPEG then enlarge:** best case. In theory fully reversible for factors above 1 with an ideal filter ([Bianchi and Piva, Sec. II](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf)). Found more easily than shrinking in both [2009](https://web.archive.org/web/20210120165032/http://ws.binghamton.edu/kirchner/papers/2009_WIFS.pdf) and 2012 tests.
- **JPEG then shrink:**
  - 2012 method, last QF 90: 63-71% at 0.6-0.9x with known factor, only 13-20% when guessed.
  - Kirchner and Gloe needed a first QF below 50 to match their no-JPEG baseline. They call shrinking "the most problematic type" (Sec. 5.2, 6).
  - The interval test can never exclude a shrink (2013, Sec. IV-A).
  - [Liu et al. 2020](https://doi.org/10.1109/TCSVT.2019.2893353) [abstract]: old blocks cause false peaks when shrinking; they add a histogram of distances between extrema of the difference image. Still "a considerable challenge".
- **Enlarge then JPEG:** the final 8x8 grid is intact, so ordinary JPEG tests apply. Finding the enlargement is what fails: "all detectors" in the 2017 comparison reacted to the JPEG quality instead of the enlargement when only the second set had been compressed ([Sec. VI-B](https://web.archive.org/web/20240424044017/https://gpsc.uvigo.es/sites/default/files/publications/TIFS17_resampling.pdf)).
- **Shrinking a never-compressed photo, saved without loss:** the 2017 paper finds it with an older predictor-based detector in nearly 100% of cases at 0.6-0.95x and almost never at 0.5x (512x512, ImageMagick with anti-aliasing, 1% FPR, read from [Fig. 11](https://web.archive.org/web/20240424044017/https://gpsc.uvigo.es/sites/default/files/publications/TIFS17_resampling.pdf)). **Conflict:** the earlier notes quote only 24.5-41% at 0.6-0.75x with anti-aliasing for a different method and data set. No JPEG step was involved in either.
- **Several resizes:** if the overall factor is above 1, the 2017 detector behaves as for one enlargement by the product; extra rounding matters little (Sec. VI-A).

### Inferences

| Order, saved without loss at the end | Resize proven? | JPEG proven? | Quality readable? |
|---|---|---|---|
| Small JPG, enlarged 3-10x smoothly | Yes, strongly | Likely, after an exact undo | Likely, low frequencies first |
| JPG, enlarged 1.1-2x | Yes | Often, factor and filter must be right | Often |
| JPG, shrunk to 0.6-0.9x | Sometimes (published results conflict) | Sometimes, coarse frequencies only | Uncertain |
| JPG, shrunk to 0.5x or less | Weak alone | Rarely; mostly "cannot tell" | No |
| Enlarged, then JPG | Hard below about QF 90 | Yes, on the final grid | Yes |
| Shrunk, JPG, enlarged (our case) | Enlargement yes; the first shrink only by comparing with the other copy | As row 1 | As row 1 |

- Crops after enlarging shift the small grid by a fraction of a small pixel (3 px at 10x = 0.3). The offset must be searched as a fraction, not only as 0-7.

### Gaps
- No tests of shrinking beyond 0.5x after JPEG were found.

---

## 5. With the better copy at hand: simulate the chain and compare

### Takeaway
The idea has published relatives but no complete published version. Image family-tree work compresses A with B's table and compares, but only for resizes of 90-110%. For our case I expect simulation to be the strongest evidence, and an exact undo removes most of the search.

### Cited Findings
- **Nearest published version:** Dias et al. (in both earlier notes): align A to B, match colours, compress A with B's quantisation table, compare. Limits: 90-110% resizing, table taken from B's file header. A BMP has no header, so the table must be estimated first. [Paper](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- **Search over inverted steps:** the 2012 method is "undo each candidate and score it". The same group did a JPEG, contrast stretch, JPEG chain, estimating stretch and first QF ([Ferrara et al. 2013](https://doi.org/10.1109/MMSP.2013.6659278), abstract only).
- **JPEG then filter:** Conotter et al. 2013 jointly name filter and QF on 600 photos using a trained classifier: 89.4% average for QF alone over QF 40-90 ([Table III](https://web.archive.org/web/20241121090408/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_jpeg.pdf)). Comparison only.
- **Exact replay:** Lewis and Kuhn test each candidate block by decoding it and comparing with the observed pixels. That is "simulate and compare" at pixel level, 94-98% of blocks up to QF 88 ([Sec. 4.6](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf)). It needs the exact decoder. The authors suggest trying several decoders to learn which one was used.
- **Same picture, different size, both JPEG:** [Iida and Kiya 2018](https://arxiv.org/abs/1809.00305) predict the small copy's block averages from the large copy's and compare signs. It answers "same source?", not "which is better".
- **Social networks:** known steps are resize above a size limit and re-save at about QF 71-85 (as cited in [Iida and Kiya](https://arxiv.org/abs/1809.00305), Sec. II-B, V-B). A [2023 paper](https://arxiv.org/abs/2310.12708), citing Sun et al., lists Facebook's steps as format conversion, optional resizing, enhancement filtering and JPEG (seen in search excerpts only). Sun et al. itself was not found.
- **Theory of operator chains:** [Comesana 2012](https://web.archive.org/web/20210507112417/https://gpsc.uvigo.es/sites/default/files/publications/wifs12_distinguishability.pdf) proposes measures of how distinguishable two chains are, without a ready detector [abstract read].

### Inferences: suggested procedure (untested design)
Let A be the better copy, B the suspect.
1. From B alone: find factor and filter by the round trip; undo exactly; check that recovered pixels near edges land on whole numbers. Result: small picture S.
2. From S: test for a JPEG past and read the low-frequency steps.
3. From A: shrink to the size of S with a few common filters, compress with those steps, decode. Compare with S **in units of steps**: what share of quantised coefficients is identical? This measure is hardly affected by flat areas if zero-valued coefficients are left out.
4. Enlarge the simulated S with the filter from step 1 and compare with B. Differences near rounding level mean the whole history is explained.
5. Control: try to make A from B the same way. It must fail. If both directions work, the copies are equivalent; if neither works, say "unknown".

- Because steps 1-2 fix the last two operations, only the shrink filter remains to be searched, instead of filter x quality x filter together.
- Do not demand a perfect match. Encoder, colour halving, decoder and shrink filter may differ, and A may itself not be the direct parent. Look for a clear **minimum** at one setting and a large gap between the directions.
- Compare against a fair alternative: "A shrunk and enlarged, no JPEG". If adding JPEG lowers the leftover sharply, that is evidence for JPEG specifically.
- For choosing the better copy, steps 1 and 5 are enough. The JPEG proof adds explanation, not a different winner.

### Gaps
- No published accuracy for a full "shrink, JPEG, enlarge" simulation against a better copy.
- No published error rates for deciding direction when the resize is larger than 10%.

---

## 6. What changes compared with the earlier notes

### Takeaway
Two earlier "untested" points now have partial evidence, and one open paper has been identified.

### Cited Findings
- Earlier: "with bilinear or bicubic they come back only approximately ... whether the coefficient tests survive is untested in anything I read." Now: they do survive, at 0.6-1.4x with bicubic, at the rates in section 2 ([Bianchi and Piva 2012](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf)).
- Earlier: accuracy of the 2012 method "deliberately not quoted". Now quoted from the full text.
- Earlier forensic tests reached about 3x. One goes to 5x, on synthetic one-dimensional signals ([2012](https://web.archive.org/web/20200321114210/http://gpsc.uvigo.es/sites/default/files/publications/wifs2012_dvazquez_pcomesan.pdf)).

### Inferences
- "Approximately" is too pessimistic at 10x **if the exact filter is found and nothing else was done**: my arithmetic suggests exact integers. This is the first thing to test on real files.

**Worth testing first, once code is allowed**
1. Recovery of integer pixels at 2, 3, 4 and 10x for common programs and filters, including Pillow's double rounding.
2. How often a wrong size or filter passes the whole-number check on graphics, text and photos.
3. JPEG test on the recovered small picture at 12 x 12, 25 x 25 and 64 x 64 blocks, at QF 50-95.
4. Negatives missing from the literature: small PNG enlarged 10x without any JPEG, and clean vector art.
5. The two-way simulation in section 5.

### Gaps
- Paywalled and most worth obtaining, in order: Niu and Chen 2026; Luo et al. 2021; IEEE Trans. Cybernetics 2021 (author copy at the [University of Macau](https://www.fst.um.edu.mo/personal/wp-content/uploads/2023/05/RobustEstimation.pdf) exists, but the server returned an error on every attempt); Zhang et al. 2024.
- The small calculation behind the two arithmetic tables in section 3 used filter formulas only, no pictures. It was run in a temporary folder and is not part of the project.
