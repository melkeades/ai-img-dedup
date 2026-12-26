# Was this PNG/BMP once a lossy WebP, AVIF or HEIC? Deterministic evidence from pixels

Checked 2026-12-26. Builds on `Which image copy is better/webp_avif_heic_traces.md` and does not repeat it. "Cited Findings" were read in the source unless marked "abstract only" or "search summary only". "Inferences" and all arithmetic marked **[own arithmetic]** are the researcher's. No detection code was written or run.

**Bottom line**
1. **The earlier "unsolved" verdict was too pessimistic for one common case.** If the file was decoded at 8 bits and saved losslessly with *no other pixel change*, there is a strong, training-free trace: about three quarters or more of all RGB colours cannot come out of an 8-bit YCbCr decoder. This is published and measured for JPEG. The mathematics is the same for WebP, AVIF and HEIC, but **nobody was found who tested it on them**.
2. The colour trace says "this went through 8-bit YCbCr", not "this was WebP". Limited versus full range narrows the family: limited BT.601 points to WebP (or video) and away from ordinary JPEG. Full range fits JPEG, and also AVIF or HEIC.
3. The half-resolution colour trace is published for JPEG with real numbers (about 93-99.9% detection at 1% false alarms on 512x512). WebP, libyuv (AVIF) and libheif all use the same 9-3-3-1 interpolation as JPEG's default, so it should carry over. Untested.
4. **How strongly** it was compressed remains the weak part. A route exists for WebP on paper (recover the exact YCbCr planes, then test the VP8 rounding steps), but it is unpublished and is hindered by the smoothing filter below about quality 96. For AVIF and HEIC no credible exact route was found.
5. **Any resize, colour-profile conversion, blur, or JPEG save destroys the exact traces.** Even a 95% resize does. After that, the honest answer is "unknown", never "clean".

Terms: **limited range** = brightness stored as 16-235 and colour as 16-240; **full range** = 0-255. **4:2:0** = colour stored at half width and half height.

---

## 1. The colour conversion trace: how many RGB colours are reachable, who uses it, and what breaks it?

### Takeaway
Only about 25% of RGB colours can come out of a JPEG decoder (published), and by the same geometry about 15-18% out of a limited-range decoder such as WebP's. A picture whose non-extreme colours all fall inside that small set was almost certainly decoded from 8-bit YCbCr. The trace is fragile but nearly free of false alarms when enough distinct colours are present.

### Cited Findings

