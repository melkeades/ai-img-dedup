# Telling how much real resolution an image holds (enlargement detection), deterministic methods only

Research date: 2026-12-26. Nothing was run on images; all numbers are from the cited papers or from reading source code. "Inferences" are mine and untested. Items marked **[abstract only]** were not readable in full.

Reading guide for the numbers: "detection at 1% FPR" = share of enlarged images caught when the threshold is set so that 1% of untouched images are wrongly flagged.

**Summary for the engineer**
1. No published test found covers the motivating case (flat vector graphic, 10x enlargement, JPEG in the middle). Forensic papers test camera photos and factors of about 0.5x to 3x.
2. Periodicity detectors (Gallagher, Mahdian/Saic, Popescu/Farid, Li et al. 2026) answer "was it resized?", not "which copy has more detail?". Most give an ambiguous factor. One of them explicitly ignores factors above 9.
3. Methods that measure where real detail stops (round trip, inverse kernel, spectral cutoff) fit "pick the best copy" better, but alone they confuse a soft original or a sparse graphic with an enlarged one.
4. Having two aligned copies removes most of that confusion. The closest published work is image phylogeny (which copy was made from which), which compares both directions A->B and B->A. It was only tested with resizing of 90-110%.
5. No single-image method read here separates an AI upscale from a real original.

---

## How exactly do these methods work?

### Takeaway
There are two families. One looks for periodic traces that interpolation leaves; the other finds the frequency or size beyond which nothing real is present. Only the second directly measures "real resolution".

### Cited Findings

