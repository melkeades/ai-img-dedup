# Deterministic traces of earlier JPEG compression, and telling which of two aligned copies was compressed harder

Researched 2026-12-26. "QF" = the 1-100 quality number of the common IJG/libjpeg encoder. "Step" = one number of a JPEG quantisation table (8x8 integers; a bigger step = more loss). "Grid" = the 8x8 block layout. "FPR" = false positive rate on never-compressed pictures.

Reading status: **[full]** = I read the full text or the code. **[abstract]** = only an abstract or a search-engine rendering of it. Numbers marked "read from chart" are my estimates from a figure.

**Short answer for the engineer**
1. For "was this PNG/BMP ever a JPG?", the strongest published non-trained test is the rounding-noise variance test of Li et al. 2015 (one number, one threshold; 100% found at 1% FPR for QF 90-100 at 256x256 grey). It says yes/no but **not how hard**.
2. For "how hard?", recover the steps from the DCT coefficients (factor histogram, or the IPOL estimator with controlled false alarms) and compare steps between the copies.
3. Pixel blockiness measures are the weakest family at QF 85-95 and are fooled by plain resizing.
4. After resizing, all 8x8 tests must be run on the picture scaled back to its JPG size. The published work on this is thin.
5. None of the accuracy figures below were measured on flat graphics, text or screenshots. That is the biggest evidence gap for this use.

---

## 1. How exactly do the methods work?

### Takeaway
There are four families: (a) jumps at block borders, (b) DCT coefficients sitting on multiples of the step, (c) counting zeroed coefficients, (d) size of the rounding noise after one more DCT. Families b and d carry far more information at high quality than family a.

### Cited Findings