**Published use of the trace (JPEG only)**
- "Around 74.6 percent of all RGB triples are associated with an empty set, as the decompressor can never output them." This is for the standard JPEG library (full-range BT.601), found by tabulating all 2^24 cases. The outer faces of the RGB cube (a channel at 0 or 255) are much more densely filled — [Lewis, *Reconstructing Compressed Photo and Video Data*, Cambridge PhD, UCAM-CL-TR-813, section 4.4.1 and Figure 4.3, p. 57](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf).
- The colour step alone is a usable test: "inverting colour space conversion was already sufficient to locate tampered regions", because naive edits are unlikely to avoid "the three-quarters of RGB cube values that the IJG decompressor never outputs" — [same, section 4.7, p. 69](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf).
- The same work proposes using failure or success of several exact inverters to say **which decoder** made an image, and suggests extending the idea to other lossy formats. It says video still-type frames "might make recompression to recover parts of the bitstream feasible" but did not do it — [same, sections 4.2.2 and 4.7.1](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf). Short version: [Lewis & Kuhn poster, 2008](https://micrological.appspot.com/cl-web/abl26-recompression.pdf).
- **A simpler, decoder-independent form was measured in 2005.** For each colour in the picture, count how many of its 26 nearest neighbours in RGB (each channel differing by at most 1) also occur; take the maximum — [Ker, "Resampling and the detection of LSB matching in colour bitmaps", section 2](http://www.cs.ox.ac.uk/andrew.ker/docs/ADK11B.pdf):
  - 3,000 pictures after JPEG quality 90: the most common maximum was 10, the highest was 19.
  - Never-JPEG pictures, **or JPEGs resized to 95%**: over 99% had the full 26.
  - Results were roughly the same at every JPEG quality "even when the quality factor is set to 100", made "little or no difference" when 4:2:0 was switched off, and were also checked on 50,000 varied JPEGs.
  - The author presents it for finding hidden messages, not compression history, but the numbers separate the two histories directly.
- Different decoders give different pixels from the same JPEG; Photoshop differed from the standard library, and even Photoshop versions differed — [same, section 1 and Figure 1](http://www.cs.ox.ac.uk/andrew.ker/docs/ADK11B.pdf).
- Poynton: converting 8-bit R'G'B' to 8-bit Y'CbCr loses "three-quarters of the available colors" — [SMPTE abstract](https://journal.smpte.org/conferences/141st%20SMPTE%20Technical%20Conference%20and%20Exhibition/1/). His figure that only 17% of 8-bit Rec. 601 (limited) codewords are real colours was seen as a *search summary only*; [the PDF](https://tams.informatik.uni-hamburg.de/lehre/2003ss/projekt/echtzeitBV/doc/yuvConversion.pdf) could not be opened.

**How many colours are reachable [own arithmetic]**

Method: the conversion matrix fixes the density of reachable points inside the cube. It equals Kg / (4 (1-Kr)(1-Kb)), times (219/255)(224/255)^2 for limited range. The cube's outer faces are nearly filled by clipping.

| Decoder type | Density inside the cube | Share of all 16.7 M colours | Count |
|---|---|---|---|
| BT.601 full (JPEG, many AVIF/HEIC) | 23.6% | 23.1-25.4% (**published: 25.4%**) | about 4.3 M |
| BT.601 limited (WebP) | 15.7% | 15.3-17.6% | 2.6-3.0 M |
| BT.709 full | 24.5% | 23.9-26.2% | 4.0-4.4 M |
| BT.709 limited (HD video) | 16.2% | 15.8-18.2% | 2.7-3.0 M |

The upper value for BT.601 full (0.2308 inside + 0.0233 faces = 25.4%) matches Lewis's exhaustive count, which supports the method. The other three rows are not published counts. An exact count per decoder needs a 2^24 table.

**Exact arithmetic used by each decoder (read in source)**

| Decoder | Range / matrix | Brightness and colour factors | Colour interpolation |
|---|---|---|---|
| **libwebp** | always BT.601 limited | integers, 14-bit factors: 19077 (Y), 26149 (V to R), 6419 and 13320 (U, V to G), 33050 (U to B), offsets -14234 / +8708 / -17685, then >>6 and clip. C code described as bit-exact with SSE2/NEON — [yuv.h](https://raw.githubusercontent.com/webmproject/libwebp/main/src/dsp/yuv.h) | (9a+3b+3c+d+8)/16, rounded to 8 bits **before** RGB conversion — [upsampling.c](https://raw.githubusercontent.com/webmproject/libwebp/main/src/dsp/upsampling.c) |
| **libyuv** (AVIF normal path) | BT.601/709/2020, each limited or full | only 6-bit factors. Limited 601: 128 or 129 (U to B, by build flag), 25, 52, 102; Y 18997, bias -1160. Full 601: 113, 22, 46, 90; Y 16320, bias 32 — [row_common.cc](https://chromium.googlesource.com/libyuv/libyuv/+/refs/heads/main/source/row_common.cc) | same 9-3-3-1 with +8, rounded to 8 bits — [scale_common.cc, `ScaleRowUp2_Bilinear_C`](https://raw.githubusercontent.com/lemenkov/libyuv/main/source/scale_common.cc) (mirror) |
| **libavif built-in** (fallback) | any | floating point; final `0.5 + value*255` — [reformat.c](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/src/reformat.c) | same weights, but colour is **not rounded** before conversion (lines 838-841) |
| **libheif** | per file; code defaults to full range, BT.601 | full: exact factors (1.402, 1.772 ...). **Limited uses 1.1689 for Y and 1.1429 for colour** (256/219 and 256/224, not the usual 255/219 = 1.1644) — [yuv2rgb.cc](https://raw.githubusercontent.com/strukturag/libheif/master/libheif/color-conversion/yuv2rgb.cc) | bilinear by default ([heif_color.cc](https://raw.githubusercontent.com/strukturag/libheif/master/libheif/api/libheif/heif_color.cc)), 9-3-3-1 with +8, rounded — [chroma_sampling.cc](https://raw.githubusercontent.com/strukturag/libheif/master/libheif/color-conversion/chroma_sampling.cc) |
| **libjpeg-turbo** | always BT.601 full | 16-bit factors 1.40200, 1.77200, 0.71414, 0.34414 — [jdcolor.c](https://raw.githubusercontent.com/libjpeg-turbo/libjpeg-turbo/main/src/jdcolor.c) | 9-3-3-1 but rounding **alternates +8 and +7** by column — [jdsample.c, `h2v2_fancy_upsample`](https://raw.githubusercontent.com/libjpeg-turbo/libjpeg-turbo/main/src/jdsample.c) |

**Defaults that matter**
- libavif's "automatic" upsampling prefers libyuv bilinear, then libyuv nearest, then its own bilinear — [avif.h, `avifChromaUpsampling`](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/include/avif/avif.h).
- Pillow writes AVIF as **full range, BT.601, 4:2:0, 8-bit** by default ([AvifImagePlugin.py](https://raw.githubusercontent.com/python-pillow/Pillow/main/src/PIL/AvifImagePlugin.py), [_avif.c](https://raw.githubusercontent.com/python-pillow/Pillow/main/src/_avif.c)), and its official builds include libyuv ([build script](https://raw.githubusercontent.com/python-pillow/Pillow/main/winbuild/build_prepare.py)).
- Chromium can skip RGB decoding and hand the YCbCr planes to its renderer: for WebP when still, lossy, without alpha and without a colour profile ([webp_image_decoder.cc](https://raw.githubusercontent.com/chromium/chromium/main/third_party/blink/renderer/platform/image-decoders/webp/webp_image_decoder.cc)); a similar path exists for AVIF ([avif_image_decoder.cc](https://raw.githubusercontent.com/chromium/chromium/main/third_party/blink/renderer/platform/image-decoders/avif/avif_image_decoder.cc)). Skia's matrices are floating point — [SkYUVMath.cpp](https://raw.githubusercontent.com/google/skia/main/src/core/SkYUVMath.cpp).

### Inferences

**A workable test (untested for these codecs)**
- Take the *distinct* colours, drop any with a channel at 0 or 255, and count how many lie in a decoder's reachable set. A straight decode gives 100% for the right decoder. Unrelated colours match by chance at about 24% (full) or 16% (limited). Chance of n independent colours all matching: 0.236^20 is about 3e-13. So a few dozen distinct colours suffice **[own arithmetic]**.
- Ker's neighbour count is a good first screen because it needs no decoder table. The expected average is 26 x density: about 6 neighbours for full range, about 4 for limited, versus up to 26 with no YCbCr history **[own arithmetic]**. It needs a picture rich in colours; a flat drawing has few neighbours for an innocent reason.
- **A near-match is informative too.** libyuv's coarse factors differ from exact ones by about 0.004 (R) and 0.006 (B) at full range, so at a colour offset of 20, roughly 9% and 13% of values shift by 1. Testing against the wrong library should therefore give something like 80-90%, not 100% and not 24%. That separates "right family, wrong decoder" from "never YCbCr", and can name the library **[own arithmetic, needs measuring]**.

**Does the range tell the codec family?** Partly.

| Result | Fits | Does not fit |
|---|---|---|
| Limited BT.601 with libwebp's exact integers | WebP | ordinary JPEG |
| Limited BT.601/709 with libyuv or other factors | AVIF, HEIC, video frames | ordinary JPEG, libwebp decode |
| Full BT.601 with +8/+7 alternating colour rounding | JPEG via libjpeg | WebP |
| Full BT.601 with constant +8 rounding and libyuv factors | AVIF (including Pillow's default) | libjpeg decode, WebP |
| Full BT.601, exact factors, constant +8 | HEIC via libheif | WebP |

An app that decodes JPEG through libyuv or a GPU would blur these lines. Confirm "JPEG" separately with its 8x8 grid.

**Grey pictures.** Limited range gives at most 220 brightness levels, so a grey picture has about 36 regularly spaced empty histogram levels, one roughly every 7 **[own arithmetic]**. Full range leaves no colour trace at all in grey. A manual contrast stretch makes the same comb, so it is a hint only.

**What breaks the trace**

| Later step | Effect |
|---|---|
| Lossless save, crop, flip, 90-degree turn | none on the colour test (crop only shifts the 2x2 phase) |
| Resize, even slight | destroyed (Ker's 95% result) |
| Colour-profile conversion, brightness, sharpening, blur | destroyed; new values are off the grid |
| Saving as JPEG, then PNG | replaced by JPEG's own trace; only the **last** YCbCr step is visible |
| Pasted text or a logo | only those areas fail; test per region |
| Decoding 10-bit AVIF/HEIC | no trace: 64 times more input points cover every RGB colour |
| Colour not rounded before conversion (libavif fallback, probably GPU rendering) | trace survives only where colour is locally constant |
| Screenshot of a browser | unreliable, for the GPU reason above plus scaling and screen profile |
| Lossless WebP, or AVIF with the identity matrix | no trace, correctly: nothing was lost here |

- **It does not prove loss of quality.** A 4:4:4 JPEG at quality 100 has the same trace as one at quality 30. It is a yes/no about history.
- iPhone HEICs usually carry a Display P3 profile. If a converter changed them to sRGB, expect no trace.

### Gaps
- No paper, tool or repository was found that applies the reachable-colour test to WebP, AVIF, HEIC or video frames, to limited range, or to BT.709. Searches covered forensics, hidden-message detection, GitHub and arXiv; absence is not proof.
- Exact counts per decoder, and the overlap between decoders, were not computed (that would be code).
- GPU conversion in browsers was inferred from the plane hand-off and float matrices, not verified on hardware. Windows (WIC), macOS and Photoshop arithmetic is not public and was not checked.

---

## 2. The colour upsampling trace: can 4:2:0 be detected in an RGB picture?

### Takeaway
Yes, and this is the best-measured method in this file, though only for JPEG. A simple statistic detects half-width colour at 1% false alarms, survives cropping, and works *better* at high quality. An exact version is also published for the JPEG library.

### Cited Findings
**Statistical test** — [Kumawat & Pankajakshan, "A JPEG Forensic Detector for Color Bitmap Images", IEEE OJSP 2021](https://doi.org/10.1109/OJSP.2021.3075917) ([archived full text](https://web.archive.org/web/2022id_/https://ieeexplore.ieee.org/ielx7/8782710/9336068/09416899.pdf)). The previous notes had the abstract only.
- Method: convert to YCbCr. In each row of Cb and Cr, collect absolute differences of odd-even and of even-odd neighbours. Compare the two distributions with a two-sample Kolmogorov-Smirnov test. In an untouched picture they match; after upsampling they do not (section III).
- 80,000 never-compressed pictures from ALASKA. Detection rate for 4:2:0 at 1% false alarms (Table II):

| JPEG quality | 64x64 | 128x128 | 256x256 | 512x512 |
|---|---|---|---|---|
| 100 | 98.5% | 99.6% | 99.8% | 99.9% |
| 95 | 96.8% | 99.2% | 99.8% | 100.0% |
| 90 | 91.6% | 97.7% | 99.3% | 99.8% |
| 80 | 79.9% | 91.9% | 96.9% | 98.9% |
| 70 | 58.6% | 75.6% | 86.6% | 93.1% |

- On different cameras (BOSSBase, RAISE, HDR, VISION, Dresden) with unchanged thresholds: false alarms 0.42-0.60%; 4:2:0 detection 92-93% at 64x64 and 97-99% at 512x512 (Table V).
- Seven other converters besides ImageMagick gave 99.8-99.9% at 512x512 (Table VI), so it does not depend on one decoder. That table uses Dresden photos, most of them 4:2:2.
- Unaffected by cropping (Table III). **Destroyed by scaling plus rotation** (section III-D, Figure 6).
- Misses grow in flat areas and at lower quality, where colour is already smooth (sections IV-C, V-A). Does not apply to 4:4:4 (section III-C).
- The textbook threshold understates false alarms; the authors set it from real never-compressed pictures (section III-C).

**Exact test**
- The JPEG library's upsampling makes each stored colour sample influence 16 output pixels, giving 16 equations per unknown. Lewis solves these with intervals: a contradiction proves the picture was not made by that decoder or was changed since — [UCAM-CL-TR-813, section 4.4.2](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf).
- Used in full (colour, upsampling, 8x8 transform, rounding steps) it recovered over 94% of blocks bit-exactly up to JPEG quality 88 and 68% at quality 90, on 1,338 pictures of 512x384. It took from 30 seconds to 30 minutes per picture on 2 GHz processors. Very dark and very bright pixels made it harder — [same, section 4.6 and Figure 4.6](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf).

### Inferences
- **Transfer to WebP, AVIF and HEIC is well founded but unproven.** The statistic depends only on the interpolation weights, and the table in section 1 shows the same 9-3-3-1 weights in libwebp, libyuv and libheif. Lossy WebP is always 4:2:0, so it is always a candidate.
- Three-of-four predictability is exact only for repeated (nearest) colour: each 2x2 group then has identical Cb and Cr. With 9-3-3-1 no single pixel equals the stored value; the equations must be solved together, as Lewis did. Since libwebp, libyuv and libheif round to whole numbers with one fixed rule, the same solver idea applies with different constants. libavif's float fallback would allow only looser bounds.
- An exact solver returns something more valuable than a yes/no: the **original half-size Cb/Cr planes and the Y plane**, which is the input needed for any strength measurement (section 3).
- Do not read the 2x2 trace as "WebP". JPEG 4:2:0, video frames and AI upscalers that repeat colour can all make it. Real doubled-size pictures should show the same pattern in **brightness** as well; true 4:2:0 shows it only in colour. That check separates the two.
- Sharp YUV changes how colour is reduced at save time, not how it is enlarged, so this trace should be unaffected.
- Drawings and screenshots: flat colour gives no signal, coloured edges give a strong one. No published test on such pictures.

### Gaps
- No upsampling-trace study was found on WebP, AVIF, HEIC or decoded video frames.
- Neither method has published results on drawings, anime or text screenshots.

---

## 3. Block and rounding traces of VP8, HEVC and AV1: can the strength be measured?

### Takeaway
H.264 and HEVC research shows that rounding steps can be estimated from decoded pixels alone, using statistics. Nothing equivalent was found for VP8, AV1 or still pictures. For WebP an exact route looks possible on paper at quality about 96 and above, because libwebp then switches its smoothing filter off; below that, the filter is the main obstacle.

### Cited Findings
- **H.264 and MPEG-2, pixels only.** Søgaard, Forchhammer and Korhonen (2015) estimate the rounding step without the file and model how the coefficients are spread *after* the smoothing filter — [IEEE TCSVT 25(10), DTU record](https://orbit.dtu.dk/en/publications/no-reference-video-quality-assessment-using-codec-analysis/). *Search summary only*; full text refused automated access. The quality score on top is trained; the step estimate is reported as analysis.
- **HEVC, pixels only.** Huang, Forchhammer and others (2017) redo the still-type prediction on decoded frames, fit the distribution of transform values after the filters, and estimate the rounding step and which frames are still-type — [JVCIR 2017](https://doi.org/10.1016/j.jvcir.2017.01.002). *Search summary only.* So the smoothing filter weakens this approach but does not defeat it, at least per frame of video. **No accuracy figures could be verified.**
- **H.264, both still-type and predicted frames** — [Tagliasacchi/Valenzise et al., MiFor 2010](https://doi.org/10.1145/1877972.1877995), *abstract only*; it says earlier work was limited to still-type frames. (Numbers from the companion paper are in the earlier notes.)
- **VP8 changes spread across the whole picture.** Two pictures differing only in one word ("YES"/"NO"), painted over with a box after lossy compression, differ only next to the box with JPEG but **across the entire image** with lossy WebP — [Karpiniec, 29 Nov 2026](https://octet-stream.net/b/scb/2026-11-29-take-care-redacting-webp-images.html). A blog demonstration by a self-described non-specialist.
- **When libwebp's smoothing filter is off.** Strength is computed from `AC step >> 2`, scaled by the setting (default 60) and by content, and set to 0 if below 2 — [quant_enc.c, `SetupFilterStrength`, `FSTRENGTH_CUTOFF`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/quant_enc.c); [filter_enc.c, `kLevelsFromDelta`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/filter_enc.c); [config_enc.c, defaults](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/config_enc.c).
- The filter changes up to 3 pixels on each side of 16x16 edges and up to 2 on each side of inner 4x4 edges, and only where the step across the edge is small enough — [libwebp dec.c, `DoFilter4_C`, `DoFilter6_C`, `NeedsFilter_C`](https://raw.githubusercontent.com/webmproject/libwebp/main/src/dsp/dec.c).
- **"Could this block have come from this codec?" is now an established type of test for JPEG.** Given exact knowledge of the pipeline, it "guarantees zero false alarms" per block, works on colour pictures, but is "a proof of concept rather than an off-the-shelf forensic tool", needs minutes for most blocks and can need hours per picture — [Levecque, Butora, Bas, "Dual JPEG Compatibility", arXiv 2408.17106v2, April 2025](https://arxiv.org/pdf/2408.17106). JPEG only; the paper treats aligned 8x8 blocks.

### Inferences
**When is the filter off? [own arithmetic]** With default settings the filter is always 0 when the AC step is 4-7 (quantiser index 0-3), and partly 0 for steps 8-11 in complex areas. By libwebp's quality formula, index 3 or lower needs quality of roughly **96 or more** for an average area. At quality 90 (index about 9) the filter is weak, about 3 of 63. At quality 75 (index about 26) it is about 8. Content moves these numbers.

**A paper design for WebP strength (unpublished, untested)**
1. Confirm libwebp's exact limited-range colours (section 1) and solve for the Y, U, V planes (section 2). This removes the RGB rounding noise that limited earlier attempts.
2. On the known 16x16 grid, rebuild each allowed prediction (4 for whole blocks, 10 for 4x4 blocks) from neighbouring pixels. These are known exactly where no filter was applied.
3. Subtract, apply the forward 4x4 transform, and look for the step whose multiples fit. VP8 has only 128 possible steps, and libwebp uses at most 4 per picture.
4. Correct prediction and step should give near-perfect multiples in many blocks at once, which is very unlikely by chance.

- Why it is plausible even at top quality: whole-number rounding of pixels adds an error of about 0.6 VP8 units per coefficient, against a smallest step of 4 **[own arithmetic]**. JPEG quality 100 is harder because its step is 1.
- Why it may still fail at ordinary quality: prediction used *unfiltered* neighbours, which are lost once the filter ran. Only blocks away from filtered edges, or where the filter's own limit left pixels untouched, stay clean. Exact proof then becomes statistics, as in the H.264 and HEVC papers.
- Karpiniec's result does not block this design. Damage propagates through prediction, but each block depends only on neighbouring decoded pixels, which are visible.
- **What transfers from H.264 to VP8:** redoing the prediction, 4x4 transform, one step per area, modelling the filter. **What does not:** H.264's step table, its filter rules, and VP8's extra transform on the 16 block averages. **HEVC** adds variable block sizes and SAO; **AV1** adds many transform shapes, CDEF, restoration, matrices and per-block steps (earlier notes). For AV1 the number of combinations makes an exact test unrealistic.

### Gaps
- No deterministic VP8 or AV1 rounding-step estimator from pixels was found, for video or stills.
- Accuracy of the 2015 and 2017 estimators, and whether they work on a single still picture, is unknown here. These two papers are the first to obtain if this is pursued.

---

## 4. Re-encoding tests: compress again at every setting and find the least change

### Takeaway
Useful evidence exists for JPEG, H.264 and HEIC; none was found for WebP or AVIF. It works when the earlier compression was clearly stronger than anything after it, and is unreliable at high quality. Working on recovered YCbCr planes instead of RGB should help, but this is untested.

### Cited Findings
- Repeating the *same* compression is not exactly stable: "Even when identical compression parameters are used during naive recompression, rounding and truncation generally lead to further information loss" — [Lewis, section 4.3.1](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf). The dip is therefore a minimum, not zero.
- **HEIC**: the first "coding ghosts" paper reports it is effective when the two quantiser values differ by more than 5 — [Springer 2024](https://doi.org/10.1007/978-981-97-3562-4_25), *search summary only*. The follow-up's detailed results are in the earlier notes and are weaker at high quality.
- **H.264, same setting repeated**: detectors recompress several times and count how many prediction modes and coefficients still change, since singly and doubly compressed video settle differently — [Zhang et al. 2017, IET Information Security](https://doi.org/10.1049/iet-ifs.2015.0361), *search summary only; page refused access*. These start from the video file, not from loose pixels.
- **HEVC 2025**: a double-compression detector scored 80.06% overall, but it is trained and uses decoder information rather than pixels — [J. Imaging 11(7):211](https://www.mdpi.com/2313-433X/11/7/211). *Comparison only.*
- **ELA** (re-save as JPEG and compare), used by hobby tools, is a JPEG test and tells nothing about WebP or AVIF; one tool's own documentation calls it technically non-applicable there — *search summary only, no reliable source to cite*.

### Inferences
- **Order matters.** Run the colour and upsampling tests first. They are cheap (one pass) and decide whether a sweep is worthwhile and for which codec. A sweep alone can always find *some* minimum, including on never-compressed pictures.
- **Recommended form if tried:** use the matching library; feed it the recovered YCbCr planes so no second colour conversion is added; keep the original block alignment; repeat with a shifted copy as control; require a sharp local dip, not merely the lowest value. Error normally falls smoothly as quality rises, so "lowest error" alone always favours the highest quality.
- WebP is less awkward than HEIC here: fixed 4x4 transform and 128 steps. But libwebp chooses modes by its own effort setting and spreads up to 4 quantisers, so the best sweep match is an *effective* quality, not the original number. Repeating the encoder's choices is also the main reason a dip may be shallow.
- Cropping by a number not divisible by 16 shifts the VP8 grid. Allow for 256 positions, or only 64 if the colour phase is already known **[own arithmetic]**.

### Gaps
- No published accuracy for WebP or AVIF, and none for any codec on drawings.
- No published rate of false dips on never-compressed pictures for HEIC, WebP or AVIF.

---

## 5. What is new in 2024-2026?

### Takeaway
No 2024-2026 publication was found that solves this. The nearest advances are the exact JPEG "compatibility" work and wider awareness that WebP leaves whole-picture traces.

### Cited Findings
- 2024-2025: exact JPEG block tests, [arXiv 2402.13660](https://arxiv.org/pdf/2402.13660) (quality 100) and [arXiv 2408.17106](https://arxiv.org/pdf/2408.17106) (forgeries, colour, double compression; code published). Deterministic, JPEG only.
- 2024: HEIC re-encoding test and follow-up ([DOI](https://doi.org/10.1007/978-981-97-3562-4_25), [Sensors 24:5103](https://doi.org/10.3390/s24165103)); codec naming with a trained network ([DOI](https://doi.org/10.1145/3658664.3659648)); WebP-then-JPEG with a trained network ([DOI](https://doi.org/10.1109/tcsvt.2024.3431669)). All covered in the earlier notes.
- November 2026: Karpiniec's WebP demonstration ([blog](https://octet-stream.net/b/scb/2026-11-29-take-care-redacting-webp-images.html)).
- December 2026: a redaction study re-encodes through JPEG and WebP but measures text recovery, not compression history — [arXiv 2612.30426](https://arxiv.org/abs/2612.30426).
- A 2026 paper on JPEG followed by scaling exists — ["JPEG-scaling operation chain forensics"](https://doi.org/10.1016/j.jvcir.2026.104767), *title only*. JPEG, but relevant to the resized case.
- A Crossref query for HEIF/HEIC/AVIF/WebP forensics since 2024 returned 40 records and no other relevant detector — [query](https://api.crossref.org/works?query.bibliographic=HEIF+HEIC+AVIF+WebP+compression+forensics+detection&filter=from-pub-date:2024-01-01&rows=40&select=title,DOI,published).

### Inferences
- The field moved to trained networks, and the older exact work (Ker 2005, Lewis 2011) was not carried over to newer codecs. That explains why the earlier search concluded "unsolved": the pieces are published for JPEG, under steganography and "exact recompression" rather than WebP forensics.

### Gaps
- OpenAlex and Semantic Scholar refused several queries (rate limits), so 2025-2026 coverage rests on Crossref, arXiv and web search. Chinese-language work was not searched separately.

---

## Verdict and suggested order (inference)

| Question about a loose PNG/BMP | Answer today | Confidence |
|---|---|---|
| Straight from an 8-bit YCbCr decoder? | Yes, testable (reachable colours) | High in principle; measured only for JPEG |
| Was colour stored at half resolution? | Yes, testable (odd/even test) | High for JPEG; expected for the others |
| WebP rather than JPEG? | Often (limited range, libwebp arithmetic, no 8x8 grid) | Medium; untested |
| AVIF or HEIC by name? | Only as a hint from the decoder's arithmetic | Low |
| How strongly compressed, WebP? | Possible in theory at about quality 96+; statistical below | Low; unpublished |
| How strongly compressed, AVIF/HEIC? | No credible deterministic method for one still | - |
| After resize or colour conversion? | The exact tests say nothing | High confidence in this limit |

**Cheapest first experiment, if approved later:** decode about 200 never-compressed pictures, including drawings, to WebP/AVIF/HEIC/JPEG at several qualities, save as PNG, and measure (a) Ker's maximum-neighbour count, (b) the share of distinct non-extreme colours reachable per decoder, (c) the odd/even colour test. Repeat after a 95% resize and after a profile conversion. This settles questions 1 and 2 before any effort goes into strength.

**Rules for using the result**
- A positive result means "this copy passed through a lossy-type colour format". It must not lower a copy's rank by itself: the other copy may be a worse JPEG.
- A negative result means "no trace found", never "original".
- With fewer than about 20 distinct non-extreme colours, or in grey pictures, report "cannot tell".
- Test by region. Edits and pasted parts give mixed results.
