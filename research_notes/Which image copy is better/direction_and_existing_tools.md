# Which copy is the source, and how existing duplicate-image tools choose the copy to keep

Research date: 2026-12-26. Nothing was run: no detection code, no tool was executed. Source code was read at these commits: Hydrus `9e972a0` (2026-12-23), Czkawka `325c587` (2026-12-24), dupeGuru `7466154` (2026-11-11), Immich `18a49e6` (2026-12-26), AntiDupl `24c5740` (2026-12-23), ImageDup `9b1f458` (2026-12-22), digiKam `0ccc9be` (2026-12-26), PhotoPrism `6b5bce4` (2026-12-25), imagededup `f0534a6` (2025-08-15), fastdup `42ed80c` (2026-08-23).

How to read this file: "Cited Findings" = what the source says. "Inferences" = my reasoning, not published. "Test pair" always means: **the WebP** (2000x1400 lossless WebP of a vector graphic, 29 KB, the right answer) versus **the BMP** (2000x1400, 8.2 MB, made from a 200x140 JPG enlarged 10x, the wrong answer).

Short answers:
1. The research field that reconstructs "which image came from which" does not cover the test pair. Its classic tests resize by only 90-110 %, and its direction signal comes from colour matching and JPEG recompression, not from lost detail.
2. The sound core idea is one-way reproduction: try to make each copy from the other. It proves "the BMP holds nothing the WebP lacks", which is what the app needs. It does not strictly prove history.
3. The best precedent for combining checks is the Columbia "Image Archaeology" rule: a parent is named only when all direction checks agree; a contradiction means "neither came from the other".
4. Of the tools read in code, dupeGuru, digiKam, Immich and Hydrus's displayed score all prefer the BMP. AntiDupl and Hydrus's automatic rule give no answer. ImageDup probably picks the WebP, by a weighted sum and not by proof.

---

## 1. Research on image family trees: what is measured, how direction is decided, how accurate, and does it cover the same-size shrink-and-enlarge case?

### Takeaway
The standard method transforms A to look like B, then B to look like A, and calls the cheaper direction the true one. It reports about 99 % correct roots on synthetic photo trees with mild edits, but later work on realistic data says direction is the weak part. I found no version tested on two same-size copies where one was shrunk and enlarged, on palette reduction, or on flat graphics.

### Cited Findings

