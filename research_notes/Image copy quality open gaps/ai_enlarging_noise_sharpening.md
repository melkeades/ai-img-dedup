# When can an app tell: AI-enlarged or native? noise added or removed? sharpened or blurred? (deterministic methods only)

Research date: 2026-12-26. Continues `noise_sharpening_blur_tone.md` and `enlarging_and_real_resolution.md` in the "Which image copy is better" folder; their content is not repeated, except where it needs correcting.

**How to read this file**
- "Cited Findings" = published facts with the place in the source. `[FULL]` = I read the text. `[ABSTRACT]` = only an abstract or search summary was reachable. `[CHART]` = value I read off a printed chart, so approximate.
- "Inferences" = my own reasoning or arithmetic. **None of it was tested on images.** No detection code was written or run. The only calculation was a filter formula (section 3).
- A = the calmer or softer copy, B = the noisier or sharper copy. σ = noise standard deviation in 8-bit grey levels.

**The answer in one table**

| Question | Answer reliably only when | Otherwise |
|---|---|---|
| (a) Native or AI-enlarged, large picture alone | Never as a proof. A periodic peak pattern (every 8 or 16 pixels) is a useful *hint* for tools built on a diffusion autoencoder, in a file never compressed or resized afterwards (81-93% found, about 11% of real photos wrongly flagged) | "Cannot decide". No published training-free test was found for ESRGAN, Real-ESRGAN, waifu2x or Topaz |
| (a) with the small copy at hand | The large one, shrunk with an ordinary filter, gives the small one **exactly to rounding**: the small one was almost certainly made from the large one | A poor match does not prove AI, and a good match does not prove real detail |
| (b) Noise added or removed | One copy carries evidence about *when* the noise arrived: noise present or absent in pure white/black areas, a compression or level grid that only one copy obeys, a colour-filter pattern in the noise | "Cannot decide". No published two-copy test with an error rate was found |
| (c) Sharpened or blurred | One copy is stuck at 0/255 over patches wider than the filter while the other still varies inside them, or an exact arithmetic match exists in one direction only (lossless files). A halo past the flat levels in one copy only proves that copy *was* sharpened, not that the other came first | "Cannot decide" the history. The keep decision is often still possible |

**Corrections to the earlier notes**
1. The 2011 overshoot paper by Cao et al. is now read in full. The earlier second-hand claim that it "cannot cope with JPEG compression" is **contradicted by the paper itself**, which tests JPEG quality 40 and 80 applied after sharpening and reports it still works (section 3).
2. The earlier notes say only that metric Q does not penalise ringing. There is a published training-free score that does: the sharpness index "S" by Leclaire and Moisan (section 3).
3. Chen, Zhu and Heng 2015 is now read in full (section 4). Its tests start at noise variance 25 (σ = 5) and contain no JPEG and no sharpened images.

---

## 1. AI enlarging: which training-free traces work, on which upscalers, and how accurately?

### Takeaway
Only one training-free trace has published numbers close to this use: periodic peaks in the spectrum left by diffusion-type decoders, 81-93% found at about 11% false alarms, on uncompressed files only. For ESRGAN, Real-ESRGAN, waifu2x and Topaz I found trained detectors only, and those also misjudge many real photos. A single-image yes/no answer is therefore not justified.

### Cited Findings

