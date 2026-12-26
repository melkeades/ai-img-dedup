# Judging damage in flat graphics, screenshots, text, logos, charts and icons without a trained model

Researched 2026-12-26. Nothing here was run or tested on images. "Cited Findings" = what a source says. "Inferences" = my own reasoning, untested.

Reading status: **[full]** = I read the full text or the code. **[part]** = I read the relevant parts of the full text. **[excerpt]** = only an abstract or the text a search engine returned.

Words used: **SROCC** = rank correlation with human scores (1 = same order as people, 0 = none). **QF** = the usual 1-100 JPEG quality number. **Reference** = a trusted original. **Edge-smoothing pixels** = the mixed-colour pixels that anti-aliasing puts along edges.

Already covered in `palette_and_dithering.md` and `jpeg_traces.md` (folder "Which image copy is better") and not repeated: screen content detection in AV1 encoders, FLATS and ZERO basics, the Delft ringing measure's principle, the undithering rule, family-tree direction tests.

**Short answer**
1. **No published method decides which of two aligned flat graphics is the better copy, and no published error rate exists for that decision.** The hole is real, not a search failure as far as I can tell.
2. If one copy *is* known to be the original, simple formulas work well on this content: SROCC about 0.80-0.84 (one dataset) and 0.92-0.95 (another) for JPEG damage. That says how bad the damage is, not which copy is the original.
3. Without a reference, scores built on photo statistics collapse on screenshots (SROCC down to 0.07).
4. **"This area is perfectly flat" is weak evidence by itself.** Strong JPEG also makes perfectly flat areas. A 2016 measure exists precisely because three others called a clean chessboard "very bad quality".
5. The best new find is a **mixing test**: in clean vector-style art every odd colour is a straight-line mix of the two neighbouring flat colours. A 2023 paper, two patents and two open-source tracers use it, with real thresholds. Nobody uses it to judge quality, but it separates edge smoothing from ringing in principle.
6. The most practical "was this PNG a JPG?" code found is a plain re-save test with printed thresholds. It has no published error rate.

---

## 1. Screen content and document quality research: which measures exist, and how accurate are they?

### Takeaway
With a true original, edge and gradient formulas are good and need no training. Without one, the few formula-like methods reach only about 0.5-0.76 overall. None was tested with an *imperfect* reference, which is the actual situation with two copies.

### Cited Findings