**A. Inverse kernel, then enlarge again (descale / getnative / GetFnative)**
- Enlarging is written as `A x = b` (A = resize matrix, x = small original, b = enlarged). It is solved by least squares: `A'A x = A'b`, where `A'A` is banded and symmetric, by LDLT decomposition. — [descale README, "How does this work?"](https://github.com/Irrational-Encoding-Wizardry/descale)
- getnative steps, read in code: convert to 32-bit float luma; for every candidate height, descale with one chosen kernel and enlarge back with the same kernel; per pixel take `|x-y|` and set it to 0 if `<= 0.015`; crop 5 px per side; average over the frame. — [getnative/app.py, `run()`](https://github.com/Infiziert90/getnative/blob/master/getnative/app.py)
- Decision rule: `ratio[i] = error[i-1]/error[i]`. Keep up to 5 ratios where `ratio-1 > 0.33*(max_ratio-1)`, not within 20 steps of each other. It is a relative rule. — [getnative/app.py, `analyze_results()`](https://github.com/Infiziert90/getnative/blob/master/getnative/app.py)
- Defaults: bicubic b=c=1/3, heights 500 to 1000 only. README example: at the true size (873p) error is 0.0000011579 versus about 0.00004-0.00006 for neighbours, a ratio of 51.54. — [getnative README](https://github.com/Infiziert90/getnative)
- GetFnative does the same for fractional sizes and cropped sources: Bicubic b=0 c=0.5, step 0.25, threshold 0.015, crop 10 px, optional linear light. — [GetFnative getfnative.py](https://github.com/YomikoR/GetFnative)
- The error curve empirically spikes near the correct size even when the wrong kernel is used. — [JET encoding guide, "Source Dimensions"](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/common/descaling/theory)

**B. resdet (sign flips in the DCT)**
- Principle: classic enlargement shows up as an odd (sign-inverted) mirror of the spectrum plus a low-pass filter. In the DCT the mirror point falls exactly at the original size. — [resdet README, "How?"](https://github.com/0x09/resdet)
- Default "sign" method, read in code: 2D DCT-II of the image; for each candidate column x, over all rows and i = 1..12, count how often `sign(F[x-i]) != sign(F[x+i])`; divide by the number of comparisons. Repeat for rows. Report every x with score >= threshold. — [resdet lib/methods.c, lib/transform/fftw.c](https://github.com/0x09/resdet/blob/master/lib/methods.c)
- Real thresholds: sign 0.55, magnitude 0.40, original 0.64, zero-crossing 0.50; range = 12 (1 for zero-crossing). — [lib/methods.c](https://github.com/0x09/resdet/blob/master/lib/methods.c), [lib/resdet_internal.h](https://github.com/0x09/resdet/blob/master/lib/resdet_internal.h)
- Width and height are analysed independently; nothing checks that they agree on a factor. — [lib/analysis.c](https://github.com/0x09/resdet/blob/master/lib/analysis.c)
- Its author says it was born from an unpublished image deduplication framework, to find whether duplicates were scaled versions of each other. — [resdet README, "Source?"](https://github.com/0x09/resdet)
- A Google patent describes the same idea: count zero crossings per column over all rows of a transformed image, optionally weighted by mirrored magnitude and opposite sign. — [US10382516B2](https://patents.google.com/patent/US10382516B2/en)

**C. Second-derivative periodicity (Gallagher 2005)**
- Steps: per row `s(i,j) = 2p(i,j) - p(i,j+1) - p(i,j-1)` -> average `|s|` over all rows -> DFT of that 1D trace -> a peak is a local maximum more than **T = 10** times the local average -> factor from peak position. — [Gallagher 2005, sec. 3 and 3.4](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)
- (The paper prints the derivative with an inconsistent sign in sec. 3.1; its eq. 5 confirms the form above.)
- Lowest frequencies are ignored, which **limits the detectable factor to a maximum of 9**. — [same, sec. 3.4](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)
- A peak maps to two factors, one above and one below 2 (e.g. 1.5 and 3.0 look the same). — [same, sec. 3.4](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)

**D. Mahdian and Saic (2008)**
- Steps: second derivative with `[1,-2,1]`; project its magnitude along 180 angles (Radon transform); autocovariance of each projection; first-order derivative filter; FFT; flag peaks "n times" above the local average. Works on a chosen block and also covers rotation and skew. — [Mahdian & Saic, companion paper 2008, sec. 5](https://library.utia.cas.cz/separaty/2008/ZOI/saic-detection%20of%20resampling%20supplemented%20with%20noise%20inconsistencies%20analysis%20for%20image%20forensics.pdf)

**E. Linear predictor / probability map (Popescu & Farid 2005; Kirchner 2008)**
- An EM algorithm jointly estimates neighbour weights and each pixel's probability of being a linear mix of its neighbours. This map becomes periodic after resizing. Settings: neighbourhood N=2 (5x5), sigma0 = 0.0075, 3x3 smoothing. — [Popescu & Farid 2005, sec. III](https://farid.berkeley.edu/downloads/publications/sp05.pdf)
- The map's Fourier transform is compared by brute force with 160 synthetic maps for enlargements of 1-100% and 160 for reductions of 1-50%. The threshold is empirical, set for under 1% FPR. — [same, sec. III-A](https://farid.berkeley.edu/downloads/publications/sp05.pdf)
- The factor is not unique: 3/4 and 5/4 give indistinguishable patterns. — [same, sec. II-B](https://farid.berkeley.edu/downloads/publications/sp05.pdf)
- Kirchner replaces EM with a fixed predictor, derives the expected peak positions, and reports a detector "orders of magnitudes faster" and "comparably reliable". **[abstract only]** — [Kirchner 2008](https://doi.org/10.1145/1411328.1411333)

**F. Spectral cutoff / energy fall-off**
- Netflix procedure: DFT of luma -> normalised log magnitude, averaged over a scene -> project to 1D along rows and columns -> cumulative curve -> fit a two-segment line. The knee is the candidate size. Fit quality = one-segment area / two-segment area. Then compare energy density inside the knee rectangle with outside. Below either threshold the frame is called native. The patent calls the thresholds tunable and gives no values. — [US9824278B2, description](https://patents.google.com/patent/US9824278B2/en)
- IMAX procedure: mean absolute DCT per row/column, plus its first and second derivatives, combined in a weighted score with bonuses for common sizes and penalties for changed aspect ratio. Threshold "determined empirically". — [US12143563B2, description](https://patents.google.com/patent/US12143563B2/en)
- The encoding community uses the same simple form: 1D DCT per row, sum absolute values, look for a spike at the source size. — [JET guide](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/common/descaling/theory)

**G. SVD and random-matrix methods (Vazquez-Padin et al.)**
- SVD: take an N x N block. An image enlarged by factor xi has only about N/xi significant singular values; the rest fall to rounding noise. The score is the log of the singular value at index about r/1.05 (r = values above 2^-52). Low score = enlarged. — [EUSIPCO 2015, sec. 2-3, eq. 4](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2015/papers/1570097585.pdf)
- Random matrix: use thin N x K slices of the block and compare the smallest eigenvalue with the rounding-noise bound. "Enlarged" if `kappa < sigma_W^2 (1+sqrt(K/N))^2` with `sigma_W^2 = step^2/12`. **The threshold is theoretical, not trained.** Pseudocode is given. Tested with N=32, K=9. — [arXiv 1704.05773, sec. 2, Alg. 1-2](https://arxiv.org/pdf/1704.05773)

**H. Newest strong method: spectral correlation with false-alarm control (Li et al., preprint 2025, IEEE TPAMI 2026)**
- Resizing from M to N samples copies and folds the spectrum, so spectrum patches M (mod N) apart become correlated. — [preprint, sec. II-III](https://doi.org/10.36227/techrxiv.174235422.29936668/v1); [TPAMI record](https://doi.org/10.1109/TPAMI.2026.3721972)
- Steps: (1) remove content with a rank transform (PNG) or total-variation denoiser (JPEG); (2) DFT; (3) for every distance d, correlate patches d apart; (4) count patches where d is the local maximum; (5) binomial tail gives the expected number of false alarms, `NFA(d) = (N-2r-1) * B(k(d), #patches, 1/(2r+1))`; (6) for JPEG drop multiples of N/8; (7) require width and height to agree. — [same, sec. III, eq. 20-23](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- It cannot recover the original size M uniquely, because `d = +-M mod N`. — [same, sec. V](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)

**I. Sharpness and "effective resolution" measures**
- Blur effect (Crete 2007, as implemented): blur again with an 11-px box; compare Sobel gradients before and after; `B = |sum(S) - sum(max(0, S - S_blur))| / sum(S)`; take the worst axis. 0 = sharp, 1 = blurred. It saturates once blur approaches the 11-px filter. — [scikit-image 0.25.2 source](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/measure/_blur_effect.py)
- Decorrelation analysis (microscopy): correlate the image with a phase-only, low-passed copy of itself while moving the cutoff; the highest-frequency local maximum over several high-pass strengths is the resolution. — [Communications Biology 2021, methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC8113488); original [Nature Methods 2019](https://doi.org/10.1038/s41592-019-0515-7)
- Its authors warn that prior up- or down-sampling should be avoided, and that Fourier filtering, thresholding, background subtraction and bit-depth changes mislead it. — [Nature Methods supplement, sec. 10](https://infoscience.epfl.ch/record/269762/files/Supplementary%20Materials%20-%20Parameter-free%20resolution%20estimation%20based%20on%20decorrelation%20analysis.pdf)

**J. Other recent work found (2023-2026)**
- 2024: a detector using the Fourier spectrum of the autocorrelation matrix, claimed to remove the factor ambiguity. **[abstract only]** — [ICCBDA 2024](https://doi.org/10.1109/icccbda61447.2024.10569570)
- 2026: GetNative-VF, a native-code rewrite of getnative with CPU SIMD, CUDA, Vulkan and Metal. Same 0.015 threshold. — [GetNative-VF](https://github.com/MysteryDove/GetNative-VF)

### Inferences
- **Plain shrink-and-enlarge round trip** is method A with an ordinary shrink filter in place of the matrix inverse. It leaves a non-zero error even on a truly enlarged image, but needs no exact kernel, offset or edge rule. For a copy that went through other processing, that tolerance may matter more than precision. I found no paper validating the plain form.
- getnative always prints a "best guess", even for a native image, because its rule is only relative. It needs an added absolute test to become a yes/no detector.
- The 0.015 threshold is about 3.8 of 255 grey levels, so ordinary JPEG noise is mostly ignored.
- For an exact 10x enlargement, resdet should fire at odd multiples of the original size (200, 600, 1000... for 2000 px) because of DCT symmetry. The smallest consistent width/height pair would be the answer, not necessarily the top score.

### Gaps
- Kirchner 2008, the main Mahdian/Saic TIFS paper and the main Vazquez-Padin TIFS 2017 paper were paywalled or blocked. I read a companion paper, a technical report and abstracts instead.
- I could not read the final TPAMI version of Li et al., only the March 2025 preprint and the code. Numbers may differ.

---

## What accuracy, false positive rate, speed and image sizes were reported, on what data?

### Takeaway
On clean PNG photos the 2026 spectral-correlation method is far ahead (about 99% at 1% FPR). All methods lose heavily once JPEG is applied after resizing. Tools popular with encoders (resdet, getnative) publish no accuracy figures.

### Cited Findings

**Best like-for-like comparison.** 1000 Raise-1k camera photos, first halved to remove camera traces, resized with bicubic, cropped to 600x600, all thresholds set at 1% FPR. — [Li et al., Table III](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)

| Detection % | PNG 1.1x | PNG 1.2x | PNG 1.5x | PNG avg 0.6-1.6x | JPEG 95 avg | JPEG 90 avg |
|---|---|---|---|---|---|---|
| Mahdian/Saic | 62.5 | 90.8 | 93.3 | 58.5 | 53.9 | 44.3 |
| Gallagher | 68.0 | 93.1 | 96.0 | 65.4 | 62.4 | 47.5 |
| Popescu/Farid | 16.8 | 97.5 | 98.7 | 69.2 | 1.9 | 0.2 |
| Li et al., both axes checked | 100.0 | 99.9 | 100.0 | 99.8 | 91.7 | 76.9 |

- JPEG here is applied **after** resizing. Factors 0.8 and 1.6 are left out of the JPEG columns because their peaks coincide with JPEG's. — [same, Table III caption](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- At JPEG quality 80 the 2026 method falls to roughly 40% with the cross-check and 20-25% without; at 50-60 it is near zero (read off a chart). — [same, Fig. 17](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- Enlargements from 1.1x to 2.0x were caught at almost 100% even at 300x300 (PNG). — [same, Fig. 18](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- It also beat a trained network (ConstNet) at every factor on 256x256 PNG: 79.2% on random factors versus 44.8% and 40.6% for its two trained versions. — [same, Table IV](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- Cost is O(L^3) for an L x L image, which the authors call a drawback. They suggest using a fast method to propose candidate distances first. — [same, sec. V](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)

**Original papers' own claims**
- Gallagher: 114 photos from one Kodak camera (1544x2080, highest JPEG quality, digital zoom 1.1-3.0x). All 13 unzoomed were correct, 85 factors exact, 16 ambiguous between 1.5 and 3.0. The camera's list of possible zooms was used to resolve ambiguity. — [Gallagher 2005, sec. 5](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)
- Popescu/Farid: 200 greyscale 512x512 TIFFs, 50 per data point, FPR under 1%. "Nearly perfect" above 1% enlargement on TIFF; steep fall at JPEG 97; near chance at JPEG 90. — [Popescu & Farid, sec. III-A](https://farid.berkeley.edu/downloads/publications/sp05.pdf)
- **Conflict:** that "nearly perfect above 1%" claim does not match the 16.8% at 1.1x measured by Li et al. on other data. The implementations and data differ, and I could not determine the cause. — [Popescu & Farid](https://farid.berkeley.edu/downloads/publications/sp05.pdf); contradicted by [Li et al., Table III](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- Mahdian/Saic: 40 images, 512x512, bicubic. TIFF: 35% at 1.01x, 90% at 1.03x, 100% from 1.05x to 2.10x. With noise at 20 dB: 7-30%. No false positive rate is given. — [companion paper, Table 1](https://library.utia.cas.cz/separaty/2008/ZOI/saic-detection%20of%20resampling%20supplemented%20with%20noise%20inconsistencies%20analysis%20for%20image%20forensics.pdf)
- SVD: 1317 uncompressed Nikon photos, one 32x32 block each, 1.05-2x. Weak at 1.05-1.2x and with Catmull-Rom or Lanczos. With 128x128 blocks, AUC >= 0.998 from 1.1x up. — [EUSIPCO 2015, sec. 4](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2015/papers/1570097585.pdf)
- Random matrix: same photos and block size; 1.21% false alarms with the fixed theoretical threshold; clearly better than SVD at 1.05-1.2x. No JPEG test in the report I read. — [arXiv 1704.05773, sec. 2, Fig. 6](https://arxiv.org/pdf/1704.05773)

**Sharpness scores used as an enlargement test.** 10,824 images at 3840x2160, half enlarged by FFmpeg (bicubic, fast bilinear, Lanczos), laptop i5. Accuracy is at the best possible threshold for each score, so it is optimistic. — [Shah et al. 2021, Table 2](https://ece.uwaterloo.ca/~z70wang/publications/icassp21_realFake4K.pdf)

| Score | Accuracy | Seconds per image |
|---|---|---|
| SPARISH (sparse representation) | 90.66% | 281 |
| HVS-MaxPol-1 | 85.34% | 0.52 |
| MLV (maximum local variation) | 81.38% | 2.27 |
| GPC (Fourier phase) | 80.83% | 78 |
| LPC (local phase coherence) | 74.60% | 29 |
| Trained network, for comparison | 99.91% | 0.75 |

- In an earlier study by the same group, simple edge statistics plus a trained SVM gave 79.7%, and Fourier statistics plus SVM 79.07%. — [Akundy & Wang 2020, sec. 3](https://ece.uwaterloo.ca/~z70wang/publications/iciar20_4K.pdf)

**Speed of native-size search**
- getnative README example: 500 candidate heights in 13.56 s. — [getnative README](https://github.com/Infiziert90/getnative)
- GetNative-VF claims about 3,600 candidates per second on an RTX 5080 (author's claim). — [GetNative-VF README](https://github.com/MysteryDove/GetNative-VF)

### Inferences
- The sharpness table is the best evidence that **a blind sharpness score is not enough**: even with the ideal threshold, fast scores misjudge about 15-25% of images.
- resdet should be cheap: one 2D DCT plus about 24 sign comparisons per pixel in total.

### Gaps
- No accuracy or false-positive figures were found for resdet, getnative, GetFnative or the patents.
- No published test above about 3x was found among the forensic papers read, and none on drawings, logos, screenshots or text.

---

## What breaks each method?

### Takeaway
JPEG or noise **after** enlarging is the main killer of periodicity methods. For flat graphics, the main risk is different: too little independent evidence, which can make a perfect original look enlarged.

### Cited Findings

**JPEG after enlarging**
- JPEG blocks alone create peaks at multiples of 1/8, so factors 8, 4, 8/3, 8/5, 4/3 and 8/7 become hard to detect. — [Gallagher 2005, sec. 4](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)
- resdet: moderate to heavy JPEG gives false positives at multiples of 1/8 of the size. The `-f` filter removes them but may also remove the correct answer; deblocking first helps somewhat. — [resdet README, "JPEG"](https://github.com/0x09/resdet)

**JPEG before enlarging (the motivating case)**
- Old JPEG blocks can *help*: Kirchner and Gloe show that blocking from the earlier compression raises detection in re-compressed images. **[abstract only]** — [WIFS 2009](https://doi.org/10.1109/wifs.2009.5386489)
- A student re-implementation of Li et al. found the same ordering effect: resize then JPEG leaves peaks at N/8 multiples; JPEG then 1.3x resize moves them elsewhere. Controlled cases only, not peer reviewed. — [project report, `rapport/`](https://github.com/ange-loisy/ai-image-resampling-detection)
- Bianchi and Piva estimate both the resize factor and the earlier JPEG quality: undo the resize for each candidate and check whether DCT values fall on a regular lattice. **[abstract only]** — [WIFS 2012](https://doi.org/10.1109/wifs.2012.6412637)
- A 2021 method derives five kinds of peak from JPEG-enlarge-JPEG, then picks the best candidate by inverse scaling in the block DCT domain. **[abstract only]** — [IEEE Trans. Cybernetics](https://doi.org/10.1109/tcyb.2021.3069999)

**Smooth or unusual kernels**
- Gallagher finds no peak for a long windowed sinc at 4x, nor for exactly 2x when sample phase is preserved. — [Gallagher 2005, sec. 6, Fig. 11 and 13](http://chenlab.ece.cornell.edu/people/Andy/publications/Andy_files/141_Gallagher_A.pdf)
- Li et al.: bilinear near 100%, bicubic similar, Lanczos lower but above 90% for enlargements, nearest-neighbour easy except close to 1x. — [Li et al., sec. IV-C, Fig. 12](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)

**Downscaling**
- With proper anti-aliasing the 2026 method drops to 24.5-41% at 0.6-0.75x. — [Li et al., Table VI](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- resdet's author knows of no reliable equivalent for downscaling. — [resdet README](https://github.com/0x09/resdet)

**Noise added afterwards**
- 20 dB noise cut Mahdian/Saic from 100% to 30% or less; the authors say this affects all periodicity detectors. — [companion paper, Table 1 and sec. 8](https://library.utia.cas.cz/separaty/2008/ZOI/saic-detection%20of%20resampling%20supplemented%20with%20noise%20inconsistencies%20analysis%20for%20image%20forensics.pdf)

**Repeating patterns**
- Repeated content (building pillars) caused strong false detections on one axis with every content filter tried. Requiring both axes to agree removed them. — [Li et al., Fig. 16](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)

**Flat areas**
- Even the trained 4K classifier fails mostly on images that are mainly flat, and had to skip flat patches. — [Shah et al. 2021, sec. 2-3](https://ece.uwaterloo.ca/~z70wang/publications/icassp21_realFake4K.pdf)
- SVD: saturated pixels create linear dependence that mimics enlargement, so special cases were added "heuristically". — [EUSIPCO 2015, sec. 2.1 and 3](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2015/papers/1570097585.pdf)

**Naturally soft photos**
- A blurred or low-detail image can have the same limited spectrum as an enlarged one. The spectrum estimates a factor only *if* you already know the image was enlarged. — [fresdet README, "Caveats"](https://github.com/Sagnac/fresdet)

**AI upscalers**
- resdet does not work on neural upscalers; the result is indistinguishable from a native image to it. — [resdet README, "Caveats"](https://github.com/0x09/resdet)
- Li et al.'s README claims suitability for AI interpolators, but I found no such test in the preprint. — [ird README](https://github.com/li-yanhao/ird)

**Inverse-kernel limits**
- Filtering after enlarging, overlays added at full size, crops (fractional sizes), edge handling, unknown kernel and colour space can each make a match fail. The guide says never to decide from graphs and error values alone. — [JET guide](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/common/descaling/theory)
- getnative cannot confirm that an image is native at its current size. — [Fansubbing guide](https://guideencodemoe-mkdocs.readthedocs.io/encoding/descaling/)

### Inferences

Expected behaviour (my judgement; "ok" does not mean measured):

| Condition | Periodicity (C, D, E, H) | resdet | Inverse kernel | Round trip / spectral cutoff |
|---|---|---|---|---|
| JPEG before enlarging | ok, often helped | ok | ok | ok |
| JPEG after, quality < 80 | fails | false hits at 1/8 | weaker | fairly robust at large factors |
| Factor 1.1-1.5x | best choice (H) | plausible | good if kernel known | weak |
| Factor 10x | outside all tests; C may miss | should work | works if range extended | easiest case |
| Soft photo | ok | ok | ok | wrongly "enlarged" |
| Flat graphic | risky | risky | usable at edges | usable at edges |
| Nearest neighbour | mostly ok | uncertain | needs its own kernel | **fails: edges stay sharp** |
| AI upscale | not reliable | fails | fails | fails |
| Noise added after | fails | weaker | weaker | fooled: noise looks like detail |

- **Why resdet's 0.55 is unsafe on flat graphics.** With 1400 independent rows, chance variation is about 0.004, so 0.55 is some 13 standard deviations out. But a picture made of a few rectangles has a nearly separable spectrum, so its rows carry almost the same signs. With about 10 truly independent rows the variation is about 0.046, and 0.55 is only 1.1 standard deviations. Across nearly 2000 candidate sizes, many false hits are then expected.
- **SVD-type methods are the worst fit for vector art.** Flat blocks are low rank by nature. In the SVD detector, a block with under 10% non-zero singular values gets score 0, on the low ("enlarged") side.
- **Nearest-neighbour enlargement needs a separate exact test**: look for constant pixel runs whose boundaries sit on one regular grid. Pixel art legitimately triggers it, so it should lower the "real size", not the quality.
- Measure only near edges, and report "not enough evidence" when there are few.

### Gaps
- No published failure rates for screenshots, text or vector art were found for any method.

---

## When two aligned copies are available, which methods become more reliable, and is there published work?

### Takeaway
Two copies turn "is this image soft?" into "does one copy contain detail the other lacks, and can one be produced from the other?" The nearest published field is image phylogeny. I found no paper that solves exactly "same pixel size, which copy holds more real resolution".

### Cited Findings
- **Image phylogeny** defines a directional difference `d(A,B) = min over T of |B - T(A)|`: how well A can be *transformed into* B. d(A,B) and d(B,A) differ, and that gives the direction. — [Dias, Goldenstein, Rocha 2013, sec. 3.1, eq. 1, Fig. 3](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- Procedure: match feature points (SURF) -> robust alignment (RANSAC) -> match colour mean and variance -> compress A with **B's own JPEG quantisation table** -> mean squared error. — [same, sec. 3.2](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- Results: the true original was found in 98.6-99.3% of 10-image families with the two better tree algorithms, and 90.9% with the weakest. Data: 50 UCID photos of 512x384, 125,000 generated families. — [same, sec. 5-6](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- **Limit:** resizing in that test was only 90-110%, combined with small colour changes, crops and JPEG. — [same, Table A.3](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- An earlier paper (2010) tests dependence between image pairs and builds a dependency graph, using a few controlled and web images. **[abstract only]** — [De Rosa et al.](https://flore.unifi.it/handle/2158/386585)
- **Fourier ring correlation** is the established two-image resolution measure in microscopy. **[abstract only]** — [Nieuwenhuizen et al. 2013](https://doi.org/10.1038/nmeth.2448)
- resdet was written for the duplicate setting but still analyses each image alone. — [resdet README](https://github.com/0x09/resdet)

### Inferences

**What improves with a pair**
- *Natural blur stops being a problem.* If the scene is soft, both copies are soft. Only a **difference** counts.
- *Kernel guessing matters less.* The blur linking A to B can be fitted directly from the pair.
- *Sharpness scores become usable as comparisons*, though noise, JPEG blocks, sharpening halos and AI detail still raise them falsely.

**Candidate procedure (untested design, built from the cited parts)**
1. Align the copies, match brightness and colour, and work on luma near edges.
2. Test both directions over a range of scales s: can `enlarge(shrink(A, s))` reproduce B, and can the same operation on B reproduce A?
3. For each copy, find the smallest s it survives (own round trip with an absolute error limit). That is its estimated real size.
4. Compare spectra by frequency band, by energy **and** by agreement between the copies. Where B has almost no energy and A has plenty, A holds more. Where both have energy but disagree, the extra content is noise, compression, sharpening or invented detail.
5. Decide only if steps 2-4 agree and width and height give similar factors. Otherwise say "unsure".
6. Optionally run resdet or Li et al. as supporting evidence of enlargement, not as the main decision.

**Applied to the motivating case**
- Shrinking the WebP to 10% and enlarging it should nearly reproduce the BMP (apart from JPEG damage). Nothing done to the BMP restores the WebP's edges. The asymmetry is large.
- The BMP should survive its own round trip at 10%; the WebP should not.
- File size and colour count point the wrong way: interpolation and JPEG *create* in-between colours.
- A further clue: 8-px JPEG blocks enlarged 10x become an 80-px grid. That grid in one copy only is strong evidence of JPEG followed by a 10x enlargement.

**What stays unsolved with a pair**
- Original versus AI upscale: both have high-frequency energy, and they disagree there. The pair shows *that* they differ, not which is genuine.
- An original versus a sharpened copy of it.
- Two copies that are both enlarged: the procedure ranks them, but neither is good.
- Fourier ring correlation assumes independent noise in the two images. Two copies of one file do not satisfy this, so its published thresholds should not be reused.

### Gaps
- No benchmark for "which of two copies has more real detail" was found.
- Full-reference quality metrics were outside this assignment.

---

## Is there usable open source code, and what thresholds does it really use?

### Takeaway
resdet is the most practical ready-made component (C, LGPL library). descale is a permissive reference for the inverse kernel. The strongest detector (Li et al.) is GPLv3 and depends on PyTorch. Every threshold below was read in the source.

### Cited Findings

| Project | Language / licence | Real settings | Last commit seen |
|---|---|---|---|
| [resdet](https://github.com/0x09/resdet) | C with Python and JS bindings; library LGPL 2.1, command-line tool MIT | sign 0.55, mag 0.40, orig 0.64, zerox 0.50, range 12 | Dec 2026 |
| [getnative](https://github.com/Infiziert90/getnative) | Python + VapourSynth; MIT | pixel 0.015, crop 5, heights 500-1000, peaks > 33% of best | Nov 2025 |
| [GetFnative](https://github.com/YomikoR/GetFnative) | Python + VapourSynth; LGPL 2.1 | pixel 0.015, crop 10, step 0.25; plot only, no decision | Apr 2024 |
| [descale](https://github.com/Irrational-Encoding-Wizardry/descale) | C plugin; MIT | none (solver only) | Apr 2023 |
| [GetNative-VF](https://github.com/MysteryDove/GetNative-VF) | C++ engine and desktop app; MIT | pixel 0.015 | Oct 2026 |
| [ird (Li et al.)](https://github.com/li-yanhao/ird) | Python + PyTorch, C++ denoiser to compile; **GPLv3** | log10 NFA: rank -5, TV -7, DCT -19, phase -12, none -17; window 10%, 20 neighbours | Oct 2026 |
| [fresdet](https://github.com/Sagnac/fresdet) | Julia; manual tool | none; user selects by eye | Oct 2024 |
| [video-fft](https://github.com/slhck/video-fft) | Python; MIT | none; its README says the score cannot be linked to a resolution | not checked |
| [scikit-image `blur_effect`](https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/measure/_blur_effect.py) | Python | box filter 11, no decision threshold | - |

- In `ird`, the thresholds follow the paper's 1% FPR calibration (Table VIII), not the theoretical "1 expected false alarm". Image content breaks the theory's assumption. — [ird detect_one_image.py](https://github.com/li-yanhao/ird/blob/main/detect_one_image.py); [Li et al., sec. IV-D](https://doi.org/10.36227/techrxiv.174235422.29936668/v1)
- `ird` differs from the preprint: it suppresses JPEG distances at multiples of N/16 (paper: N/8), and the command-line default checks the horizontal axis only. Its large-scale test scripts are labelled outdated. — [ird src/ird.py](https://github.com/li-yanhao/ird/blob/main/src/ird.py), [test/README](https://github.com/li-yanhao/ird/blob/main/test/README.md)
- Patent status as shown by Google Patents (which says this is not a legal conclusion): Netflix US9824278B2 active, expires 2035-12-11; IMAX US12143563B2 active, expires 2042-11-04; Google US10382516B2 expired for unpaid fees. — [Netflix](https://patents.google.com/patent/US9824278B2/en), [IMAX](https://patents.google.com/patent/US12143563B2/en), [Google](https://patents.google.com/patent/US10382516B2/en)

### Inferences
- Thresholds from these projects are not transferable to flat graphics: 0.015 was chosen for anime video, 0.55 has no published basis, and the NFA values were fitted on 600x600 photos.
- The round trip and band-by-band comparison need only a resize function and an FFT, so no third-party code or licence is required.
- Check the two active patents before copying the cumulative-curve knee fit (Netflix) or the DCT-derivative scoring (IMAX).

### Gaps
- No public code was found for the SVD or random-matrix methods, though the latter's pseudocode is complete.
- Any chosen thresholds need calibration on the app's own image types: vector art, screenshots, text, soft photos, 1.1-10x factors, JPEG before and after, nearest neighbour and AI upscales.
- I did not compile or run any of this code.
