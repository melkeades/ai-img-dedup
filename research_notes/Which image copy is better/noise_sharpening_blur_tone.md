# Telling real detail from noise, sharpening halos, denoising and blur, and originals from tone-edited copies, using two aligned copies (deterministic methods only)

Research date: 2026-12-26.

**How to read this file**
- "Cited Findings" are published facts. Each says where in the source it is. `[FULL]` = I read the paper text or code. `[ABSTRACT]` = only the abstract was reachable. `[SECOND-HAND]` = another paper's description of it.
- "Inferences" are my own reasoning or derivations. **None were tested on images.** No detection code was written or run.
- Notation: A and B are the two aligned copies. S_AA(f), S_BB(f) = power spectra averaged over blocks; S_AB(f) = cross-spectrum; coherence γ²(f) = |S_AB|² / (S_AA·S_BB). σ = noise standard deviation in 8-bit grey levels unless stated.

**The five results that matter most**
1. No single-image sharpness score separates "more detail" from "more ringing". The best noise-aware one (Zhu and Milanfar's Q) drops with noise, but its own later users say a high value means *either* a sharp image *or* ringing.
2. "Noise was added to B" and "A is a denoised B" cannot be separated in general. They become separable only when extra evidence exists (leftover coarse noise, signal leaking into the difference, a JPEG or level grid that one copy sits on). Conditions are listed below.
3. For sharpening versus blurring, the linear relation between the copies gives no direction either (the two are inverses). Direction needs overshoot at edges, clipping, or exact lossless arithmetic.
4. For tone edits, direction IS decidable in lossless files whenever levels were merged, clipped or stretched apart. A later JPEG save weakens or destroys this evidence.
5. The published "which copy came from which" work (image phylogeny) is a two-way fitting test, works well on mild tone, scale and JPEG changes, and **did not include noise, blur or sharpening** in the transformations I could verify.

---

## 1. Sharpening: detectors of unsharp masking, overshoot and ringing

### Takeaway
Overshoot beside edges is the only well-supported deterministic sign of sharpening. Simple threshold versions work on strong sharpening of uncompressed images, and are reported to fail on JPEG and to be sensitive to the sharpening settings. The stronger published detectors for weak sharpening are trained classifiers.

### Cited Findings

**What sharpening does**
- Unsharp masking is I' = I + λ·M, with mask M = I − I∗G (G a Gaussian with standard deviation σ); λ is strength. `[FULL]` — [Zhao, Song, Wu 2023, IJNS 25(1), Section 2, Eq. 1–3](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)

**Cao, Zhao, Ni 2009: histogram gradient aberration plus ringing**
- Measures the gradient of the grey histogram built from unsaturated luminance regions; ringing around step edges is a second clue for when the histogram clue is unavailable. `[ABSTRACT]` — [bibliography abstract, Cao 2009](https://micrological.appspot.com/static/cl/bibliography/abstract/Cao-2009aa.html)
- Reported accuracy up to 93.9 %, using a linear classifier (so not training-free); described as susceptible to anti-forensics. `[SECOND-HAND]` — [Al-Fehani and Al-Kuwari 2024 survey, image retouching part, pp. 12–13](https://arxiv.org/pdf/2402.02089)
- Works only for images with wide histograms, a limit the same authors found later. `[SECOND-HAND]` — [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)

**Cao, Zhao, Ni, Kot 2011: overshoot strength**
- Overshoot appears around side-planar edges (edges with a flat plateau on each side) of sharpened images; the detector measures it. `[ABSTRACT]` — [abstract record](https://data.zhenzhi.com/details/1/877910426)
- Published shape of the algorithm, as returned by search summaries of later papers and **not verified in the paper**: Canny edge map, pixel sequence across each edge point, keep side-planar sequences, compute an overshoot strength per sequence, average over the image, compare to a threshold. `[SECOND-HAND, search summary]` — [Semantic Scholar entry](https://www.semanticscholar.org/paper/Unsharp-Masking-Sharpening-Detection-via-Overshoot-Cao-Zhao/1e7d8d7ccc4aee9deab5abbd8921ed6ca39c36e7), [Springer 2016 follow-up](https://link.springer.com/article/10.1007/s11042-016-3938-5)
- "Cannot cope with JPEG compression" and is sensitive to changes in sharpening parameters. `[SECOND-HAND]` — [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)
- Described elsewhere as accurate even on small images. This conflicts in tone with the line above; the two are compatible only if "accurate" means uncompressed and strongly sharpened. `[SECOND-HAND]` — [2024 survey, pp. 12–13](https://arxiv.org/pdf/2402.02089)

**Coding of pixels perpendicular to edges (EPBC, EPTC and variants)**
- Edge perpendicular binary coding places a window perpendicular to each edge point and encodes the pixels in it. `[ABSTRACT]` — [Ding et al., IEEE SPL](https://doi.org/10.1109/lsp.2014.2359033); description `[SECOND-HAND]` in [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)
- EPBC fails on weakly sharpened images; the ternary version (EPTC) is better. `[SECOND-HAND]` — [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)
- EPTC: at least 95 % accuracy for weak and strong sharpening. `[SECOND-HAND]` — [2024 survey](https://arxiv.org/pdf/2402.02089)
- A Gray-code variant halves the number of codes and uses Otsu thresholds inside Canny. `[ABSTRACT]` — [EPGC 2016](https://doi.org/10.1109/icit.2016.7474851)

**Strength limits**
- On 64×64 crops, σ=1: a hand-designed DCT/co-occurrence method (trained classifier) reaches only 56.8 % at λ=0.1 and 62.6 % at λ=0.8 (50 % is guessing). A small CNN: 67.8 % and 82.5 %. A small transformer: 76.7 % and 90.9 %. `[FULL]` — [Zhao et al. 2023, Table 3](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf). Same paper says existing methods handle images above about 384×384 and strong sharpening on small ones.

**What breaks them**
- An anti-forensic method that removes the overshoot invalidates both Cao detectors. `[SECOND-HAND]` — [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf); [Lu et al. 2013 record](https://igi-global.com/article/anti-forensics-for-unsharp-masking-sharpening-in-digital-images/84136)
- Halo-limited sharpening exists in products, so sharpening without strong overshoot is realistic. `[ABSTRACT]` — [US patent 8687912, adaptive overshoot control](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8687912)
- Cameras use adaptive unsharp masks that amplify less where gradients are low, to avoid boosting noise. `[FULL]` — [Fry et al. 2019, section on MTF](https://arxiv.org/pdf/1907.08924)

**Is sharpened always worse?**
- 2026 study, 28 participants: viewers on average preferred a *slightly* sharpened version over the reference; images already rich in edges needed less. `[FULL]` — [Aurangabadkar et al. 2026, Section V-A, Fig. 2](https://arxiv.org/pdf/2608.13989)

### Inferences
- **A pairwise overshoot test avoids the main weakness of the one-image detector (choosing a threshold).** At the same edge location in both copies: sample a profile perpendicular to the edge; take plateau levels P_lo and P_hi from the *less* sharp copy far from the edge; overshoot = max(0, max(profile) − P_hi) / (P_hi − P_lo), and the same for undershoot. Compare the two copies edge by edge and use the median. This is my formulation, not Cao's formula.
- A blur kernel with no negative weights applied to a clean step can never go beyond the plateaus. So overshoot in B that is absent in A is strong evidence of a filter with negative lobes. Causes other than unsharp masking: Lanczos or bicubic resizing, camera sharpening, JPEG ringing, and drawn outlines (cartoon ink lines look exactly like overshoot).
- JPEG ringing differs from sharpening halos: it stays inside the 8×8 (or 16×16) block that contains the edge and oscillates; a sharpening halo follows the edge at constant width and ignores the block grid. Checking whether the overshoot stops at block borders should separate them.
- If the sharpened copy hit 0 or 255, halo pixels sit on a flat clipped line while the other copy still has varying values there. This is direction evidence (see section 4).
- Overshoot tests need clean plateaus of several pixels. They give no answer on dense texture (grass, hair) and should abstain there.

### Gaps
- **I could not read the 2009 and 2011 Cao papers.** Both are hosted by the authors ([2011](http://mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf), [2009](http://mepro.bjtu.edu.cn/res/papers/2009/Detection%20of%20Image%20Sharpening%20Based%20on%20Histogram%20Aberration%20and%20Ringing%20Artifact.pdf)) but the server timed out repeatedly, and other hosts refused access. The exact overshoot formula, threshold, ROC figures and tested strengths are therefore unverified.
- EPBC and EPTC papers are paywalled; the exact code definitions were not read. They produce a histogram of codes and so appear to need a trained classifier (my inference).
- No open source code for Cao, EPBC or EPTC was found.

---

## 2. Added noise versus true texture: noise level estimation

### Takeaway
Block-based noise estimators are accurate for white noise of about σ ≥ 5 on images with some smooth area, and unreliable below σ ≈ 2 on textured images because texture is counted as noise. With two aligned copies, estimate noise on the *same* smooth blocks in both rather than trusting two separate whole-image numbers.

### Cited Findings

**Immerkaer 1996 (fast, simplest)**
- Convolve with the mask [1 −2 1; −2 4 −2; 1 −2 1], then σ = sqrt(π/2) · mean(|result|) / 6. The mask is separable as [1 −2 1] twice. `[FULL, from code]` — [MedPy noise.py](https://raw.githubusercontent.com/loli/medpy/master/medpy/filter/noise.py). Note: the MedPy comment prints one entry as −1; the code correctly builds −2.
- MedPy authors: works well for medium to strong noise, tends to underestimate low noise. `[FULL]` — [same file](https://raw.githubusercontent.com/loli/medpy/master/medpy/filter/noise.py)
- Edge structure survives the mask, so others add an edge mask first. `[SECOND-HAND, search summary]` — [Reich et al.](https://cse.unl.edu/~reich/publications/ijrs24-4.pdf)

**Wavelet median (Donoho and Johnstone), as in scikit-image**
- σ = median(|finest diagonal detail|) / 0.6745. The implementation **first discards coefficients that are exactly zero**. Assumes Gaussian noise. `[FULL, code]` — [scikit-image `_denoise.py`, `_sigma_est_dwt`](https://raw.githubusercontent.com/scikit-image/scikit-image/v0.24.0/skimage/restoration/_denoise.py)

**Ponomarenko et al. as analysed by Colom and Buades (IPOL 2013)**
- Exact algorithm: all overlapping 8×8 blocks; orthonormal DCT; low frequencies are 0 < i+j < 9; rank blocks by low-frequency energy; keep the lowest 0.5 %; per-frequency variance over those blocks for i+j ≥ 9; the final value uses the median of those variances. `[FULL]` — [IPOL article, Sections 1.2.1–1.2.5, Algorithm 2](https://www.ipol.im/pub/art/2013/45/article.pdf)
- Noise as a function of brightness: split blocks into brightness bins of about 42,000 blocks each and run per bin. `[FULL]` — [Section 2.1](https://www.ipol.im/pub/art/2013/45/article.pdf)
- Must drop blocks containing 2×2 groups of exactly equal pixels: these come from clipping or from JPEG zeroing high frequencies. In natural images that are not heavily compressed such groups are very rare. `[FULL]` — [Section 2.3](https://www.ipol.im/pub/art/2013/45/article.pdf)
- Accuracy (error of the σ estimate, 704×469 images, 7 bins, added white noise): 0.56 at σ=1; 0.39 at σ=2; 0.28 at σ=5; 0.34 at σ=10; 0.49 at σ=20. On a perfectly flat image 0.02 at σ=1; on "lawn" 1.46 and "leaves" 1.47 at σ=1, meaning the error is larger than the noise. The authors call values below 2 clearly unreliable and values above 5 quite reliable. `[FULL]` — [Table 1 and text](https://www.ipol.im/pub/art/2013/45/article.pdf)
- On highly textured images the high-frequency variance may come from texture rather than noise. `[FULL]` — [Section 1.2.4](https://www.ipol.im/pub/art/2013/45/article.pdf)

**Liu, Tanaka, Okutomi 2013**
- Algorithm: estimate σ from the smallest eigenvalue of the covariance of all patches; compute a texture-strength threshold from σ (strength = trace of the patch gradient covariance; significance 1−10⁻⁶; 7×7 patches); keep only weak-texture patches; repeat until σ stops changing. `[FULL]` — [paper copy, Sections II–III](http://www.ok.sc.e.titech.ac.jp/res/NLE/TIP2013-noise-level-estimation06607209.pdf)
- Using all patches greatly overestimates on richly textured images, especially at σ 1–10. Example: true σ=2, first estimate 9.47, second 3.08, stable after three rounds. `[FULL]` — [Figs. 3, 11, 12](http://www.ok.sc.e.titech.ac.jp/res/NLE/TIP2013-noise-level-estimation06607209.pdf)
- 0.835 s per TID2008 image versus 1.491 s for Pyatykh et al. (Matlab, 3 GHz Core2 Quad), with comparable accuracy. `[FULL]` — [same paper, evaluation section](http://www.ok.sc.e.titech.ac.jp/res/NLE/TIP2013-noise-level-estimation06607209.pdf)

**Chen, Zhu, Heng 2015**
- Idea: clean patches lie near a low-dimensional subspace. `[ABSTRACT]` — [CVF page](https://openaccess.thecvf.com/content_iccv_2015/html/Chen_An_Efficient_Statistical_ICCV_2015_paper.html)
- Algorithm from code: 8×8 patches, stride 3; eigenvalues of the patch covariance; drop the largest eigenvalues one at a time until the mean of the rest equals their median (as many above as below); σ = square root of that mean. `[FULL, code]` — [Python version by Z. Yue, Apache-2.0](https://github.com/zsyOAOA/noise_est_ICCV2015)

**White versus shaped noise**
- In JPEG images noise does **not** halve at each 2× downscale as white noise does; it grows at coarser scales, because JPEG removed only the fine part. Low-frequency noise is not altered by JPEG. `[FULL]` — [Noise Clinic, IPOL 2015, multiscale section and Fig. 7](https://www.ipol.im/pub/art/2015/125/article.pdf)
- Classic denoisers (named there: DCT, NL-means, BM3D, NL-Bayes, wavelet, total variation) work for moderate noise but "keep an often disturbing low frequency noise". `[FULL]` — [same section](https://www.ipol.im/pub/art/2015/125/article.pdf)
- Coarse scales are less reliable: small sub-images contain few smooth areas and signal may be mistaken for noise; about three scales is advised. `[FULL]` — [same article](https://www.ipol.im/pub/art/2015/125/article.pdf)

**Perfectly flat or repeated areas**
- A detector of global noise addition uses constant blocks and strip blocks, and first decides whether the image is testable at all before giving a yes/no. `[ABSTRACT]` — [Cao et al. 2014, J. Electronic Imaging](https://doi.org/10.1117/1.jei.23.2.023004)
- Natural photos rarely contain 2×2 groups of equal pixels unless clipped or strongly compressed. `[FULL]` — [IPOL 2013/45, Section 2.3](https://www.ipol.im/pub/art/2013/45/article.pdf)

### Inferences
- **Paired estimation beats two separate estimates.** Pick blocks by the smoothness of the *average* of A and B (picking on one copy biases toward blocks where that copy happens to be calm), then compare the high-frequency variance of both copies on exactly those blocks. Texture bias is then common to both and largely cancels in the comparison.
- The scikit-image estimator is unsafe on flat graphics: because zeros are discarded, its answer comes only from the few non-flat pixels (edges, anti-aliasing), so a clean logo can score as "noisy".
- The Immerkaer mask cancels straight horizontal and vertical structure but responds to diagonals, corners and fine texture, so textured or line-art images read as noisy.
- **Exactly flat areas are the best evidence available on graphics and screenshots.** Take regions where one copy is exactly constant (or exactly on few levels) over many pixels. If the other copy is not constant there: random, grid-free variation points to added noise; variation confined to 8×8 blocks touching an edge points to JPEG; smooth halos following edges point to sharpening or resizing. Large exactly constant areas practically never come from an uncompressed photograph except by clipping, so on graphics the constant copy is normally nearer the original. Counter-example: a denoiser, posteriser, palette reduction or strong JPEG can *create* constant areas in a photograph.

### Gaps
- The Chen 2015 PDF returned an access error; its accuracy and speed tables were not read.
- The full text of the 2014 noise-addition detector was not reachable; features, accuracy and minimum noise strength are unknown.
- No published paired (two-copy) version of these estimators was found.

---

## 3. Noise present in only one aligned copy: was it added, or was it removed from the other?

### Takeaway
**Not decidable in general.** If the denoiser was ideal, both histories give the same pixels. It becomes decidable only from imperfections: coarse noise left behind, image structure leaking into the difference, a JPEG or level grid that one copy sits on, or implausible noise statistics.

### Cited Findings
- **The general theory.** For y = f(x) + n with n independent of x, the joint distribution usually reveals the direction, but for linear f with Gaussian x and Gaussian n the reverse model fits equally well, so direction cannot be found. Theorem 1 and Corollary 1: when noise and input are Gaussian, a backward model exists only if f is linear. Linear with non-Gaussian data is usually identifiable, with special exceptions. `[FULL]` — [Hoyer, Janzing, Mooij, Peters, Schölkopf, NIPS 2008, Sections 2–3 and Fig. 1](https://proceedings.neurips.cc/paper_files/paper/2008/file/f7664060cc52bc6f3d620bcedc94a4b6-Paper.pdf)
- **Same conclusion in image provenance practice.** Reversible operations give ambiguous dissimilarity values and several plausible histories; directed links depend on whether the transformations are reversible or can be inferred from pixels; outside information may be needed. Finding which images are linked reached about 0.8 overlap on vertices, but directions remained a struggle. `[FULL]` — [Moreira et al. 2018, results and conclusions](https://arxiv.org/pdf/1801.06510)
- **A direction test that works when a JPEG history exists (Stamm and Liu 2010, Section V).** Detects noise added globally *after* an earlier JPEG. A decoded JPEG has luminance values on a countable set, so applying round(c·y) with c = p/q in lowest terms leaves a periodic pattern in the histogram; added noise destroys it. The statistic is the peak height at the expected frequency relative to its neighbours in the DFT of the histogram. `[FULL]` — [paper, Eq. 24–37](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
  - Results: Gaussian noise of variance 1 on 277 camera JPEGs, saved as bitmaps: about 80 % detected at under 0.4 % false alarms, nearly 99 % at under 6.5 %. For previous JPEG quality ≥ 50 (244 images): 99 % at ≤ 3.7 % false alarms; lower quality is harder. `[FULL]` — [Figs. 14–15 and text](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- Real sensor noise depends on brightness (photon noise), while simple added noise often does not. `[FULL]` — [IPOL 2013/45, Section 2.1](https://www.ipol.im/pub/art/2013/45/article.pdf)

### Inferences (derivations are mine)

**Why it is undecidable.** Let S be the clean image and N independent noise. History 1: original A = S, edited B = S + N. History 2: original B = S + N, edited A = perfect denoiser(B) = S. Both give the identical pair (S, S+N). No calculation on the two pixel arrays can tell them apart. Only priors ("is S plausible as an untouched photo?", "is N plausible as camera noise?") or file evidence can.

**What practical denoisers give away.** Let R = B − A (B is the noisier copy).

| Test on R = B − A | Noise added to A | A is a denoised B |
|---|---|---|
| Covariance of R with A, per frequency band | Zero: N is independent of A | Usually positive. For a linear filter with gain W: S_RA = (W − W²)·S_BB ≥ 0. For Gaussian noise and a general denoiser F, Stein's identity gives noise part E⟨N, F(B)⟩ = σ²·E[div F], positive wherever the denoiser lets noise through. The remaining signal part is zero for an ideal least-squares denoiser and can have either sign for others |
| Coherence γ² where R is strong | Below 1 | Equal to 1 for a purely linear filter, whatever the noise; below 1 for non-linear denoisers |
| R along edges and texture | No image structure | Ghost of edges and fine texture; R is *smaller* at strong edges if the denoiser protects them |
| R size across the image | Even, or a smooth function of brightness | Varies with local content |
| Coarse noise in smooth areas (after 2×, 4×, 8× downscale) | A clean at all scales; B's noise halves per scale | A still holds the *same* coarse noise as B (coherent between copies), because denoisers and JPEG often leave it |

- The last row is the most promising separating test, since it rests on the Noise Clinic observations. It fails if the denoiser is multiscale or if the "noise adder" used coarse grain.
- **When the first row fails too:** if the denoiser is all-or-nothing per frequency or per region (W is 0 or 1), W − W² = 0 and the covariance vanishes, exactly as for added noise. This is the undecidable case returning.
- **JPEG grid check, both ways.** Suppose A sits on a JPEG lattice (its DCT coefficients are multiples of a quantisation table) and B does not. Two histories: B = A + something, or A = JPEG(B). Test: recompress B with A's table and grid. If it reproduces A (almost) exactly, A came from B. If the residual B − A is far larger than A's quantisation steps allow, B came from A. This is decisive when it applies.
- **Clean graphic check.** If A has large exactly constant areas and few colours, and B has random variation there, "B is A plus noise" is far more likely than a denoiser restoring exact constants. It is a likelihood argument, not proof.
- **For ranking copies, direction and quality differ.** If A is denoised but lost texture, B is better despite its noise; if B is noise-added, A is better. When direction is undecided, say so rather than guess. A useful fallback: check whether *structured* detail (coherent, oriented) is lost in A. If R contains image structure, A lost information and B should win; if R is structureless, choosing A loses nothing visible.

### Gaps
- No published method was found that takes two aligned copies and decides "noise added" versus "noise removed". The table is reasoning, and needs testing on known pairs with several denoisers.
- Whether Stamm and Liu's test survives a *second* JPEG save after the noise was not tested in the paper (altered images were bitmaps).

---

## 4. Blur, median, bilateral and other smoothing traces; sharpness measures that do not reward noise

### Takeaway
Median filtering has good simple traces but only in uncompressed files. For reference-free sharpness, Zhu and Milanfar's Q is the most suitable: it drops for blur and for noise and tells you which patches to skip. It does not penalise ringing and must not be used on flat or isotropic patches. Most other scores were validated only on blurred images.

### Cited Findings

**Median filter traces**
- Kirchner and Fridrich: first differences between neighbouring pixels; ratio h0/h1 (count of zeros over count of ones) is about 1 in natural images and much larger after median filtering; computed per block because saturated areas distort it. `[SECOND-HAND but formula given]` — [Fontani and Barni, EUSIPCO 2012, Section 2.1](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2012/Conference/papers/1569579745.pdf)
- Cao et al. 2010: fraction of exactly-zero row and column differences, weighted by local variance so only textured pixels count: f_r = Σ I_r·V / ΣV, same for columns, then averaged. `[SECOND-HAND with formula]` — [Section 2.2](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2012/Conference/papers/1569579745.pdf)
- Yuan: five order statistics per block fused into one number, near 1 for untouched images and about a thousand times larger after median filtering; decided by a threshold. `[SECOND-HAND with formula]` — [Section 2.3](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2012/Conference/papers/1569579745.pdf)
- Limits: these assume no JPEG after filtering, and a small linear 3×3 filter can hide the traces. `[FULL]` — [Sections 2 and 3](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2012/Conference/papers/1569579745.pdf). The h0/h1 ratio does not resist JPEG; the JPEG-tolerant alternative is a 686-value feature set that needs training. `[SECOND-HAND, search summary]` — [Kirchner and Fridrich record](https://www.researchgate.net/publication/221210668_On_Detection_of_Median_Filtering_in_Digital_Images)

**Gaussian and bilateral filters**
- Frequency-residual methods exist (filter the image again, study what changes). `[ABSTRACT, search summary]` — [Universal smoothing forensics](https://www.igi-global.com/gateway/article/215319). For small JPEG crops a *trained* model reaches 81.6 % (Gaussian), 96.9 % (average), 92.1 % (median). `[SECOND-HAND, search summary]` — [Electronics 2023](https://doi.org/10.3390/electronics12122637)

**Metric Q (Zhu and Milanfar 2010), the noise-aware option**
- Per 7×7 or 8×8 patch: gradient matrix, singular values s1 ≥ s2; coherence R = (s1 − s2)/(s1 + s2); Q = s1·R. Use only patches with R above a threshold from a noise-only significance test (example significance 0.001); add local Q over those patches and normalise. `[FULL]` — [paper, Eq. 28–32 and Algorithm 1](https://users.soe.ucsc.edu/%7emilanfar/publications/journal/MetricQ_Final.pdf)
- On patches with a dominant direction, Q drops with blur *and* with white noise. At very high noise it starts to rise again. `[FULL]` — [Section III-B, Figs. 6–8](https://users.soe.ucsc.edu/%7emilanfar/publications/journal/MetricQ_Final.pdf)
- **On flat and isotropic patches Q rises with noise**, so they must be excluded. `[FULL]` — [Section III-B](https://users.soe.ucsc.edu/%7emilanfar/publications/journal/MetricQ_Final.pdf)
- The same paper shows an older edge-width score (JNB) failing to register loss of quality from noise, and says most sharpness metrics "can hardly distinguish image quality decay against high frequency behavior due to noise". `[FULL]` — [Introduction and Fig. 8](https://users.soe.ucsc.edu/%7emilanfar/publications/journal/MetricQ_Final.pdf)
- **Weakness:** "A high value of Q either corresponds to a sharp image or an image with ringing." Correlation of Q alone with viewer scores on sharpened images is only 0.46 (KADID-10k) and 0.54 (authors' set). `[FULL]` — [Aurangabadkar et al. 2026, Section III and Table I](https://arxiv.org/pdf/2608.13989)

**LPC-SI (2013)**
- Built on local phase coherence in log-Gabor filters. The authors say it was not designed for noise; on **one** example image it *decreases* as noise grows, and they call the question open. `[FULL]` — [paper, discussion before Table VII, Figs. 6–7](https://ece.uwaterloo.ca/~z70wang/publications/TIP_LPCSharpness.pdf)

**Others**
- S3: per block, combines the slope of the magnitude spectrum with total variation, by a weighted geometric mean. Evaluated on blur. `[ABSTRACT]` — [Vu, Phan, Chandler](https://doi.org/10.1109/tip.2011.2169974)
- FISH: weighted average of the log-energies of the subbands of a three-level wavelet transform. `[ABSTRACT]` — [Vu and Chandler 2012](https://doi.org/10.1109/lsp.2012.2199980)
- MLV: largest absolute difference to the 8 neighbours per pixel, larger values weighted more; the score is the standard deviation of that distribution. `[ABSTRACT]` — [Bahrami and Kot 2014](https://doi.org/10.1109/lsp.2014.2314487)
- CPBD: 0 = very blurry, 1 = very sharp; based on edge widths and a just-noticeable-blur model. `[README/licence only]` — [python-cpbd](https://github.com/sprt/python-cpbd)
- Crete blur measure (scikit-image `blur_effect`): blur the image again and measure how much edge strength is lost. `[FULL, code]` — [`_blur_effect.py`](https://raw.githubusercontent.com/scikit-image/scikit-image/main/src/_skimage2/measure/_blur_effect.py)
- Ponomarenko, Lukin et al. 2012: wavelet energy with a noise estimate subtracted (low order statistics of the same map). Clean image scores 3.468; the same image with noise of variance 525 scores −0.967. `[FULL]` — [paper, Eq. 1, Figs. 3–4](https://webpages.tuni.fi/imaging/lists/ponomarenko2012sharpness.pdf)
- Laplacian-based focus measures are more sensitive to noise than gradient-based ones. `[SECOND-HAND, search summary of the companion page of Pertuz et al.]` — [focus measure page](https://sites.google.com/view/cvia/focus-measure)
- A 2024 gradient-decay score for satellite images uses only pronounced edges plus a check on whether the image is usable at all; its uncertainty still grows with noise. `[FULL, partly]` — [Antonel 2024](https://arxiv.org/pdf/2410.10488)

### Inferences
- **Scores that will reward noise, from their definitions:** Laplacian energy, MLV, FISH, gradient energy. All measure high-frequency amplitude and none asks whether it is structured. S3 is likely affected too (noise flattens the spectrum slope and raises total variation). I found no published test of noise on S3, FISH or MLV, so this is reasoning, not a reported result.
- `blur_effect` also rewards noise: re-blurring removes noise, so a noisy image loses much edge strength and is reported as *less* blurred. On a perfectly constant image the code's safeguard value makes the ratio 1, so a flat graphic reads as "maximally blurred".
- On flat graphics almost every whole-image score is driven by the *amount* of edge, not its quality. With two aligned copies this disappears if the score is compared at the same edge pixels or patches in both.
- **Median versus JPEG confusion:** counting zero differences also fires on clipped areas, flat graphics and strong JPEG. In a pair, use only pixels where the *other* copy is textured.
- Gaussian blur leaves γ² ≈ 1 and a smooth falling gain; bilateral and other edge-preserving filters leave edges intact with gain falling only in low-contrast areas. So measuring gain separately on strong edges, weak texture and smooth areas identifies the type of smoothing. No threshold is published for this.

### Gaps
- Full texts of S3, FISH, MLV and CPBD were not reachable (paywall or dead host), so their own statements about noise are unknown.
- Behaviour of all of these on flat graphics, line art and screenshots: no published test was found.
- Kirchner and Fridrich's accuracy figures were not verified.

---

## 5. Pairwise comparison: transfer function, coherence and "which copy explains the other"

### Takeaway
Two-way fitting is the right framework: model B from A, model A from B, and compare what each cannot explain. Coherence separates "a linear filter was applied" from "something unrelated was added". It says nothing on its own about which copy came first.

### Cited Findings

**Transfer function from two registered images**
- For y = filtered x: φ_yy = |H|²·φ_xx and φ_yx = H·φ_xx, so H(f) = φ_yx(f) / φ_xx(f). `[FULL]` — [Sumner et al. (Imatest), Eq. 3–5](https://www.imatest.com/wp-content/uploads/2017/01/Effects-of-misregistration-on-the-dead-leaves-cross-correlation-texture-blur-analysis.pdf)
- The older method without a registered reference is |H| = sqrt((φ_yy − φ_noise)/φ_xx), with noise measured on a flat patch. `[FULL]` — [same paper, Eq. 1–2](https://www.imatest.com/wp-content/uploads/2017/01/Effects-of-misregistration-on-the-dead-leaves-cross-correlation-texture-blur-analysis.pdf); original definition in [Cao, Guichard, Hornung 2010](https://corp.dxomark.com/wp-content/uploads/2017/11/Dead_Leaves_Model_EI2010.pdf)
- For linear filters both agree; for non-linear, content-dependent processing the cross-spectrum version reports only what is still locally aligned with the reference. `[FULL]` — [same paper, cross-correlation section](https://www.imatest.com/wp-content/uploads/2017/01/Effects-of-misregistration-on-the-dead-leaves-cross-correlation-texture-blur-analysis.pdf)
- **Alignment is critical:** misregistration as small as 0.15 pixel causes large variation if the real part of H is used; |H| is significantly less affected. `[FULL]` — [abstract and proposal section](https://www.imatest.com/wp-content/uploads/2017/01/Effects-of-misregistration-on-the-dead-leaves-cross-correlation-texture-blur-analysis.pdf)
- The cross-spectrum method is less biased by noise, but one group states that reversible processing such as sharpening or contrast stretching "is not accounted for". `[FULL]` — [Fry et al. 2019, MTF section](https://arxiv.org/pdf/1907.08924). This looks inconsistent with Eq. 5 above, where linear sharpening would show as |H| > 1. I could not check their source (Kirk et al. 2014 is paywalled).
- Noise measured on uniform patches underestimates noise in real scenes for content-aware cameras, which denoise flat areas more. `[FULL]` — [Fry et al. 2019, NPS section and Fig. 2](https://arxiv.org/pdf/1907.08924)

**Signal-to-noise from several copies**
- The spectral signal-to-noise ratio compares the energy of the averaged signal with the residual between copies in rings of spatial frequency, minus 1 to remove bias. It assumes a common signal plus independent zero-mean noise in every copy. `[FULL]` — [Unser, Trus, Steven 1987, Eq. 1–11](https://bigwww.epfl.ch/publications/unser8701.pdf)

**"Which image explains the other": image phylogeny**
- d(A,B) = minimum over transformations T of |B − T(A)|. In practice: align (SURF + RANSAC), match colours (Reinhard transfer), compress A with B's JPEG settings, compare by mean squared error. It is asymmetric; the smaller direction is taken as parent to child. `[FULL]` — [Costa et al. 2014, Section II, Eq. 1](https://www.ic.unicamp.br/~siome/papers/Costa-TIFS-2014.pdf)
- Accuracy: for trees of 10 images the true original was found in 98.6 % (Oriented Kruskal) and 99.3 % (optimum branching) of cases. Data: 50 images of 512×384, 125,000 test cases. `[FULL]` — [Dias et al. 2013, Section 5](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- **Tested changes were mild:** scale 90–110 %, rotation ±5°, crop up to 5 %, brightness and contrast ±10 %, gamma 0.9–1.1, JPEG quality 50–100. **No noise, blur or sharpening.** `[FULL]` — [Dias et al. 2013, Appendix A](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- Known failure: sometimes d(B,A) < d(A,B) although A is the true parent, giving the wrong direction. `[FULL]` — [Costa et al. 2014, results discussion](https://www.ic.unicamp.br/~siome/papers/Costa-TIFS-2014.pdf)

**Pairwise score that penalises ringing (2026)**
- Per 4×4 patch: ζ = |Q(test) − Q(reference)| / Q(reference); multiply the squared error by a power of ζ; convert to PSNR. Correlation with viewers on sharpened images: 0.905 and 0.857 versus 0.876 and 0.720 for plain PSNR. Plain SSIM scored 0.885 and 0.912. It needs to be told which image is the reference, and also reacts to blur and noise. `[FULL]` — [Aurangabadkar et al. 2026, Eq. 1–4, Table I](https://arxiv.org/pdf/2608.13989)

### Inferences (derivations are mine; standard linear-systems reasoning)

**Reading the spectra.** With G_BA = S_AB/S_AA (gain predicting B from A) and G_AB = S_AB/S_BB:

| History | Gain predicting B from A | Gain predicting A from B | Coherence γ² |
|---|---|---|---|
| B = A + independent noise | 1 at all frequencies | S_AA/(S_AA+S_NN), falls where noise dominates | S_AA/(S_AA+S_NN), below 1 |
| B = linearly sharpened A | rises above 1 | its inverse, below 1 | about 1 |
| B = linearly blurred A | falls below 1 | its inverse, above 1 | about 1 until rounding noise takes over |
| B = non-linear denoise, JPEG | falls, uneven by content | in between | below 1 |

- Unexplained power in B given A is S_BB·(1 − γ²), and in A given B is S_AA·(1 − γ²). **Coherence itself is symmetric**, so any asymmetry comes only from the power spectra: the copy with more power always has more "unexplained" power, whether that is real detail or noise. This is why coherence cannot by itself say "detail" or "noise".
- **What does separate them is structure of the unexplained part.** Compute E = B − (G_BA applied to A). Then test E: (a) is it spatially white, and equal in smooth and textured areas? noise; (b) is it concentrated on edges with a consistent sign pattern? halos; (c) does it contain oriented structure (metric Q's coherence R above the noise-only threshold) where A is blank? real detail that A lost. Applying Q's noise-only significance test to the *difference* image is my suggestion and has a sound statistical base for white noise only.
- **Sharpen or blur: undecidable from the linear relation.** B = H·A and A = H⁻¹·B are both exact. Tie-breakers: overshoot past plateaus (section 1); clipping (section 6); and in lossless files, exactness. In the true direction, rounding the filtered parent reproduces every child pixel. In the false direction from blurred to sharp, rounding error is amplified by |1/H|², so the residual is far larger than the 1/12 variance of plain rounding. That needs the kernel to be known or fitted, and any JPEG save hides it.
- Even with direction unknown, the *quality* decision is often possible: if B has overshoot and A does not, and γ² ≈ 1, then B contains no extra information, only a tone-of-detail change. A is the safer keep.
- If γ² ≈ 1 with |G_BA| falling smoothly to a level below rounding noise at high frequency, A holds information that B cannot return. A wins, provided A's high band is not itself noise.
- Practical limits: use overlapping windowed blocks, average many blocks (with one block, γ² is always 1), align below about 0.1 pixel, use |·| rather than the real part, undo tone differences first with a monotone level map, and ignore clipped blocks. Resampling one copy to align it is itself a blur, and will tilt the gain: if a non-integer shift or a resize is needed, apply matching interpolation loss to both, or restrict the test to low and middle frequencies.
- The phylogeny asymmetry test should be extended with blur, sharpen and noise in the transformation family. Caution: richer families fit both directions well, so asymmetry shrinks. A fair comparison must charge for the complexity of the fitted transformation.

### Gaps
- No published accuracy exists, as far as I found, for coherence or two-way fitting used to rank two consumer copies with noise, blur or sharpening.
- Kirk et al. 2014 (origin of the cross-spectrum method) was not readable.

---

## 6. Tone and colour edits

### Takeaway
In lossless files, a level mapping leaves gaps and merged levels, and comparing both copies tells direction in most cases with certainty. JPEG *before* the edit is manageable; JPEG *after* the edit is still described as hard even by trained methods. Clipping and colour-to-grey are one-way and are the most robust evidence.

### Cited Findings

**Stamm and Liu 2010, contrast enhancement detector**
- Basis: untouched photographs have smooth histograms (spline-predictable, average 30.67 dB over 341 images). A level mapping merges levels (peaks) and pulls others apart (gaps). `[FULL]` — [Sections II–IV](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- **Any** increasing mapping other than identity cannot reduce the sum of squared histogram counts, so high-frequency histogram energy grows. `[FULL]` — [Eq. 8–10](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- Algorithm: 256-bin histogram; multiply by a window that fades both ends, to cancel natural clipping spikes; DFT; sum of magnitudes above a cutoff, divided by pixel count; threshold. Accuracy improved as the cutoff was raised over the tested range 32 to 112 (of 128). `[FULL]` — [Eq. 11–15, Fig. 6](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- Accuracy: 99 % detection at about 3 % false alarms or less for gamma 0.5–2.0 and one custom curve; 4,092 test images, uncompressed. `[FULL]` — [Section IV-A, Fig. 7](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- By area at about 5 % false alarms: 200×200 blocks at least 95 %, 100×100 at least 80 %, 25×25 insufficient. **Nearly constant areas such as sky cause false alarms**; requiring agreement of all three channels helps. `[FULL]` — [Section IV-B, Figs. 8–10](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)
- Histogram equalisation has its own test: 99 % detection at about 0.5 % false alarms. `[FULL]` — [Section IV-C](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf)

**Cao et al. 2014, zero-height gaps**
- JPEG also produces peaks and gaps, which fools the energy test on medium and low quality JPEGs. The difference: empty (zero-count) gap bins appear with contrast enhancement and not with JPEG alone. The detector counts them. `[SECOND-HAND]` — [Yang et al., related work](https://arxiv.org/pdf/1910.07992); [record of the original](https://doi.org/10.1109/TIFS.2014.2300937)
- Independent retest on 128×128 crops: uncompressed 93.9 / 93.9 / 80.3 / 81.4 % for gamma 0.6 / 0.8 / 1.2 / 1.4; when the source was first a JPEG at quality 50: 94.0 / 93.8 / 80.4 / 81.6 %. So it tolerates JPEG *before* the edit, and is weaker for gamma above 1. `[FULL]` — [Yang et al. 2018, Tables 1–2](https://arxiv.org/pdf/1803.04749)
- Fails completely against deliberate trace hiding. `[FULL]` — [same, Table 4 text](https://arxiv.org/pdf/1803.04749)

**After a later JPEG save or noise**
- Detecting edits "in the case of post-JPEG compression with lower quality factors" is "still a hard task" even for existing trained schemes. `[FULL]` — [Yang et al. 2019, conclusion](https://arxiv.org/pdf/1910.07992)
- Even mild JPEG destroys gap artifacts. `[SECOND-HAND, search summary]` — [Global contrast enhancement detection, 2018 record](https://ieeexplore.ieee.org/document/8545647/)
- Gaussian noise of σ=1 fills the gaps. `[FULL]` — [Wen, Qi, Lyu 2017, Section 3.2, Fig. 3](https://arxiv.org/pdf/1706.03875v1.pdf)
- Over 500 images, gamma correction always increased the number of empty bins; this paper recovers the curve and original histogram from one image without training, and models noise. `[FULL]` — [Section 3.1, Fig. 2](https://arxiv.org/pdf/1706.03875v1.pdf)

**Colour**
- Hue change can be estimated from the shifted colour-filter pattern left by cameras (Choi et al. 2013, 10,366 images). It needs the camera's filter pattern to be known, and scaling or JPEG disrupts it. `[SECOND-HAND, search summary]` — [Choi et al. record](https://www.bohrium.com/paper-details/estimation-of-color-modification-in-digital-images-by-cfa-pattern-change/813256843370430464-12088), [Jeon and Eom 2018](https://jivp-eurasipjournals.springeropen.com/articles/10.1186/s13640-018-0286-6)
- Automatically colourised greyscale photos differ statistically in hue, saturation and dark/bright channels. Hand-designed features with a *trained* classifier still err about 17–18 % (average half total error). `[FULL]` — [Guo et al. 2018, Fig. 5 text](https://arxiv.org/pdf/1801.02768)

### Inferences

**Direction from the joint histogram (lossless copies, aligned pixel for pixel).** Build a table of (level in A, level in B) counts per channel.

| What the table shows | Meaning | Certainty |
|---|---|---|
| Each A level goes to one B level, and some B level receives several A levels | B was computed from A | Certain for a pure level mapping: A cannot be recovered from B |
| One-to-one, B's histogram has regular empty bins and A's does not | A was stretched to make B | Very strong; the reverse needs an original with a comb-shaped histogram |
| One-to-one and no gaps in either (invert, constant shift without clipping, channel swap) | **Undecidable from pixels** | none |
| A varies where B is 0 or 255 | B was clipped from A | Certain, barring repainting |
| Each level goes to several levels both ways | Not a pure level mapping: local edit, JPEG, noise, or saturation/hue change | Go to the next tests |

- **Three simple one-way quantities for deterministic per-pixel edits.** (1) The number of distinct RGB colours cannot increase. (2) The sum of squared histogram counts cannot decrease (Stamm and Liu's argument, applied to a pair). (3) Entropy cannot increase. Any of the three moving the wrong way *rules out* a pure per-pixel edit in that direction. Dithering, resizing, JPEG or noise break the premise.
- Saturation and hue edits are per-pixel maps on RGB triples, so test (1) and the many-to-one test apply to the triple rather than to each channel. Saturation increase typically clips one channel first; look for a channel at 0 or 255 where the other copy varies.
- **Black and white versus colour:** grey = weighted sum of R, G, B is many-to-one, so a true grey copy cannot be the source of a colour copy unless someone colourised it. If grey B equals a fixed weighting of A's channels within rounding, B from A is by far the best explanation. A colourised photo also satisfies this relation exactly when only colour was added, so that one exception **cannot be excluded from pixels alone**. Near-grey JPEGs can carry small colour residue; judge "grey" by a tolerance on chroma, not by R=G=B.
- **What survives a later JPEG save (my estimate, in decreasing order):** missing colour; large clipped areas (seen as flat areas near 0 or 255 where the other copy varies); the overall shape of the level curve between copies; histogram comb patterns (mostly lost). After JPEG, direction rests mainly on clipping and on which copy keeps finer steps in smooth gradients (banding).
- **"Edited" is not "worse".** A gentle, unclipped level change loses almost nothing. A sensible quality penalty is information lost: share of pixels newly clipped, number of levels merged, banding in smooth areas. Which look is preferable is not a pixel-decidable question.
- The one-image detectors expect photographs. Graphics, screenshots and palette images naturally have gaps and spikes and will be falsely flagged. The pairwise table does not have this problem.

### Gaps
- The full text of Cao et al. 2014 was not reachable: exact gap definition, thresholds and JPEG curves are unverified.
- No numbers found for a training-free contrast detector when JPEG comes *after* the edit.
- No deterministic saturation-change detector with reported accuracy was found.

---

## 7. Accuracy, data, speed, code and licence at a glance

### Takeaway
Reusable open code exists for noise estimation, metric Q, CPBD, LPC-SI and HVS-MaxPol. Nearly all are Matlab, or carry GPL or unclear terms. The formulas are short enough to write fresh from the papers.

### Cited Findings

| Method | Reported accuracy and data | Reported speed | Code and licence |
|---|---|---|---|
| Ponomarenko/Colom noise curve | σ error 0.28–0.56 for σ 1–10; 10 textured or plain images + flat ([Table 1](https://www.ipol.im/pub/art/2013/45/article.pdf)) | not extracted | C++, [IPOL page](https://www.ipol.im/pub/art/2013/45/): GPL-3.0-or-later |
| Pyatykh PCA, IPOL version | see [IPOL 2016/124](https://www.ipol.im/pub/art/2016/124/article.pdf) | 1.491 s per TID2008 image, original Matlab ([Liu et al.](http://www.ok.sc.e.titech.ac.jp/res/NLE/TIP2013-noise-level-estimation06607209.pdf)) | C++ at IPOL; licence not checked |
| Liu/Tanaka/Okutomi | comparable to Pyatykh on TID2008 | 0.835 s per image (Matlab) | official page is gone (404); third-party ports [1](https://github.com/NiraliSheladiya/Noise-Level-Estimation), [2](https://github.com/degawong/noiselevel) state **no licence** |
| Chen/Zhu/Heng | not read | not read | [Python port](https://github.com/zsyOAOA/noise_est_ICCV2015), Apache-2.0 |
| Immerkaer | not read | one small convolution | [MedPy](https://github.com/loli/medpy), GPL-3.0; formula is trivial to re-implement |
| Wavelet median | n/a | fast | [scikit-image](https://github.com/scikit-image/scikit-image), BSD-3-Clause |
| Crete blur measure | n/a | fast | scikit-image, BSD-3-Clause |
| Metric Q | tracks error on blur/noise grid; 0.46–0.54 correlation on sharpened images ([2026](https://arxiv.org/pdf/2608.13989)) | related H metric 3.86 s for 1024×1024 ([LPC-SI Table VII](https://ece.uwaterloo.ca/~z70wang/publications/TIP_LPCSharpness.pdf)) | [author page](http://www.soe.ucsc.edu/~xzhu/doc/metricq.html) responds; licence not verified |
| LPC-SI | consistent over four blur databases | 4.37 s, 1024×1024 Matlab, i7 2.4 GHz | [Matlab](https://ece.uwaterloo.ca/~z70wang/research/lpcsi/); licence not verified |
| CPBD | blur databases | 11.29 s, same test | [ASU code terms](https://raw.githubusercontent.com/sprt/python-cpbd/master/LICENSE.txt): use and modification allowed with notice, plus acknowledgement and citation in publications |
| S3 | tested on blur sets in [MaxPol Table V](https://arxiv.org/pdf/1808.00617); its columns did not extract cleanly, so no figure is quoted | 142.5 s for 1024×1024; 43 s average on natural sets | original host unreachable |
| MLV | among the best on natural blur sets in the same table | about 1.6× slower than HVS-MaxPol-2 | not found |
| HVS-MaxPol | best overall on natural blur sets by its own authors | fastest in its own test | [GitHub](https://github.com/mahdihosseini/HVS-MaxPol), GPL-3.0 |
| Stamm and Liu contrast / noise-after-JPEG | 99 % at ≤3 %; 99 % at ≤3.7 % false alarms (quality ≥ 50) | one histogram and a 256-point DFT | no code found |
| Sharpness-Informed PSNR (2026) | 0.857–0.905 on sharpened images | not stated | [repository](https://github.com/aurangau/MMSP2026) states **no licence** |
| Image phylogeny | original found 98.6–99.3 % of the time, mild edits only | not extracted | no licence information found |

- All sharpness speeds above are old Matlab runs; use them only for relative cost. — [LPC-SI Table VII](https://ece.uwaterloo.ca/~z70wang/publications/TIP_LPCSharpness.pdf)

### Inferences
**Suggested order of tests for two aligned copies (untested proposal):**
1. **Exact facts first.** Identical pixels; one grey and one colour; one clipped where the other varies; joint level table many-to-one; one sits on a JPEG grid the other lacks. These give direction with near certainty when they fire.
2. **Remove the tone difference** with the fitted level curve, then compute gain and coherence between copies separately on strong edges, weak texture and smooth areas.
3. **High coherence and gain not equal to 1:** same information, filtered. Check overshoot at plateau edges. The copy with new overshoot loses; without overshoot the copy with higher gain wins (the other is blurred).
4. **Low coherence at high frequency:** examine the unexplained part. Structured and oriented: real detail, that copy wins. White and even, or non-zero in areas exactly flat in the other copy: noise, that copy loses *unless* the tests in section 3 show the clean copy was denoised and lost structure.
5. **Metric Q on shared directional patches** as a tie-breaker, never alone, never on flat patches.
6. **Otherwise answer "cannot tell"** and fall back on file facts (resolution, compression quality).

- Do not use Laplacian energy, MLV, FISH or `blur_effect` as a deciding score. If one is kept, measure it only where both copies are coherent.
- Thresholds: apart from metric Q's significance level and the Stamm/Liu operating points, no published threshold applies directly to this two-copy problem. They need calibrating on pairs made with known edits, including flat graphics, line art, film grain and phone photos.

### Gaps
- No public benchmark was found for "pick the better of two copies of the same picture" with mixed noise, sharpening, blur and tone edits.
- Search for 2024–2026 work found trained detectors, general surveys and the 2026 ringing-aware PSNR, but no new training-free method for direction between two copies. Absence in my searches is not proof that none exists.
