# Trained models that compare two versions of the same picture

Checked 2026-12-26. Age rule: the weights AND the base network must have been released on or after 26 December 2023.

How to read this file:
- "Cited findings" are published facts with a link and the place in the source. "Inferences" are this researcher's reasoning.
- "Read in code" means the public source file or model card was read. Nothing was run and no weights were downloaded.
- "Accuracy" means the share of pairs where the model picked the same image as people did.
- Rank agreement is Spearman correlation with human scores: 1 is perfect, 0 is none.
- Almost all numbers are the authors' own. Independent tests are marked as such.

## Which models compare two versions of the same content, and can any be used as they are?

### Takeaway
No ready-made model fits. The two best-known ones, A-FINE and FGResQ, are both fine-tuned from OpenAI CLIP (2021-2022), so both break the age rule. The published pair models that obey the rule are 7-8 billion parameter vision-language models, and none was tested on "original against a damaged copy of it" for ordinary file damage. The only small rule-compliant quality models found (0.34 and 0.8 billion parameters) score one image at a time.

### Overview table

| Model | Released | Base network and its date | Parameters | Input handling | Compares two? | Licence, weights | Age rule |
|---|---|---|---|---|---|---|---|
| A-FINE | Apr 2025 | CLIP ViT-B/32 (OpenAI, 2021) | not reported | Full size; sides must divide by 32; both images must have equal size | Yes, but one image must be named the reference | Apache 2.0 code, Google Drive; also in pyiqa | **Too old** |
| FGResQ (v1 Aug 2025, v2 Jun 2026) | 2025-2026 | CLIP ViT-B/16 (on Hugging Face since Mar 2022), used twice | not reported; files 694 MB + 599 MB | **Squashes to 256x256, keeps the central 224x224** | Yes: A better, B better, similar | Apache 2.0, Hugging Face | **Too old** |
| RQI (relative quality index) | Mar 2025 paper | AHIQ, MANIQA, TOPIQ (older quality models) | not reported | Random crops at several scales | Yes, signed difference | No code or weights found | **Too old**, but the training recipe is reusable |
| PICNIQ | Mar 2024 | DBCNN with VGG-16 | not reported | 1150x1150 crops | Yes, portraits | No release mentioned | **Too old** |
| Q-Insight, "comparison" weights | May 2025 | Qwen2.5-VL-7B (Jan 2025) | 8.3 billion | Released demo takes a low-quality source plus two enhanced versions | Yes: A, B or similar | Apache 2.0, Hugging Face | Passes |
| EvoQuality | paper Sep 2025, weights Jun 2026 | Qwen2.5-VL-7B (Jan 2025) | 7.6-8.3 billion | not stated | Yes, by voting; also scores one image | Apache 2.0, Hugging Face | Passes |
| Q-DeepSight | Apr 2026 | Qwen3-VL-8B (Oct 2025) | 8.8 billion | zooms into regions | Yes | "Code will be released soon" | Passes, no weights found |
| LL-Score | Jun 2026 | Qwen3-VL-8B (Oct 2025) | 8.8 billion | not checked | Scores a restored image next to its damaged input | Promised, not found | Passes, no weights found |
| iDiff (contest winner) | May 2026 | Answers: five ImageNet networks; explanations: Qwen3-VL-8B | not reported | 256 resize, 224 crop, whole view plus crop | Yes, left or right | No code or weights given | Answer part too old |
| Q-ReAlign Mini | Jun 2026 | Qwen3.5-0.8B (Feb 2026) | 0.8 billion by name, 1.1 billion stored | Keeps full size up to about 16.8 megapixels | **No, one image at a time** | Apache 2.0, Hugging Face | Passes |
| DSR-IQA | Nov 2026 | Q-ReAlign Mini, cut down | 340 million | not checked | **No, one image at a time** | Weights public, **no licence stated** | Passes |

### Cited Findings

