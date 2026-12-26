# Making each copy from the other: can this test be trusted to pick the copy to keep?

Research date: 2026-12-26. No detection code was written or run. Papers were downloaded to the temp folder and read there. This file adds to `Which image copy is better/direction_and_existing_tools.md` and does not repeat it.

How to read it:
- "Cited Findings" = what the source says, with place. "Inferences" = my reasoning, not published.
- "Target" = the copy we try to produce. "Start copy" = the copy we process to get there.
- "Leftover" = the difference that remains after the best processing.
- "Families" = sets of 10 or more related images. Most papers test only these, not single pairs.

**Short answers**
1. **Still no published accuracy for one pair of same-size copies.** The nearest figures are for finding the source of a whole family. They range from about 99 % down to about 56 %, depending on dataset and error measure.
2. **The idea is sound, but "smaller leftover wins" is not a safe rule.** Every image paper read decides this way, with no margin. It gives a wrong answer for added noise (worked example in section 3).
3. **What makes it safe (my reasoning):** two conditions must both hold. One direction must reproduce the other copy *down to rounding or compression error*, and the reverse must fail *clearly*. Otherwise: "cannot decide".
4. **More allowed steps is not automatically better.** Two studies give direct evidence that a better or more flexible fit can make direction worse.
5. **ADM and VIF should not decide direction.** Swapping the images gives a signal, but it mostly says "which copy has more contrast and fine variation", so noise and JPEG speckle win too. The *splitting step* inside ADM is useful as a map of "only A has this" and "only B has this".
6. **Best working precedent found:** HOTPANTS, an astronomy program. It tries both directions on one image pair, divides the leftover by the expected noise, and rejects outlier areas. It has no "cannot decide".

**Two corrections to the earlier notes**
- They say Costa's per-method accuracy exists only in charts. It is in tables in Appendix B of the thesis (section 1 below).
- The "91-99 %" figure in the earlier report comes from one small dataset (50 photos). On Costa's harder dataset the same basic error measure found the source in only 70-71 % of single-family cases.

---

## 1. Image family-tree papers: exact formula, normalisation, accuracy

### Takeaway
All use the same recipe: process A to look like B, measure the leftover, do the reverse, and prefer the smaller. Normalisation is weak or absent. No paper read reports accuracy for an isolated pair, and none has a tested margin.

### Cited Findings