**What the measures compute (all need a reference)**
- **ESIM (2017):** fits an edge model to both pictures and compares three things: edge contrast, edge width, edge direction. Pooling is weighted by edge width. — [authors' code page, abstract](https://github.com/eezkni/ESIM) [excerpt]
- **SQMS (2016):** compares gradient strength, then weights by a map of where people look. — [survey text via search](https://dl.acm.org/doi/fullHtml/10.1145/3470970) [excerpt; the page refused a full download]
- **GFM (2018):** compares Gabor filter responses. — [paper record](https://www.researchgate.net/publication/325325667_A_Gabor_Feature-Based_Quality_Assessment_Model_for_the_Screen_Content_Images) [excerpt, title-level only]

**Test sets**
- SIQAD: 20 originals, 980 damaged versions, 7 damage types at 7 levels: noise, blur, motion blur, contrast change, JPEG, JPEG 2000, layer-based compression. — [Chen et al. 2020, section 6](https://arxiv.org/pdf/2008.05396) [part]
- SCID: 40 originals, 1,800 damaged versions, 9 types at 5 levels, 1280x720. It is the only one found that includes **colour quantisation with dithering**, plus saturation change and screen-content video compression. — [same source](https://arxiv.org/pdf/2008.05396)

**Accuracy with a reference (SROCC)** — [Chen et al. 2020, Tables 2 and 3](https://arxiv.org/pdf/2008.05396) [part]. The row labels are shifted one line in the extracted text; I matched rows by counting.

| Measure | SIQAD, JPEG only | SIQAD, all types | SCID, JPEG only | SCID, all types compared |
|---|---|---|---|---|
| ESIM | 0.799 | 0.863 | 0.946 | 0.848 |
| GFM | 0.843 | 0.874 | 0.928 | 0.876 |
| EFGD | 0.846 | 0.890 | 0.944 | 0.877 |
| SVQI | 0.793 | 0.884 | 0.929 | 0.839 |
| SFUW | 0.750 | 0.880 | 0.900 | 0.856 |
| SQMS | not listed | not listed | 0.924 | 0.832 |
| SR-CNN (trained, comparison only) | 0.837 | 0.906 | 0.951 | 0.915 |

- The weakest damage type for nearly all of them is contrast change (ESIM 0.611 and 0.618).
- Ordinary PSNR and SSIM reach only 0.611 and 0.651 on SIQAD, 0.655 and 0.671 on SCID. — [Electronics 2026, 15, 3725, Table 4](https://www.mdpi.com/2079-9292/15/16/3725) [part]. Other papers give slightly different baselines (PSNR 0.561, SSIM 0.584 on SIQAD, seen in a search excerpt only), because fitting and splits differ.

**Rendered pictures (games, animated films), 25 originals, 500 damaged** — [Kundu and Evans 2015, Table I](https://users.ece.utexas.edu/~bevans/papers/2015/imagequality/syntheticImageQualityICIP2015PaperDraft.pdf) [part] and [Kundu et al. 2018, Tables 3 and 8](https://www.live.ece.utexas.edu/publications/2018/kundu2018perceptual.pdf) [part]
- JPEG damage, with reference: FSIM 0.940, FSIMc 0.938, MAD 0.933, PSNR 0.695, plain SSIM 0.633.
- **SSIM jumps from 0.633 to 0.904 once both pictures are first shrunk for viewing distance** (2018 paper, "SSIM-D").
- JPEG damage, **no reference**: the Wang/Bovik/Sheikh 2002 blockiness formula 0.928; the zero-coefficient method NJQA 0.743.
- These are detailed renders, not logos or text.

**Without a reference, on screenshots**

| Method | Trained? | SIQAD all | SIQAD, JPEG only | Source |
|---|---|---|---|---|
| NIQE | fixed photo statistics | 0.37 | 0.45 | [DFSS paper, Table V](https://arxiv.org/pdf/2209.05321) |
| IL-NIQE | fixed photo statistics | 0.36 | 0.27 | same |
| BPRI (compares the picture with a deliberately worsened copy of itself) | almost none | 0.556 | not found | [Table III](https://arxiv.org/pdf/2008.08561) |
| BQMS | fitted to another measure's scores | 0.725 | 0.60 | [DFSS paper, Table V](https://arxiv.org/pdf/2209.05321) |
| SIQE | fitted to SQMS scores | 0.763 | 0.74 | same |
| ASIQE | same, faster | 0.757 | 0.66 | same |

- SIQE's own paper reports a higher 0.824 on SIQAD. — [Gu et al. 2017](https://www.live.ece.utexas.edu/publications/2017/gu2017no.pdf) [part]
- BRISQUE (trained on photos) falls to **0.070 on SCID**, "close to random prediction". The stated reason is that screenshots mix very sharp edges with "flat zero-gradient regions", which breaks the photo model. — [Electronics 2026, section on Table 4](https://www.mdpi.com/2079-9292/15/16/3725)
- BPRI's idea is relevant here: the picture is compared with a copy that has the *most severe* damage expected. The authors call it almost training-free except for a step that identifies the damage type. — [author page](https://scispace.com/authors/xiongkuo-min-a65kqq60ud), [record](https://researchconnect.buffalo.edu/en/publications/blind-quality-assessment-based-on-pseudo-reference-image/) [excerpt]. Its JPEG part (PSS) is described as the best on the screen content database. — [IEEE abstract](http://ieeexplore.ieee.org/document/7552955/) [excerpt]

**Newer perceptual measures**
- SSIMULACRA 2 was tuned on CID22, TID2013, KADID-10k and KonFiG-IQA. — [repository](https://github.com/cloudinary/ssimulacra2) [excerpt]. I found no screenshot or logo results for it or for Butteraugli.

**Documents**
- Document quality research mostly predicts whether text recognition will succeed, for camera photos and scans. CG-DIQA measures gradients on character patches. — [CG-DIQA](https://arxiv.org/abs/1807.04047) [excerpt], [ACM survey](https://dl.acm.org/doi/10.1145/3606692) [excerpt]
- I found no document measure built for JPEG damage in clean digital text.

### Inferences
- These correlations rank *visible* damage across many pictures. They do not give the chance of picking the right copy in a pair. Do not quote 0.9 as "90% correct".
- Full-reference scores are symmetric or nearly so. Feeding copy A as "original" and B as "damaged" cannot reveal direction. Use such a score only for "is the difference big enough to matter?", after direction is settled by other evidence.
- Edge width from ESIM is useful in a pair without any reference: at the same edge, the narrower one is the sharper one. Overshoot must be checked separately, since sharpening also narrows edges.
- The Wang formula works on renders (0.928) but fails on perfectly flat blocks (section 2). It must not be used on logos.

### Gaps
- Per-type SCID results for colour quantisation with dithering: in the original ESIM paper, which I could not get in full. This is the most relevant missing table.
- ESIM, SQMS and GFM formulas and constants were not read at source.
- No paper found evaluates any of these measures with a damaged reference.

---

## 2. Mosquito noise and ringing in flat areas next to edges

### Takeaway
Published detectors exist with exact thresholds, but nearly all come from video and noise-removal work and were not scored on flat graphics. Two ideas transfer: find the background colour as the most common value, and only trust ripple beside an edge inside the same 8x8 block.

### Cited Findings
- **Background-colour method (patent US7734089B2)** — [text and claims](https://patents.google.com/patent/US7734089B2/en) [part]
  1. For each pixel, take the average difference from its neighbours.
  2. If it exceeds about **15**, add one to a brightness histogram at that pixel's value. This gathers pixels *near edges*.
  3. The fullest bin is the background brightness.
  4. Pixels within about **10** of it count as background.
  5. Those are averaged with neighbours that differ by less than about **10**.
  - It is made to remove noise, not measure it. No accuracy figures.
- **FLATS (NIST) exact rule** — [Fenimore et al.](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=28452), section 5 [part]: an 8x8 block that is constant over the whole block, or along rows, or along columns, **and** differs from its 4 neighbour blocks by a contrast above **0.03**. The authors warn it is very good at finding 8x8 blocks but "may fail to identify other blocking", such as that in predicted video frames.
- **Mosquito noise is not only beside the edge pixel.** One patent notes it is generated per transform block, so it also appears in parts of the block far from the edge. — [US8767262](https://patents.google.com/patent/US8767262B2/en), background section [part]
- **Text blocks suffer most.** Wong, Bouman, Pollak and Fan (2009): text blocks "suffer most severely from the ringing artifacts", background blocks from block borders. — [PDF, section I](https://engineering.purdue.edu/~bouman/publications/orig-pdf/tip27.pdf) [part]
  - They model each text pixel as a **mix of two colours plus noise**: pixel = a x colour1 + (1 - a) x colour2 + noise, with a between 0 and 1 and mostly near 0 or 1 (Eq. 7-9). Start values come from splitting the block's pixels into two groups.
  - Tested on 60 document pictures (30 digital, 30 scanned). On scans the gain shrinks, because removing real scan noise *raises* the measured error.
  - Block sorting into text and picture uses a trained step; the two-colour model itself is a formula.
- **Cartoon clean-up**
  - Wang, Wong and Heng 2006, "Deringing cartoons by image analogies", learns from artefact examples, so it is trained. — [record](https://research.monash.edu/en/publications/deringing-cartoons-by-image-analogies/) [excerpt]. **I found no Microsoft Research cartoon JPEG paper**; this one is the likely source of that memory.
  - Xu et al. 2011 (L0 smoothing) does it with a formula that limits the *number* of brightness changes, strength 0.02-0.1. Tested on 100 clip-art pictures at QF 10-90. Some QF 40 pictures became structurally comparable to QF 90+. — [section 4.3 and Fig. 14](https://legacy.sites.fas.harvard.edu/~cs278/papers/l0.pdf) [part]
  - The same section states that ordinary denoising does not suit this, because the damage is "strongly correlated with edges", and that the damage also "locally shift[s] color".

### Inferences
- The two-colour model gives a direct ripple measure for text and logos: fit the two colours per block, then look at what the mix cannot explain. Clean edge smoothing leaves almost nothing. JPEG ripple leaves noise in blocks that an edge crosses.
- **Clipping hides half the ripple on pure white and pure black.** Ripple above 255 or below 0 is cut off, so a white page keeps many exact 255 pixels between darker specks. Expect weaker evidence there than on mid-tone or coloured backgrounds.
- L0-style clean-up is also a **warning**: a cleaned JPG can look like a perfect flat original. Colour shift, lost thin lines and broken edge smoothing are what remains.
- Smoothed-over noise means "no ripple" never proves "never compressed".

### Gaps
- No published hit or false alarm rate for any ringing or mosquito noise detector on logos, text or screenshots.

---

## 3. Exact flatness as evidence

### Takeaway
Runs of identical pixels are used, successfully, to say "this is a screenshot or drawing". I found **no published use as proof of a master copy**. The problem of telling naturally flat blocks from flattened ones is named in the literature, with only partial answers.

### Cited Findings

**Flatness to recognise screenshots and graphics**
- **Naval Postgraduate School thesis (Sharpe, 2013)** — [archive copy](https://archive.org/details/featuresetsforsc1094534741), chapters 3-4 [part]. States that long runs of the same pixel are more likely in computer-made pictures. On 2,400 screenshots and 2,400 others:

| Feature | Accuracy | Precision | Recall |
|---|---|---|---|
| Entropy of grey values alone | 0.905 | 0.954 | 0.852 |
| Horizontal and vertical lines by length, 1000 bins | 0.891 | 0.999 | 0.783 |
| Best combination | F-score 0.98 | | |

  - Under 0.18 s per picture. Features are formulas, the final decision is a trained simple classifier. I found no mention of JPEG in the text, so the effect of compression is untested.
- **Patent US9280723B2 (synthetic versus photo)** — [text](https://patents.google.com/patent/US9280723B2/en) [part]:
  - *Contiguous pixels:* group touching pixels whose colours differ by less than a threshold; graphics had mostly groups of **10 or more**, photos 10 or fewer.
  - *Histogram:* graphics show periodic peaks and gaps.
  - *Compression response:* save and reload with a photo codec; **graphics lose more**, so a low PSNR means "graphic".
  - It warns that edge smoothing reduces equal neighbours, although graphics still have more than photos. No accuracy given; thresholds are left "empirical".
- **A deep screenshot detector (93% accuracy) mistook a plain letter on a uniform background for a screenshot.** — [US10949961](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10949961) [excerpt]

**Naturally flat versus flattened by compression**
- **NJQA (2014)** counts zero transform coefficients per block and builds a map meant to separate "naturally uniform blocks and compressed uniform blocks", using two kinds of frequency analysis. — described in [MUG paper, section I](https://arxiv.org/pdf/1609.03461) [full]; original at [IEEE SPL 21(2)](https://ieeexplore.ieee.org/xpl/tocresult.jsp?isnumber=6687259), not obtained.
- **MUG and MUG+ (2016)** — [paper](https://arxiv.org/pdf/1609.03461) [full]
  - Take the gradient strength at every pixel, keep only the **distinct** values. More compression gives **fewer distinct values and a higher middle value**.
  - MUG = median of distinct values / their count. MUG+ also accounts for spread and averages several values around the median, because naturally flat pictures behave the opposite way.
  - **Chessboard failure case (section II-C, Fig. 3), a clean picture with flat squares:** Wang/Bovik/Sheikh score **-245.89** (absurdly bad), NJQA "bad" (0.3414), GridSAR gave **no number**, MUG "very bad" (0.8060). Only MUG+ (0.0448) said "very good".
  - The authors add that none of their seven test sets contains a picture like that.
  - On rendered pictures (ESPL): MUG+ SROCC 0.927, Wang 0.933, NJQA 0.739. With the grid shifted by cropping, Wang drops to 0.641 and MUG+ stays at 0.927 (Tables I and II). About 0.23 s for 1920x1080.

**Flat patches in edge-smoothed clip art**
- Yang et al. 2023: a pixel fully inside a shape keeps its colour "as-is"; a pixel crossing shapes gets a weighted average. So patches of equal neighbours "are likely to originate from region interiors". — [section 3](https://diglib.eg.org/server/api/core/bitstreams/630259b1-8271-4093-bbdf-6758f7fb7c83/content) [part]
- They treat a flat patch as a real colour if it is **at least two pixels wide** (section 5.1).
- Typical edge-smoothed clip art has **100 to 200 distinct colours**, while the shapes themselves use about a dozen (section 1). This is an independent confirmation that a colour count says little.

**Pixel art tools**
- unfake.js finds the true pixel size from runs of equal pixels or from edges, including fractional sizes. MIT licence. — [repository](https://github.com/jenissimo/unfake.js)
- RePixel finds it with a Fourier transform and offers blur against JPEG noise. MIT licence. — [repository](https://github.com/chenyu76/RePixel)
- depix does scale detection too. MIT licence. — [repository](https://github.com/akx/depix)

### Inferences

**How much can JPEG shift a perfectly flat block? (arithmetic from the format, standard libjpeg brightness table)**
A flat 8x8 block has only one non-zero coefficient, equal to 8 x the grey offset. Rounding it moves the grey level by at most step/16.

| QF | Step | Largest shift in grey levels |
|---|---|---|
| 90 | 3 | 0.19 (vanishes in rounding) |
| 75 | 8 | 0.5 |
| 50 | 16 | 1 |
| 10 | 80 | 5 |

This leads to four rules:
1. **Blocks that no edge touches stay perfectly flat in a JPG, at any quality.** So the global share of flat pixels barely separates a clean logo from its JPG. Do not use it.
2. **All evidence sits in the blocks an edge crosses.** Compare only those. In the clean copy, flatness runs right up to the edge-smoothing pixels. In the JPG, the rest of that 8x8 block ripples. With half-resolution colour, the affected area is 16x16 for colour, and slightly more after smooth colour enlargement.
3. **A uniform colour offset** of 1 or more levels over a whole flat area, identical everywhere, fits compression or colour conversion. It has no direction by itself.
4. **Flat blocks that follow the 8x8 grid, with small steps between them, across an area the other copy shows as a smooth ramp** mean compression in the flat copy.

**Separating clean flat from flattened**

| Look at | Clean flat area | Flattened by strong JPEG | Flattened by palette | Flattened by denoising or tracing |
|---|---|---|---|---|
| Outline of the flat area | Follows the drawing | Follows 8x8 squares | Follows colour contours along ramps | Follows the drawing, corners rounded |
| Within a block an edge crosses | Flat up to the edge | Rippled | Flat up to the edge | Flat |
| Other copy inside the area | Same colour, perhaps rippled near edges | Ramp or texture | Ramp or texture | Faint texture or thin lines |
| Edge-smoothing pixels | Straight-line mixes | Disturbed | Few steps, or merged | Missing or odd |

- The Wang score of -245.89 is exactly that formula's constant term. When every change falls on a block border, in-block activity is zero and the rest of the formula vanishes. Any graphic drawn on an 8-pixel layout can trigger this.
- MUG's "fewer distinct gradient values" points the **wrong way** on flat graphics: a clean logo has very few, its JPG has many. In a pair of flat graphics, *more* distinct gradient values suggests the damaged copy. This is the colour-count trap in another form, so it cannot decide alone either.

### Gaps
- No paper gives a tested rule for "flat because clean" against "flat because compressed" on graphics.
- The NJQA paper itself was not obtained, so how its map separates the two is unknown to me.

---

## 4. Compression history, noise and copy-move methods on graphics: reported failures and advice

### Takeaway
Authors rarely test graphics. Where flat or text pictures are mentioned, the advice is always the same: leave flat areas out, or handle them separately. One published experiment on text pictures shows real failure numbers.

### Cited Findings
- **Copy-move detectors on black text on white (2016)** — [Abramova and Böhme, IS&T](https://library.imaging.org/admin/apis/public/api/ist/website/downloadArticle/ei/28/8/art00004) [part]
  - Detection varied from 44% to 87% with settings. The main cause of high false alarms was **blank space between lines marked as copied**.
  - Conclusion: methods made for photos "yield many false positive matches"; inspect the content first, treat text and background separately.
  - Their own per-letter method: exact copies found 100% with 0% false alarms when never compressed. After JPEG: 84% at QF 100, 76% at 95, 54% at 90, 42% at 85, 36% at 80, false alarms 4.7-5.3%. **Exact-equality logic on text breaks down quickly after JPEG.**
- Copy-move methods usually demand a minimum distance between matching blocks to avoid matching "within the same (homogeneous) region". — [Christlein et al.](https://dl.gi.de/server/api/core/bitstreams/67326e0b-6009-4c0c-b3a3-d00e87507ea3/content) [part]
- A keypoint method with controlled false alarms cannot work in flat areas at all, because no keypoints exist there. — [Ehret 2019, conclusion](https://arxiv.org/pdf/1906.00649) [part]
- **A practical "was this PNG a JPG?" script, `jpeg_origin.py` (GitHub pull request)** — [code and notes](https://github.com/MoiAcen/py-resize-png-to-jpg/pull/23) [full; comments in Chinese, my reading]
  - Principle: saving a decoded JPG again with the *same* quality and grid loses almost nothing, so PSNR peaks sharply at that quality.
  - Steps: from nine 256x256 candidates take the **most varied** one; find the grid among 64 offsets on brightness; try QF 50-98; compare the best quality with its two neighbours on each side.
  - "Was a JPG" if the peak is at least **4 dB** above the neighbours **and** at least **50 dB**.
  - "Cannot tell" if the peak is **80 dB or more**: too little texture, every quality looks lossless. Also if the best value lies at the end of the range.
  - Stated limits: any resizing hides the trace; unusual tables (Photoshop) may be missed; QF 98 and up not detectable; **"not detected" does not mean "clean"**; coloured sharp edges fool the colour-resolution guess.
  - The author's comment says fully flat areas are almost lossless at any quality and **cause false results**, which is why a textured crop is chosen.
  - No error rate is given.
- A design note for a similar tool lists regular textures and screens as likely false alarms for grid detection. — [issue 83](https://github.com/amandalucena/ImageAnalysis/issues/83) [full; a plan, not tested code]
- A review of manipulation detectors says grid variation may come from the picture's own content, giving false alarms from features that are not JPEG. — [arXiv 2304.09414](https://arxiv.org/pdf/2304.09414) [excerpt]
- resdet's own notes say strongly compressed JPEGs tend to give false hits at multiples of the true size. — [repository](https://github.com/0x09/resdet) [excerpt]

### Inferences
- The re-save test suits graphics better than most, because text and logo edges give many non-zero coefficients. Run it only on blocks that contain an edge, and require several separated crops to agree.
- With two copies there is a clean control: run the same test on both. If B peaks sharply and A does not at the same places, content cannot be the cause.
- Repeated letters give a free check. In a clean screenshot, identical letters at identical sub-pixel positions are pixel-identical. In a JPG they differ depending on their position in the 8x8 grid. If identical letters differ in B and match in A, B is the compressed copy. The numbers above support the direction, but nobody published it as a quality test.

### Gaps
- **Still no published accuracy or false alarm rate of JPEG history detectors on logos, text or screenshots.** This confirms the gap already noted in `jpeg_traces.md`.
- Nothing found on resampling detectors or noise estimators tested on graphics.

---

## 5. Palette copies versus naturally few colours: the mixing test

### Takeaway
Yes, "mixed colours only along edges" is used as a signature, in compression patents, vector tracing tools and one 2023 paper, with explicit thresholds. No source uses it to decide direction between two copies. It is the strongest new building block found.

### Cited Findings

**Microsoft patents: two-colour edge smoothing lies on a line**
- A picture made of two colours with edge smoothing is "constrained to a line in RGB space". Test: scan the pixels and check they lie on the line between the two end colours. For black on white the line is R = G = B, and **one failing pixel rejects the picture**. — [US20090290790A1](https://patents.google.com/patent/US20090290790A1/en) [part]
- For three base colours (a company logo), pixels are again interpolations of the base colours.
- A quick pre-check: about 256 distinct colours or fewer, possibly more "to account for rounding effects".
- Purpose is choosing a codec. Status listed there: US8515161B2 active until 2027-06-13, US7587084B1 expired. **Check with a lawyer before copying the claimed form.** The page also lists an IBM application on detecting edge-smoothed text (GB2495370A) as citing it; I did not read that one.

**Outlier test (Yang et al. 2023)** — [paper](https://diglib.eg.org/server/api/core/bitstreams/630259b1-8271-4093-bbdf-6758f7fb7c83/content) [part]
- A pixel is an *outlier* if its colour **cannot be written as a mix of its neighbours' colours**, with a tolerance of **5 levels per channel** (section 5.1 and Appendix A). They apply it to a double-size, partly deblurred version made by a trained step, **not to the raw picture**. Using it on raw copies is my extension.
- Outliers mark thin details that never fill a whole pixel. The purpose is repair, not judging quality. The test itself is plain arithmetic.

**VectorFree (open-source tracer, Apache-2.0)** — [palette.rs](https://github.com/zavants/VectorFree/blob/main/engine/src/palette.rs) [full]
- `blend_dist2`: distance in RGB from a colour to the line between two palette colours. Counts only if the position on the line is between **0.03 and 0.97**.
- A colour counts as a mix only if it covers **at most 0.4%** of the picture. Reason in the code: a tone covering a sizeable area is a real colour, for example grey between black and white.
- The palette grows until 99-99.7% of pixels are explained as a palette colour or a mix of two.
- Deciding the type of picture:
  - *Flat, no edge smoothing:* 64 or fewer exact colours, and colours covering under 0.2% of the picture total under 0.3%.
  - *Photo:* more than 16 palette colours needed, or over **18%** of pixels are "mixed" and more than half of those are **surrounded on all four sides by other mixed pixels**.
  - *Edge-smoothed art:* the rest. Comment: mixed pixels form **1-2 pixel bands along edges** in art and fill whole areas in photos. "Logos with glossy gradients or JPEG noise stay below ~15%", photos about 20%.
  - The limits come from the author's own test pictures. No published accuracy.

**slop-vectorizer (MIT)** — [readme](https://github.com/meigo/slop-vectorizer) [part]: finds the palette from **flat interior pixels only**, then uses edge mixes as measurements of the true edge position (claimed error about 0.04 pixel).

### Inferences

**The mixing test as a damage test (needs validation).** Take the flat colours from interiors. For every other pixel, find the two flat colours on either side of its nearest edge and compute (a) its position between them and (b) its distance from the line.

| Cause | Position on the line | Distance from the line | Where |
|---|---|---|---|
| Clean edge smoothing | 0 to 1 | About 0, only rounding | 1-2 pixel band, position changes steadily across the edge |
| Blur or enlargement | 0 to 1 | About 0 | Wide band |
| Sharpening or Lanczos-type resizing | **Below 0 or above 1** | About 0 | Constant-width band beside the edge |
| JPEG brightness ripple | Below 0 and above 1, alternating | Often small on black/white, larger on colours | Anywhere in the 8x8 block |
| JPEG colour damage | Any | **Large** | Up to 16 pixels away |
| Palette reduction | Jumps between few fixed values | Small to medium | Edge band, and contours along ramps |
| Dithering | Exactly 0 or 1, alternating | 0 | Whole areas |

- Blur and clean smoothing differ only in width, so combine this with an edge width comparison between the copies.
- **Coloured text rendering (ClearType)** gives coloured fringes that leave the line in clean screenshots. Check per channel, or treat a constant left/right colour fringe as natural.
- Gamma-correct or soft-light drawing bends the line. Real gradients, shadows and transparency also break the two-colour assumption. Skip places where no two flat colours can be found.

**Direction between two aligned copies**
1. *Edge smoothing present in A, missing or stepped in B, same edge:* B probably went through a palette or a tracer. Clean smoothing can hardly be invented by a palette tool.
2. *Two neighbouring flat colours in A are one colour in B, along a real edge:* B merged colours. This is one-way evidence, as long as the difference in A is constant over the area and not ripple.
3. *An edge in B that has no step in A:* false contour. Covered in `palette_and_dithering.md`.
4. *Dither check without guessing:* in the area, B holds only a few exact values, they alternate pixel by pixel, and a small average of B equals A. For a fixed ordered pattern, the choice between the two values must depend only on position modulo the pattern size (2, 4 or 8) and A's local value. That is an exact consistency test and needs no trained part. Error-diffusion patterns fail it and need the average test.
5. *Trap case:* the 100-colour clean logo has steady 1-2 pixel mixes with near zero distance. The blurred JPG has wide bands, off-line colours and block-limited ripple. All point to the clean copy.

### Gaps
- No new 2023-2026 method was found for detecting palette reduction or for direction between two such copies.
- No published test of the mixing idea under JPEG, WebP or AVIF.

---

## 6. What practitioners do

### Takeaway
People compare by eye at 100% or more and rely on source and format. Deterministic checks exist only for file validity, size, format, checksum and bit depth. No community was found with a measured pixel rule for flat art.

### Cited Findings

**Archives and libraries**
- **FADGI guidelines, 3rd edition, May 2023** — [PDF](https://www.digitizationguidelines.gov/guidelines/FADGI%20Technical%20Guidelines%20for%20Digitizing%20Cultural%20Heritage%20Materials_3rd%20Edition_05092023.pdf) [part]
  - Masters: uncompressed or losslessly compressed TIFF, JPEG 2000 or PNG. Up to 20:1 "visually lossless" JPEG 2000 is allowed for federal agencies, with visual checks for artefacts that hide information.
  - Archival masters are "the best copy produced", suitable for making derivatives, minimally adjusted. No retouching of masters.
  - Section 10.1 inspection: technical file check (JHOVE recommended), then a trained person views **at least 10 images or 10% of each batch, whichever is larger, at 100% size**. The list includes banding, posterisation, clipping, loss of fine detail, over-sharpening and inconsistent sharpness.
  - The list has **no automatic test** for these.
- **jpylyzer / jprofile (National Library of the Netherlands)**: checks that JP2 files are valid and that masters are lossless, access files lossy, with the required resolution and colour space. It reads file properties, not picture damage. — [jprofile](https://github.com/KBNLresearch/jprofile) [part], [jpylyzer manual](https://jpylyzer.openpreservation.org/doc/2-2/userManual.html) [excerpt]
- **Matchbox** finds duplicate pages with local features and structural similarity. — [repository](https://github.com/openpreserve/matchbox) [part], [project page](http://wiki.opf-labs.org/display/TR/Matchbox+Tool) [excerpt]. It finds duplicates; I found no rule for which is better. Last change 2014.

**Wikimedia Commons**
- Tags JPEG logos, flags and diagrams as "BadJPEG", and advises redrawing or retouching. Saving as PNG "will not remove artifacts". — [template page](https://commons.wikimedia.org/wiki/Template:Convert_to_PNG) [excerpt]
- "SVG is preferred when creating diagrams"; "converting a lossy compression into a 'lossless' format doesn't buy you anything". — [File types](https://commons.wikimedia.org/wiki/Commons:File_types) [read through a summarising tool]

**Danbooru (public help and wiki pages, through search excerpts only; the site refused automated access)**
- Parent choice: "Highest resolution, unless it is upscaled"; fewer JPEG and scan artefacts; "Larger filesize tends to mean higher quality, but not always"; lossless format preferred. An upscaled version should be the child. — [Post relationships](https://danbooru.donmai.us/wiki_pages/help:post_relationships)
- "md5 mismatch" means the file differs from the one at its source. It is a checksum fact and says nothing about which is better. — [Duplicate](https://danbooru.donmai.us/wiki_pages/duplicate)
- AI-enlarged versions by third parties are accepted only if the original is unavailable. — [Waifu2x](https://danbooru.donmai.us/wiki_pages/waifu2x)
- **Users say flat colours hide AI enlargement:** with the usual flat anime colours, an enlarged copy "can easily pass off as a genuine larger version". They found **faint blush lines missing**, and suggested the tool mistakes them for JPEG noise. — [forum topic 11824](https://danbooru.donmai.us/forum_topics/11824)

**Sprite collectors**
- The Spriters Resource asks for PNG, 1:1 scale at the system's native resolution, no stretching. JPG only if the game itself stores JPG, with a note explaining it. — [sprites](https://www.spriters-resource.com/page/guidelines_sprites/), [textures](https://www.spriters-resource.com/page/guidelines_textures/) [excerpt; direct access refused]

**Video encoding communities**
- One guide covers ringing, haloing, blocking and banding by eye and recommends tools for each, but has no rule for choosing between sources. — [guide.encode.moe](https://guide.encode.moe/encoding/video-artifacts.html) [read through a summarising tool]
- The JET guide points to Sneedex, a list of best releases with comparisons made by people. — [resources page](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/resources/) [excerpt]

**Which practitioner checks are deterministic?**

| Check | Exact? | Shows damage? |
|---|---|---|
| Checksum against the source | Yes | Only "different file" |
| Format, lossless or lossy, bit depth | Yes | Last save only |
| Pixel size, 1:1 scale | Yes | No, enlargement passes |
| File size | Yes | Weak, stated by the communities themselves |
| Artefacts, over-sharpening, banding, lost thin lines | By eye | Yes |

### Inferences
- The practitioner order matches a sound program: origin first, then true resolution, then damage, and format or file size only as a tie-breaker.
- "Faint thin lines present in one copy only" is worth turning into a check. AI enlargement and denoising both erase them, and flat art gives few other clues.

### Gaps
- No written, measured rule from any community for judging two copies of flat art.
- Danbooru wording could not be confirmed on the live pages.
- No icon collector or game texture guide with pixel checks was found.

---

## 7. What this suggests for two aligned copies of a flat graphic (my synthesis, untested)

1. Decide true resolution first. An enlarged copy should lose there.
2. Find flat colours from patches at least 2 pixels wide that are flat **in both copies** or in the flatter one.
3. Look **only at blocks an edge crosses**, plus ramps. Ignore large flat interiors.
4. In those blocks, compute for each copy: distance from the mixing line, share of positions below 0 or above 1, and the share of exactly flat pixels up to the edge.
5. Run the re-save peak test on the same blocks in both copies.
6. Look for one-way losses: merged colours, missing faint lines, missing edge-smoothing steps, false contours.
7. Decide only if damage evidence and one-way losses agree. Otherwise say "cannot tell".

**Cases that should give "cannot tell"**
- Pictures with almost no edges, or black and white only with heavy clipping.
- Both copies at about QF 98 or above.
- A cleaned or retraced copy against a lightly damaged JPG: the cleaned one looks perfect and may have lost detail.
- Clean screenshots with coloured text fringes, unless handled.
- Graphics drawn on an 8-pixel layout, for any grid-based test.

**Minimum test set, because no published one fits:** clean logos, charts, text (grey and coloured smoothing), icons, pixel art, flat drawings with gradients. Each with JPEG at several qualities, half-resolution colour, palette with and without dithering, enlargement, denoising and retracing. Count wrong choices separately from "cannot tell". SCID is the closest public set, because it includes JPEG and dithered colour reduction with human scores, but its originals are always known.

---

## 8. Could not verify
- Full texts not obtained: ESIM, SQMS, GFM, NJQA, PSS, BPRI, Wang/Wong/Heng 2006, the ACM screen content survey, the ACM document survey, Matchbox accuracy.
- Tables in sections 1 and 3 were read from extracted text. Check the PDFs before quoting them elsewhere.
- Patent status is as shown by Google Patents and is not legal advice.
- The thresholds in `jpeg_origin.py`, VectorFree and the patents are the authors' choices without published error rates.