**The strongest result: a peak detector with no trained part (Mandelli et al., October 2025)**
- Exact method: filter the image with a Laplacian-of-Gaussian kernel (σ = 0.7, 11×11); take the magnitude of its Fourier transform; average the values lying on an 8×8 grid of frequencies (or 16×16); compare with a threshold. The threshold was set for 5% false alarms on a separate set of real images. `[FULL]` — [Section 4, Eq. 2](https://arxiv.org/pdf/2510.05633)
- Fully generated images, uncompressed, about 1024×1024, share detected (8-grid / 16-grid): DALL-E 3 98.5 / 93.8%; Flux 1.1 Pro 100 / 100%; Midjourney 100 / 99.7%; Stable Diffusion 3.5 59.4 / 97.4%; Flux.1 64.4 / 51.6%; SDXL 53.6 / 33.4%; Starry AI 30.4 / 23.3%. `[FULL]` — [Table 1](https://arxiv.org/pdf/2510.05633)
- **Closest test to an AI restorer or diffusion upscaler:** real camera photos only passed through a generator's encoder and decoder, with content kept. Detected (8-grid / 16-grid): SDXL 82.2 / 75.6%, SD 3.5 92.9 / 88.1%, Flux.1 80.8 / 74.2%. **False alarms on the untouched photos: 10.6 / 12.8%**, about double the 5% the threshold was set for. `[FULL]` — [Table 4 in the paper's repository](https://github.com/polimi-ispl/beyond-spectral-peaks/blob/main/additional_results_real_laundered.pdf)
- On those re-encoded photos it beats most trained detectors in the same table (several find only 12-44%). `[FULL]` — [same table](https://github.com/polimi-ispl/beyond-spectral-peaks/blob/main/additional_results_real_laundered.pdf)
- The authors say its performance "would inevitably drop under post-processing". They kept everything uncompressed because JPEG has its own 8×8 pattern, and say resizing and rotation leave similar disturbances. `[FULL]` — [Sections 4-6](https://arxiv.org/pdf/2510.05633)
- Removing the peaks with a simple mask defeats it. `[FULL]` — [Tables 2-3](https://arxiv.org/pdf/2510.05633)
- An earlier peak-based method (SynthBuster) was dropped from their comparison for "excessively high false alarms on original content". `[FULL]` — [Section 4](https://arxiv.org/pdf/2510.05633)

**Why the peaks exist, and what hides them (Corvi et al. 2023)**
- Peak position follows the decoder's enlargement step: a factor of 4 gives peaks at multiples of 1/4, a factor of 8 gives multiples of 1/8. `[FULL]` — [Section 4.1, Fig. 3](https://arxiv.org/pdf/2304.06408)
- These are shown on averages over many images, not on single files. `[FULL]` — [Section 3](https://arxiv.org/pdf/2304.06408)
- After blur, sharpening, resizing or JPEG the pattern "can be hardly associated with the original one"; strong JPEG hides it completely. `[FULL]` — [Section 4.2, Fig. 4](https://arxiv.org/pdf/2304.06408)
- **A trap:** models trained on JPEG pictures reproduce the JPEG 8×8 pattern in their output, the same pattern seen in real photos saved at quality 75. `[FULL]` — [Section 4.2, Fig. 5](https://arxiv.org/pdf/2304.06408)
- Real photo spectra follow a near-perfect power law in the middle and high range; generated ones deviate. But photos that had merely been *interpolated* (the FFHQ set) look like some generated ones. `[FULL]` — [Section 5, Fig. 6](https://arxiv.org/pdf/2304.06408)

**The well-known 2020 and 2024 papers all need training**
- Frank et al. 2020: enlargement steps leave a grid in the cosine-transform spectrum. The 100% figure comes from a *trained* linear classifier on 1024×1024 faces from one generator; better anti-aliasing inside the generator lowers it. `[FULL]` — [Sections 3.3, 4.1, 4.2, Tables 1-2](https://arxiv.org/pdf/2003.08685)
- Durall et al. 2020: enlarging by transposed convolution distorts the top of the spectrum; "up to 100%" is on public face benchmarks. `[FULL for the claim]` — [Abstract and introduction](https://arxiv.org/pdf/2003.01826)
- Neighbouring pixel relationships (Tan et al. 2024): the feature is simply the difference between pixels inside each 2×2 cell, but the decision is made by a trained network with 1.44 million parameters. No training-free threshold is offered. `[FULL]` — [Sections 3.2 and 4.1](https://arxiv.org/pdf/2312.10461)

**Super-resolution networks specifically**
- **ESRGAN-type:** spectra of Real-ESRGAN output sit slightly *below* those of real DIV2K photos in the middle and high range, with heavily overlapping spreads. `[CHART]` — [Luo et al. 2023, Fig. 1a](https://arxiv.org/pdf/2307.12027)
- **The same network trained without the adversarial part** (Real-ESRNet) has a "catastrophic component loss" at the very top: its curve falls off a cliff at about 0.71 of the normalised radius. `[FULL + CHART]` — [Section 3, Fig. 1a](https://arxiv.org/pdf/2307.12027)
- The authors describe what Real-ESRGAN adds there as "random high-frequency details", and say plain ESRGAN on simple bicubic input "can already match the real spectra well". `[FULL]` — [Sections 3 and 5](https://arxiv.org/pdf/2307.12027)
- Fingerprints of 205 super-resolution models (Vonderfecht and Liu): strong at 4× and with adversarial training, weakest at 2× with plain pixel-error training. Which model made an image: 98.7% (4×, adversarial), 87.9% (4×, pixel error), 77.4% (2×, pixel error), with a *trained* network. `[FULL]` — [Section 4.1.2](https://arxiv.org/pdf/2410.21653)
- The hand-made alternative in that paper (average noise residual as a fingerprint) separated sibling models in 62.2% of cases (chance 33%), against 98.6% for the trained network. It needs many images from each known model, and only answers "which model", not "real or not". `[FULL]` — [Table 4](https://arxiv.org/pdf/2410.21653)
- The authors stress that these networks "often generate images that closely match the corresponding ground truth and thus likely leave little flexibility to embed signatures". `[FULL]` — [Abstract](https://arxiv.org/pdf/2410.21653)

**Trained detectors, for comparison only**
- Meshchaninov et al. 2022, *video* frames, uncompressed: Topaz Gigapixel 99.5%, Real-ESRGAN 100%; after video compression 99.1% and 96.7%. `[FULL]` — [Table I](https://arxiv.org/pdf/2205.10406)
- Same method on still images: Real-ESRGAN 95.2%, but only **87.7% of genuine images** are accepted as genuine; an older trained network accepts 73.4%. `[FULL]` — [Table III](https://arxiv.org/pdf/2205.10406)
- Göring et al. 2025 (Real-ESRGAN, BSRGAN, KXNet, waifu2x, Lanczos): their best of 16 trained networks recognises waifu2x patches 79% of the time and Real-ESRGAN 78%, but untouched 1080p patches only **65%**. `[FULL]` — [Table III and Fig. 8](https://arxiv.org/pdf/2502.14013)

**What communities use**
- Encoders' tools measure ordinary enlargement; the tool author's statement that AI output looks native to it is in the earlier notes. The JET guide mentions waifu2x only as a *good way to re-enlarge*, not as something to detect, and its artifact guide covers halos, ringing, aliasing and "poor upscaling algorithms". `[FULL]` — [descaling theory](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/common/descaling/theory), [recognizing artifacts](https://jaded-encoding-thaumaturgy.github.io/JET-guide/master/filtering/recognizing-artifacts)

### Inferences

**Coverage by tool**

| Tool family | Training-free evidence found | Verdict for one image |
|---|---|---|
| Diffusion upscalers and restorers working through an autoencoder | Peaks at 1/8 or 1/16. Tested on encoder-decoder passes, not on upscalers themselves | Hint, only for an uncompressed, unresized file |
| ESRGAN / Real-ESRGAN (adversarial) | Average spectrum slightly low; overlaps with real photos | Cannot decide |
| waifu2x, SwinIR and similar trained on pixel error | Possible loss at the extreme top frequencies (seen for Real-ESRNet only) | Weak hint; a soft, resized or JPEG photo looks the same |
| Topaz | Nothing training-free found | Cannot decide |

- The Real-ESRNet cliff at 0.71 is where the circle of radius 0.707 touches the image's own frequency limit, so beyond it lie only the *corners* of the spectrum (finest diagonal detail). Ordinary photos also lose these corners through demosaicing, JPEG and resizing. I would not use it alone.
- With 10.6% false alarms and AI copies being rare in a normal photo folder, most flagged photos would be innocent. Example: if 2% of files are AI-processed and 85% of those are caught, 1.7 true flags come with 10.4 false ones per 100 files. As evidence *between two copies of one picture* it is stronger, because the picture content is the same: "B has the peaks and A does not" removes much of the content-caused variation. That gain has not been measured.
- The peak test must be skipped if either copy shows a JPEG, WebP, HEIC or AVIF block grid.
- A quieter reading that is safe: **peaks can only accuse, never acquit.** No peaks says nothing.

### Gaps
- No training-free detector tested on ESRGAN, Real-ESRGAN, waifu2x, SwinIR, SUPIR, SeedVR or Topaz still images was found in several differently worded searches. Absence in my searches is not proof.
- No test on drawings or anime with real numbers was found.
- Danbooru and e621 pages on upscaled art refused automated access, so I could not check their advice.

---

## 2. AI enlarging with the small source at hand: is shrinking and comparing evidence?

### Takeaway
Yes, but only one way round. An exact match to rounding is strong evidence that the small copy was made *from* the large one. A close but inexact match fits an AI enlargement and also a real original saved or resized differently. Invented detail cannot be told from real detail by comparing with the small copy, because the small copy does not contain that information.

### Cited Findings
- **How far AI enlargements drift from their source.** Shrinking the result with the *same* bicubic filter and comparing with the small input (PSNR in dB, DIV2K / BSD100 / Urban100). `[FULL]` — [AdFlow paper, Table 2](https://arxiv.org/pdf/2111.03649)

| Method | 4× | 8× |
|---|---|---|
| ESRGAN | 39.0 / 37.7 / 36.8 | 31.3 / 31.7 / 28.9 |
| RankSRGAN | 42.3 / 41.7 / 39.9 | - |
| AdFlow | 45.2 / 45.6 / 43.4 | 46.0 / 46.8 / 42.1 |
| SRFlow | 50.0 / 49.9 / 49.5 | 49.0 / 51.0 / 48.1 |

- The authors say this comparison "penalizes hallucinations and artifacts that cannot be explained from the input image", and name colour shift as one cause. `[FULL]` — [Section 4](https://arxiv.org/pdf/2111.03649)
- **The limit in principle:** endlessly many different large images shrink to exactly the same small one, and an add-on module can force *any* upscaler's output to match its input exactly. `[FULL]` — [Bahat and Michaeli, Explorable Super Resolution, Fig. 1 and Section 2](https://arxiv.org/pdf/1912.01839)
- Their example: a licence plate whose true digit was 1 would be read as 0 from the ESRGAN result, and several digits are consistent with the same small image. `[FULL]` — [Fig. 3](https://arxiv.org/pdf/1912.01839)
- A 2025 paper defines invented content through two properties: it could not plausibly be present in the small input, **or** it differs from the true large original. The second needs the true original. It uses a language model for scoring, so it is not deterministic. `[FULL for the definition]` — [Hallucination Score, problem definition](https://arxiv.org/html/2507.14367v2)

### Inferences

**Expected residuals (my arithmetic).** If the small copy S was computed from the large copy L by a plain resize and one rounding, the only error is rounding: variance 1/12, about 58.9 dB. So:

| Shrink L with the best-fitting ordinary filter, compare with S | Reading |
|---|---|
| About 55 dB or more, error within about ±1 level everywhere (lossless S) | S was made from L. L is the source of S. The exception is an upscaler with a forced-match step, which I expect to be rare |
| About 30-50 dB | **Cannot decide.** Fits an AI enlargement of S, and also a real L where S was later saved as JPEG, sharpened after shrinking, or resized with an unknown filter |
| Below about 30 dB, or differences that follow objects | Different edit or crop, wrong alignment, colour change, or strong invention |

- A normal JPEG save of the small copy costs more than the whole difference between rows 1 and 2. **So the decisive case needs a lossless or very lightly compressed small copy.** Most web thumbnails do not qualify.
- Try several filters (box, bilinear, bicubic, Lanczos, each with and without anti-aliasing) and linear-light variants, or fit the filter by least squares. Report "exact" only when one of them reaches rounding accuracy.
- **What the comparison does tell even without an exact match:** where L, once shrunk, disagrees with S in *shape* (not in brightness or noise), L contains something S contradicts. That is a mark against L whatever its history.
- **With a third copy** (two large ones, one small): two large copies that agree on fine detail beyond the small one's limit support each other, because two different upscalers rarely invent the same texture. If they disagree, at least one is wrong. The pixels do not say which.
- **For the keep decision:** if the large copy cannot be shown to be native, the app can state the fact it knows ("the larger copy holds extra fine detail that the smaller one can neither confirm nor refute") instead of ranking by pixel count.

### Gaps
- No published error rate for "exact shrink match means the large one is the source" was found, nor any study using it as a direction test.
- I found no figures of this kind for Real-ESRGAN, waifu2x, Topaz or diffusion upscalers.

---

## 3. Sharpening versus blur: exact formulas, thresholds, accuracy, JPEG, and direction between two copies

### Takeaway
The overshoot test is now fully specified and survives later JPEG at quality 40 in its authors' own test, but as a one-image test it makes about 10% false alarms for 80-95% detection. For a pair, two things give direction: patches stuck at 0 or 255 in one copy while the other varies inside them, and an exact arithmetic match in one direction. Halos beyond the flat levels in one copy show which copy is over-sharpened, which is enough to choose but not to prove history. Without these, history stays undecidable.

### Cited Findings

**Cao, Zhao, Ni, Kot 2011: complete method** `[FULL]` — [archived author copy](https://web.archive.org/web/2020id_/http://mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf); original at mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf (timed out)
1. Canny edge map on luminance (optionally smooth first).
2. At each edge point take the line of pixels across the edge, positions −7 to +7. Distances: ω1 = 1, ω2 = 6. (Section III, Fig. 2, Section IV)
3. Mean μ and standard deviation σ of the pixels at distance 1 to 7 on each side. Keep the point if |μ_left − μ_right| > **100** and at least one side has σ < **10**. (Eq. 9)
4. Walking from the edge toward the flat side, find the first and second turning points n1 and n2. Overshoot d = max of the pixels between n2 and n1, minus max of the pixels between the far end and n2. Mirror for undershoot. (Eq. 10)
5. Count it only if d > **11** grey levels. (Section IV)
6. Image score f = average d over the counted points; "sharpened" if f exceeds a final threshold. (Eq. 11) **The paper gives no value for that final threshold**, only curves.
- Proof in the paper: a plain blurred edge has zero overshoot; unsharp masking always creates some. (Eq. 5-8)
- Data: 400 camera photos, 1200×900 to 2832×2128, stored as JPEG; green channel; also scaled to heights 1000 and 500. (Section IV)
- Accuracy, blur radius 1 and strength 1: **95% found at 10% false alarms** for height 500. (Section IV)
- At 10% false alarms, read off the curves: about 85% at height 1000, about 78% at original size; about 70% at strength 0.5; about 95% at strength 1.5. `[CHART]` (Fig. 3a-b)
- **After sharpening then JPEG:** at 10% false alarms about 80% at quality 40 and a little more at quality 80; added noise of σ = 1 or 3 about the same. The text calls it "robust against post-JPEG compression" and noise. `[CHART + text]` (Fig. 3c)
- Six sharpening algorithms, including adaptive ones: all above 88% at 10% false alarms. (Fig. 4a)
- Typical scores: originals about 3-12, sharpened about 8-25, JPEG 40-80 / gamma / scaling / noise about like originals, blurred and median-filtered about 1-7. So the ranges overlap. `[CHART]` (Fig. 4b)
- Stated limit: works only for sharpening that produces overshoot. (Section IV)
- **About the 2009 paper by the same authors:** it "fails to process the images with narrow pixel value histogram" and its strict edge conditions make its success rate low; at height 500 it performs about as well as the 2011 method, and worse at larger sizes. (Section I, Fig. 3a)

**Conflict to note**
- Zhao et al. 2023 say the 2011 method cannot cope with JPEG (earlier notes). The paper's own test shows otherwise for JPEG *after* sharpening. The later claim may refer to weak sharpening or small images; I could not verify it. — [2011 paper, Fig. 3c](https://web.archive.org/web/2020id_/http://mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf); contradicted by [Zhao et al. 2023, Section 1](http://ijns.jalaxy.com.tw/contents/ijns-v25-n1/ijns-2023-v25-n1-p175-183.pdf)

**Later work**
- Zhu, Deng, Gao 2017 relate overshoot strength to the slope of the edge and analyse several scales. `[ABSTRACT]` — [Springer record](https://link.springer.com/article/10.1007/s11042-016-3938-5)
- Edge perpendicular binary coding (Ding et al. 2015): paper and code definitions still unreachable. `[ABSTRACT]` — [NJIT record](https://digitalcommons.njit.edu/fac_pubs/7102)

**A training-free score that falls when sharpening goes too far (Leclaire and Moisan)** `[FULL]` — [author copy](https://helios2.mi.parisdescartes.fr/~moisan/papers/2014-03r2.pdf)
- Idea: destroy the phase of the image's Fourier transform and see how surprisingly small the real image's total variation was in comparison. The fast version "S" has an explicit formula and needs one Fourier transform. (Section 2)
- It falls with blur and with noise. Example: a blur of 1.5 px costs as much as noise of σ = 12.6. (Section 4.4, Fig. 6)
- It falls with ringing: during progressive sharpening it rises, peaks at the point where ringing starts to appear, then drops. On one image from about 680 to about 980 and down to about 150. `[text + CHART]` (Section 4.6, Fig. 8)
- Metric Q just keeps rising on the same series. (Section 4.7, Fig. 11)
- **Weakness:** anything that makes crisp structure raises it, including JPEG block edges and denoiser streaks. The authors warn it was not designed as a quality score. (Section 4.8)
- C and Matlab code is published. — [author page](https://helios2.mi.parisdescartes.fr/~moisan/sharpness/)

**Identifying which filter was applied**
- For an image that was first JPEG-compressed and then filtered with a known set of 12 filters, matching the histogram of the block cosine coefficients to calculated models names the right filter in 77-89% of cases (average per JPEG quality 40-90), and 90-95% when only low-pass filters are considered. 1338 images. It assumes the earlier JPEG table is known, and it works because the earlier JPEG left a grid. The reference models use statistics fitted on half of the image set. `[FULL]` — [EU REWIND project, report D2.2, Section 3.1, Tables 3.2-3.4](https://cordis.europa.eu/docs/projects/cnect/8/268478/080/deliverables/002-REWINDD22final.pdf)
- A later detector of "filtered or not" that covers JPEG and uncompressed files reaches about 80% and needs a trained classifier. `[FULL]` — [Ravi et al. 2015, Table 3](https://faculty.iiitd.ac.in/~subramanyam/ICIP2015_Image%20Filtering%20Detection_AuthVersion.pdf)

**When is order or history undecidable? Published theory**
- Chu's dissertation (Maryland, 2015) defines formally when an order of operations is "distinguishable" and shows that for resizing plus blurring some settings are and others are not. After a final JPEG save all five candidate histories "are easily confused with each other and may not be distinguishable" with the features used. `[FULL for Sections 4.1 and 4.4.3]` — [dissertation](https://drum.lib.umd.edu/bitstream/1903/17010/1/Chu_umd_0117E_16454.pdf)
- Comesaña and Pérez-González 2012: different chains of operations can in general be told apart, but some, such as double versus triple quantisation, "can be completely indistinguishable". `[ABSTRACT]` — [Springer record](https://link.springer.com/10.1007/978-3-642-40099-5_18)

### Inferences

**Direction test 1: halo in one copy only (works after JPEG too).** Run steps 1-4 of the 2011 method at the *same* edge points in both copies, taking the flat level from the softer copy.
- B overshoots and A does not: B carries a sharpening halo. This does not prove that A came first, because blurring an already sharpened picture can remove its halo. So the safe wording is "B contains sharpening halos", which already settles the quality question, not "A is the original".
- Neither overshoots, and B has higher gain: blur of B, or a halo-limited sharpening of A. Undecided; blur is the simpler explanation.
- Both overshoot, B more: undecided.
- The paired form avoids the unknown final threshold and most of the overlap between images, since the same edge is its own control. How much it lowers the 10% false alarms is unknown.

**Direction test 2: areas cut off at 0 or 255.** If B is exactly 255 (or 0) over a patch *wider than the filter could reach*, any filter applied to B gives a constant there. If A still varies inside that patch, A was not computed from B. One-way and robust, if several such patches exist. **Thin halos do not qualify:** blurring B mixes a thin 255 line with its darker neighbours, and that also gives varying values. For thin halos the test only works together with a fitted filter: A's values must be unreachable by the blur that fits the rest of the picture.

**Direction test 3: exact arithmetic (lossless files only).** My calculation for an unlimited plain filter with one rounding at the end:

| True history | Error when checking the true direction | Error when checking the false direction |
|---|---|---|
| Sharpened (radius 1, strength 0.1 / 0.5 / 1 / 1.5) | never more than ±0.5 | spread of 0.27 / 0.21 / 0.16 / 0.14 levels; 6% / 1.5% / 0.2% / 0.02% of pixels exceed ±0.5 |
| Blurred, radius 0.5 / 0.7 / 1.0 px | never more than ±0.5 | spread of 0.9 / 4.4 / about 300 levels |

- **Blur is easy to confirm:** rebuilding the sharp copy from the blurred one fails badly, because at radius 1.0 the finest detail is reduced to 0.7% of its strength and drowns in rounding.
- **Sharpening is hard to confirm:** rounding errors *shrink* when undoing it, so the false direction also looks almost perfect. Only a strict "not one pixel beyond ±0.5" check could separate them, and it needs the exact filter. Programs that round in the middle of the calculation, limit halos or work in another colour space break it.
- The rule for the app: if one direction reproduces every unclipped pixel within ±0.5 (allow ±1) and the other does not, state the direction. Otherwise do not. JPEG, resizing or colour conversion after the filter makes this test unusable.

**Using "S" for the keep decision.** If the sharper copy has a *lower* S than the softer one, and noise and block edges are not the reason, it is past the useful point. A higher S says "sharper without visible ringing". It does not say which came first, because mild sharpening of a soft original also raises S.

**When the app should decide what to keep without knowing the history**

| Evidence | Keep |
|---|---|
| Same information in both (high agreement at all frequencies), B has new halos | A |
| Halos clipped at 0/255 in B only | A |
| No halos in either, B has clearly more fine detail that A lost below rounding | B |
| B higher gain, no halos, nothing lost in A | either; no visible loss |
| Both have halos, or few usable edges | cannot decide |

### Gaps
- **Cao, Zhao, Ni 2009 not obtained**: the author server timed out and seven differently dated archive requests returned "not found". Its formula and threshold stay unverified.
- The 2011 paper gives no final threshold, no weak-sharpening test below strength 0.5, and no drawings or screenshots.
- No published direction test between a sharpened and a blurred copy was found. "Invertibility" appears in the literature only as the general theory above.

---

## 4. Noise: added to one copy or removed from the other?

### Takeaway
No published method takes two aligned copies and returns this direction with an error rate. The physics gives a few one-way signs, best where the picture touches pure white or black. Camera-noise signs survive only in files close to the camera original. Everywhere else the honest answer is "cannot decide".

### Cited Findings

**What real camera noise looks like, and when that stops being visible**
- At the sensor, noise variance grows in a straight line with brightness and is independent from pixel to pixel. `[FULL]` — [Bammey et al. 2021, Section 3](https://arxiv.org/pdf/2105.02700)
- After colour-filter interpolation the noise is no longer independent between neighbours and each colour channel has its own curve. `[FULL]` — [same section](https://arxiv.org/pdf/2105.02700)
- After gamma correction the noise-versus-brightness curve no longer simply rises. `[FULL]` — [same section, Fig. 2d](https://arxiv.org/pdf/2105.02700)
- JPEG lowers the noise and removes the high frequencies where the colour-filter pattern lies. Methods based on that pattern are "notoriously weak on JPEG images"; one could make no prediction at qualities 93 and 75. `[FULL]` — [Sections 3 and 5](https://arxiv.org/pdf/2105.02700)
- Directly measured pixels have higher variance than interpolated ones (Shin et al.) and more often take extreme values (Choi et al.). `[SECOND-HAND]` — [Section 2](https://arxiv.org/pdf/2105.02700)
- A study of noise through the whole camera chain: with JPEG 95 to 50 "the global shape of the noise is conserved", yet by the time of a JPEG, "even a high-quality one", noise is so changed that using it for forgery detection "seems extremely challenging". `[FULL]` — [IWDW 2015 paper, Sections 3 and 7](https://www.inf.u-szeged.hu/~gnemeth/kurzusok/igazsagugyi_kepelemzes/kepzaj/iwdw2015.pdf)
- The same paper imitates camera noise by adding a brightness-dependent and a constant part, and shows that light added noise (σ = 2.5) weakens double-JPEG detection. So added noise can be made to look natural. `[FULL]` — [Sections 5-6](https://www.inf.u-szeged.hu/~gnemeth/kurzusok/igazsagugyi_kepelemzes/kepzaj/iwdw2015.pdf)

**Pure white and pure black areas**
- In saturated areas the measured noise of a real photo drops, because values are cut off at the limit. `[FULL]` — [Azzari, Borges, Foi 2018, text on Figs. 2, 3 and 5](https://www.cs.tut.fi/~foi/papers/Azzari2018-ModEstSigDepCorrNoise.pdf)
- Near the limit the noise becomes one-sided and its average is no longer the true value. `[FULL]` — [Section 4.6](https://www.cs.tut.fi/~foi/papers/Azzari2018-ModEstSigDepCorrNoise.pdf)
- Therefore averaging neighbouring noisy pixels near the limit gives a systematically wrong level. `[FULL]` — [Plötz and Roth 2017, image formation section](https://arxiv.org/pdf/1707.01313)

**Detecting added noise in one image**
- Cao et al. 2014 detect globally added noise from constant and strip-like blocks. Still only the abstract. `[ABSTRACT]` — [DOI](https://doi.org/10.1117/1.jei.23.2.023004)

**Chen, Zhu, Heng 2015, now read** `[FULL]` — [paper](https://www.cv-foundation.org/openaccess/content_iccv_2015/papers/Chen_An_Efficient_Statistical_ICCV_2015_paper.pdf)
- Method confirmed: 8×8 patches (all three colours together, 192 values); eigenvalues of their covariance; drop the largest one at a time until mean equals median; σ² is that mean. (Algorithm 1)
- Condition: at least about 67 of the 192 directions must be free of picture content (Section 2.3, Fig. 4). The paper's wording around this number is inconsistent; I read it as "about 35% pure noise directions suffice".
- 0.58 s per image versus 3.4-4.2 s for the two rivals, Matlab, 2.67 GHz i7-920. (Table 1)
- Real test: 100 low-light shots of one scene (Nikon D5200, ISO 6400) with true σ = 5.95. Mean error 0.12 versus about 3.3-3.4 for the two rivals. (Table 2). One scene, one camera.
- On textured BSDS500 images with σ = 10-50 it beats both. At the lowest level tested on TID2008 (variance 25) the Pyatykh method is better on average but less steady. (Fig. 5, Section 3.2)
- **Not tested:** σ below 5, JPEG files, sharpened images, drawings. It assumes noise that is white and equal everywhere. (Sections 1 and 4)

### Inferences (all untested)

**The most useful new sign: does the noise exist inside pure white or black areas?** Camera noise arrives *before* values are cut off; noise added in an editor arrives *after*. Take larger areas where A is exactly 255 (or 0), and compare with areas just below.

| Clipped areas of A | What B shows there | Reading |
|---|---|---|
| Exactly 255 | One-sided noise: many pixels at 255, the rest below | Noise was added to A. If B were the noisy original, a denoised version would sit *below* 255 by about 0.4·σ (average of noise cut off on one side), not exactly at 255 |
| Exactly 255 | Also exactly 255, while B is clearly noisy at brightness just below | Noise was there before the cut-off: B is the native noisy copy and A was denoised |
| No such areas | - | Cannot decide |

- Limits: needs σ above about 2, otherwise 0.4·σ disappears in rounding. Film-grain tools that fade grain out in whites and blacks imitate the second row. A levels change after denoising can push A back to 255 and imitate the first row. A later JPEG adds small errors near edges, so use the inside of areas only.

**Ranking of all signs**

| Sign | Which way it points | Works after JPEG? | Published error rate |
|---|---|---|---|
| B's values fall on no grid while A's coefficients sit on a JPEG grid, and re-saving B with A's table does not give A | Noise added to A | Test needs A's grid intact | One-image version with rates in the earlier notes (Stamm and Liu) |
| Re-saving B with A's JPEG table gives A almost exactly | A came from B | Yes, by design | None found |
| Clipped-area test above | Both ways | Partly | None |
| Difference B − A has stronger variation at every second pixel, in a diamond or row/column pattern | B is near the camera original, A denoised | No | None for a pair |
| Difference has a brightness curve that dips to zero at white | B native | Partly | None |
| Difference shows ghosts of edges and texture | A denoised | Partly | None ("method noise" is used to judge denoisers, not direction) |
| Same coarse blotches in both copies' smooth areas | A denoised | Yes | None |
| Difference is perfectly white, the same at every brightness and in every channel, independent per channel | Noise added to A | No | None. Weak: many graphics programs add exactly this, but a good imitation avoids it |

- Per-camera sensor fingerprints need many other photos from the same camera, so they do not fit a two-copy comparison.
- Large exactly constant areas in A (graphics, screenshots) remain strong evidence for "noise added", as in the earlier notes.
- **Suggested rule:** give a direction only if at least one of the first three signs fires clearly and no other sign points the other way. Everything lower in the table may support but not decide.
- **Keep decision without direction:** if the difference holds no picture structure, either copy is safe and the calmer one looks better. If it holds edges or texture, A lost real detail and B should be kept.

### Gaps
- No error rate exists, as far as I found, for any sign applied to a pair.
- Gallagher and Chen 2008, Dirik and Memon 2009 and Ferrara et al. 2012 (colour-filter pattern tests) all refused download, so I cannot give their formulas or accuracy.
- Whether modern phone photos (heavily denoised in the camera) keep any of these signs was not covered by anything I read.

---

## 5. The no-reference sharpness scores: any test on noisy or sharpened images?

### Takeaway
Full texts of S3, FISH, CPBD and MLV are still not reachable, and I found no published test of these four on noise or over-sharpening. The scores with such tests are metric Q (blur and noise, blind to ringing) and Leclaire and Moisan's S (blur, noise and ringing).

### Cited Findings
- The S3 authors' supplement lists tests on perceived sharpness, JPEG2000 images and blur amount, and no noise or sharpening test. `[FULL page]` — [archived supplement](https://web.archive.org/web/2014id_/http://vision.okstate.edu/s3/)
- S3's overall score is the average of the highest 1% of its local map. `[SECOND-HAND, from a search summary; I did not see the sentence in a source]` — most likely [Yu et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5436206/)
- General warning (Zhu and Milanfar 2009): most such scores ignore noise; one tensor-based score that handles blur well *rises* when noise increases. `[FULL]` — [introduction](https://users.soe.ucsc.edu/%7emilanfar/publications/conf/qomex_zhu.pdf)
- Relative speed, average seconds per image on the LIVE set (2021 study): MLV 0.12, CPBD 0.20, FISH 0.30, LPC-SI 1.88, S3 17.1. `[FULL table]` — [Sensors 21(12):3963, Table 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC8229120/table/sensors-21-03963-t006)

| Score | Falls with blur | Falls with noise | Falls with ringing | Source |
|---|---|---|---|---|
| Metric Q | yes | yes, on directional patches | **no** | [Leclaire and Moisan, Section 4.7](https://helios2.mi.parisdescartes.fr/~moisan/papers/2014-03r2.pdf) |
| S (Leclaire and Moisan) | yes | yes | **yes** | [Sections 4.4-4.6](https://helios2.mi.parisdescartes.fr/~moisan/papers/2014-03r2.pdf) |
| S3, FISH, CPBD, MLV | yes | no test found | no test found | - |

### Inferences
- S3 taking the top 1% of local values makes it react to a few very sharp or ringing spots. That is a risk for picking between copies.
- If one score is kept as a tie-breaker, S fits this problem best, with two conditions: not across copies with different JPEG blockiness, and only on the same region in both.

### Gaps
- How S behaves on flat graphics, line art and screenshots is not published. The authors' own "single bright pixel" example misbehaves (Section 4.5), so graphics need care.
- The licence of the S code was not visible on the page.

---

## 6. When to answer and when to say "cannot decide"

### Takeaway
Direction should be stated only for evidence that is one-way by construction. Everything statistical should lower or raise confidence, never decide alone.

### Cited Findings
- Published statistical tests in this file still make about 10% false alarms at useful detection rates: [peak detector, Table 4](https://github.com/polimi-ispl/beyond-spectral-peaks/blob/main/additional_results_real_laundered.pdf), [overshoot, Section IV](https://web.archive.org/web/2020id_/http://mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf).
- Undecidable cases are a recognised result, not just a weakness of tools: [Chu, Chapter 4](https://drum.lib.umd.edu/bitstream/1903/17010/1/Chu_umd_0117E_16454.pdf), [Comesaña and Pérez-González](https://link.springer.com/10.1007/978-3-642-40099-5_18).

### Inferences

| Evidence | Say | Confidence (my judgement) |
|---|---|---|
| Large copy shrinks to the small one exactly to rounding | "The small copy was made from the large one" | High |
| Every pixel of X follows from Y by one filter within rounding, not the reverse, lossless | "X was made from Y" | High for blur, medium for sharpening |
| B stuck at 0/255 over patches wider than the filter, A varies inside them | "A was not made from B" | High |
| Re-saving B with A's compression table reproduces A | "A was made from B" | High |
| A exactly white over an area, B has one-sided noise there | "Noise was added to A" | Medium to high |
| Both exactly white there, B noisy next to it | "A was denoised" | Medium |
| New halos beyond the flat levels in B only | "B contains sharpening halos" (not "A is the original") | Medium to high |
| 8- or 16-pixel peaks in one copy only, no block compression in either | "Possibly processed by an AI tool" | Low to medium |
| Smooth spectrum difference, no halos, no clipping, lossy files | "Cannot decide" | - |
| One copy has more fine detail, no small copy, no other sign | "Cannot tell real from invented detail" | - |

- Keep two outputs apart: *history* (often undecidable) and *what to keep* (often decidable, since halos, clipping and lost texture are visible faults whatever caused them).

### Gaps
- Every confidence level above needs measuring on pairs with known history: several AI upscalers, denoisers, sharpening strengths, JPEG and WebP saves, phone photos, drawings and screenshots. No public benchmark for this was found.