**Dias, Rocha, Goldenstein 2012 (now read in full)** — [PDF](https://ic.unicamp.br/~siome/papers/Dias-TIFS2012.pdf)
- Formula (Eq. 1, section III): the smallest leftover between B and the best allowed processing of A. It is stated not to be a distance, because it is not symmetric.
- Steps fitted (section IV-A): match SURF points; fit an affine warp with RANSAC; match each colour channel's mean and variance; compress with **B's** JPEG table; then plain mean squared error. **No further normalisation.**
- The authors' own example of asymmetry is a *size* difference: when sizes differ, the leftover is computed at the target's size (section III).
- They deliberately used a different library to create the copies (ImageMagick) than to compare them (OpenCV), and used gamma edits that the fit does not include, to avoid flattering themselves (section IV-A).
- Results (section VI-A, Fig. 8): source found in over 98.5 % of families; parent-child links about 80 % correct. Families of 10-50 images from 50 photos.
- With only 5 of 50 images left and the source kept: 45.1 % of links and 54.7 % of ancestor relations correct (section VI-B). This is the closest figure to "very few images".
- With the source missing, a correct root was found in just over 50 % of cases when 35 or fewer images were removed (section VI-B).
- Real web images: a copy added by the authors was attached to the right parent in about 76.5 % of tests (section VI-D).
- They list "how different families of transformations impact the quality" as an open question (section VII).

**De Rosa et al. 2010 (full text not obtainable; described in detail by Dias)** — [Dias 2012, sections II and VI-C](https://ic.unicamp.br/~siome/papers/Dias-TIFS2012.pdf); [SPIE record](https://doi.org/10.1117/12.840235)
- Each image is split into scene content and a content-independent part (random noise). Processing is estimated from the content; the *noise parts* are then correlated. The direction with the **higher correlation** wins, and links under a threshold are dropped.
- Steps: scaling, rotation, cropping, colour transfer, JPEG.
- Two test cases of ten images. Dias reports 1 of 2 sources and 7 of 9 links right in both. The error was a **reversed** link (2 and 7 swapped).

**Costa, PhD thesis: accuracy tables for four error measures** — [thesis](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf), Appendix B, Tables B.1 and B.2; methods in chapter 4
- Source found when the set holds **one** family (row "1 tree"). MC = several cameras, OC = one camera:

| Leftover measured by | Colour matched by mean and variance: MC / OC | Colour matched by full histogram: MC / OC |
|---|---|---|
| Plain pixel error | 70.7 % / 69.6 % | 71.6 % / 66.3 % |
| Pixel error on edges (gradients) | 60.9 % / 58.0 % | 58.5 % / 56.0 % |
| Mutual information on pixels | 83.9 % / 81.8 % | 82.4 % / 79.9 % |
| Mutual information on edges | **88.9 % / 90.0 %** | 87.2 % / 85.6 % |

- Mutual information = how well one image's values predict the other's. Its size is limited by the entropy of each image (Eq. 4.9). **It is not divided by that entropy.** The final score averages six values: two edge directions times three colour channels (section 4.1.4).
- Reason given for its advantage: it tolerates slight misalignment, while point-by-point edge error is hurt by it (section 4.3.1).
- Allowed edits stay mild: resampling 90-110 %, JPEG quality 50-100, gamma 0.9-1.1 (Table 3.1). No blur, noise, palette or shrink-then-enlarge.

**Milani et al.: "processing age"**
- The 2016 image paper could be read only as an [abstract](https://doi.org/10.1109/ICASSP.2016.7472038). It models *how much an image was edited, from that image alone*.
- The 2017 video version was read in full: [EUSIPCO 2017](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2017/papers/1570347037.pdf).
  - Age = how far the histogram of block-transform values departs from a smooth fitted curve (Jensen-Shannon divergence, Eq. 3), over the first 9 frequencies, plus motion statistics.
  - **It has a real three-way rule for one pair** (section III): each measure votes "i is older", "j is older", or, inside a dead zone, nothing. A majority removes the impossible direction; otherwise nothing is removed.
  - Result (section IV, Fig. 2): about 15 % of links could be excluded almost without mistakes; at 25 % excluded, about 5 % of true links were wrongly lost. Voting beat any single measure.
  - It was less reliable when codecs were mixed or geometry changed (Fig. 3).
  - It names parent-child inversion as "one of the most frequent errors", occurring when the edit changes little (section II).

**Others**
- Moreira et al. 2018 use one line for a single link: compare the two mutual-information scores, larger wins, no margin. They conclude that direction depends on whether edits are reversible or visible in the pixels — [arXiv 1801.06510](https://arxiv.org/pdf/1801.06510), graph construction and conclusion.
- Melloni et al. 2014: abstract only. It says the best method depends on the evaluation measure — [record](https://doi.org/10.1109/EUVIP.2014.7018370).
- Oikawa et al. 2015: abstract only. It is about separating families, not direction — [record](https://doi.org/10.1109/TIFS.2015.2442527).
- Castelletto et al. 2020: the [PDF](https://re.public.polimi.it/retrieve/e0c31c11-1714-4599-e053-1705fe0aef77/icassp20_mst.pdf) was refused (HTTP 403). According to search summaries it cleans a noisy table of scores with a trained network, so it is not a pair test.
- Banerjee and Ross 2020 (**trained, comparison only**): fit flexible functions both ways, then ask whether the fitted *parameters* look like a forward or a reverse edit (a likelihood ratio) — [arXiv 2002.09068](https://arxiv.org/pdf/2002.09068), section 3.2. The best source identification on the full face set was only 56 % at first guess (Table 5).

### Inferences
- **Normalisation is the weakest part of this literature.** Plain pixel error favours whichever target is smoother. Raw mutual information favours whichever target has more variation. Neither says whether a leftover is large *for this picture*.
- **A fairer scale:** divide both leftovers by the same number, the plain difference between A and B. The result reads "processing A explains 97 % of the difference; processing B explains 12 %". A shared divisor cannot favour either side.
- Family figures cannot be converted to a pair figure. A family gives a wrong link many chances to be corrected by other images; a pair gives none.
- Banerjee's idea has a version without training: check whether the fitted step is a *plausible edit*. "Blur by 2 pixels" is one. "Sharpen by a strange 9-value filter" is not.

### Gaps
- Not read in full: De Rosa 2010, Dias 2010 (the paper before the 2012 one), Melloni 2014, Milani 2016, Oikawa 2015, Castelletto 2020.
- The Edges and Leaves columns of Costa's appendix are misaligned in the extracted text, so only the source ("Roots") column is quoted.

---

## 2. The same question outside images

### Takeaway
Astronomy has the closest working single-pair test. Audio decides by codec-specific traces or by trying every encoding, and its best deterministic result used exact codec settings. Manuscript scholars have the clearest logic: only *errors that could not have been undone* prove direction.

### Cited Findings

**Astronomy: HOTPANTS (matches the sharpness of two sky photos)**
- By default it tries both directions on the pair (`D_CONVOLVE "b" /* try both ways by default */`) — [defaults.h, line 64](https://github.com/acbecker/hotpants/blob/master/defaults.h)
- It fits a blur-like filter from the first image to the second, then the reverse, and keeps the direction with the smaller score. There is no margin; a tie goes to one fixed side — [main.c, about lines 1019-1060](https://github.com/acbecker/hotpants/blob/master/main.c)
- **Score:** the average of leftover² divided by the expected noise of that pixel, taken over many small areas. Outlier areas are rejected first (up to 10 rounds) and the score is divided by the total filter strength — [alard.c, `check_stamps` and `getStampSig`](https://github.com/acbecker/hotpants/blob/master/alard.c)
- The manual warns that starting from the *blurrier* image "requires deconvolution (sharpening)" and leads to false detections — [README](https://github.com/acbecker/hotpants/blob/master/README.md)
- Why the wrong direction fails: undoing blur divides by values near zero, which amplifies noise and creates ringing — [Zackay et al., arXiv 1601.02655, section 2](https://arxiv.org/pdf/1601.02655)
- In the original method, a correct match gave a noise-normalised leftover of 1.05, where 1.0 means "only noise remains" — [Alard and Lupton, arXiv astro-ph/9712287](https://arxiv.org/pdf/astro-ph/9712287)

**Focus and depth measurement:** a 2026 preprint estimates how much blurrier one image is than another by blurring the sharper one, also when each is sharper in different places. Mean error is under 1.7 % on *synthetic* blur — [arXiv 2601.18099, abstract](https://arxiv.org/pdf/2601.18099). Not peer reviewed at the time of writing.

**Audio**
- Nucci et al. 2013 apply every combination of trim, fade, MP3 and AAC settings, up to two in a row, and score the match with a signal-to-noise ratio — described in [Gerhardt et al. 2023, section II and Table I](https://zenodo.org/records/10124333/files/WIFS_2023___phylogeny_preprint.pdf). The original was not read.
- Cost of trying everything: 207 s for ten files, against 31-33 s for the other methods — [same, Table III](https://zenodo.org/records/10124333/files/WIFS_2023___phylogeny_preprint.pdf)
- Verde et al. 2018 set the impossible direction to infinite cost when only one copy shows an overdub or added tape leader. On 10 small families, half were fully right and 10 % had ancestor and descendant swapped — [Applied Sciences 8(2):226, sections 4.2, 4.4 and 6](https://www.mdpi.com/2076-3417/8/2/226/htm)
- **"Fake lossless" audio, without training:** Kim and Rafii search for the codec settings and frame position used. They identified the format with 0.96 overall accuracy on 20 excerpts at five bit rates, including after an analogue copy — [EUSIPCO 2018, section IV](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2018/papers/1570436395.pdf)
- **Warning about simple cut-off rules:** a trained detector scored 99.79 % on default settings and dropped by about 70 points for one AAC encoder, 30 for MP3 and 10 for Vorbis when only the codec's cut-off frequency changed. The authors say the cut-off is "neither necessary nor sufficient" — [Koops et al. 2024, sections 4.1 and 5](https://arxiv.org/pdf/2407.21545)

**Text**
- Word edits work equally well in both directions, so the authors use symmetric scores and look for direction elsewhere. The untrained rule found the true source in only about 30 % of artificial families — [Marmerola et al. 2016, PLOS ONE](https://doi.org/10.1371/journal.pone.0167822), dissimilarity and results sections

**Manuscripts:** a copy can be discarded only if *all* its differences from the other could be independent guesses by the copyist. If even one could not, it is a sibling and must be kept (Timpanaro). The source warns that the step "conceals many dangers" — [Helsinki stemmatology wiki](https://wiki.helsinki.fi/xwiki/bin/view/stemmatology/Eliminatio%20codicum%20descriptorum/)

**Biology:** the Dollo assumption is that a trait is gained once but can be lost many times, on a tree whose root is given — [arXiv 2011.13479](https://arxiv.org/pdf/2011.13479)

**Medical images:** the DICOM standard does not guess. A computed image must be marked DERIVED, and once the "lossy compressed" mark is set it "shall not be reset", even after decompression — [DICOM PS3.3, C.7.6.1.1.2 and C.7.6.1.1.5](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_C.7.6.html)

### Inferences
- **HOTPANTS is the design to copy, plus a margin and a "neither" answer.** Its key trick is dividing by *expected* error, so that 1.0 means "fully reproduced". Here the expected error would come from rounding (8-bit) and, where relevant, the JPEG step sizes.
- The manuscript rule transfers directly: before deleting B, **every** area where B differs must be explained as something processing A would produce. One unexplained area (a caption, a restored edge) is enough to keep both.
- The audio results suggest that *using the real encoder with the right settings* beats general traces, but it is slow and depends on having the same encoder.
- The Dollo assumption ("detail can only be lost") is what the app needs, and AI enlarging breaks it.

### Gaps
- No accuracy figure found for HOTPANTS choosing the right direction.
- Scientific image archives: the SILA paper builds provenance graphs, but its full text was blocked, so how it sets direction is unknown — [record](https://doi.org/10.1038/s41598-022-21535-3).
- No satellite source found with a pixel test for "which product is derived". Not searched deeply.
- Derrien's deterministic AAC detector was not readable.

---

## 3. Theory with practical value

### Takeaway
"Fewer bits needed" and "smaller error" are both unsafe alone. A direction claim needs equal scaling, a noise floor, and an absolute check that one direction really succeeds.

### Cited Findings
- **Regression error comparison (RECI)** predicts each variable from the other and picks the direction with the smaller error. It is proven only when both are **equally scaled**, noise is nearly zero, there is no common cause, and the relation can be inverted — [Blöbaum et al. 2019, arXiv 1802.06698](https://arxiv.org/pdf/1802.06698), sections 2.3 and 3
- It suggests a confidence value: 1 − (smaller error / larger error) (Eq. 23). In one of the four tests shown in the main text, a bigger gap meant a *less* reliable answer. The authors call it a good heuristic in most cases but not reliable in all (section 5.4, Fig. 8)
- RECI's accuracy on 100 real data pairs was about 64-75 % depending on the function used, and on some artificial sets the simplest functions fell below 50 % (Table 3). These are tables of measurements, not images.
- The normalised information distance takes the *larger* of the two one-way description lengths, which makes it symmetric by construction — [Nikvand and Wang, Eq. 2](https://ece.uwaterloo.ca/~z70wang/publications/asilomar19.pdf). The same authors note that raw description length counts all bits equally, relevant or not (introduction)
- Random data has very high description length "even though there is no interesting structure in it". The proposed remedy is to describe a smoothed version instead — [Aaronson et al., arXiv 1405.6903](https://arxiv.org/pdf/1405.6903)
- **Processing only one image creates a false direction.** In brain scans, resampling one of two scans but not the other produced apparent shrinkage of the same order of magnitude as the real disease effect. Treating both alike removed it — [Yushkevich et al. 2010](https://adni.loni.usc.edu/adni-publications/Yushkevich_NeuroImage_2009%20epub.pdf), abstract and Table 2

### Inferences

**Worked example: why "smaller error wins" fails for noise.** Let B = A plus noise of strength 5 levels.
- Making B from A: the noise cannot be predicted, so the error stays 5.
- Making A from B: in smooth areas a little blur removes part of the noise, so the error falls *below* 5.
- "Smaller wins" therefore names **B, the damaged copy**, as the better one.
- With an absolute check, neither direction gets near rounding error, so the answer is "cannot decide". That is correct behaviour.

**Known failure cases and what the two-condition rule does:**

| Case | A makes B | B makes A | Verdict |
|---|---|---|---|
| B blurred, shrunk and enlarged, or JPEG of A, step in the list | reaches the floor | fails | keep A |
| Reversible edit (inversion, rotation, mild tone curve without merged levels) | reaches | reaches | equal; use file facts |
| Noise added to A | fails | fails | cannot decide |
| Noise removed from A, exact method unknown | fails | fails | cannot decide |
| Both damaged differently from a lost original | fails | fails | cannot decide |
| Edit not in the list | fails | usually fails | cannot decide |
| Clean redraw of a poor copy | clean makes poor, if the redraw is faithful | fails | keep the redraw (wrong history, right choice) |
| Flat image or nearly no edges | reaches | reaches | falsely "equal"; needs a minimum amount of detail |
| Slight misalignment | fails at edges | fails at edges | cannot decide; align first |
| AI enlarging of A | fails (new detail) | may reach the floor | **wrong: keeps the AI copy** |

- **The last row is the most dangerous case, because the rule gives a confident wrong answer.** Shrinking an AI-enlarged picture can give back the small original. This matters mainly when pixel sizes differ or when one copy tests as enlarged.
- Description length can serve as a *report* ("how much of A is missing from B"), not as the judge. If used, first drop everything below the noise floor.
- Always send both images through the same steps, including the resampling used for alignment.

### Gaps
- No paper found that computes a one-way compression size between two copies of one picture to decide direction.
- No published noise-floor correction made for this purpose was found.

---

## 4. Many possible steps: help or harm, error bars, "cannot decide"

### Takeaway
There is direct evidence that a more flexible fit can lower direction accuracy even as it lowers the error. No image paper read uses a significance test for direction.

### Cited Findings
- **Colour matching, image families.** Replacing mean-and-variance matching with the more flexible histogram matching *lowered* source accuracy in 7 of 8 single-family comparisons (table in section 1), for example 90.0 % to 85.6 %. With ten mixed one-camera families it helped a lot: 76.8 % to 90.6 % — [Costa thesis, Tables B.1 and B.2](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf)
- **Face images.** The function type with the *lowest* leftover was not the one that best separated forward from reverse; simpler polynomials were — [arXiv 2002.09068, section 5.1 and conclusions](https://arxiv.org/pdf/2002.09068) (trained method)
- **General data.** The RECI authors conclude that simple functions show the asymmetry better than complex ones, possibly because they fit the true direction well and the reverse badly. They say a clear explanation is lacking. Their own table is mixed: the best function type differs per data set — [arXiv 1802.06698, sections 4 and 5.6](https://arxiv.org/pdf/1802.06698)
- **Audio, more step types.** Going from 9 to 13 types reduced correct first guesses of the edit from 87.4 % to 83.5 % — [Gerhardt et al., Table IV](https://zenodo.org/records/10124333/files/WIFS_2023___phylogeny_preprint.pdf) (trained)
- **Pixels are not independent evidence.** If neighbouring pixels are related over r pixels, an n x n image has roughly n²/r² independent samples, not n². Splitting data into separated blocks gives honest error estimates; random pixels do not — [Young 2026, arXiv 2610.08227, abstract](https://arxiv.org/pdf/2610.08227) (preprint)
- Statistical tests for comparing two non-nested models exist (Vuong). The classical version can give wrong error rates in some cases — [Shi, "A nondegenerate Vuong test"](https://users.ssc.wisc.edu/~xshi/research/NDVT-QE.pdf) (search summary only)
- "Cannot decide" rules found: a dead zone plus majority vote ([Milani 2017](https://new.eurasip.org/Proceedings/Eusipco/Eusipco2017/papers/1570347037.pdf)) and an error-ratio limit ([RECI, Algorithm 2](https://arxiv.org/pdf/1802.06698)). Neither was calibrated for a stated error rate.

### Inferences
- **Why flexibility hurts:** a flexible fit also learns to undo damage. If "sharpen" is allowed, blur looks reversible and the asymmetry disappears.
- **So the list should contain only steps that lose information:** shrink and enlarge, JPEG, palette reduction, blur, merging or clipping of levels. Allow reversible steps (colour shift, brightness) in *both* directions. Never allow sharpening, denoising or free-form filters as "damage" steps.
- **Do still try the strongest standard sharpening in reverse, as a challenge.** If it brings B back to A, the blur was mild and nothing much was lost.
- **Keep the choices few and countable.** For example, 20 enlarging factors x 5 methods x 20 JPEG settings is 2,000 tries. With so many tries a chance match on a tiny or flat picture becomes possible. Report the number of tries, and fit on half of the tiles while scoring on the other half.
- **Penalty:** scoring on unseen tiles already punishes overfitting, so no separate penalty formula is needed. If two explanations score equally, take the one with fewer steps.
- **Error bars:** resample whole tiles, not pixels (block bootstrap). Tiles must be larger than the reach of the damage. After a 10x enlargement, neighbouring pixels are related over at least 10 pixels, so a 2000x1400 picture carries at most about 28,000 independent samples.
- **Vote and worst case:** require (a) the overall gap to be clear in nearly all resamples, and (b) no single tile where the losing copy holds something unexplained. Condition (b) catches captions, logos and local retouching.
- An a-contrario rule ("would chance do this less than once in all tries?") fits part (a), but only shows the gap is real, not that the copy is better.

### Gaps
- No study found that adds blur, palette or noise steps to a two-way image test and measures the effect. This must be measured on the project's own pairs.
- No published margin, threshold or error bar for this use.

---

## 5. Separating "only A has this" from "only B has this": ADM and VIF

### Takeaway
ADM's splitting step does separate the two parts, and does so almost symmetrically. Neither metric knows whether a part is real content or damage. Swapped scores mostly measure contrast energy, so they are weak clues at best.

### Cited Findings

**ADM (detail loss and additive impairment)** — formulas read from the [VMAF source, adm_tools.c, `adm_decouple_s`](https://github.com/Netflix/vmaf/blob/master/libvmaf/src/feature/adm_tools.c). The original paper ([Li et al. 2011](https://doi.org/10.1109/TMM.2011.2152382)) was readable only as an abstract.
- Both images are split into wavelet bands (fine detail by size and direction). For each pair of values, reference `o` and test `t`:
  - k = t / o, limited to 0...1
  - preserved part: r = k x o
  - added part: a = t − r
- Exception: if horizontal and vertical detail point the same way within 1 degree, the change counts as contrast change. The preserved part may then exceed the reference, up to a gain limit, which is [100 by default](https://github.com/Netflix/vmaf/blob/master/libvmaf/src/feature/adm_options.h). The "no enhancement gain" version sets it to 1.0 — [VMAF changelog](https://github.com/Netflix/vmaf/blob/master/CHANGELOG.md)
- Detail score = weighted energy of the preserved part / weighted energy of the reference. Newer code also outputs the added part divided by the same reference energy, cut off at 1 — [adm.c, end of `compute_adm`](https://github.com/Netflix/vmaf/blob/master/libvmaf/src/feature/adm.c)
- VMAF itself uses only the detail-loss half — [VMAF feature docs](https://github.com/Netflix/vmaf/blob/master/resource/doc/features.md)

**VIF (visual information fidelity)** — [Sheikh and Bovik 2006](https://live.ece.utexas.edu/publications/2004/hrs_ieeetip_2004_imginfo.pdf), Eq. 14 and section "Properties of VIF"; [VMAF vif_tools.c](https://github.com/Netflix/vmaf/blob/master/libvmaf/src/feature/vif_tools.c)
- In each small window the test is modelled as gain x reference + noise: g = covariance / reference variance; leftover variance s = test variance − g x covariance.
- Score = sum of log(1 + g² x ref variance / (s + n)) divided by sum of log(1 + ref variance / n), where n is an assumed eye-noise constant, [2.0 by default in VMAF](https://github.com/Netflix/vmaf/blob/master/libvmaf/src/feature/float_vif.c).
- **Above 1:** the authors say a linear contrast increase without added noise gives VIF above 1, which they read as better quality than the reference. Their example scores 1.10, against 0.07 for blur and 0.10 for JPEG (Fig. 6). Clipping, rounding or display limits can cancel the gain.
- In windows where the reference is nearly flat, VMAF's code replaces the formula with 1 − test variance x a very small constant (vif_tools.c).

**Are high scores trustworthy?** Pre-processing raised VMAF by up to 218.8 % and the "no enhancement gain" version by up to 23.6 %, while perceived quality mostly fell or stayed the same — [arXiv 2107.04510, abstract](https://arxiv.org/pdf/2107.04510)

**Work that drops the perfect-reference assumption:** A-FINE (CVPR 2025, **trained**) combines closeness to the reference with naturalness of the test image. It calls itself one case of a wider family of asymmetric measures and warns it can be biased when the reference is poor — [arXiv 2503.11221, abstract and conclusion](https://arxiv.org/pdf/2503.11221)

### Inferences (algebra on the formulas above; not run on images)

**ADM swapped**
- If both values have the same sign, the preserved part is simply the smaller of the two. That is **the same whichever image is the reference**. If signs differ, it is zero both ways.
- So ADM (with gain limit 1.0) splits the pair into three parts: shared, only in A, only in B. "Detail loss" with A as reference *is* "added impairment" with B as reference.
- The two swapped detail scores therefore have nearly the same top line and differ mainly in the bottom line, the energy of each reference. Their ratio says "which copy has more fine energy". **Noise, ringing and oversharpening win that contest.** Contrast masking changes this slightly.
- With the default gain limit of 100 the split is no longer symmetric. Use 1.0 for this purpose.

**VIF swapped**
- With correlation c between the windows, the top line becomes log(1 + c² x test variance / ((1 − c²) x test variance + n)). For well-textured windows this is about the same in both directions. The bottom line is the log variance of the reference.
- So VIF(A as reference) below VIF(B as reference) mostly means A has more local variance. Same weakness as a sharpness score.
- For a pure contrast change the two swapped scores are exact inverses in each window (one above 1, one below; product 1). **The product measures what was lost; the ratio only measures contrast.** The product has no direction.
- **Trap for flat graphics:** by the flat-window rule, JPEG speckle on a flat background costs almost nothing. With test variance 100 the window still scores about 0.99. VIF is nearly blind to the most visible JPEG damage in logos.

**Useful combination: let reproduction judge the parts**
1. Align, then split into shared, only-A and only-B parts per tile.
2. Produce B from A with the best damage step.
3. If the produced picture also shows the only-B part (same ringing, same blocks), that part is **explained damage**.
4. If only-B remains unexplained, it is **possible real content**. Keep both copies.
5. Repeat from the other side.

This answers "a JPEG both loses detail and gains artefacts": the gained part is recognised because processing A *predicts* it, not because it looks like an artefact. I found no paper that does this.

### Gaps
- No study found that swaps the two images in ADM or VIF to decide direction.
- The masking and contrast-sensitivity details of the 2011 ADM paper were not checked against VMAF's code.

---

## 6. Public datasets with known history

### Takeaway
No dataset found has all four: known history, same-size pairs, graphics, and WebP or palette damage. Reference-and-damaged-copy sets cover parts and give direction for free. Generating our own pairs from clean sources is still needed.

### Cited Findings

| Dataset | Contents | Useful for | Missing |
|---|---|---|---|
| [SCID](https://eezkni.github.io/publications/ESIM.html) | 40 screen images, 1,800 damaged copies at 1280x720. [Nine types](https://arxiv.org/pdf/2008.05396): noise, blur, motion blur, contrast, saturation, **palette with dithering**, JPEG, JPEG 2000, HEVC | **Best match for graphics and text** | WebP, enlarging |
| [KADID-10k](https://database.mmsp-kn.de/kadid-10k-database.html) | 81 photos, 25 types x 5 levels, 10,125 copies. Includes 3 blurs, JPEG, noise, **denoise**, colour quantisation, pixelate, sharpening, contrast | Widest range of single edits | Graphics, WebP |
| [CID22](https://cloudinary.com/labs/cid22) | 250 references, about 22,000 copies in JPEG, **WebP, AVIF, HEIC**, JPEG XL, JPEG 2000. CC BY-SA 4.0 | Modern codecs | Blur, palette, resizing; graphics not stated |
| [CQ100](https://data.mendeley.com/datasets/vw5ys9hfxw/3) | 100 clean 24-bit images for palette research, permissive licence (search summary) | Clean starting images | Damaged copies |
| TID2013 | 25 photos, 24 types x 5 levels, incl. palette with dither ([summary](https://arxiv.org/pdf/2010.09414), search result only) | Overlaps KADID-10k | Graphics, WebP |
| [UNICAMP families](https://www.ic.unicamp.br/~rocha/pub/communications.html) | The image families of Dias et al.; link sent on e-mail request | Multi-step history | Blur, palette, graphics, WebP |
| [Reddit provenance set](https://arxiv.org/pdf/1801.06510) | Real Photoshop contests; history taken from comment replies | Real edits | Mostly montage, not quality loss |
| [IDMT audio phylogeny](https://doi.org/10.5281/zenodo.8135331) | 120 audio families | Not images | - |

### Inferences
- In SCID, KADID-10k and CID22 each damaged file has exactly one known parent, so "reference against copy" is a labelled pair. But every damaged copy is *one step* from a clean source. They cannot test "both copies damaged".
- Two damaged copies of the same reference make a good test for "cannot decide".
- References may have their own past (camera JPEG, earlier resizing). "Reference" means "better in this pair", not "never processed".
- KADID-10k "denoise", "sharpen" and "contrast" are the right stress tests, because the direction rule should mostly refuse to answer there.
- For enlarging, palette without dithering, WebP saved as PNG, and combinations, copies must be generated. Follow Dias: **use a different library to create the damage than to test it.**

### Gaps
- Licences for SCID and KADID-10k are stated only as free for research; no named licence found.
- Access to the NIST provenance sets was not checked.

---

## 7. What this means for the design (all reasoning, to be tested)

### Takeaway
Trust the test only as a proof of "nothing would be lost", not as a contest between two scores.

### Cited Findings
- None new. This section combines sections 1-6.

### Inferences

**Proposed test, in order**
1. Align both copies, treating both the same way. Refuse if there is too little detail.
2. Fit a short list of information-losing steps from A to B and from B to A, singly and in pairs. Choose settings on half of the tiles.
3. On the other half, compute for each direction: leftover / expected error (rounding, JPEG step), and share of the A-B difference explained.
4. Decide:

| Result | Verdict |
|---|---|
| A makes B down to expected error; B clearly does not make A; no unexplained tile | Keep A |
| Both succeed | Equal; use file facts |
| Neither succeeds | Cannot decide; keep both |
| One succeeds overall but some tiles are unexplained | Cannot decide; show those tiles |
| Success only with an implausible or very complex step | Cannot decide |

**What would make me reject the idea**
- If the "expected error" cannot be set reliably because the enlarging method or encoder is unknown, the good direction will rarely reach the floor and most pairs will end as "cannot decide". This is the most likely practical problem.
- Test it first: how close does a *slightly wrong* enlarging method get, compared with how badly the reverse fails? The gap between those two numbers decides whether the method is usable. For 10x enlarging I expect a large gap; for 1.1x or JPEG quality 95, possibly none.

**Suggested minimum evidence:** on pairs from sources never used for tuning, count wrong choices separately from refusals, per damage type, and include the noise and AI-enlarging cases from section 3.

### Gaps
- Margins, floor values and refusal rates are unknown for every damage type.
- Speed of fitting pairs of steps is unknown. The audio figures suggest that trying everything costs about 6 times more than targeted detection.
