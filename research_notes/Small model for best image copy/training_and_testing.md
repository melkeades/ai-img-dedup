# Training and honestly testing a small "which copy is better" model

Date of research: 2026-12-26. Papers were read in full text (PDF text, tables checked on the page where the text extraction was unclear), unless marked otherwise.

**How to read this file**
- "Cited findings" = published, with the place in the source. "Inferences" = my own reasoning or arithmetic, not published.
- "Rank agreement" = Spearman correlation between model scores and human scores. 1 = same order, 0 = no relation. It is **not** a percentage of right picks.
- "Source picture" = the clean picture from which copies are made.
- **Age rule** (no pretrained weights released before 26 December 2023): nearly every published model below starts from ImageNet weights that are older than that. Their *recipes* can be used; their *weights and their exact scores* cannot be assumed. Marked **[old weights]** where it matters.

## 0. Which recipe does the evidence support? (summary)

### Takeaway
A small two-picture model trained on automatically damaged pairs is well founded for "same picture, more of the same damage". It is weakly founded for comparing *different* damage, and there is no published proof for real duplicate files, for the "cannot tell" answer on them, or for unseen AI upscalers. No paper was found that does this exact task end to end.

### Cited Findings
| Choice | Support |
|---|---|
| Make pairs by damaging clean pictures; one shared network reads both copies | [RankIQA](https://arxiv.org/pdf/1707.08347), sections 3–4 |
| Several damage steps, random order, sometimes repeated twice, some steps skipped | [BSRGAN](https://arxiv.org/pdf/2103.14006) 3.4; [Real-ESRGAN](https://arxiv.org/pdf/2107.10833) 3.2, 4.3; [QPT](https://arxiv.org/pdf/2303.00521) Table 9 |
| Two JPEG saves with a shifted 8x8 grid | [FBCNN](https://arxiv.org/pdf/2109.14573) 3.3 |
| Video-type codecs (WebP, H.264, HEVC, VP9) besides JPEG | [APISR](https://arxiv.org/pdf/2403.01598) 3.2; [tool with these options](https://github.com/umzi2/wtp_dataset_destroyer/blob/master/instructions/compress.md) |
| Label a pair only if several formula measures against the hidden clean source agree by a margin | [dipIQ](https://arxiv.org/pdf/1904.06505) III-A |
| A "similar" answer besides "better" and "worse" | [A-FINE / DiffIQA](https://arxiv.org/pdf/2503.11221) 3.2–3.3 |
| Check source pictures for hidden JPEG damage | [DiverSeg](https://arxiv.org/pdf/2409.00768) 3.1, Table 7 |
| Same file format, size and content on both sides of the label | [Fake or JPEG?](https://arxiv.org/pdf/2403.17608); [B-Free](https://arxiv.org/pdf/2412.17671) |
| Ask twice with swapped order; disagreement counts as failure | [2AFC prompting study](https://arxiv.org/pdf/2402.01162) section III |
| Pick the refusal threshold on held-out pictures with a proven error bound | [Selective classification](https://arxiv.org/pdf/1705.08500), section 3 |
| About 5 independently trained copies of the model | [Ovadia et al.](https://arxiv.org/pdf/1906.02530), section 5 |
| Split by source picture | [RankIQA](https://arxiv.org/pdf/1707.08347) 4.4; [UNIQUE](https://arxiv.org/pdf/2005.13983) IV-A |

### Inferences
Proposed recipe (a design, untested):
1. **Define "better" as closer to the lost clean original**, not "looks nicer". Otherwise sharpening and AI upscaling get rewarded.
2. **Sources:** start with 5,000–10,000 pictures, half photos and half graphics, rendered or developed from raw/vector wherever possible. Grow only if the error on new pictures still falls.
3. **Pairs in four groups:** (a) B is A with extra damage: label certain; (b) both damaged differently: label only when the measures agree by a margin; (c) truly equal: identical pixels, lossless re-save, rounding only; (d) hard-to-call pairs such as noise against blur: "cannot tell".
4. **Remove every file clue:** decode both copies, feed pixels only, never file name, size, type or original dimensions.
5. **Force order symmetry in the design:** output = g(A,B) − g(B,A). Swapping the copies then flips the answer exactly.
6. **Train 3–5 copies** from random start (satisfies the age rule), average them, refuse when they disagree.
7. **Set the refusal threshold** on calibration pictures never used in training, separately for photos, graphics and each damage family.
8. **Test** on held-out sources, a held-out encoder, a held-out enlarging filter, held-out AI upscalers, held-out picture kinds and real duplicates found in the wild. Report wrong picks, refusals and coverage per group.
9. **AI-upscaled copies:** do not let the model decide alone; send "winner has extra fine detail" cases to the user.

### Gaps
- No published error rate for "pick the better of two copies of the same picture" with a refusal option.
- No published small model (1–10 million parameters) trained from random start for exactly this job.

## 1. How should the pairs be made, and does this transfer to real pictures?

### Takeaway
Broad, mixed, repeated damage helps. But the evidence is mixed on which recipe is best, and training on synthetic damage clearly transfers imperfectly to real pictures. Labels are reliable only when one copy is a further-damaged version of the other, or when the gap is large.

### Cited Findings

**Damage chains**
- BSRGAN shuffles blur (two kinds), shrinking, Gaussian noise, JPEG and camera noise in random order. JPEG quality is drawn from 30–95. Two JPEG steps are used, with probability 0.75 and 1; the last step is always JPEG. — [BSRGAN](https://arxiv.org/pdf/2103.14006), 3.3–3.4
- Its shrinking step is picked at random from nearest, bilinear, bicubic and "shrink then enlarge". The authors accept that some results rarely happen in reality and still expect better generalisation. — [BSRGAN](https://arxiv.org/pdf/2103.14006), 3.4 and "Discussion"
- Real-ESRGAN runs the chain (blur, resize, noise, JPEG) twice, adds a filter that creates ringing halos, and randomly swaps that filter with the last JPEG. Settings: blur strength 0.2–3 (second round 0.2–1.5), noise 1–30 (then 1–25), JPEG 30–95, halo filter probability 0.8 at the end, second blur skipped with probability 0.2. — [Real-ESRGAN](https://arxiv.org/pdf/2107.10833), 4.1
- **What mattered in Real-ESRGAN (visual examples, no numbers):** the second round mattered for noise and blur in real photos; halo filters mattered around text and lines; exotic blur shapes made only a marginal difference on most samples. — [Real-ESRGAN](https://arxiv.org/pdf/2107.10833), 4.3, Figs. 8 and 10
- The authors say the chain "could not cover the whole degradation space in the real world". — [Real-ESRGAN](https://arxiv.org/pdf/2107.10833), 3.2

**Which chain helps a quality model (numbers)**
- QPT, tested on real photos (BID set): rank agreement 0.8875 with skipping, shuffling and two rounds; 0.8828 with one of these removed; 0.8745 with two removed; 0.8626 with none. So the gain is real but small. **[old weights not needed for pre-training; ImageNet pictures used]** — [QPT](https://arxiv.org/pdf/2303.00521), Table 9
- ARNIQA found the opposite of "just copy Real-ESRGAN": using that fixed-order, 4-group recipe gave an average of 0.791, against 0.929 for its own 24 damage types in 7 groups, random order, up to 4 at once. A **single** damage per picture gave 0.924, almost as good. These four test sets contain synthetic damage only. — [ARNIQA](https://arxiv.org/pdf/2310.14918), Table 3
- ARNIQA keeps 5% untouched pictures in training and favours mild damage, because heavy stacking destroys the picture. — [ARNIQA](https://arxiv.org/pdf/2310.14918), 3.1 and 4.1

**Double JPEG is a trap**
- If a picture was saved at low quality, shifted by even one pixel, then saved at high quality, models trained on single JPEG saves read only the **last** save. A quality predictor answered "about 90" for a 10-then-90 picture. Training on shifted double saves (random 0–7 pixel shift) is one of the paper's two fixes. — [FBCNN](https://arxiv.org/pdf/2109.14573), 3.3

**Newer formats**
- APISR argues that JPEG alone is not enough because WebP and video codecs predict blocks from neighbours; it adds single-frame WebP/H.264-type compression and places the resize step at a random position. — [APISR](https://arxiv.org/pdf/2403.01598), 3.2
- A public tool (MIT licence) offers JPEG with four colour-sampling modes, WebP, H.264, HEVC, MPEG-2, MPEG-4 and VP9, plus 12 named resize filters or filter combinations, dithering, halo and pixelation. **AVIF is not in its documented list.** — [compress options](https://github.com/umzi2/wtp_dataset_destroyer/blob/master/instructions/compress.md); [resize options](https://github.com/umzi2/wtp_dataset_destroyer/blob/master/instructions/resize.md)
- The same named resize filter differs strongly between programs: Pillow widens the filter when shrinking; OpenCV, TensorFlow and PyTorch defaults did not, which causes jagged artefacts. — [Parmar et al.](https://arxiv.org/pdf/2104.11222), Figs. 1–2

**Labels when both copies are damaged differently**
- dipIQ needs no humans. It scores both pictures against the clean original with three formula measures (MS-SSIM, VIF, GMSD), rescales them to 0–100 and takes the **smallest** of the three differences, T. Uncertainty falls to zero at T = 20. Uncertain pairs count less in training. — [dipIQ](https://arxiv.org/pdf/1904.06505), III-A
- The same idea was later used with several "agents" voting on pairs; more agents gave better results. — [Wang et al.](https://arxiv.org/pdf/2106.14076), component study
- FGRestore removes pairs whose difference is below what people notice, using a visibility estimate, before asking people. — [FGRestore](https://arxiv.org/pdf/2508.14475), dataset section
- DiffIQA has a real three-way label. Three people each chose worse / similar / better; three-way splits were thrown out (1.05%). Result: 42.70% worse, 13.76% similar, 42.49% better. — [A-FINE](https://arxiv.org/pdf/2503.11221), 3.3
- Google's JPEG pair data stores the **share** of 32 raters who preferred copy 2; 0.5 means "no visible difference". — [CIQA paper](https://arxiv.org/pdf/2103.01114), sections 3–4
- UNIQUE turns each pair into a probability from the spread of human votes, and prefers a loss that behaves well near 50:50. — [UNIQUE](https://arxiv.org/pdf/2005.13983), III

**Does learning from known damage strength transfer?**
- **Same damage type: yes.** A ranking network trained on Places pictures separated the five JPEG levels on a different picture set. — [RankIQA](https://arxiv.org/pdf/1707.08347), 4.3, Fig. 2
- **Across damage types: weak.** On TID2013, ranking-only training reached 0.7–0.9 on most of the first 13 damage types, but 0.623 on all types together; 0.780 after adding human scores. The authors say it was trained "without comparing among different distortions". **[old weights]** — [RankIQA](https://arxiv.org/pdf/1707.08347), Table 2
- **On real photos: poor.** Rank agreement on two real-photo sets (LIVE Challenge / KonIQ-10k): RankIQA trained for LIVE 0.451 / 0.617; RankIQA for TID2013 0.289 / 0.460; dipIQ 0.187 / 0.228. A model trained on synthetic and real data together: 0.854 / 0.896. — [UNIQUE](https://arxiv.org/pdf/2005.13983), Table IV
- UNIQUE's comment: dipIQ "may only be able to deal with distortions included in the training set". — same, IV-B
- **A 2026 paper confirms the gap still exists.** Baseline trained on KADID-10k averaged 0.7155 on three real-photo sets. Adding varied source pictures and dropping near-repeats raised it to 0.7426. — [SynDR-IQA](https://arxiv.org/pdf/2601.00225), Table 4

### Inferences
- The real-photo numbers above ask a harder question than ours: they rank *different* pictures on one scale. Comparing two copies of the *same* picture removes content differences, so results should be better. How much better is not published.
- **Safest labels:** B is A plus one more lossy step (save, shrink-and-enlarge, palette reduction, blur, noise). Then A cannot be worse in terms of kept information. This also covers "both damaged": A = clean + chain 1, B = A + chain 2.
- That rule fails for repair steps. Denoising, deblocking or AI upscaling can bring a copy closer to the clean original. Give those the measured label or "cannot tell", never "B is worse because it is later".
- The JPEG number of the last save must never be the label (FBCNN shows why). Use the whole known history.
- **Noise against blur:** no published rule says which is better. Label "cannot tell" unless one side is overwhelming. Include many such pairs, or the model will learn to guess.
- Use formula measures without learned weights for labelling (MS-SSIM, VIF, GMSD). LPIPS and DISTS rely on old pretrained networks, so they would arguably break the age rule.
- Generate damage with different software (Pillow, OpenCV, libvips, ImageMagick, a browser, Photoshop if available), because "bicubic" is not one filter.

### Gaps
- No study was found that tests AVIF or HEIC damage in training and measures the effect on real files.
- No published comparison of label rules for differently damaged pairs of the same picture.
- QPT Table 9: the tick marks were partly lost in the text version; the numbers are certain, which single step was removed in each row is not.

## 2. Which clean source pictures are available, and how many are needed?

### Takeaway
Clean photos are easy to get from raw files. For flat graphics, no ready-made "never compressed" benchmark set was found; the reliable route is to render them from vector files, web pages and chart code. "Clean" web pictures often contain JPEG damage, so they need a check. Published models used from 800 to 140,000 sources, and variety matters more than extra damaged versions.

### Cited Findings

**Photos**
| Collection | Size, format | Licence (as stated on the page) |
|---|---|---|
| [RAISE](http://loki.disi.unitn.it/RAISE/) | 8,156 raw photos, "never touched or processed"; 3 cameras, 4 photographers | [Non-commercial research and education](http://loki.disi.unitn.it/RAISE/download.html) |
| [MIT-Adobe FiveK](https://data.csail.mit.edu/graphics/fivek/) | 5,000 raw DNG photos plus 16-bit TIFF edits, ~50 GB | Research use, two licence texts |
| [DIV2K](https://data.vision.ee.ethz.ch/cvl/DIV2K/) | 1,000 PNG, collected from the internet | Academic research only; copyright stays with owners |
| [LSDIR](https://ofsoundof.github.io/lsdir-data/) | 84,991 training, 1,000 validation, 1,000 test pictures, checked by hand | Not found on the page |
| [imagecompression.info](http://imagecompression.info/test_images/) | About 15 large photos, 8 and 16 bit | Free use and redistribution, no selling |
| [TESTIMAGES](https://testimages.org/) | Photos and generated patterns, PNG, 8/16 bit | CC BY-NC-SA 4.0 |
| [AIC2026 sources](https://doi.org/10.18419/DARUS-6156) | 70 sources incl. products, 2 illustrations, 2 screenshots | CC BY-SA 4.0 |
| [CID22 sources](https://cloudinary.com/labs/cid22) | 250 "pristine" pictures | CC BY-SA 4.0 |
| KADIS-700k sources ([paper](https://arxiv.org/pdf/2001.08113), III-A) | 140,000 Pixabay pictures shrunk to 512x384 | Pixabay licence, per the paper |

**Graphics, icons, charts, screenshots, comics, pixel art**
| Collection | Size, format | Licence |
|---|---|---|
| [SVG-Stack](https://huggingface.co/datasets/starvector/svg-stack) | 2.17 million vector files | Mixed; per-file licences appear inside files |
| [SVG-Icons](https://huggingface.co/datasets/starvector/svg-icons) | 89,376 vector icons | Not stated in what I could read |
| [MMSVG-Illustration](https://huggingface.co/datasets/OmniSVG/MMSVG-Illustration) | 100K–1M vector illustrations | CC BY-NC-SA 4.0 |
| [Material icons](https://github.com/google/material-design-icons) | Vector icons | Apache 2.0 |
| [Tabler icons](https://github.com/tabler/tabler-icons) | Vector icons | MIT |
| [Twemoji](https://github.com/twitter/twemoji) | Vector emoji, colour | Graphics CC BY 4.0 |
| [OpenMoji](https://openmoji.org/faq/) | Vector emoji, colour | CC BY-SA 4.0 |
| [Noto Emoji](https://github.com/googlefonts/noto-emoji) | Vector and PNG emoji | Fonts OFL 1.1, most images Apache 2.0 |
| [PlotQA](https://github.com/NiteshMethani/PlotQA) | Generated charts | Data CC BY 4.0, code MIT |
| [WebUI](https://uimodeling.github.io/) | 400,000 rendered web pages with screenshots, split by website | Not found on the page |
| [Pepper&Carrot](https://www.peppercarrot.com/en/license/index.html) | Digitally painted comic | CC BY 4.0 unless noted |
| [Manga109](http://www.manga109.org/en/) | 109 volumes, 21,142 pages; 87 volumes allow commercial use | Academic non-commercial, on request |
| [Kenney](https://kenney.nl/support) | Game graphics incl. pixel art | CC0 |
| [OpenGameArt](https://opengameart.org/content/faq) | Game graphics | Differs per item |

**Hidden JPEG damage in "clean" pictures**
- Flickr photos: "at full resolution, many images contain visible JPEG artifacts". The authors shrank them to 960 pixels until they saw none. — [Fingerprints of SR networks](https://arxiv.org/pdf/2410.21653), dataset section
- **Effect of JPEG in the sources (upscaling model, LSDIR, Urban100 test):** 24.91 dB when sources were saved at quality 50, 27.30 at 75, 28.22 at 85, 28.37 at 95, 28.45 untouched. So damage below about 85 hurts clearly; 95 is nearly harmless **for that task**. — [DiverSeg](https://arxiv.org/pdf/2409.00768), Table 7 (checked on the page; DF2K shows the same pattern: 25.04 at 50, 27.93 untouched)
- **Blockiness check:** measure how much 8x8 block statistics change when the picture is cropped by 4 pixels. Estimated quality of whole collections: ImageNet 95.5%, Places365 75.0%, PASS 99.8%; Places365 was dropped. — [DiverSeg](https://arxiv.org/pdf/2409.00768), 3.1
- A stricter blockiness limit (30 down to 10) did not improve results in that study. — [DiverSeg](https://arxiv.org/pdf/2409.00768), Table 4 discussion. A hobbyist experiment uses the limit 30 for this reason. — [BHI filtering](https://huggingface.co/blog/Phips/bhi-filtering)
- **File-size check:** HQ-50K keeps only pictures of at least 1024 pixels per side and over 500 KB. — [HQ-50K](https://arxiv.org/pdf/2306.05390), collection section
- **Metadata check:** AIC2026 accepts raw, or JPEG at quality 96 or higher, at least 2000x3000 pixels, with full camera data. — [AIC2026](https://arxiv.org/pdf/2607.22783), Table II
- CIQA kept only JPEGs of quality 99 or more. — [CIQA paper](https://arxiv.org/pdf/2103.01114), section 3
- Anime frames: take only the keyframes of a video, which are compressed least, then keep the most complex ones: 3,740 pictures from 562 videos. — [APISR](https://arxiv.org/pdf/2403.01598), 3.1

**How many sources did others use?**
| Work | Clean sources |
|---|---|
| TRIQA 2025 | [DIV2K only](https://arxiv.org/pdf/2507.12687) (1,000 pictures; 800 are its training part) |
| Upscaler fingerprint study | [1,000, of which 800 for training](https://arxiv.org/pdf/2410.21653) |
| RankIQA | [4,744, or 36,500 lower-quality ones: nearly the same result](https://arxiv.org/pdf/1707.08347) (Table 4) |
| CIQA pair model | [6,667](https://arxiv.org/pdf/2103.01114) |
| ARNIQA | [140,000, 10 passes, 2.8 million training views](https://arxiv.org/pdf/2310.14918) |

- Theory and experiment in SynDR-IQA: the number of *different* samples dominates the error bound; repeated versions of the same source help little and can hurt. — [SynDR-IQA](https://arxiv.org/pdf/2601.00225), 3.2, Table 4

### Inferences
- The strictest danger for this project: if "clean" sources carry JPEG traces, the model learns that light JPEG traces mean "clean". The published tolerance (quality 95 is fine) was measured for an upscaler, not for a judge of copies. Use raw- or vector-derived sources at least for calibration and testing.
- **Shrinking a JPEG photo to a half or less** removes most traces, but gives unusually sharp pictures. Mix with full-size raw photos, or the model may learn "very sharp per pixel = original".
- Render graphics yourself: SVG at many sizes with different renderers and text smoothing, web pages in several browsers saved as PNG, charts from plotting code. This gives certainty about the past, which no web collection does.
- Pixel art needs care: nearest-neighbour enlargement of pixel art is lossless and must be "equal", not "damaged".
- A reasonable first target is 5,000–10,000 sources. This is an estimate from the table above, not a proven need.

### Gaps
- No learning curve (error against number of sources) was found for a small pair model.
- The KADID/KADIS page and the Pixabay licence page blocked automatic reading; the Kodak page returned an error. Rico's old page is gone ("Not Found").
- No check exists that proves a downloaded picture was never compressed.

## 3. What shortcuts do such models learn, and how are they prevented and found?

### Takeaway
Shortcuts are the main reason why excellent laboratory results collapse. File format, picture size and content leak are documented with numbers. The cure is to make both sides of the label identical in everything except the damage, then test with swaps and neutral controls.

### Cited Findings
- **File format:** a detector meant to spot AI pictures actually spotted JPEG. It called real photos "real" 80.45% of the time as PNG, 94.84% at JPEG 95, 98.93% at 90 and 100% at 60. — [Fake or JPEG?](https://arxiv.org/pdf/2403.17608), Table 2
- **Picture size:** the same detectors did worse on real pictures whose size resembled that of the generated ones. — same, 3.2, Fig. 3
- Removing format and size differences raised accuracy on unseen generators by more than 11 percentage points. — same, abstract and results
- This problem has been known since at least 2013, when a tampering test set turned out to use different JPEG qualities for real and forged pictures. — [B-Free](https://arxiv.org/pdf/2412.17671), related work
- **Content:** B-Free builds the fake from the same real picture, so content cannot give the answer away, and avoids resizing because it erases faint traces. — [B-Free](https://arxiv.org/pdf/2412.17671), introduction and method
- When ARNIQA took both training crops from the **same** picture, the average fell from 0.929 to 0.825, because the network learned content. — [ARNIQA](https://arxiv.org/pdf/2310.14918), Table 3, "same image"
- **Crop position:** a network learned where a crop lay in the photo from lens colour fringes. The authors had to shift crops randomly and remove colour cues. — [Doersch et al.](https://arxiv.org/pdf/1505.05192), 3.1
- Convolutional networks also encode absolute position. — [Islam et al.](https://arxiv.org/pdf/2001.08248), abstract
- **Order of the two pictures:** two of the tested language-and-vision models chose the "second" picture in more than 70% of cases, another preferred the "first". The study scores consistency under swapping, and counts a right answer only if it survives the swap. — [2AFC study](https://arxiv.org/pdf/2402.01162), section III and Table II discussion. These are large chat models, not small two-input networks.
- **"Sharper or more contrast = better":** the video measure VMAF rose by up to 218.8% through simple preprocessing, while viewers preferred the untouched video in 58.3% of direct comparisons. — [Hacking VMAF](https://arxiv.org/pdf/2107.04510), abstract and subjective part
- KADID-10k includes over-sharpening as a damage type. — [KADID/KADIS paper](https://arxiv.org/pdf/2001.08113), distortion list #24
- **Resizing library:** a different resize routine changes low-level statistics enough to shift scores strongly. — [Parmar et al.](https://arxiv.org/pdf/2104.11222)
- **Leaky split:** the FGRestore authors split 8:2 **by image pairs**, not stated as by source picture, so the same content may be in both parts. — [FGRestore](https://arxiv.org/pdf/2508.14475), implementation section

### Inferences
**Prevention**
- Both copies go through the same final steps (decode, same colour profile, same size on screen, 8-bit). If only one side was ever resized to match, "was resized" becomes a clue.
- Use the same crop window in both copies, at random positions **not** tied to multiples of 8 for the picture as a whole.
- Order symmetry can be guaranteed by design: subtract the swapped result. Models that give each copy one score and compare the scores (RankIQA, UNIQUE) have it automatically. CIQA joins both feature sets, so it must learn it.
- Include counter-examples: over-sharpened copies that lose, brightness and contrast changes that are neutral, blurry-by-nature originals that win, grainy originals that beat denoised copies.
- Balance: every encoder, filter and size must appear equally often on the winning and the losing side.

**Detection checks (cheap, run every time)**
| Check | Expected result |
|---|---|
| Swap A and B | Exactly opposite answer |
| Same pixels twice | "Equal" every time |
| Same picture as PNG, BMP and lossless WebP | "Equal" every time |
| Apply the same extra save to both copies | Winner unchanged, or refusal |
| Slightly brighten, crop or shift both | Winner unchanged |
| Show only copy A, hide B | Success near chance on balanced pairs; if not, a leak exists |
| Train on shuffled labels | Chance level on new sources |

### Gaps
- No study was found that measures these shortcuts for small two-copy models specifically.
- The size of a first-picture bias in small two-input networks is not published.

## 4. How can the model say "cannot tell", and what is really guaranteed?

### Takeaway
A refusal threshold with a mathematically valid error limit exists and is simple. The guarantee holds only when new files behave like the calibration files, which real files will not. Averaging about five models is the best-supported protection, but it also weakens under change. So the honest promise is "under X% on this tested mix", not "under X% on your files".

### Cited Findings
- **Raw confidence is not a probability.** Modern networks are poorly calibrated. A single correction number (temperature) fitted on held-out data fixes much of this, assuming the same kind of data. — [Guo et al.](https://arxiv.org/pdf/1706.04599), abstract, section 4
- **It breaks under change.** Calibrating on held-out data "does not guarantee calibration on shifted data"; most other methods beat it there. The quality of uncertainty falls with growing change "regardless of method". — [Ovadia et al.](https://arxiv.org/pdf/1906.02530), 4.1 and section 5
- **Ensembles** did best on most measures and were more robust; about 5 models give most of the gain. — same, section 5 and appendix D
- **Threshold with a guarantee (selective classification).** Choose the accepted error and the certainty; the method finds the threshold. For 99.9% certainty: CIFAR-10, target 1% gave 0.92% measured error while answering 78.6%. ImageNet top-5, target 1%: 0.78% error, but only 33.4% answered. Requires independent samples from the same distribution. — [Geifman and El-Yaniv](https://arxiv.org/pdf/1705.08500), Tables 1 and 4, section 3
- **Learn then Test** gives similar finite-sample limits for more complex rules and covers refusal; calibration data must be independent and identically distributed. — [Angelopoulos et al. 2021](https://arxiv.org/pdf/2110.01052), sections 1.1–1.2
- **Conformal risk control** limits the *average* error of a rule and needs a loss that only falls as the rule gets more careful. Without that, the error can exceed the limit by an arbitrary amount. — [Conformal risk control](https://arxiv.org/pdf/2208.02814), Theorem 1, Proposition 1
- **Known change can be corrected** by weighting, if the ratio between old and new data is known or can be estimated from many unlabeled new files. — [Tibshirani et al.](https://arxiv.org/pdf/1904.06019), abstract, section 2
- **Unknown change:** the loss of guarantee is bounded by how different the data are. The bound itself requires knowing that difference. — [Barber et al.](https://arxiv.org/pdf/2202.13415), equation 3
- **Simple scores win.** In a large comparison, none of the special confidence methods beat the plain highest output probability across a realistic range of failures. — [Jaeger et al.](https://arxiv.org/pdf/2211.15259), results
- Under moderate change, the gap between the top two raw outputs did as well as or better than probability-based scores; detectors of "unusual input" did not help reliable refusal. — [Liang et al.](https://arxiv.org/pdf/2405.05160), section 4 conclusion
- "Not sure" is also standard for people: the JPEG committee's test offers left / right / not sure. — [AIC-3 study](https://arxiv.org/pdf/2410.09501), method section

### Inferences
- **"Equal" and "cannot tell" are different.** Equal = confident that there is no meaningful difference. Cannot tell = damage of different kinds, or unfamiliar input. Train "equal" as a class; produce "cannot tell" from both labelled hard pairs and the threshold.
- Ordinary conformal prediction promises that the *set* of possible answers contains the truth. It does not promise that single answers are right 99% of the time. For "of the copies we picked, under 1% wrong", the first method above fits better.
- Calibrate on whole source pictures. Many pairs from one picture count as one independent case.
- A global limit can hide a bad group, for example 0.3% on photos and 6% on pixel art. Set and report the limit per group; unknown group = refuse.
- Practical rule: answer only if all 5 models agree, both orders agree, several crops agree, and the averaged gap passes the threshold.
- Extra protection from the earlier project idea: let the model and the "can one copy remake the other" check vote. Pick only when they agree.

### Gaps
- No method offers a proven error limit for arbitrary real files.
- No published refusal results were found for same-picture pair comparison.

## 5. How should it be tested, and which public test sets exist?

### Takeaway
Split by source picture and hold out complete groups. Zero wrong picks on about 300 **independent** pictures supports "under 1%" (95% certainty) for one group only. Public sets cover compression of photos well, screenshots partly, and logos, pixel art or mixed real histories hardly at all.

### Cited Findings
**Splitting**
- Splitting by reference picture is standard practice in careful work. — [RankIQA](https://arxiv.org/pdf/1707.08347), 4.4; [UNIQUE](https://arxiv.org/pdf/2005.13983), IV-A; [KADIS paper](https://arxiv.org/pdf/2001.08113), V-B
- WebUI splits by website, so similar pages cannot land in both parts. — [WebUI](https://uimodeling.github.io/)
- The upscaler study held out whole groups of upscalers. — [Fingerprints](https://arxiv.org/pdf/2410.21653), introduction and section 4
- Evidence that held-out types matter: rank agreement falls sharply outside the training damage (section 1). — [UNIQUE](https://arxiv.org/pdf/2005.13983), Table IV

**How many**
- With no error in n independent trials, the upper 95% limit is about 3/n. — [Rule of three](https://en.wikipedia.org/wiki/Rule_of_three_(statistics))

**Public sets with several versions of the same picture**
| Set | Content | Use here | Licence |
|---|---|---|---|
| [AIC2026](https://arxiv.org/pdf/2607.22783) (July 2026) | 9,618 versions of 70 sources; 17 codec set-ups incl. AVIF, WebP, JPEG XL, JPEG AI, pngquant; 20 fine steps. **No human scores yet** ("test bed for future subjective studies") | Best for unseen encoders; order known within one codec | [CC BY-SA 4.0](https://doi.org/10.18419/DARUS-6156) |
| [CID22](https://cloudinary.com/labs/cid22) | 250 sources, 21,903 versions; JPEG, WebP, AVIF, JPEG XL, JPEG 2000, HEIC; medium to near-lossless | Human scores public for the 49-source part (4,292 versions) | CC BY-SA 4.0 |
| [AIC-3 study](https://github.com/jpeg-aic/dataset-BTC-PTC-24) | 5 sources, 5 codecs, 10 steps; about [440,000 answers](https://arxiv.org/pdf/2410.09501) incl. "not sure" | Fine differences; only 5 pictures | No licence detected in the repository |
| [CIQA](https://github.com/google-research/google-research/tree/master/CIQA) | 7,808 JPEG pairs from 6,667 sources, 32 votes each | Direct pair test for photos | Repository Apache 2.0; pictures come from AVA and are separate |
| [KADID-10k](https://arxiv.org/pdf/2001.08113) | 81 sources, 25 damage types, 5 levels, 10,125 versions | Damage-type hold-out | [OSF entry](https://osf.io/xkqjh/): CC BY 4.0 |
| [SCID](https://eezkni.github.io/publications/ESIM.html) | 40 screen pictures (web pages, slides, comics...), 9 damage types, 5 levels, 1,800 versions | Main graphics test | Public download, citation asked; no formal licence found |
| [SIQAD](https://sites.google.com/site/subjectiveqa/) | 20 screen pictures, 980 versions ([contents](https://arxiv.org/pdf/2008.05396)) | Second graphics test | Not found |
| [FGRestore](https://github.com/sxfly99/FGResQ) | 18,408 restored pictures, 30,886 close pairs, six repair tasks; public since March 2026 | Repair and upscaling | Repository Apache 2.0; "for research purposes" |
| [DiffIQA](https://arxiv.org/pdf/2503.11221) | About 180,000 diffusion-enhanced pictures: worse / similar / better | The only large three-way label set found | Project: [Apache 2.0](https://github.com/ChrisDud0257/AFINE), plus licences of the parts it builds on; terms for the pictures themselves not verified |
| [DISRQAD](https://arxiv.org/pdf/2610.09077) (Oct 2026) | 14,000 upscaled pictures, 10 diffusion + 4 other upscalers | AI upscaling | Partly released; licence not verified |

- Warning from AIC2026: formula measures disagree strongly when versions are close, above all for AI-based codecs. — [AIC2026](https://arxiv.org/pdf/2607.22783), contributions and analysis
- Its sources include only 2 illustrations and 2 screenshots added by hand. — same, end of section III

### Inferences
**Number of independent pictures for "under 1% wrong", 95% certainty (exact binomial arithmetic)**
| Wrong picks seen | Pictures needed |
|---|---|
| 0 | 299 |
| 1 | 473 |
| 2 | 628 |
| 3 | 773 |

- For "under 0.1%" with no error: about 3,000 pictures.
- Count only **answered** cases. If the model refuses half, about 600 pictures are needed for 299 answers.
- The number applies **per group**. For 10 groups that must all hold together, about 530 error-free answers each (strict correction).
- Ten pairs from one picture are not ten pictures. Use one random pair per source for the headline number, or resample whole sources.
- Choosing the threshold and testing it need different pictures. Otherwise the claim is void.

**Proposed hold-outs**
1. New source pictures, same damage (easy level).
2. One encoder per format never used in training, for example a different JPEG or AVIF encoder.
3. One enlarging program and two filters never used.
4. One complete damage type, for example dithering.
5. One complete picture kind, for example pixel art or comics.
6. Longer chains than in training.
7. Real duplicates from the web, labelled by hand with known history where possible.

Report the worst group, not the average. Keep level 7 locked until the end.

- Human-scored sets measure what people *like or notice*. Our goal is what is *closer to the original*. Disagreement is expected with sharpening and AI upscaling, so use these sets mainly for ordinary compression, noise and blur.

### Gaps
- No public set of real web duplicates with known history was found.
- No ranked set for logos, icons or pixel art was found.
- SIQAD's own page could not be read as text; its contents come from another paper.

## 6. Can models tell AI-upscaled copies from real originals, also for unseen upscalers?

### Takeaway
Partly. One older video study shows useful detection of some unseen upscalers, but it wrongly flagged about 12% of genuine pictures in its single-image test. No modern test on diffusion upscalers, drawings or upscaled-then-compressed still pictures was found. This remains the least safe case.

### Cited Findings
**Main study: [Meshchaninov et al. 2022](https://arxiv.org/pdf/2205.10406)** (video; ResNet-50 **[old weights]**; tables checked on the page)
- Trained on six upscalers: Real-ESRGAN, ESRGAN, RRN, RBPN, SOF-VSR, RealSR.
- Accuracy for **unseen** upscalers: Topaz 99.5%, or 99.1% after compression; LGFN 94.3%, or 89.5% after compression (Table I).
- Single still pictures: **genuine pictures recognised only 87.7% of the time**, so 12.3% false alarms. Upscaled ones: 95.2–99.6%. All three upscalers in this test were also in the training list (Table III).
- Hard content: only 50.0% of the 32 methods were caught on coloured lines and 68.8% on a QR code (Table II). This set has 10 genuine videos.
- A small network came close: MobileNetV2 with the extra losses 92.9%, against 94.8% for ResNet-50 (Table V).
- Adding blur, JPEG or noise during training did not help detection; hiding random patches did: 92.4% to 95.1% (Table IV).
- For comparison, a general fake-picture detector reached 93.6% average precision on upscaled originals and 78.1% after JPEG (introduction).

**Every upscaler leaves its own trace**
- 205 upscalers, 205,000 pictures: even models that differ only in their random start were told apart in 98.6% of cases on average. — [Fingerprints](https://arxiv.org/pdf/2410.21653), 4.1
- The traces are weakest for 2x upscalers trained without the "adversarial" method: 77.4% attribution, against 98.7% for 4x adversarial ones. — same, pretrained-model results
- For upscalers never seen in training, the classes were separated less well; 4x adversarial ones stayed "modestly separable". — same, 4.1.3
- This study tells upscalers apart from each other. It does not report genuine against upscaled.

**General fake detectors confuse upscaling with faking**
- A deepfake detector's false alarms on genuine faces rose from 3.2% to 10.1% (EDSR upscaling 2x) and 41.3% (4x). In another set-up, 4x gave 61.4%. — [SR attack study](https://arxiv.org/pdf/2410.04205), detection tables
- Simply enlarging real photos makes a well-known detector call them fake more often. — [Stay-Positive](https://arxiv.org/pdf/2502.07778), Fig. 7

**Quality scores do not help**
- On diffusion upscaling, the best standard score without a reference reached a rank agreement of 0.431, against 0.813 on other upscaling. The authors note that invented detail can look plausible. — [DISRQAD](https://arxiv.org/pdf/2610.09077), abstract

### Inferences
- Fine detail in the larger copy can be real or invented. A model trained to prefer "more detail" will choose the AI copy.
- With 12% false alarms, detection cannot decide on its own. It can only trigger "please check".
- If upscaled copies are used in training, hold out complete families (one GAN type, one diffusion type, one commercial program) and test after shrinking and JPEG.
- **Age-rule question for the user:** making such copies needs upscaler weights. Real-ESRGAN, ESRGAN and similar weights are older than the cut-off. Using them only to *create damage* does not put them in the app, but the rule as written may still forbid it. This needs the user's decision; newer upscalers avoid the problem.

### Gaps
- No study found that measures "genuine or AI-upscaled" on still pictures with unseen modern upscalers, several picture kinds and later compression.
- No results found for upscaled logos, comics or pixel art.
- Topaz was tested in a 2021 version only.

## 7. What does training cost?

### Takeaway
The network itself is cheap: published runs of an 11-million-parameter network take from half an hour to a few hours on one data-centre card. Making and compressing the pairs will probably cost more time than the network.

### Cited Findings
- ResNet-18 on 1.28 million ImageNet pictures, one A100 card: 16 passes in 35 minutes, 88 passes in 187 minutes, with an optimised loader. — [ffcv-imagenet table](https://github.com/libffcv/ffcv-imagenet)
- The bottleneck is often reading and processing data, not the graphics card. — [FFCV paper](https://arxiv.org/pdf/2306.12517), introduction. The standard loader needed over 30 hours in the same type of test (Fig. 1, read from the chart).
- DeepFL-IQA: 600,000 training pictures of 512x384, 10 passes, on two Titan Xp desktop cards. Time not stated. — [KADIS paper](https://arxiv.org/pdf/2001.08113), V-B
- RankIQA: 50,000 steps. — [RankIQA](https://arxiv.org/pdf/1707.08347), 4.2
- ARNIQA: 2.8 million training views, 224-pixel crops, batch of 16. — [ARNIQA](https://arxiv.org/pdf/2310.14918), 4.1 and results
- Upper end: QPT needed 53–75 hours for its ResNets; the paper used 8 V100 cards. — [QPT](https://arxiv.org/pdf/2303.00521), ablation text and 4.1
- From random start, deeper networks still ranked better: 0.937 for a shallow network, 0.949 AlexNet, 0.974 VGG-16 (LIVE). Old weights improved results further. — [RankIQA](https://arxiv.org/pdf/1707.08347), Table 1 and text

### Inferences
- ResNet-18 has about 11 to 12 million parameters, just above the wanted range.
- 16 passes x 1.28 million pictures in 2,100 seconds is about 9,800 pictures per second. Ten million pairs (20 million pictures) would take roughly 35 minutes at that speed. Larger crops, a slower card and full-resolution branches could make this 5–10 times longer: **a few hours per model, about a day for five models.** Rough estimate, not published.
- AVIF and HEIC encoding on the fly will likely be the slowest part. Create damaged full pictures once, store them losslessly, then crop at random.

### Gaps
- No published training time for a 1–10 million parameter same-picture comparison model.
- No figures found for current desktop cards on this kind of task.

## 8. Open points for the report writer

### Takeaway
Three things decide whether this approach is worth building, and none is answered by the literature.

### Cited Findings
- See sections 1, 4 and 6 for the sources behind each point.

### Inferences
1. **Transfer to real duplicates.** Test early with a small hand-labelled set; published transfer from synthetic to real is weak.
2. **Refusal rate.** A 1% error limit can cost many answers: 21% refused in an easy task, 67% in a hard one (section 4).
3. **AI-upscaled copies.** Keep the user in the loop.

- A cheap first experiment: 2,000 sources (half rendered graphics), four damage families, one small network from random start, hold out one encoder and one filter. If errors on the held-out encoder are far above those on known ones, more data will not fix it; the damage mix must change first.

### Gaps
- Licences: several useful sets are for research or non-commercial use only (RAISE, FiveK, DIV2K, Manga109, TESTIMAGES, MMSVG). Whether training a personal local app on them is allowed was not examined legally.