**Fan and de Queiroz 2003 [full]** - [PDF](https://image.unb.br/queiroz/papers/quant_estimation_jpeg.pdf)
- Detection (Sec. II): in every 8x8 block compute Z' = |A-B-C+D| on 4 neighbouring pixels in the block centre, and Z'' = |E-F-G+H| on the same 4-pixel pattern straddling the corner where four blocks meet. Build normalised histograms of Z' and Z'' over the image. The score K is the difference between the two histograms. "Compressed" if K > 0.25, a threshold "found empirically" (Sec. V).
- Finding the grid (Eq. 3): try the 64 offsets and take the one where the neighbour differences are largest.
- Step estimation (Sec. III-IV): skip blocks containing 0 or 255 (clipping) and uniform blocks. Rounding pixels to integers adds roughly Gaussian noise of variance 1/12 to each DCT coefficient, with a hard bound. For each coefficient choose the step q with the maximum likelihood of the data lying near multiples of q; a second term penalises too-small q (otherwise every divisor of q fits). Only candidates around the highest histogram peak outside zero, plus or minus 1, and their integer fractions are tested. If no peak exists outside zero, the step is "undetermined".
- If the table is assumed to be a scaled standard table, only the one scale number is estimated (Eq. 16-17).

**Neelamani et al. 2006 [full]** - [PDF](https://image.unb.br/queiroz/papers/neelsh-journal.pdf)
- Extends the above to colour. Dictionary version (Sec. V-B): for each candidate colour space and chroma upsampling method, convert the picture, undo the upsampling (average down, or deconvolve then downsample), run the step estimator per channel, keep the combination with the highest total probability.
- Settings used: noise limits 0.5 / 0.75 / larger for no subsampling / plain repetition / smoothed upsampling; AC range parameter 6; step search 1-100.
- Blind version (Sec. VI-VIII): with no subsampling and a linear colour transform, the 3-channel DCT vectors lie on a skewed 3-D lattice; lattice reduction (LLL) recovers colour transform and steps. **It does not work with chroma subsampling.**
- Evidence is thin: worked examples on Lena, plus a statement that other images "performed equally well"; no error-rate table.

**Luo, Huang, Qiu 2010 [not read; described by later papers]**
- Detection feature: compare the number of DCT coefficients in (-1,1) with the number in (-2,-1] and [1,2). JPEG empties the second range. Step estimate: position of the first/highest non-zero histogram peak. Described in [Yang et al.](https://yang-jq.github.io/pdfs/paper.pdf) (Sec. 1) and [Li et al.](https://oar.a-star.edu.sg/communities-collections/articles/13117) (Sec. I).

**Factor histogram, Yang et al. 2015 [full]** - [PDF](https://yang-jq.github.io/pdfs/paper.pdf)
- Take 8x8 DCT of all blocks without 0/255 pixels, round coefficients to integers, histogram them, set bins -1, 0, 1 to zero.
- h(x) = share of coefficients divisible by x. In never-compressed pictures h falls steadily with x; after JPEG it has a bump at the step.
- Detection: s = max over x of [h(x) - h(x-1)], pooled over all 63 AC frequencies. "Compressed" if s >= a threshold trained per image size (Eq. 7). The paper does not print the threshold values.
- Step per frequency: the largest x with h(x) >= 0.7 (Eq. 8; authors say 0.6-0.8 all work).

**IPOL 2022 table estimator, Nikoukhah et al. (JPEGQ) [full text and code]** - [article](https://ipol.im/pub/art/2022/399/article.pdf), [code](https://github.com/tinankh/JPEGQ)
- Y = round(0.299R+0.587G+0.114B); 8x8 DCT on grid (0,0). For each of 63 AC coefficients and each q = 1..255: V = round(v/q); ignore V = 0; error e = 2|v/q - V| in [0,1]; s = sum of e over the n remaining blocks.
- Null model: with no quantisation, e is uniform on [0,1], so s follows the Irwin-Hall distribution. NFA = 64 x 63 x 255 x P(S_n <= s). Accept q if NFA < 1, keep the q with the smallest NFA.
- Code uses log10 and the smaller of two upper bounds: `n*log10(s) - 0.5*log10(2*pi) - (n+0.5)*log10(n) + n*log10(e)` and Hoeffding `-2t^2/n * log10(e)` with t = n/2 - s. Output is the step or "-", plus log10(NFA) as a confidence per coefficient.
- "NFA < 1" means at most about one false step per picture is expected **if the uniform model holds**.

**ZERO 2021, Nikoukhah et al. [full text and code]** - [article](https://www.ipol.im/pub/art/2021/390/article.pdf), [code](https://github.com/tinankh/ZERO)
- For every 8x8 window at **every pixel position**, compute the DCT and count AC coefficients with |c| < 0.5. Each pixel votes for the grid offset (1 of 64) of the window with most zeros among the 64 windows covering it. Ties, a 7-pixel border, and blocks constant along rows or columns do not vote.
- NFA = 64^2 x (X*Y)^2 x BinomialTail(n/64, votes/64, 1/64). Grid found if NFA < 1. The offset tells whether the picture was cropped.
- Gives presence, offset and a confidence. It does **not** measure compression strength.

**IPOL 2020 blocking-artefact grid detector [full]** - [article](https://www.ipol.im/pub/art/2020/283/article.pdf)
- Cross-difference C = |I(x,y)+I(x+1,y+1)-I(x+1,y)-I(x,y+1)|; local maxima vote for x mod 8 and y mod 8 inside windows; binomial test; needs both directions with NFA < 1.

**Rounding-noise variance, Li, Ng, Li, Tan, Huang 2015 (TIFS) [full]** - [open copy](https://oar.a-star.edu.sg/communities-collections/articles/13117)
- Y = 8x8 DCT of the luminance on the grid, z = Y - round(Y), compute the variance of z over **all** coefficients (DC and AC).
- Theory: never compressed -> up to 1/12 = 0.0833; once JPEG-compressed -> at most 0.0638; all-ones table (QF 100) -> at most 0.0548 (Eq. 7, 10, 11).
- Decision: compressed if variance <= T. T for 1% FPR: 0.0822 (256x256), 0.0817 (128x128), 0.0802 (64x64), 0.0775 (32x32) (Table I).
- For large pictures: apply it per tile (128, 64 or 32 px) and call the picture compressed if at least half the tiles are (Sec. V-A).

**Step estimation from the same noise, Li et al. 2015 (TIP) [full]** - [open copy](https://oar.a-star.edu.sg/communities-collections/articles/13116): looks for the local minimum of the noise statistic over candidate steps, with rules to reject minima at false multiples.

**Blockiness measures**
- Wang, Sheikh, Bovik 2002 [full text and code] - [paper](https://ece.uwaterloo.ca/~z70wang/publications/icip02.pdf), [code](https://ece.uwaterloo.ca/~z70wang/research/nr_jpeg_quality/jpeg_quality_score.m): B = mean |difference| across column 8, 16, ...; A = (8 x mean |difference| - B)/7; Z = rate of sign changes of the difference. Averaged over both directions. Score = -245.8909 + 261.9373 x B^-0.02398886 x A^0.01601664 x Z^0.00642859, about 1 (bad) to 10 (good). Constants were fitted to 120 grey images, so it is a fitted formula. Grid fixed at (0,0), period 8.
- GBIM (Wu and Yuen 1997) [described by a later thesis, original not read]: border differences weighted by a masking model for brightness and texture, divided by the same measure at all other pixels - [Liu, TU Delft thesis, Ch. 2](https://repository.tudelft.nl/file/File_6e947961-3c47-41a4-8868-6fa58c7b569e). The thesis says it is slow, weak on textured pictures, and needs the grid position to be known.
- Muijs and Kirenko 2005, as coded in FFmpeg `blockdetect` [code] - [source](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_blockdetect.c): each pixel difference is divided by the sum of 6 neighbouring differences (minimum 1); sum along columns/rows; for each period from `period_min` (3) to `period_max` (24, hard limit 64) take mean at grid positions / mean elsewhere; keep the maximum. Offset is not searched. Comments say it also tries to find grids on scaled images.

**JPEG ghosts, Farid 2009 [full]** - [PDF](https://farid.berkeley.edu/downloads/publications/tifs09.pdf): re-save at many qualities and plot the squared pixel difference. The curve has a minimum at the last quality and a **second minimum at an earlier, lower quality**. Must be tried at all 64 offsets if the grid was shifted.

**Exact compatibility, Levecque, Butora, Bas (v2 April 2025) [read in part]** - [arXiv 2408.17106](https://arxiv.org/abs/2408.17106): asks whether any set of integer JPEG coefficients could produce this exact 8x8 pixel block. If none exists, the block did not come straight out of that decoder with that table.

**Double JPEG detection**
- Known classes: periodic peaks/holes in DCT histograms (Lin; Bianchi and Piva), first-digit (Benford) statistics, ghosts, block convergence at identical quality. Summaries in [Korus 2018](https://arxiv.org/pdf/1811.12915) [read in part] and [Pasquini et al. 2016](https://gpsc.uvigo.es/wp-content/uploads/2016/12/HQ_multipleJPEG.pdf) [read in part].

### Inferences
- The rounding-noise test and the coefficient tests need the exact grid offset. For possibly cropped copies: find the offset first (ZERO), or run the cheap variance test at all 64 offsets and take the minimum. With 64 tries the 1% threshold must be tightened.
- Li's paper does not say whether luminance was rounded before the DCT; the IPOL code does round it. This changes the noise level, so thresholds cannot be copied blindly.

### Gaps
- Not read in full: Luo 2010, GBIM 1997, Muijs and Kirenko 2005, [Thai et al. 2017](https://doi.org/10.1109/TIFS.2016.2604208) (download blocked), [the 2017 "fake uncompressed images" paper by Zhang et al.](https://biomedicaloptics.spiedigitallibrary.org/journals/journal-of-electronic-imaging/volume-26/issue-03/033028/High-quality-JPEG-compression-history-detection-for-fake-uncompressed-images/10.1117/1.JEI.26.3.033028.full).
- Fan's equation 2 did not survive text extraction; the description of K comes from the surrounding text and Fig. 3c.

---

## 2. Reported accuracy and false positives

### Takeaway
For natural photos of 64x64 or more, presence of an earlier JPG at QF 50-95 is close to solved by coefficient or noise tests. Pixel blockiness falls apart above QF 90. Recovering the actual steps is much less certain in colour pictures, but the **low-frequency** steps are the reliable ones.

### Cited Findings

**Presence, true positives at 1% FPR** (3,000 photos from BOSSbase, NRCS, UCID; [Li et al. TIFS 2015](https://oar.a-star.edu.sg/communities-collections/articles/13117), Tables III and VII):

| QF | Noise variance, grey 256 | Luo ratio, grey 256 | Noise variance, colour with halved chroma, 256 | same, 64x64 | same, 32x32 |
|---|---|---|---|---|---|
| 100 | 100.00 | 0.20 | 99.97 | 99.13 | 97.53 |
| 98 | 100.00 | 42.37 | 99.93 | 98.73 | 96.13 |
| 95 | 100.00 | 100.00 | 99.90 | 98.47 | 95.67 |
| 90 | 100.00 | 100.00 | 99.90 | 98.53 | 95.47 |
| 85 | 100.00 | 100.00 | 99.87 | 98.47 | 95.03 |
| 75 | 100.00 | 99.97 | 99.80 | 97.90 | 95.13 |
| 50 | 100.00 | 99.97 | 99.83 | 97.97 | 94.80 |

- Real web pictures, same paper, Table X: 15,000 web JPGs vs 10,000 uncompressed photos, 64x64 tiles, half-the-tiles rule: 98.87% of JPGs found, 99.38% of clean pictures accepted (0.62% false positives).
- The same paper's Fig. 3 shows QF 75 and QF 90 piled on the same variance (about 0.064). QF 100 sits lower. So the variance does not order quality.

**Presence, independent comparison** on UCID 512x384 ([Mathematical Biosciences and Engineering 2019](https://aimspress.com/aimspress-data/mbe/2019/5/PDF/mbe-16-05-277.pdf), Table 1), percent correct:

| Method | 60 | 80 | 85 | 90 | 95 | 96 | 97 | 98 | 99 | never compressed |
|---|---|---|---|---|---|---|---|---|---|---|
| Fan blockiness | 97.10 | 96.00 | 95.14 | 89.78 | 69.14 | 59.80 | 48.33 | 25.53 | 17.27 | 84.10 |
| Factor histogram | 99.90 | 100 | 100 | 99.80 | 98.69 | 96.58 | 88.74 | 78.16 | 39.79 | 96.59 |

- So in that test the Fan measure wrongly flagged 15.9% of clean photos and the factor histogram 3.4%.
- **Conflict:** Yang's own paper reports about 90% or more at QF 98 for sizes above 64x64 ([Sec. 4.1, Fig. 5](https://yang-jq.github.io/pdfs/paper.pdf)); the independent test gives 78%. Test sets and threshold training differ.
- Yang's average over QF 50-99, 5,000 grey photos (Table 1): factor histogram 99.94 / 99.74 / 99.14 / 97.60 / 93.16% at 256 / 128 / 64 / 32 / 16 px; Fan 90.30 / 80.24 / 64.20 / 54.72 / 50.98%.
- Fan's own evidence is 10 pictures (Table I): at QF 90 two of ten fall below the 0.25 threshold (0.1855, 0.1794); one never-compressed picture (Cameraman) already scores 0.2279. The conclusion's "as high as 95" is not backed by Table I, which has no QF 95 column. [PDF](https://image.unb.br/queiroz/papers/quant_estimation_jpeg.pdf)
- ZERO: detects QF 99 on a 512x512 example with log10(NFA) = -296; fails at QF 100 and QF 1 ([Sec. 7.1, 8.1](https://www.ipol.im/pub/art/2021/390/article.pdf)). It reports examples, not a rate over a dataset.

**Recovering the steps**
- Colour pictures with halved chroma, percent of all 64 steps exactly right ([Li et al. TIP 2015](https://oar.a-star.edu.sg/communities-collections/articles/13116), Table II, 128x128):

| QF | Li noise model | Neelamani likelihood | Lin spectrum | Luo peak |
|---|---|---|---|---|
| 98 | 97.71 | 59.52 | 95.67 | 78.90 |
| 95 | 88.36 | 65.24 | 86.99 | 77.03 |
| 90 | 73.83 | 67.68 | 74.96 | 68.68 |
| 85 | 63.29 | 59.60 | 67.33 | 61.12 |
| 75 | 47.96 | 47.05 | 55.98 | 50.23 |
| 50 | 29.57 | 30.53 | 40.96 | 36.28 |

- The low figures at low quality count high frequencies where every coefficient became zero. Restricted to the first 20 AC frequencies, grey, QF 50-99 average, the factor histogram gets 99.24 / 98.35 / 96.58% at 256 / 128 / 64 px ([Yang, Table 2](https://yang-jq.github.io/pdfs/paper.pdf)).
- Fan's step estimator over 7 pictures x 64 steps: errors near zero, "undetermined" grows as quality falls; correct share is highest around QF 90-95 (Fig. 6). With the scaled-standard-table assumption: no errors in their tests.
- IPOL estimator: one photo at 3000x2000 px gave all 63 steps right for QF 90-100; at QF 80 and below only missing entries, no wrong ones (Fig. 8-9). On 75x50 px crops at QF 93, a flat crop gave few steps and a textured crop gave most (Fig. 11). No dataset-wide error rate is given. [Article](https://ipol.im/pub/art/2022/399/article.pdf)

**Block-grid methods as a class:** in a 4,620-image test of locating edits with both qualities in 80-100, the two grid-based detectors separated edited from clean areas at only 64.5% and 64.2%, against 88.5% for the coefficient-histogram method of Bianchi and 84.6% for a neural network ([Korus, Fig. 1](https://arxiv.org/pdf/1811.12915)). Different task (localised edits), but it shows the ordering.

### Inferences
- For ranking, compare only steps that **both** copies yield with confidence, mostly low frequencies. "Undetermined because everything is zero" is itself a sign of strong compression, but only if the other copy has energy at that frequency.

### Gaps
- No published accuracy for these methods on graphics, text, screenshots or drawings was found.

---

## 3. What breaks each method

### Takeaway
Flat or synthetic content breaks the statistical assumptions, plain resizing breaks the grid tests **and can invent a grid**, and re-saving at lower quality wipes the older history.

### Cited Findings
- **Resizing invents grids.** An *uncompressed* picture simply enlarged 2x gave a "meaningful" JPEG grid in 10,473 of 14,400 windows (72%) with the blocking-artefact detector ([IPOL 2020, Sec. 4.2, Fig. 11](https://www.ipol.im/pub/art/2020/283/article.pdf)). The authors list periodic patterns with period 8 as the method's main limitation.
- ZERO on a JPG stretched from 512 to 520 px high reported **8 different** global grids, one per vertical offset ([Sec. 8.5](https://www.ipol.im/pub/art/2021/390/article.pdf)). Several grids at once is thus a resizing warning.
- **High quality.** Fan degrades above QF 90 (table above); grid detector may fail at QF 98-100 on small images (IPOL 2020, Sec. 4.1); ZERO cannot see QF 100; factor histogram drops from QF 97 up; the noise test still works at QF 100.
- **Very strong compression.** ZERO finds nothing at QF 1 because constant blocks do not vote (Sec. 8.1). Step estimators lack non-zero samples.
- **Flat areas.** ZERO: saturated or constant areas give ties and no votes (Sec. 3.5, 8.3); before the authors excluded blocks constant along one direction, a blurred photo background produced false detections (Fig. 7). IPOL 2022: few steps recovered in flat crops. Ghosts: areas with variance below 2.5 grey levels had to be excluded ([Farid, Sec. III](https://farid.berkeley.edu/downloads/publications/tifs09.pdf)).
- **Crops off the grid.** The IPOL estimator returns nothing at offset (4,4) but gives weak, partly wrong steps at offsets one pixel away in one direction (Sec. 4.5). Choose the offset with the strongest confidence.
- **Clipped pixels** (0 or 255) add large unmodelled errors; Fan, Neelamani and Yang exclude such blocks.
- **Chroma subsampling** costs little for presence (tables VI vs VII in Li TIFS), but lowers step accuracy, mostly below QF 90 (Li TIP, Sec. V-D). ZERO and the IPOL estimator ignore chroma.
- **Later re-saving.** When the second quality is lower than the first, "all blocks become compatible" and the earlier trace is gone ([arXiv 2408.17106](https://arxiv.org/abs/2408.17106), Sec. V). ZERO keeps the older grid only if the second save is milder and the grids are not aligned (Sec. 7.3).
- **Different decoder.** Exact compatibility breaks if the DCT variant is guessed wrong (same paper, Fig. 9).
- **Compiler differences** can flip borderline ZERO results between systems (Sec. 7.10).

### Inferences (not published; test before relying on them)
- **Noise-variance test on flat graphics gives false positives by construction.** A constant block has integer DC and zero AC, so z = 0 and the variance is far below the threshold. The paper only proves an *upper* bound for clean pictures; its test sets are photos. Skip constant and near-constant blocks, and require a minimum count of busy blocks.
- **IPOL estimator on synthetic graphics:** repeated identical edges or tiles give the same few coefficient values again and again. Those are not uniform or independent, so the "at most one false alarm" promise does not hold. Demand agreement of several frequencies with one plausible table, and a clearly best offset.
- **Pixel art or nearest-neighbour enlargement by 2, 4 or 8** produces true period-8 structure and will look like a grid.
- **Deblocking or blur** removes border jumps first (hurting family a) and also pulls coefficients off their multiples (families b and d). I found no published numbers for this in the sources read.
- Text helps the coefficient tests (many non-zero coefficients) but hurts blockiness tests, since real edges swamp the border jumps.

### Gaps
- No measured robustness to modern learned deblocking, sharpening, or WebP/HEIC/AVIF re-saves was found.

---

## 4. JPG files: what can be read exactly, and how far does it rank two JPGs?

### Takeaway
Tables, subsampling and image size are exact. They describe **only the last save**. They rank two JPGs well when both were saved once from the same source, and mislead when a bad JPG was saved again at high quality. That case is exposed by finding coarser steps in the pixels than the header states.

### Cited Findings
- The header must carry the tables, because decoding needs them ([IPOL 2022, Sec. 1](https://ipol.im/pub/art/2022/399/article.pdf)). The JPEG standard does not define a table per quality number; equal QF can mean different tables (Sec. 2).
- ImageMagick's quality number is a guess: it sums all table entries and four selected entries, looks them up in fixed 101-entry lists, and logs "exact" or "approximate" ([coders/jpeg.c, JPEGSetImageQuality](https://github.com/ImageMagick/ImageMagick/blob/main/coders/jpeg.c)).
- Encoder signature: Photoshop's 13 levels each had their own table, none shared with 204 cameras ([Farid 2006, Sec. 3.1](https://farid.berkeley.edu/downloads/publications/tr06a.pdf)). In 337,626 Flickr photos, table alone was unique for only 5.1% of camera/resolution entries; with resolution 26.6% ([Farid 2008](https://farid.berkeley.edu/downloads/publications/tr08.pdf)). Good for "which software family", not proof.
- **Re-save at higher quality, worked example:** QF 90 then QF 98, same grid. The header says QF 98; the IPOL estimator returned mostly the QF 90 table, with 17 of 63 steps off by 1 and 5 showing the QF 98 step ([Sec. 4.4, Fig. 12](https://ipol.im/pub/art/2022/399/article.pdf)). With a 4-pixel crop between saves, both tables were recovered at their two offsets (Fig. 16).
- Ghosts at 1% FPR, 200x200 px region, final quality 40-90: found 14.8 / 52.6 / 88.1 / 93.8 / 99.9% for a quality gap of 5 / 10 / 15 / 20 / 25 ([Farid 2009, Table I](https://farid.berkeley.edu/downloads/publications/tifs09.pdf)). Small gaps are often missed.
- First-table estimation from 64x64 patches with final QF 90 ([arXiv 2008.03206, Table I](https://arxiv.org/pdf/2008.03206)): the histogram method of Galvan et al. gets 0.52-0.74 for first QF 55-85, and 0.00 once the first QF is 90 or more. With final QF 80 it is 0.00 from first QF 80 up.
- High-quality double saves (both QF >= 90): a decision tree over two statistical tests reached >= 97.5% on single saves and >= 99% when the first quality was lower ([Pasquini et al.](https://gpsc.uvigo.es/wp-content/uploads/2016/12/HQ_multipleJPEG.pdf)). The tree is trained, so comparison only.
- Same-table re-save: accuracy 99.4% at QF 95 but 55% at QF 90 on 128x128 for the noise method; the older Huang method 99.3% and 75% ([arXiv 1405.7571, Table I](https://arxiv.org/pdf/1405.7571)). Such a re-save loses little.

### Inferences
- Rank two JPGs by **comparing steps frequency by frequency**, not by QF. For a coefficient that survives, expected squared error is about q^2/12; for one that is zeroed, it is that coefficient's own energy. Summing gives an estimated pixel error that also works for custom tables. If one table is smaller or equal everywhere, the ranking is clean.
- Give chroma halving its own penalty: it matters for coloured text and graphics, little for photos.
- Simple exposure rule: decode the JPG, estimate steps, and if several low-frequency steps are clearly coarser than the header's, treat the estimated table as the true quality.
- Reading coefficients straight from the JPG file avoids rounding noise and is better than decoding to pixels, when the grids match.

### Gaps
- No study was found that measures how often header-based ranking picks the wrong copy in real collections.

---

## 5. Copies resized after JPEG

### Takeaway
Two workable ideas exist: find the stretched grid period in the pixels, or guess the scale, undo it, and run the normal 8x8 tests. The second is stronger but published detail and numbers are mostly behind paywalls. An 80-pixel period is outside the range tested by anyone I could read.

### Cited Findings
- **Finding a stretched grid, Liu and Heynderickx 2009 [read in thesis]:** sum |neighbour difference| along columns to get a 1-D signal, subtract its median-filtered version (window 9 for width 384), find the period with a Fourier transform, then the offset by summing at each candidate offset. Works separately per direction. Shown for a 2x enlargement (period 16) and a 4/3 x 7/3 enlargement (blocks about 11x19), where GBIM and another fixed-grid measure reported "no blockiness" on a visibly blocky picture. Single examples, no error rates. [Thesis Ch. 2](https://repository.tudelft.nl/file/File_6e947961-3c47-41a4-8868-6fa58c7b569e), [article](https://doi.org/10.1155/2009/263540)
- **Unknown block size, Luo, Huang, Qiu 2008 [full]:** two cross-differences compared per pixel give a yes/no map; erosion with a 5-pixel line keeps only long straight borders; average, subtract a 3-wide median, choose the period with the least leftover noise. 1,338 photos of 512x352: 89.16% average over block sizes 4-64 and QF 50-90, vs 50.01% for the older gradient method. Read from chart: 8x8 blocks about 0.93 at QF 90; **64x64 blocks about 0.90 at QF 50, 0.67 at QF 80, 0.35 at QF 90**. [PDF](https://people.cs.nott.ac.uk/pszqiu/webpages/Papers/A%20Novel%20Method%20for%20Block%20Size%20Forensics%20Based%20on%20Morphological%20Operations.pdf). These were real larger DCT blocks with sharp borders, **not** enlarged 8x8 blocks.
- **"JPEG Compression Forensics against Resizing", Dong and Wang 2016 [abstract]:** exposes block borders with a spatial filter and a "Gaussian transformation", and works for any block size, on the reasoning that resizing changes the block size but does not destroy the borders. Claims parity with earlier methods when there is no resizing. No numbers seen. [IEEE](https://ieeexplore.ieee.org/document/7847051/)
- **Bianchi and Piva 2012 [abstract and later descriptions]:** for JPG -> resize -> JPG. Estimate candidate resize factors, undo each, and measure how closely the DCT coefficients then sit on a lattice; above a threshold it is declared, giving both the resize factor and the first quality. [IEEE](https://ieeexplore.ieee.org/document/6412637/), [record](https://flore.unifi.it/handle/2158/790373). A later paper lists it at 1024x1024 images with 512x512 patches and says this kind of method degrades quickly below 512x512 ([arXiv 2003.01364](https://arxiv.org/pdf/2003.01364)).
- **2024 follow-up [abstract]:** primary step estimation on resized and re-saved JPGs using the DCT distribution of the inverse-resized picture, a likelihood function and filtering; 1,000 UCID images. It states that resizing "remains a challenge" for step estimation. [Springer](https://link.springer.com/article/10.1007/s11042-024-19376-5)
- **Old JPEG traces help find resizing:** Kirchner and Gloe 2009 [abstract], [record](https://www.wi.uni-muenster.de/publication/27018).
- Patents also treat scaled grids as a known problem, e.g. [US9569856](https://patents.google.com/patent/US9569856B2/en) (block size and offset from filtered edge differences).

### Inferences for "shrink to 10%, JPG, enlarge 10x to BMP"
- **Do not hunt for an 80-pixel grid first.** Smooth enlargement spreads each border jump over about 10 pixels, so single-pixel differences shrink about tenfold. FFmpeg's detector cannot even be set beyond period 64. A 1000-pixel picture has only 12 such borders per direction.
- **Do this instead:** detect the enlargement (the picture holds almost no fine detail; the other copy does), scale back to the small size, run the 8x8 tests there. With nearest-neighbour enlargement the small JPG's pixels come back exactly. With bilinear or bicubic they come back only approximately, because sample positions usually do not coincide and rounding was added; whether the coefficient tests survive is **untested in anything I read**.
- Size limit: 2000 px -> 200 px leaves 25 x 25 blocks, enough by the tables above (64x64 px already works). 600 px -> 60 px leaves 7 x 7, near the floor.
- For choosing the better copy, the lost resolution already decides this case. The JPEG evidence is only a tie-breaker.
- Mild resizing (say 90% or 110%) is the hard case: no large detail loss, grid gone, coefficients smeared. Expect "unknown" often.

### Gaps
- Full texts of Dong and Wang, Bianchi and Piva 2012, and the 2024 paper were not reachable. Their accuracy figures are unverified and deliberately not quoted.
- No source tests scale factors near 10x.

---

## 6. With two aligned copies

### Takeaway
I found **no paper that does exactly this**: use one copy's perfectly flat areas to expose JPEG speckle in the other, without a trusted original. The pieces are published separately, and the closest complete idea is the "which is the parent" comparison from image family-tree research.

### Cited Findings
- **Direction test, Dias, Rocha, Goldenstein 2012 [read in part]:** to score "A is the parent of B": align A to B, match colours, **compress A with B's quantisation table**, decompress both, take the mean squared error. Repeat the other way. The lower-cost direction wins because loss is one-way. The original was found in more than 98.5% of complete synthetic families, with resampling, cropping, colour change and recompression mixed. IEEE TIFS 7(2), 2012, Sec. IV; [authors' later paper with the same framework](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf), [Rocha slides](https://www.lirmm.fr/icar/presentation/Anderson_Rocha_university-montpellier-provenance-and-phylogeny.pdf).
- **Ringing near edges, Liu et al. (TU Delft) [read in part]:** find strong edges, take the zone beside them, compute variance in 3x3 windows there, subtract the variance of the nearby background, average. They state the variance is only meaningful if the area was **originally smooth**, which a single picture cannot confirm. Tested on 55 images (QF 25-70 and originals). [Thesis Ch. 4](https://repository.tudelft.nl/file/File_6e947961-3c47-41a4-8868-6fa58c7b569e)
- Ringing measures that use a true original exist, e.g. Marziliano et al. 2004 [abstract only], [EPFL](https://infoscience.epfl.ch/record/87134).
- **Warning, flat can mean worse:** NIST's FLATS detector counts 8x8 blocks that are constant along rows and/or columns **as compression damage** ([NIST](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=28452), Sec. 5). ZERO describes the same effect: strong JPEG turns nearly flat blocks fully flat (Sec. 3.5).
- **Recent trained work, comparison only:** a 2025 provenance pipeline decides direction from JPEG artefacts with a neural network: F1 86.7% on Reddit, 66.8% and 70.7% on two mixed-format sets, and weaker after scaling ([arXiv 2506.23707](https://arxiv.org/pdf/2506.23707)).

### Inferences: comparisons that should be more reliable with two copies (to be tested)
1. **Re-create one from the other.** Find B's grid and steps, compress A that way, compare with B. If the leftover is about rounding noise, B was made from A and A is better. Doing it both ways gives a built-in check. This is the strongest option: it needs no perceptual threshold and flat areas do not fool it.
2. **Speckle beside edges.** Where A is exactly constant in a zone touching an edge and B is not, B has added noise. The key guard is geometry: genuine flat areas run right up to the edge **inside the same 8x8 block**, whereas JPEG-made flat areas come as whole blocks lined up with the grid. JPEG can rarely keep part of a block perfectly flat when an edge crosses that block.
3. **Step comparison.** Same scene content means differences in recovered steps and zero counts come from processing, not content. This removes the main weakness of single-picture scores.
4. **Blockiness difference, not level.** Border-to-inside difference ratio in A minus the same in B at the same places cancels real edges.
5. Beware of a third explanation: film grain, dithering or added noise in the *better* copy also gives "speckle where the other is flat" (the flat copy may be denoised). Ringing hugs edges and stays within the block; grain is everywhere.

### Gaps
- No published error rates for items 2-4. I searched for full-reference ringing/mosquito noise in flat areas and pairwise reference-free comparison and found only the works above.

---

## 7. Usable open source code

### Takeaway
The two best-documented detectors are AGPL, which is a problem for a closed desktop app. The methods themselves are short enough to write anew from the papers.

### Cited Findings

| Code | Language, licence | Does | Real thresholds | Speed evidence |
|---|---|---|---|---|
| [JPEGQ](https://github.com/tinankh/JPEGQ) | C, AGPL-3.0, last push May 2022 | steps from pixels, luminance, grid (0,0) only | log10(NFA) < 0 | linear in pixels; core is about 200 lines with a plain, slow DCT |
| [ZERO](https://github.com/tinankh/ZERO) | C + Python, AGPL-3.0, last push Oct 2022 | grid presence and offset | coefficient zero if < 0.5; log10(NFA) < 0 | authors: cost of about 129 JPEG compressions incl. forgery pass; OpenMP option |
| [PhotoHolmes](https://github.com/photoholmes/photoholmes) | Python, Apache-2.0 base, **per-method licences** | includes ZERO and a double-quantisation method | as in methods | - |
| [pyIFD](https://github.com/EldritchJS/pyIFD) | Python, Apache-2.0 | ghosts, blocking grid, double-JPEG maps | - | - |
| [jpeg-antecedent](https://github.com/EtienneLevecque/jpeg-antecedent) | Python, MIT per GitHub (PyPI 0.1.3 states none; needs Python 3.12) | exact block compatibility | proof, no threshold | authors: can take **hours** on big high-QF images |
| [FFmpeg blockdetect](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_blockdetect.c) | C, LGPL-2.1+ | blockiness with period search | none; periods 3-24 by default, max 64 | simple per-pixel pass |
| [Wang/Bovik score](https://ece.uwaterloo.ca/~z70wang/research/nr_jpeg_quality/jpeg_quality_score.m) | Matlab, GPL-2+ | 1-10 score | none | very cheap |
| [JPEGsnoop](https://github.com/ImpulseAdventure/JPEGsnoop) | C++, GPL-2.0 | reads tables, encoder signatures | - | - |
| [Sherloq](https://github.com/GuidoBartoli/sherloq) | GPL-3.0, active in 2026 | desktop forensic toolbox | - | - |

- Timings in Matlab on a 2.8 GHz PC, 256x256 px: detection 14 ms (factor histogram), 11 ms (Luo), 1 ms (Fan); step estimation 28 ms (factor histogram), 207 ms (Neelamani) ([Yang, Tables 3-4](https://yang-jq.github.io/pdfs/paper.pdf)).
- The IPOL 2020 grid detector took 1.54 s at window step 64 and 392 s at step 16 on 768x512 ([Sec. 3.1](https://www.ipol.im/pub/art/2020/283/article.pdf)).

### Inferences
- Counted from the code: JPEGQ does 63 x 255 roundings per block, about 3 billion for 12 megapixels. Limiting candidates (Fan's peak trick) or capping the number of blocks makes it fast. ZERO needs a DCT at every pixel position; on large files run it on a few tiles.
- The noise-variance test needs one DCT pass and one variance: cheap enough for every file.

### Gaps
- Licence of the ZERO copy inside PhotoHolmes was not opened; it has its own LICENSE file. No public code was found for the Li noise tests or the factor histogram.

---

## 8. Newer work (2023-2026)

### Takeaway
New deterministic work is mostly exact block compatibility. The rest of the field has moved to trained models. Nothing found replaces the 2015-2022 methods for this job.

### Cited Findings
- [Finding Incompatible Blocks, 2024](https://arxiv.org/abs/2402.13660) and [Dual JPEG Compatibility, 2024, revised April 2025](https://arxiv.org/abs/2408.17106): deterministic; zero false alarms **only** if the exact decoder is known and enough computing time is spent. The authors call it a proof of concept.
- [Survey on JPEG image forensics, Computers & Security vol. 165, June 2026](https://www.sciencedirect.com/science/article/abs/pii/S0167404826000404) by Wang et al. [abstract]: covers compression detection, step estimation and uses, and describes the shift to deep learning.
- [Multi-scale re-save error analysis, July 2026](https://arxiv.org/abs/2607.06615) [abstract]: re-saves at seven qualities plus boosted trees (trained). Useful warning: in a common dataset 60% of tampered images are TIFF, and file type alone scored 0.80 AUC.

### Gaps
- The 2026 survey's full text returned an access error, so its view on resizing and decompressed bitmaps is unknown.

---

## 9. Suggested order of use (my synthesis, not published)

1. JPG files: read tables and subsampling exactly.
2. Every copy: check for enlargement / lost detail first. If enlarged, work at the reduced size.
3. Noise-variance test on busy, unclipped blocks -> was it ever a JPG? (needs the offset)
4. If yes: estimate low-frequency steps; compare with the header and with the other copy.
5. Re-create the worse copy from the better one with those steps as confirmation.
6. Edge-speckle comparison as support, with the block-geometry guard.
7. Say "cannot tell" when confidences are weak: small pictures, almost flat graphics, mild resizing, or both copies above about QF 95 where the visible difference is small anyway.

Before trusting any threshold, measure false positives on clean graphics, text, screenshots, pixel art and enlarged-but-never-JPG pictures. The published thresholds come from photos only.