**A-FINE (too old to use)**
- Base network is CLIP ViT-B/32 with all its weights fine-tuned; position data is interpolated so any image size works — [paper, Sec. 4.1](https://arxiv.org/html/2503.11221v2)
- The authors' readme loads OpenAI's `ViT-B-32.pt`, gives Apache 2.0 for the code, and says the two inputs must not be swapped — [readme](https://github.com/ChrisDud0257/AFINE)
- Read in code: no shrinking, but an assertion requires sides divisible by 32, and a comment says the inputs "cannot" be switched — [pyiqa source](https://raw.githubusercontent.com/chaofengc/IQA-PyTorch/main/pyiqa/archs/afine_arch.py)
- Training data DiffIQA: about 30,000 photos cropped to 512x512, six AI-enhanced versions each. People judged the enhanced version better than its source 42.49% of the time, similar 13.76%, worse 42.70% — [paper, Sec. 3 and Table 1](https://arxiv.org/html/2503.11221v2)
- The datasets are for non-commercial academic research only — [readme](https://github.com/ChrisDud0257/AFINE)

**FGResQ (too old to use)**
- Trained on 18,408 restored images and 30,886 pairs with small differences, all pairs having identical content, across six repair tasks — [paper](https://arxiv.org/html/2508.14475v4)
- Read in code: every image is resized to 256x256 ignoring its proportions, then centre-cropped to 224x224. The base is `openai/clip-vit-base-patch16`, loaded twice. The answer comes from one linear layer over the two images' features placed side by side — [source file](https://raw.githubusercontent.com/sxfly99/FGResQ/main/model/FGResQ.py)
- The pyiqa version uses the same 256 and 224 sizes — [pyiqa source](https://raw.githubusercontent.com/chaofengc/IQA-PyTorch/main/pyiqa/archs/fgresq_arch.py)
- Version 2 weights (3 June 2026) were retrained on a set the authors call FGRestore-100k — [readme](https://github.com/sxfly99/FGResQ)
- The model card names the CLIP base and Apache 2.0 — [Hugging Face](https://huggingface.co/orpheus0429/FGResQ)

**Large pair models that pass the age rule**
- Q-Insight has a separate `comparison` folder of weights. The demo shows a low-quality reference and two enhanced outputs, and asks for Image A, Image B or Similar — [demo code](https://github.com/bytedance/Q-Insight/blob/main/src/eval/demo_comparison.py), [weights](https://huggingface.co/ByteDance/Q-Insight)
- It was trained for comparison on the DiffIQA validation set, the same data source as A-FINE — [readme, dataset section](https://github.com/bytedance/Q-Insight)
- EvoQuality is based on Qwen2.5-VL-7B and trained from its own majority votes on pairs. It reports no pairwise accuracy — [paper](https://arxiv.org/html/2509.25787), [weights](https://huggingface.co/ByteDance/EvoQuality)
- A third party reports EvoQuality at 4.4-7.5 GB when compressed for local use — [model card](https://huggingface.co/Doradus-AI/EvoQuality-IQA-GGUF)
- Base dates: [Qwen2.5-VL-7B, Jan 2025](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct); [Qwen3-VL-8B, Oct 2025](https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct); [Qwen3.5-0.8B, Feb 2026](https://huggingface.co/Qwen/Qwen3.5-0.8B)

**Trained with pairs, but score one image each**
- VisualQuality-R1 (Qwen2.5-VL-7B, MIT licence) — [model card](https://huggingface.co/TianheWu/VisualQuality-R1-7B)
- FQD-R1 (11 Dec 2026, Qwen2.5-VL-7B) outputs a 1-5 score; its pairwise results appear only in a chart — [paper, Sec. 4 and Fig. 5](https://arxiv.org/html/2612.17836)

**Small models that pass the age rule (one image at a time)**
- Q-ReAlign Mini runs in under 4 GB of graphics memory and can run on a processor. Up to 26.7 images per second on an RTX 4090 — [readme](https://github.com/Q-Future/Q-ReAlign)
- Its settings allow up to 16,777,216 pixels before shrinking — [preprocessor file](https://huggingface.co/q-future/Q-ReAlign-Mini-0.8B/raw/main/preprocessor_config.json)
- Average rank agreement 0.879 over seven quality benchmarks, against 0.869 for the much larger Q-Align — [readme](https://github.com/Q-Future/Q-ReAlign)
- DSR-IQA is a cut-down copy with 340 million parameters. It accepts common formats including WebP, BMP and GIF — [model card](https://huggingface.co/visualprior/DSR-IQA), [paper, Sec. 6](https://arxiv.org/html/2610.09077)

**Codec standards work**
- JPEG AIC-4 (objective quality measurement) received four proposals by its 109th meeting — [press release](https://jpeg.org/items/20251110_press.html). In December 2026 it only says joint development "has now been initiated"; no chosen metric is named — [113th meeting](https://jpeg.org/items/20261207_press.html)
- JPEG AIC2026 (Jul 2026) has 70 sources, 12 codecs and 9,618 compressed images, including two screenshots and two illustrations. It has no human judgements yet and proposes no model. Licence CC BY-SA 4.0 — [paper](https://arxiv.org/html/2607.22783v1)
- On the JPEG AIC-3 data the best metric was CVVDP, statistically better than all others tested — [paper, Tables III and V](https://arxiv.org/html/2509.13150v1). All metrics there need the known original.

### Inferences
- FGResQ would be a poor fit even without the age rule. At 256x256, a 200x140 logo and its 2000x1400 enlargement become nearly the same picture, and 8x8 JPEG block traces vanish.
- FGResQ's final layer simply adds a contribution from each image. It never compares matching places in the two pictures, so in effect it scores each image separately with weights learned from pairs.
- A-FINE needs both images at the same size, so a small original must first be enlarged, which already changes what is being judged.
- Q-Insight's pair weights expect three images. Using them on just two copies is outside what was trained and tested.
- The best starting points by date, size and full-size input are Q-ReAlign Mini or DSR-IQA. Both would need retraining to compare two copies. DSR-IQA's missing licence is a blocker until clarified.

### Gaps
- No small, released, rule-compliant model that takes two images was found. arXiv listings, Hugging Face and the pyiqa model list were searched; an obscure release may have been missed.
- FGRestore-100k: no paper or accuracy figures for the version 2 weights were found.
- The CLIC 2025 site says results are posted, but no result of its quality-model track could be read.
- It was not checked whether the vision part of Qwen models was started from an older network. If the rule covers ancestors of a base network, this needs checking.
- Dates given for ImageNet networks inside iDiff (2016-2022) are general knowledge, not checked at a source.

## How accurate are they on pairs of the same content?

### Takeaway
Published accuracy is about 70-82% on pairs of AI-enhanced or restored photos, far from safe for automatic deletion. It drops further on unseen AI upscalers. No figures exist for screenshots, logos, text or charts.

### Cited Findings

**A-FINE, share of correct choices** — [paper, Tables 2 and 3](https://arxiv.org/html/2503.11221v2)

| Test | A-FINE | Best simple comparison |
|---|---|---|
| Two damaged versions, standard lab damage (TID2013 / KADID / PIPAL) | 88.1 / 88.3 / 81.0 | PSNR 75.8 / 74.8 / 70.7 |
| AI-enhanced version truly better than its source | 78.5 | PSNR 18.2 |
| AI-enhanced version truly worse than its source | 82.3 | PSNR 92.1 |
| Outputs of ten upscalers | 82.4 | DISTS 72.4 |

**FGResQ, share of correct choices** — [paper, Table 3](https://arxiv.org/html/2508.14475v4)

| Task | FGResQ | A-FINE | DeQA-Score (one image at a time) | SSIM |
|---|---|---|---|---|
| Deblurring | 87.3 | 86.5 | 81.9 | 69.5 |
| Denoising | 76.0 | 74.7 | 77.8 | **78.9** |
| Upscaling | 72.1 | 68.8 | 71.8 | 64.1 |
| Mixed | 71.3 | 64.5 | 69.7 | 68.4 |
| Rain removal | 77.8 | - | 42.6 | - |
| Haze removal | 66.9 | - | 64.4 | - |

- The averages (FGResQ 75.2, A-FINE 73.6) cover different task sets, so they are not directly comparable. Over the four shared tasks FGResQ averages 76.7 (calculated from the table).

**Tests by other teams**
- LL-Bench: FGResQ 70.9% overall, 82.1% on compression-artefact removal, 69.2% on denoising, 54.6% on low light. The authors' own LL-Score gets 81.8% overall — [paper, Table 2](https://arxiv.org/html/2606.02535v1)
- DISRQAD, 14,000 upscaled images: rank agreement falls from 0.787 to 0.310 for A-FINE and from 0.593 to 0.006 for FGResQ when moving from ordinary to diffusion-based AI upscalers. This covers all images together, not pairs — [paper, Table 3](https://arxiv.org/html/2610.09077)
- On the same data the 340-million model reaches 0.496 on diffusion upscalers and 0.729 on others (its authors' own test) — [paper, Sec. 5-6](https://arxiv.org/html/2610.09077)
- Everypixel (Nov 2026, a company blog with a commercial interest): among 23 one-image scorers, none was reliably above zero on both tests. FGResQ was right 53% and 43% of the time. The images were clean AI pictures, not damaged copies — [article](https://research.everypixel.com/nr-iqa-metrics-vs-human-raters/)

**Large vision-language models**
- On the ten-upscaler test: Q-Insight 75.5%, Q-DeepSight 79.1%, VisualQuality-R1 59.6%, against A-FINE 82.4% — [Q-DeepSight, Table 2](https://arxiv.org/html/2604.16858)
- NTIRE 2026 contest, same scene shot by different phones, about 100 test pairs: the winner fell from 91.2% on validation to 71.3% on the final test. Best final-test accuracy of any team was 72.3% — [report, ranking table](https://arxiv.org/html/2604.12512v1)

**Screenshots and graphics**
- One damage-separation method was tested on screen content (rank agreement up to 0.915), but it needs the known original — [paper, Table II](https://arxiv.org/html/2604.21654v3)

### Inferences
- PSNR's 18% against 92% shows why a rule that trusts one image as the original cannot serve the app: it nearly always picks the reference.
- The contest drop from about 91% to 71% suggests that roughly 100 training pairs and heavy tuning do not generalise.
- These tests measure what people find nicer. The app needs "which copy is closer to the source", a different target.

### Gaps
- No pair accuracy on screenshots, logos, text or charts was found for any model here.
- No speed was published for A-FINE or FGResQ. iDiff reports 0.21 seconds per pair for its answer part on an H20 card — [paper, Table 7](https://arxiv.org/html/2605.19522)

## How do they do on the exact kinds of damage the app meets?

### Takeaway
Nobody has published a test of "original against one damaged copy, neither marked as original" for enlarged, JPEG, WebP, AVIF, palette, noisy or over-sharpened files. The closest evidence is indirect, and AI-upscaled files are the known weak spot.

### Cited Findings and status

| Case | What is published | Status |
|---|---|---|
| Plain enlargement against original | Ordinary upscaler outputs are ranked against each other (see above), not a stretched copy against its source | **Nothing published** |
| JPEG against original, same size | JPEG is one of 25 damage types in [KADID-10k](https://database.mmsp-kn.de/kadid-10k-database.html), part of A-FINE's training. Only a combined 88.3% is reported | No per-type result |
| WebP or AVIF against original | [JPEG AIC2026](https://arxiv.org/html/2607.22783v1) contains such files but no human judgements | **Nothing published** |
| Palette GIF or 8-bit PNG against original | KADID includes colour quantization, mixed into the same combined result. AIC2026 includes colour-reduced PNG, no judgements | **Nothing published** |
| Added noise | Four noise types in KADID, same combined result | No per-type result |
| Over-sharpening | "High sharpen" is one KADID type, same combined result | No per-type result |
| AI upscaled or enhanced against original | A-FINE: 78.5% when the AI version is better, 82.3% when worse | Published, photos at 512x512 only |

- With compressed images, Gemini 2.5 Flash agreed with people on 83.8% of comparisons and the older LPIPS metric on 92.3%. Both saw the original as a third image — [VLIC paper, Table 2](https://arxiv.org/html/2512.15701)
- On DiffIQA, people were told to mark an image down for deformed or fake detail — [A-FINE paper, Appendix E](https://arxiv.org/html/2503.11221v2)

### Inferences
- KADID, TID2013 and DiffIQA cover several of the app's damage types with human answers, but the reported accuracies for the first two compare two damaged versions given a known original. They are not evidence for "original against copy".
- For most of these cases the correct answer is known by construction (the app's own tool made the damage), so training pairs can be generated without human judges. AI upscaling is the exception in human tests, but not for "keep the source".

### Gaps
- Every row marked "nothing published" is a real hole after targeted searches, not proof that no study exists.

## What biases are known?

### Takeaway
Preference for AI-made detail is built into the training goal of these models. Position bias is measured and severe in small vision-language models. Resolution changes scores, sometimes strongly.

### Cited Findings

**AI-invented detail**
- In DiffIQA, 42.49% of AI-enhanced images were labelled better than their source, so models trained on it learn that preference — [A-FINE paper, Sec. 3](https://arxiv.org/html/2503.11221v2)
- The authors list as a limitation that a poor reference may bias A-FINE's result considerably — [Sec. 6](https://arxiv.org/html/2503.11221v2)
- DISRQAD states that it measures how good an image looks, not how faithful it is, and shows AI outputs rated above the original — [abstract and Fig. 1](https://arxiv.org/html/2610.09077)
- One-image scorers miss changed content because they see no reference — [RQI paper, Sec. 5.5](https://arxiv.org/html/2503.13074v2)

**Position**
- With both orders tested, leading commercial models picked the same image 73-91% of the time, Qwen3.5/3.6 models (9 to 122 billion parameters) about 59-65%, and two 4-billion-class models about 18%. One of these picked the first image in 86% of trials. Medical photoacoustic images — [paper, Dec 2026](https://arxiv.org/html/2612.13242)
- For very similar compressed images, Gemini 2.5 Flash contradicts itself when the order is reversed. The authors call this "a serious issue" and ask in both orders with repeated votes — [VLIC, Sec. 4.2](https://arxiv.org/html/2512.15701)
- EvoQuality shuffles pair order in training but does not measure the effect — [paper, Sec. 3.1](https://arxiv.org/html/2509.25787)
- FGResQ and iDiff publish no swap test ([FGResQ](https://arxiv.org/html/2508.14475v4), [iDiff](https://arxiv.org/html/2605.19522))

**Resolution**
- Scoring at full size instead of the size people saw moved one popular scorer's agreement from -0.25 to -0.51 — [Everypixel](https://research.everypixel.com/nr-iqa-metrics-vs-human-raters/)
- JPEG AIC2026 found that metrics disagree more as quality steps get finer — [paper](https://arxiv.org/html/2607.22783v1)

### Inferences
- FGResQ's design does not force opposite answers when the inputs are swapped, so any use would need both orders.
- A new model can remove position bias by design: run the same network on both images and use the difference, so swapping flips the sign exactly.

### Gaps
- No study was found that measures preference for sharpened or high-contrast copies in these pair models. One study compares general vision-language models with people on contrast, but on tone-mapped photos, not sharpening ([paper](https://arxiv.org/html/2603.24578v2)).

## Does comparing two images directly beat scoring each one alone?

### Takeaway
Yes in most evidence found, but the size varies a lot and no test covers copies of files. The gain is large for big general models, modest for trained scorers, and absent on some tasks.

### Cited Findings
- **Large gain, general models.** On medical photoacoustic images, agreement with people rose from 0.33-0.51 (one image) to 0.59-0.75 (two images) for commercial models, a median gain of 0.26 on a scale to 1. For Qwen3.5 9B it rose only from 0.21 to 0.33. Two 4-billion-class models stayed near chance — [paper](https://arxiv.org/html/2612.13242)
- **Same networks, retrained on pairs.** RQI trained on any two versions of the same content and predicted the signed quality difference. Against the usual training with a perfect reference, average rank agreement rose by 0.077, 0.085, 0.146 and 0.138 on four upscaling datasets — [paper, Sec. 5.2 and Table 1](https://arxiv.org/html/2503.13074v2)
- **Mixed damage matters.** The same recipe trained only on pairs with one damage type did worse: 0.653 against 0.744, and 0.416 against 0.529 — [paper, Table 4](https://arxiv.org/html/2503.13074v2)
- **Video.** Predicting the difference between two videos gave 0.753 average rank agreement, against 0.711 for scoring each alone — [VersusQ, ablation table](https://arxiv.org/html/2605.21130v1)
- **Small or no gain.** FGResQ beats the one-image DeQA-Score by 7.2 points on average, but only by 0.3 points on upscaling, and loses by 1.8 on denoising — [paper, Table 3](https://arxiv.org/html/2508.14475v4)

### Inferences
- RQI compares two ways of training on pairs, not pairs against single images. It supports the training recipe more than the general claim.
- FGResQ against DeQA-Score is also not a clean test, because the two models differ in more than the comparison step.
- The most useful finding for the app is RQI's recipe: train on any two versions of the same picture, include the original as just another version, mix damage types, and predict a signed difference. It needs only a newer base network and full-size crops.

### Gaps
- No clean test was found on still images with one network and one dataset, comparing "two images together" with "each alone", for ordinary file damage.
- No study was found that aligns the two copies and compares matching places when neither is known to be the original.