**The standard method (Dias, Rocha, Goldenstein 2010/2012, reused unchanged for years)**
- Definition: the distance from A to B is the smallest remaining difference after applying the best transformation from an allowed family to A: `d(A,B) = min |B - T(A)|` — [Costa et al., IEEE TIFS 2014, Eq. 1, section II-A](https://www.ic.unicamp.br/~siome/papers/Costa-TIFS-2014.pdf)
- Four concrete steps: (1) match SURF points; (2) estimate the geometric warp with RANSAC; (3) shift A's colour channels to B's mean and variance; (4) compress A with **B's JPEG quantisation table**; then compute mean squared error — [Dias et al., JVCI 2013, section 3.2](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- Allowed family: resampling, cropping, affine warp, brightness and contrast, and lossy JPEG — [Dias et al. 2013, section 3.1](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf). Blur, noise, palette reduction and shrink-then-enlarge are not in that list.
- **Tested parameter ranges: resampling 90-110 %**, rotation -5 to 5 degrees, cropping 0-5 %, brightness and contrast ±10 %, gamma 0.9-1.1, recompression quality 50-100 % — [Dias et al. 2013, Appendix A, Table A.3](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf) (the PDF's text layer scrambles row alignment for cropping; the resampling row is clear)
- Direction is the lower-cost direction of the asymmetric matrix. A tree algorithm then picks one root for the whole set — [Costa et al. 2014, section II-A](https://www.ic.unicamp.br/~siome/papers/Costa-TIFS-2014.pdf)

**Reported accuracy**
- 125,000 test cases built from only 50 uncompressed 512x384 photos (UCID set), trees of 10 to 50 images. For 10-image trees the correct root was found in 98.6 % (Oriented Kruskal), 90.9 % (Best Prim) and 99.3 % (optimum branching) of cases — [Dias et al. 2013, sections 5.3 and 5.4](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf)
- The 2012 journal paper reports more than 625,000 test cases, synthetic and real (abstract only read) — [Dias et al., IEEE TIFS 2012](https://doi.org/10.1109/TIFS.2011.2169959)

**Better distance measures (Costa)**
- Mean and variance colour matching was "not very accurate"; it was replaced with histogram matching. Pixel error was replaced with mutual information computed on image gradients. The combination beat plain pixel error in all their cases; gradients with plain pixel error were *worse* than the baseline — [Costa, PhD thesis, chapter 4, sections 4.1 and 4.3](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf)
- The same thesis states why direction exists at all: the forward transformation is "not completely reversible", so mapping back gives a more scattered joint histogram — [thesis, section 4.1.3](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf)

**Other approaches**
- De Rosa et al. 2010 split each image into content and content-independent parts, estimated the processing from one image to the other, then correlated the camera sensor noise. Weak links are dropped by threshold — [described in Costa's thesis, section 2.2.1](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf); original: [SPIE 7541](https://doi.org/10.1117/12.840235) (abstract only read). It was evaluated on "a few practical examples".
- Melloni et al. 2014 added a second distance on the denoising residual to reduce ambiguity about the parent — [described in Costa's thesis, section 2.2.1](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf); [original](https://doi.org/10.1109/EUVIP.2014.7018370) (abstract only). Its abstract says that no single variant wins on every metric.
- Bestagini et al. compared regions: if a logo exists only in one copy, the direction is forced, because adding the logo cannot be undone — [described in Costa's thesis, section 2.2.1](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf)
- Milani et al. 2016 estimated a "processing age" for each image **on its own** (how much it was edited) and fed it into the tree — [ICASSP 2016 abstract](https://doi.org/10.1109/ICASSP.2016.7472038) (full text not reachable)
- Oikawa et al. 2015 is about separating several families before building trees, not about pair direction — [abstract](https://doi.org/10.1109/TIFS.2015.2442527)

**Columbia "Image Archaeology" (Kennedy and Chang 2008, patent US 8,849,058): separate direction checks plus a consistency rule. Closest precedent to the app.**
- Separate detectors for copy, scaling, colour removal, cropping, overlay and insertion each vote on direction — [US8849058B2, description](https://patents.google.com/patent/US8849058B2/en)
- **Contradiction rule:** when the scaling, overlay and insertion checks say the right image is the child but the greyscale check says the opposite, the conclusion is that *neither* came from the other; they are likely "cousins or siblings". A parent is named when all detected edits agree (Fig. 6a and 6b) — [US8849058B2](https://patents.google.com/patent/US8849058B2/en)
- Results on 22 web queries: simple checks about 95 % precision at about 90 % recall; parent-child links on average **92 % precision, 71 % recall** — [US8849058B2](https://patents.google.com/patent/US8849058B2/en)
- **Trap:** its scaling direction is always "from the larger image to the smaller image" — [US8849058B2](https://patents.google.com/patent/US8849058B2/en)

**Provenance graphs (Bharati, Moreira)**
- Bharati et al. 2017 built graphs *without* direction, stating that when real edits are not asymmetric "the established concept of finding directions fails". They also note that earlier work was tied to JPEG images — [arXiv 1705.11187, section 6](https://arxiv.org/pdf/1705.11187)
- Moreira et al. 2018 decide one edge by comparing the two mutual-information values computed after warping and colour matching in each direction: `dij > dji` means i probably generated j — [arXiv 1801.06510, graph construction section](https://arxiv.org/pdf/1801.06510)
- They conclude the methods "still struggle when inferring edge directions", because direction depends on whether the edits are reversible or visible in pixels, and that metadata and compression data may be needed. Directed edge overlap on the Reddit set was 0.037 (MI-SURF) and 0.027 (MI-MSER) — [arXiv 1801.06510, results tables and conclusion](https://arxiv.org/pdf/1801.06510)
- Adding simple metadata votes (dates, camera, editing software, thumbnail present) raised correct edge overlap from 0.124 to 0.445 when the right image set was given, but only from 0.353 to 0.384 end to end — [Bharati et al. 2019, arXiv 1807.03376, Table 1](https://arxiv.org/pdf/1807.03376)

**2023-2026 (all trained, listed only for comparison)**
- Lai et al. 2025 keep undirected links and add a trained network that reads JPEG residue to decide direction: the original has one compression, the edited copy two. The model assumes both files are JPEG — [arXiv 2506.23707, section 4.3.2](https://arxiv.org/pdf/2506.23707)
- Zhang et al. 2024 process all images together with a transformer — [arXiv 2408.14170](https://arxiv.org/html/2408.14170v1) (search summary only)
- Banerjee and Ross use sensor-noise features plus a graph network on near-duplicate faces — [arXiv 2408.07689](https://arxiv.org/pdf/2408.07689)
- I found no newer deterministic method and nothing from 2026 on pair direction.

### Inferences
- **The classic measure would probably have no opinion on the test pair.** Geometry is identical, colours nearly equal, and a BMP has no quantisation table to apply. What remains is plain pixel error, which is the same in both directions. Any small leftover asymmetry would come from colour matching, not from lost detail. A shrink-and-enlarge step must be *added* to the transformation family.
- The 98-99 % figures should not be carried over: photos only, tiny size changes, sets of 10 or more images. A pair gives none of the group evidence a tree algorithm uses.
- Columbia's larger-to-smaller scaling rule would name an enlarged copy as the source. Any rule based on pixel dimensions alone has this flaw.
- Bestagini's idea generalises well: something present in only one copy forces a direction *if adding it is irreversible*. Real fine detail present only in the WebP is such evidence.

### Gaps
- **Accuracy for a single pair is not reported** in the papers I read in full.
- No test found for: same size with shrink and enlarge, palette reduction, added noise, or flat graphics.
- Only abstracts or second-hand descriptions for De Rosa 2010, Dias 2010/2012, Melloni 2014, Milani 2016 and Oikawa 2015. Costa's per-method accuracy is in charts, so I give no numbers.

---

## 2. "Which can be made from the other" tests: what is sound and what is only heuristic?

### Takeaway
Sound: processing cannot add information about the original, so if B can be rebuilt from A and not the reverse, A is the safe copy to keep. Not sound: turning that into "A is historically the source", or using general compression or cause-and-effect scores, which are symmetric in theory and only moderately accurate in practice.

### Cited Findings
- Data processing inequality: for a chain X → Y → Z, information about X cannot increase, `I(X;Y) >= I(X;Z)`. It becomes an equality when the processing keeps everything relevant — [TTIC information theory notes 2025, Lemma 2.1 and Definition 2.2](https://home.ttic.edu/~madhurt/courses/infotheory2025/l3.pdf)
- Mutual information between two images is bounded by the smaller entropy and is one shared value — [Costa thesis, Eq. 4.4 and 4.9](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf). The asymmetry used by Moreira appears only because the *transformations* differ by direction — [arXiv 1801.06510](https://arxiv.org/pdf/1801.06510)
- Shortest-description lengths are symmetric in general: `K(x)+K(y|x) = K(y)+K(x|y)` up to a constant. Compression-based direction tests therefore rely on a separate assumption about distributions (cause plus mechanism is simpler than the reverse) and need no hidden common cause — [Marx and Vreeken, arXiv 1702.06385, section 3](https://arxiv.org/pdf/1702.06385)
- Their best method got 77.2 % right on 100 real two-variable pairs, over 90 % on the 41 % it was most confident about. Most rival methods were **not distinguishable from a coin flip** — [arXiv 1702.06385, section 7 and Fig. 4](https://arxiv.org/pdf/1702.06385). These are tables of measurements, not images.
- Normalised compression distance is designed as a symmetric similarity, so it gives no direction by itself — [discussed in arXiv 1509.00689](https://arxiv.org/pdf/1509.00689) (search summary only)
- Hydrus states the practical version: conversions are "a downward slope of ever-decreasing quality", but warns that AI enlarging erodes this assumption — [Hydrus auto-resolution docs](https://hydrusnetwork.github.io/hydrus/advanced_duplicates_auto_resolution.html)
- One near-certain case: a JPEG and PNG with identical pixels. The PNG came from the JPEG — [same page](https://hydrusnetwork.github.io/hydrus/advanced_duplicates_auto_resolution.html). A Hydrus user reports the same for PNGs that match lossy WebPs, which the rule misses — [Hydrus issue 1689](https://github.com/hydrusnetwork/hydrus/issues/1689)

### Inferences

| Test | Status |
|---|---|
| B equals f(A) exactly, f lossy with few parameters, reverse fails | Sound for "keep A". Chance match over millions of pixels is negligible. |
| Exact in both directions (rotation, lossless resave) | Correctly undecidable from pixels. Use file facts or a tie rule. |
| B close to f(A), reverse clearly worse | Strong evidence. Needs an error scale (rounding and JPEG noise) and a margin. |
| Smaller remaining error wins, no margin | Heuristic. Smooth copies are always easier to predict. |
| Single-image traces (JPEG grid, colour count, blur) | Evidence about one file's past, not about the pair. |
| Lossless file size, entropy, colour count as "information" | Unsound as direction. Noise and JPEG damage *raise* all three. |

- **Change the question.** The app needs "which copy can be deleted with least loss", not "who came first". Example: someone redraws a poor JPG as a clean vector. Historically the JPG is the source, but the JPG can be reproduced from the clean version and not the reverse. Reproduction still picks the version a user would want. Do not label the result "original"; say "the other copy can be recreated from this one".
- **The data processing inequality does not rank unrelated descendants.** If both copies came from a lost third file, each may hold something the other lacks. That is the "neither" outcome, and it should block automatic deletion.
- **Fairness problem.** Comparing "bits needed to make the WebP from the BMP" with "bits needed to make the BMP from the WebP" can repeat the original failure: a 29 KB file is cheap to describe from anything. Use pixel error after the best allowed transformation, or normalise by what is needed without the other copy.
- **Reciprocal test for the colour-count failure.** "Few colours" has two explanations: a clean graphic, or a palette-reduced copy. If the WebP had been reduced from the BMP, mapping each BMP pixel to the WebP's palette should reproduce the WebP. Blurred edges in the BMP map to in-between colours, so it should fail there, while shrinking and enlarging the WebP should land close to the BMP. Dithered copies need a local-average comparison instead. So colour count should *start* this test, never decide.
- **Failure cases:** added sharpening, noise or grain on the copy (reverse error rises, making the damaged copy look richer); AI enlarging (invents detail that cannot be reproduced); slight misalignment (looks like lost detail in both directions); an unknown resize filter; true originals that are naturally soft.

### Gaps
- No paper found that applies cause-and-effect inference to two copies of one picture, or that calibrates error margins for one-way image reproduction. Margins must be measured on the project's own controlled pairs.

---

## 3. Combining several signals without training, and what beats a fixed order?

### Takeaway
Published fusion results favour using all checks together with reliability limits, but come from forgery detection, not from choosing a copy. I found no experiment comparing fusion with "first check that answers wins", so the case against fixed order is logical plus indirect evidence.

### Cited Findings
- **Dempster-Shafer fusion** (each tool splits its confidence between "yes", "no" and "don't know"): it handles uncertain tools and missing prior odds, can encode which traces can or cannot occur together, and beat both simple OR and an SVM, "particularly when strong generalization capabilities are needed" — [Fontani et al., IEEE TIFS 2013, abstract](https://doi.org/10.1109/TIFS.2013.2248727) (the full text returned HTTP 403)
- **Knowing when a check is reliable mattered more than the fusion formula.** On 50,600 synthetic splices, adding conditions such as JPEG quality raised Dempster-Shafer from 0.71 to 0.82 and SVM from 0.74 to 0.88 (Gini score). The slides call it "different frameworks, comparable performance gain" — [Fontani et al., WIFS 2013 slides](https://clem.dii.unisi.it/~vipp/website_resources/publications/conferences/2013_KEYNOTE_WIFS_FontaniATB_The_Watchful_Forensic_Analyst_MultiClue_Information_Fusion_with_Background_Knowledge.pdf)
- The same slides show tools collapsing outside their range: on very bright regions (mean 230-255) several tools dropped to scores near 0-0.2, one negative. Listed cost: complexity grows exponentially with the number of traces — [same slides, Table II](https://clem.dii.unisi.it/~vipp/website_resources/publications/conferences/2013_KEYNOTE_WIFS_FontaniATB_The_Watchful_Forensic_Analyst_MultiClue_Information_Fusion_with_Background_Knowledge.pdf) (this version trains its belief values on labelled data)
- **A-contrario detection** (accept a finding only if chance would produce it less than once per image): `NFA = number of tests x P(at least k votes by chance)`, detect when `NFA < 1`. This limits expected false alarms and also lets two candidate findings be ranked — [ZERO, IPOL 2021, section 3.4, Eq. 1-5](https://www.ipol.im/pub/art/2021/390/article.pdf)
- **ZERO's authors had to exclude flat areas:** blocks constant in one direction caused false grid detections, so they do not vote. The method cannot see a JPEG at quality 100 or at extremely low quality — [ZERO, sections 3.5 and 4.1](https://www.ipol.im/pub/art/2021/390/article.pdf)
- ZERO also notes that a bound of one false *grid* per image would be unacceptable as a bound on false *forgery* verdicts — [section 3.4](https://www.ipol.im/pub/art/2021/390/article.pdf)
- **Unanimity or no answer** already exists in practice:
  - Columbia: contradiction means siblings — [US8849058B2](https://patents.google.com/patent/US8849058B2/en)
  - Hydrus: every comparator must pass in one arrangement, otherwise no action — [ClientDuplicatesAutoResolutionComparators.py, `PairSelector.GetMatchingAB`](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesAutoResolutionComparators.py)
  - AntiDupl: size, pixel area and blockiness must all point the same way, otherwise no hint — [adHintSetter.cpp](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adHintSetter.cpp)

### Inferences

**Why first-answer-wins is wrong here.** Its error rate is roughly that of the earliest check that fires, and a stronger later check cannot correct it. Order is safe only if the early checks are proofs. Colour count is not a proof.

**Suggested procedure (my design, to be tested, not a published method):**
1. **Proofs first; these may stop early.** Identical decoded pixels: apply file facts (lossy file beats a lossless copy with the same pixels, then richer metadata, then a tie rule).
2. **Eligibility.** Align the copies and normalise orientation, transparency and colour profile. Mark each check "not applicable" where it is known to be weak: JPEG grid on flat or clipped blocks, blur tests with too few edges, very small images.
3. **Run every applicable check. None may return a final verdict.** Each returns: which copy it is against, strength, area used, and *what kind of claim it makes* (loss proven by reproduction, trace in one file, or preference such as file size).
4. **Main evidence: reproduction in both directions**, using resize down and up, JPEG, palette reduction, blur, and pairs of these.
5. **Explain conflicts rather than voting them away.** If "few colours" is against the WebP and "reproduction" is against the BMP, ask whether palette reduction of the BMP yields the WebP. If not, withdraw the colour-count claim.
6. **Decide:**
   - One direction reproduces with margin, no unexplained contrary evidence: pick it.
   - Both reproduce within tolerance: equivalent; choose by file facts and say so.
   - Neither reproduces: "cannot decide". Keep both or ask.
   - Only single-file traces, all agreeing: a *suggestion*, not an automatic deletion.
7. **Never let** file size, pixel dimensions, colour count or date override step 4.

**On the statistics:**
- Adding likelihood ratios or multiplying probabilities assumes independent checks. These are not: enlargement causes blur, more colours, smooth bands and shifted JPEG grids together. Counting them separately inflates confidence. Group checks by cause and take one vote per cause.
- If probabilities are used, "smallest probability x number of checks" stays valid under any dependence. Multiplying does not.
- A low chance probability means "this trace is real", not "this copy is worse". Convert to a verdict separately.
- Dempster-Shafer's useful parts are the explicit "don't know" share and the compatibility table. For four to eight checks a readable rule table gives both, without invented belief numbers. Its normalisation step also hides strong conflict, which here should trigger "cannot decide".
- For three or more copies, compute all pairs, drop any copy reproducible from another, and keep what is left. If a cycle appears, the margins are wrong: answer "cannot decide".

**Minimum evidence before trusting it:** controlled pairs of flat graphics, photos, text, pixel art and gradients, crossed with enlargement (1.5x to 10x, several filters), JPEG, palette with and without dithering, blur, sharpening, noise, and combinations. Score wrong choices separately from "cannot decide", because a wrong automatic deletion costs far more.

### Gaps
- No published head-to-head of fixed order versus fusion.
- Fontani 2013 full numbers and formulas not read. Ferrara et al. 2015 (unsupervised fusion for localisation) was not reachable either.
- No untrained, calibrated likelihood-ratio method for this task found.

---

## 4. How do existing tools really choose the copy to keep?

### Takeaway
Most tools use pixel dimensions, then file size, then date, and never look at the picture. Only ImageDup, AntiDupl and Hydrus inspect quality in the code I read. None tests whether one copy can be made from the other, and none tests properly for enlargement.

### Cited Findings

**Hydrus Network** (licence: WTFPL v3)
- Displayed score is a sum. Defaults: much larger file (over 2x) ±20, larger file (over 1.05x) ±10, much higher resolution (over 2x pixels) ±50, higher resolution ±20, much better JPEG quality ±20, better ±10, more tags ±8, older ±4 (only if over a month apart), nicer aspect ratio ±10, has audio ±20 — [ClientOptions.py lines 543-552](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/ClientOptions.py)
- Fixed rules: identical pixels with PNG versus JPEG gives the PNG -100 and the JPEG +100, "almost certainly a derivative copy"; better chroma subsampling ±10. Transparency, EXIF, ICC and format differences are shown but score 0 — [ClientDuplicatesComparisonStatements.py](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesComparisonStatements.py)
- **JPEG quality estimate:** average of the sums of the quantisation tables, raised to the power 1/subsampling factor (4:4:4 = 1.00, 4:2:2 = 0.93, 4:2:0 = 0.83, unknown 0.75, grey 0.967). Lower is better. Labels: under 330 extremely high, 480 very high, 700 high, 1000 medium high, 1400 medium, 2000 medium low, 2800 low, above that very low. Scored only when **both** files are JPEG — [HydrusImageMetadata.py lines 189-286](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/core/files/images/HydrusImageMetadata.py)
- It reads only the last save, so a poor JPEG resaved at high quality looks high quality (my reading of the code).
- **Visual comparison** asks "same picture or an edited version?", not "which is better". It compares Lab colour histograms in 16x16 tiles and an edge map, after a light 0.95-sigma blur to hide JPEG noise. Main limits: largest tile difference 0.01, mean 0.003, variance 0.0000035, skew 50; edge point difference 19, edge tile skew 16.5 — [ClientVisualData.py](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/files/images/ClientVisualData.py)
- **Automatic rule "visually similar pairs":** needs visual match "almost certainly", A's file larger, A's width and height at least equal, **same file type**, plus metadata and ICC conditions. All must hold — [ClientDuplicatesAutoResolution.py, `GetDefaultRuleSuggestionsVisuallySimilar`](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesAutoResolution.py)
- **"Near-perfect jpegs vs pngs"** prefers the JPEG only when it is the *smaller* file; the comment says this avoids "bloated 95%+ quality jpegs of screenshots" — [same file](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesAutoResolution.py)
- Docs prefer PNG for screenshots and vector art and JPEG for most else, and warn that a larger file is sometimes "a bad upscaling" — [duplicates docs](https://hydrusnetwork.github.io/hydrus/duplicates.html)
- **Complaint matching the app's failure:** a user asks for blur detection because larger, badly enlarged copies turn up. Open since 2025-02-13 — [issue 1677](https://github.com/hydrusnetwork/hydrus/issues/1677). A trained quality score was proposed in 2020 and is still open — [issue 762](https://github.com/hydrusnetwork/hydrus/issues/762)

**ImageDup (atiburzi, 2026)** (licence: MPL 2.0)
- Weighted sum out of 100: resolution 20.4, sharpness 20.4, colour mode 15, no block artefacts 11.9, low noise 8.5, bit depth 5.95, no clipping 5.95, no banding 4.25, low enlargement risk 3.4, has ICC profile 2.55, chroma subsampling 1.7 — [README, "Quality ranking"](https://github.com/atiburzi/ImageDup#quality-ranking); [ImageDup.Groups.pas, `CalculateGroupQuality`](https://github.com/atiburzi/ImageDup/blob/main/Source/ImageDup.Groups.pas)
- Resolution = square root of the pixel ratio to the largest member; sharpness = strength of local contrast relative to the sharpest member — [same code](https://github.com/atiburzi/ImageDup/blob/main/Source/ImageDup.Groups.pas)
- "Enlargement risk" is only the share of neighbouring pixels differing by at most 1, scaled from 10 % to 70 % — [ImageDup.Core.pas, `AnalyzePixels`](https://github.com/atiburzi/ImageDup/blob/main/Source/ImageDup.Core.pas). The README admits it "does not prove artificial enlargement".
- The README reports no measured accuracy and suggests separate profiles for photos, documents and graphics as future work — [README, "Limitations"](https://github.com/atiburzi/ImageDup#limitations-diagnostics-and-validation)

**AntiDupl.NET** (licence: MIT)
- Zero difference: hint to delete the smaller file; same size: delete the newer one.
- Non-zero difference: a hint appears only if the difference is under a limit **and both files have the same format**. Then one copy must be at least as good on file size, pixel area *and* blockiness. Same size, same area and both under the blockiness limit: delete the newer. Otherwise no hint — [adHintSetter.cpp](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adHintSetter.cpp)
- Blockiness: strongest of eight grid positions against the second strongest, lower of the two directions; default limit 10 — [adDataCollector.cpp](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adDataCollector.cpp)
- A separate multi-scale **blur detector** exists, but blur and blockiness checks are **off by default** (blur limit 4) and do not enter the pair rule — [adBlurringDetector.cpp](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adBlurringDetector.cpp), [adOptions.cpp](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adOptions.cpp)
- Complaint: users do not understand why some rows have no hint — [issue 29](https://github.com/ermig1979/AntiDupl/issues/29)

**dupeGuru** (licence: GPLv3)
- Default reference is the **largest file**. Ties: avoid names with "copy" or an added digit, then prefer the deeper folder — [core/scanner.py, `_key_func` and `_tie_breaker`](https://github.com/arsenetar/dupeguru/blob/master/core/scanner.py)
- Users can re-rank by type, folder, name, size, dimensions or date — [core/pe/prioritize.py](https://github.com/arsenetar/dupeguru/blob/master/core/pe/prioritize.py)

**digiKam** (GPL family; licence file not checked)
- Default "Older or Larger": most pixels, then larger file, then older date. Alternatives: preferred or excluded folder, newer creation or modification date — [haariface.cpp, about lines 850-1000](https://invent.kde.org/graphics/digikam/-/blob/master/core/libs/database/haar/haariface.cpp)
- It has a separate quality scorer (blur, noise, compression, exposure), but the duplicate code above does not call it.
- Complaints: before 2021 the choice was "more of a coincidence" according to the developer — [KDE bug 444578](https://bugs.kde.org/show_bug.cgi?id=444578); lower-quality references led to the current order — [KDE bug 466938](https://bugs.kde.org/show_bug.cgi?id=466938)

**Immich** (licence: AGPLv3)
- Suggests the **largest file in bytes**; EXIF field count only breaks exact ties — [server/src/utils/duplicate.ts](https://github.com/immich-app/immich/blob/main/server/src/utils/duplicate.ts)
- An open pull request says the EXIF step is "effectively never reached" and that larger re-encoded copies beat originals. It proposes resolution, then EXIF count, then size. Not merged on 2026-12-26 — [PR 33667](https://github.com/immich-app/immich/pull/33667)
- Complaint: HEIC originals lose to larger converted JPEGs — [issue 15411](https://github.com/immich-app/immich/issues/15411)

**Czkawka / Krokiet** (MIT for the code outside the app licences; icons CC BY 4.0)
- No automatic best copy. The user runs a command: keep biggest or smallest size, biggest or smallest resolution, newest, oldest, shortest or longest path. On a tie the first listed item is kept — [krokiet/src/connect_select/mod.rs](https://github.com/qarmin/czkawka/blob/master/krokiet/src/connect_select/mod.rs)
- Rows are listed by difference, then larger file first — [krokiet/src/connect_scan/similar_images.rs](https://github.com/qarmin/czkawka/blob/master/krokiet/src/connect_scan/similar_images.rs)
- Request: resolution first, then size — [issue 1992](https://github.com/qarmin/czkawka/issues/1992). For video, a developer of a similar tool warns that a low-quality file re-saved at high settings would win — [issue 868](https://github.com/qarmin/czkawka/issues/868)

**PhotoPrism** (AGPLv3): groups files by name or metadata, not by picture content. The first preview image indexed becomes primary; the user can change it — [index_mediafile.go lines 348-360](https://github.com/photoprism/photoprism/blob/develop/internal/photoprism/index_mediafile.go), [Stacks docs](https://docs.photoprism.app/user-guide/organize/stacks/). Its "quality score" uses favourites, dates, location and resolution, for review only — [photo_quality.go](https://github.com/photoprism/photoprism/blob/develop/internal/entity/photo_quality.go)

**imagededup** (Apache 2.0): keeps the first file met in the result list and removes its matches; no quality test — [general_utils.py, `get_files_to_remove`](https://github.com/idealo/imagededup/blob/master/imagededup/utils/general_utils.py)

**fastdup** (CC BY-NC-ND 4.0): `delete_components` keeps the first file in the group and deletes the rest. Blur and size statistics exist but are not used there — [fastdup/\_\_init\_\_.py, line 1615 on](https://github.com/visual-layer/fastdup/blob/main/fastdup/__init__.py)

**Closed-source tools (documentation only)**
- **VisiPics:** auto-select offers higher resolution, "space-saving filetype", smaller file size, or all — [archived official page](https://web.archive.org/web/2015/http://www.visipics.info/index.php?title=Main_Page). The original domain has since changed hands, according to Wikipedia via search.
- **Duplicate Cleaner Pro:** the user marks by smallest or largest width x height, file size, date, name or folder — [Selection Assistant manual](https://duplicatecleaner.com/manual4/selection_assistant.htm). No picture-quality rule is listed.
- **Gemini 2:** similar pictures are never selected automatically by default; it can learn rules such as "newer files" — [MacPaw help](https://macpaw.com/support/gemini/knowledgebase/gemini-2-smart-selection). How the "original" is chosen is not explained.
- **PhotoSweeper:** "Auto Mark" with adjustable rules and an AI "Quality Score" rule — [App Store page](https://apps.apple.com/us/app/photosweeper/id463362050). Order and weights not published there.
- **Apple Photos:** the current guide says only that "one original photo or video" remains — [Apple guide](https://support.apple.com/guide/photos/remove-duplicates-pht5a3157c1d/mac). Forum users report the smaller or more compressed copy being kept — [thread 255557484](https://discussions.apple.com/thread/255557484), [thread 255194802](https://discussions.apple.com/thread/255194802) (seen in search excerpts only; the pages did not load)
- **Google Photos:** automatically picks a "top pick" cover for a stack, changeable by the user; criteria not stated — [Google help](https://support.google.com/photos/answer/14169846)
- **Awesome Duplicate Photo Finder:** no official rule found; appears to be manual.

### Inferences
- Complaints repeat one pattern: users ask for "best quality", tools answer with resolution and size, and re-encoded or enlarged copies win. Immich's proposed fix (resolution first) still would not catch a same-size or larger enlarged copy.
- ImageDup shows the danger of weighted sums. Against a 200x140 original, a 10x enlarged copy gains 18.4 points from resolution (20.4 x 0.9), and only a large sharpness gap can offset it. Unrelated points (ICC profile, clipping) can tip the result.
- ImageDup's "enlargement risk" penalises clean flat graphics, because their neighbouring pixels are equal. It is the same mistake as the colour-count check.
- Worth reusing: Hydrus's quantisation-table score as *one-file information*, its pixel-identical JPEG/PNG rule extended to other lossy formats, and AntiDupl's "all must agree or no hint" pattern.

### Gaps
- Forum pages for Apple Photos and the full PhotoSweeper rules could not be opened. I did not check digiKam's licence file.

---

## 5. Would each tool pick correctly for the test pair?

### Takeaway
No tool reaches the right answer by recognising the enlargement. Four rule sets actively prefer the BMP. ImageDup likely gets it right through sharpness.

### Cited Findings
All verdicts apply the rules cited in section 4: [Hydrus](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesComparisonStatements.py), [ImageDup](https://github.com/atiburzi/ImageDup/blob/main/Source/ImageDup.Groups.pas), [AntiDupl](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adHintSetter.cpp), [dupeGuru](https://github.com/arsenetar/dupeguru/blob/master/core/scanner.py), [digiKam](https://invent.kde.org/graphics/digikam/-/blob/master/core/libs/database/haar/haariface.cpp), [Immich](https://github.com/immich-app/immich/blob/main/server/src/utils/duplicate.ts), [Czkawka](https://github.com/qarmin/czkawka/blob/master/krokiet/src/connect_select/mod.rs).

### Inferences (derived from the rules, assuming the tool matches the two files at all)

| Tool | Result | Why |
|---|---|---|
| dupeGuru | **Wrong** | Largest file is the reference. |
| digiKam (default) | **Wrong** | Same pixel count, so the larger file wins. |
| Immich (current) | **Wrong** | Largest file. With PR 33667: resolution ties, then EXIF count; if that also ties, wrong again. |
| Hydrus, displayed score | **Wrong** | Same resolution scores 0. The BMP is over 2x larger: +20. JPEG quality is not scored. Tags and age (at most 12 together) cannot reverse it. |
| Hydrus, automatic rule | **No action** | File types differ. If both were the same type, it would keep the BMP copy, provided the visual match passes. |
| AntiDupl.NET | **No hint** | Formats differ. If both were BMP: equal size and area, so it would delete the *newer* file unless blockiness differs enough. |
| ImageDup | **Probably right** | Resolution ties. The WebP gains on sharpness (up to 20.4) and noise; it may lose up to about 3.4 on "enlargement risk" and a little on banding. Not computed on real files. |
| Czkawka / Krokiet | **Depends on the user** | "Keep biggest size": wrong. "Keep biggest resolution": a tie, so the first listed stays, which is by similarity and then size. "Keep smallest size": right by luck. |
| VisiPics | **Right by luck** | "Space-saving filetype" or "smaller file size" keeps the WebP, if WebP loads at all. The same rules would favour a crushed JPG elsewhere. |
| Duplicate Cleaner Pro | **Depends on the user** | Dimensions tie, so only size, date or name rules can decide. |
| imagededup, fastdup | **Arbitrary** | First file in the list. |
| PhotoPrism | **No choice** | Would not group them by content. |
| Gemini 2 | **No selection** | Similar files are left to the user by default. |
| PhotoSweeper, Apple Photos, Google Photos | **Unknown** | Rules not published. |
| Awesome Duplicate Photo Finder | **User decides** | No automatic rule found. |

- **Harder variant to keep in the test set:** same format, small clean original against a *larger* enlarged copy. Pixel dimensions then also favour the bad copy, so digiKam and Immich's proposed rule fail, and ImageDup's margin mostly disappears.

### Gaps
- Not verified: whether each tool's similarity step pairs these two files, WebP support in VisiPics, and BMP support in Czkawka. ImageDup needs the Windows WebP codec ([README, "Formats and decoding"](https://github.com/atiburzi/ImageDup#formats-and-decoding)).
