# Detecting palette reduction, posterising and dithering, and telling them apart from images with few colours by nature

Researched 2026-12-26. Nothing below was run or tested on images. "Cited Findings" are what a source says. "Inferences" are my own reasoning and are untested.

**Short answer**
- I found no published method, trained or not, that answers "was this true-colour image once reduced to a palette?" and still works after JPG or WebP re-saving.
- I found no published method for the trap (clean flat graphic with 100 colours against a blurred JPG copy with 233,412 colours).
- Several papers and tools do state the cause of the trap: resizing and JPEG both inflate the colour count.
- What can be used: exact file facts, published building blocks, and a two-copy test I derived from them (section 4). That test needs validation on real pairs before anyone trusts it.

## 1. What do the files say exactly, and when is it meaningful?

### Takeaway
A palette in the file proves only that the picture has 256 or fewer colours now. It never proves damage, because optimisers and WebP encoders switch to a palette without loss whenever the count allows it. The reverse also holds: a true-colour file proves nothing about its past.

### Cited Findings

**PNG** (all from the [PNG specification, third edition](https://www.w3.org/TR/png-3/))
- Colour type 3 means indexed colour, with bit depth 1, 2, 4 or 8. Each pixel is a palette index and a PLTE chunk is required (section 11.2.1).
- PLTE holds 1 to 256 entries of 8 bits per channel. Entries need not all be used, and need not all differ (11.2.2). So count the colours used by pixels, not the palette entries.
- PLTE may also appear in true-colour files (types 2 and 6). There it is only a *suggested* palette for limited displays (11.2.2, 12.5). **"Has a PLTE chunk" is therefore the wrong test. Use colour type 3.**
- sBIT records the original number of significant bits per channel when samples were scaled up. If it is absent, all bits count as significant (11.3.2.4). It is an honest but optional hint of a lower original bit depth.

**GIF** (all from the [GIF89a specification](https://www.w3.org/Graphics/GIF/spec-gif89a.txt))
- Global and local colour tables have 2^(size field + 1) entries, so at most 256 (sections 18 to 21). A local table replaces the global one for a single image block.
- The "Color Resolution" field is meant to record bits per primary colour "available to the original image, minus 1", to show the richness of the original palette (section 18). By definition it is a field about the source. See Gaps on its reliability.
- The file has no field for the dithering method. The [GIF2Video paper](https://arxiv.org/pdf/1901.02840) says so directly: programs use different error diffusion algorithms and the choice "is not stored in a GIF file" (section 4.1.1).

**WebP lossless** (from the [bitstream specification](https://raw.githubusercontent.com/webmproject/libwebp/main/doc/webp-lossless-bitstream-spec.txt) and [encoder source](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/vp8l_enc.c))
- The colour indexing transform is transform type 3. It stores a table size of up to 256 and packs several pixels together at 16 colours or fewer (section 4.4). Finding it requires reading the transform list at the start of the lossless stream; it is not a RIFF chunk.
- The encoder sets `use_palette` whenever the count from `GetColorPalette()` is 256 or fewer. The [counting function](https://raw.githubusercontent.com/webmproject/libwebp/main/src/utils/palette.c) stops early at 257.
- In the predictor step the "near lossless" strength is forced to 100 (off) when a palette is used (`ApplyPredictFilter`).

**Optimisers create palettes without any loss**
- oxipng converts 8-bit grey, RGB or RGBA images to indexed when `build_palette` finds no 257th colour ([color.rs](https://raw.githubusercontent.com/shssoichiro/oxipng/master/src/reduction/color.rs)). It also drops unused palette entries and re-sorts the palette ([palette.rs](https://raw.githubusercontent.com/shssoichiro/oxipng/master/src/reduction/palette.rs)).

**Common tools dither by default when they really reduce colours**
- pngquant: `.floyd = 1.f` by default ([pngquant.c](https://raw.githubusercontent.com/kornelski/pngquant/main/pngquant.c)). Its library, libimagequant, builds a map so that dithering strength varies by area and edges ([image.rs, `update_dither_map`](https://raw.githubusercontent.com/ImageOptim/libimagequant/main/src/image.rs)).
- Pillow `quantize()`: 256 colours and Floyd-Steinberg are the defaults; median cut is the default method for images without transparency ([Image.py](https://raw.githubusercontent.com/python-pillow/Pillow/main/src/PIL/Image.py)).
- FFmpeg `paletteuse`: default `sierra2_4a` (error diffusion), with 8x8 Bayer as an option ([filters.texi](https://raw.githubusercontent.com/FFmpeg/FFmpeg/master/doc/filters.texi)).
- gifsicle: dithering is off by default ([manual](https://raw.githubusercontent.com/kohler/gifsicle/master/gifsicle.1)).

### Inferences

| Fact in the file | What it proves | What it does not prove |
|---|---|---|
| PNG type 3, single-frame GIF, WebP colour indexing | 256 or fewer colours now | That any colour was lost |
| GIF, and the other copy has over 256 real colours | GIF could not have stored them, so GIF is the more likely loser | That the extra colours are real (the trap) |
| sBIT below 8 | The writer says the source had fewer bits | Anything if absent |
| True colour and 256 or fewer used colours | Same as an indexed file | Same |
| JPG or lossy WebP | The pixel values passed through a lossy codec | That a palette stage came before it |

- Compare decoded pixels, never containers. A GIF, an 8-bit PNG and a 24-bit PNG with identical pixels are equal in quality.
- Dithering is the default in several common tools, so a detector that only looks for flat bands will miss much palette damage.
- WebP lossless without a palette may still have been altered by the near-lossless option. "Lossless WebP" is not proof of untouched pixels.

### Gaps
- I found no measurement of how often encoders fill GIF "Color Resolution" truthfully. Treat it as unreliable.
- I did not check palette fingerprints of specific tools (entry order, padding). The steganalysis papers below show that such fingerprints exist for some old programs, but I found no current catalogue.

## 2. Published methods for a single image

### Takeaway
There is solid material for four neighbouring problems: false contours, pure halftones, histogram gaps, and altered palettes. None was tested on "photo reduced to a palette, then re-saved as JPG". The video banding metrics are a poor fit for palette images in their default form.

### Cited Findings

**A. False contours (edges created by coarse colour steps)**
- *Pixel gradient and monotonic method.* The patent application [US20170208345A1](https://patents.google.com/patent/US20170208345A1/en) works in three steps:
  1. Drop very smooth pixels, because areas that stay one value after quantisation hold no false contour.
  2. Drop texture and real edges, using the largest and summed gradients in several directions.
  3. Keep only pixels where values rise or fall steadily *across* the contour.
- It appears closely related to Huang et al., "Understanding and Removal of False Contour in HEVC Compressed Images" ([DOI](https://doi.org/10.1109/TCSVT.2016.2607258)). I read the patent, not the paper. GIF2Video calls that paper the "most recent state-of-the-art approach" as of 2019, says it can reduce mild colour quantisation artifacts, and tested it on GIFs as a repair baseline ([paper](https://arxiv.org/pdf/1901.02840)).
- *Two-stage method (Lee et al., 2006).* Stage one removes smooth regions by re-quantising; stage two separates false contours from edges and texture by directional contrast ([IEEE abstract](https://ieeexplore.ieee.org/abstract/document/1605045)). Abstract only; no thresholds seen.
- *BBAND (2020)*, [paper](https://arxiv.org/pdf/2002.11891), section 2.2. Smooth with a self-guided filter, then take Sobel gradients. Below 2 is flat, above 12 is texture, and between them are candidate band pixels. Keep candidates whose neighbours are flat or candidates, then thin, link and drop short edges. Correlation with viewers was 0.933 (Spearman), but on one dataset of six 720p clips compressed with VP9.
- *CAMBI (Netflix, 2021)*, [paper](https://arxiv.org/pdf/2102.00079) and [code](https://raw.githubusercontent.com/Netflix/vmaf/master/libvmaf/src/feature/cambi.c). For each low-gradient pixel it counts neighbours in a 65x65 window that differ by exactly k levels, over 5 scales.

**Do BBAND and CAMBI apply to palette images? Mostly no.**
- CAMBI uses only luma (paper, section II-A).
- CAMBI looks for steps of 1 to 4 levels on a 10-bit scale. Its own help text says the default equals "4 luma levels at 10-bit and 1 luma level at 8-bit" and is "recommended for banding from compression". The option goes up to 5, which is 32 levels at 10-bit or 8 at 8-bit.
- CAMBI applies a 2x2 average specifically to suppress dithering before measuring (paper, section II-A). It is built to ignore a pattern we want to find.
- Both were validated on compressed video, not on GIF or 8-bit PNG.

**B. Dithering and halftone type**
- [Liu, Guo and Lee, 2011](https://doi.org/10.1109/TIP.2011.2136354): least-mean-square filter features and naive Bayes, nine halftoning methods, 100% accuracy reported. Only the abstract was available. The classifier is learned, though very simple.
- [Digital Halftone Database, 2018](https://www.apsipa.org/proceedings/2018/pdfs/0001091.pdf): about 4,508 images over 23 halftone types, covering ordered (Bayer and others), error diffusion, dot diffusion and iterative methods. It describes them with radially averaged power spectrum and direction dependence (anisotropy), both plain formulas. All are *binary black/white* halftones apart from two multi-tone types.
- [Kite et al., 1998](https://users.ece.utexas.edu/~bevans/papers/1998/error_diffusion/paper.pdf): error-diffused images have "high noise power at high frequencies and strong idle tones", which breaks ordinary gradient estimates.
- Wong, 1995: the error diffusion kernel can be estimated from the halftone itself ([record](https://www.bohrium.com/paper-details/inverse-halftoning-and-kernel-estimation-for-error-diffusion/812460317740105729-2430)). Abstract only.
- [Undithering patent CA2100064C](https://patents.google.com/patent/CA2100064C/en): compares small windows with a table of patterns that ordered dithering can produce, and separates dithered regions from line art. Fully deterministic.
- *Palette dithering against no dithering.* GIF2Video trained a five-layer network that reached 100% and 98.6% on its two test sets, with 32-colour GIFs ([paper](https://arxiv.org/pdf/1901.02840), section 6.1.1). This is trained and is listed only for comparison. It shows the signal is strong **while the GIF pixels are intact**.
- The same paper notes that dithered GIFs *still* contain flat regions, false contours and shifted colours (section 3.2).

**C. Histogram gaps and peaks**
- [Stamm and Liu, 2008](https://research.coe.drexel.edu/ece/misl/wp-content/uploads/2017/07/Stamm_ICIP08.pdf): a many-to-one value mapping leaves peaks, and a stretching one leaves gaps. Method: take the 256-bin grey histogram, damp both ends, Fourier transform it, sum the high-frequency energy, and compare with a threshold. Built for contrast changes on a 4,092-image set made from 341 photos.
- **Stated limit:** the model covers camera output "excluding computer generated images". It assumes a smooth histogram, which flat graphics never have.

**D. Bit-depth forensics**
- [Safonov and Vatolin, 2022](https://arxiv.org/pdf/2211.04799): detects video whose low 2 bits were invented. On clips from a second dataset not used for training, F1 is 0.92 for 6-to-8 bit both before and after compression, and 0.89 before against 0.80 after for 8-to-10 bit (Table I). Uses trained SVM and boosting on hand-made features. It throws away areas where the high bits are flat, which are exactly the areas that matter for graphics.

**E. Steganalysis of palette images: useful clues, different goal**
- [Fridrich, Du and Long, 2000](https://dde.binghamton.edu/publications/icme00b.doc): adding tiny noise to an image with few unique colours creates "many pairs of very close colors". They count colour pairs that differ by at most 1 in each channel, divided by all pairs. They found no single threshold that works for all images, so they compare the ratio before and after adding a test noise.
- Follow-up work says this is reasonable below about 30% unique colours per pixel and unreliable above about 50% ([Fridrich et al., 2001](https://www.cs.uaf.edu/2015/spring/cs463/lecture/04_06_stego/stego_detection_2001.pdf)).
- [Johnson and Jajodia, 1998](https://web.archive.org/web/2020/http://www.jjtc.com/ihws98/jjgmu.html): one tool reduces to 32 base colours, then expands each into near-identical entries. They report not seeing such clusters arise naturally, even in images with large areas of similar colours.
- [Fridrich et al., Pairs Analysis](https://ws2.binghamton.edu/fridrich/Research/pairs01.pdf): cartoons break natural-image assumptions. In one cartoon, a two-colour dithered purple background was misread as a large hidden message (section 6). Few-colour images made by dithering and images that are artificial by nature needed *different* handling.

**F. Search for newer work (2023 to 2026)**
- Queries on web search, OpenAlex and arXiv for palette, GIF, dithering, posterising, colour quantisation and bit-depth forensics returned steganography, AI-image detection, restoration and new quantisation algorithms. Example: a [2026 quantisation paper](https://faculty.uca.edu/ecelebi/documents/CVIU_2026.pdf), which makes palettes and does not detect them.
- [FS-BAND, 2023](https://arxiv.org/pdf/2311.18216) is a trained banding detector (comparison only).

### Inferences

| Signal | Lossless re-save | JPG/WebP re-save | Resize | Clean flat graphic |
|---|---|---|---|---|
| Exact count of 256 or fewer | Survives | Destroyed | Destroyed, except nearest-neighbour | **False alarm** |
| Regular histogram gaps (uniform posterising) | Survives | Mostly filled in | Mostly filled in | **False alarm** |
| Clusters of colours around a few centres | Exact points | Likely survives at good quality | Weakened by edge mixtures | **Also present** |
| False contours along smooth ramps | Survives | Likely survives if steps are large | Softened | Normally absent |
| Bayer pattern (fixed grid) | Strong periodic peaks | Damaged, partly mixed with the 8x8 JPEG grid | Peaks move or vanish | Absent, unless a pattern was drawn |
| Error diffusion texture | Strong high frequencies | High frequencies are removed first | Averaged away by shrinking | Normally absent |

- Of these signals, only false contours and dithering separate damage from nature. The count, histogram gaps and colour clusters all flag clean graphics too.
- BBAND's upper gradient limit of 12 would label many palette steps as texture, since neighbouring colours in a small palette can be much further apart. The thresholds would have to follow the image's own palette spacing.
- Plain histogram-gap tests suit uniform posterising (the same steps in every channel). An adaptive palette such as median cut has irregular gaps, so the regular comb pattern is missing.
- A Bayer 8x8 pattern has the same period as JPEG blocks. After JPG saving, an "8-pixel period" is not proof of dithering.
- Vector art with gradients can have genuine banding from its own export. Pixel art can contain hand-drawn dithering. A single image cannot settle those cases.

### Gaps
- No accuracy figures exist, as far as I found, for detecting an earlier palette stage in a JPG or lossy WebP.
- No method found was tested on *multi-colour* palette dithering without training. The halftone literature is mostly black and white.
- I found no detection work specific to blue-noise dithering of colour images. The halftone database includes one blue-noise-type screen (void and cluster), in black and white.
- Papers read only as abstracts: Lee 2006, Huang 2016, Liu 2011, Wong 1995.

## 3. How tools decide between photo, line art and screenshot

### Takeaway
Tools use exact 256-colour limits only to choose *lossless* storage, never to judge quality. Those that classify content add local flatness or gradients. The most useful ideas are the AV1 encoders' per-block colour count that ignores edge-smoothing pixels, and Chromium's coarse colour buckets.

### Cited Findings

**Direct statements about the trap's cause**
- [Athitsos, Swain and Frankel, 1997](https://crystal.uta.edu/~athitsos/publications/athitsos_cbaivl1997.pdf), section 6.3: JPEG images "have thousands of colors regardless of whether they are photographs or graphics". They therefore trained **separate** classifiers for GIF and JPEG.
- [Chen et al., 2006](https://www.cecs.uci.edu/~papers/icme06/pdfs/0000973.pdf), section 1: because of interpolation in resizing, "the number of unique colors would greatly increase", which degrades that feature.
- [Chromium](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/third_party/blink/renderer/platform/graphics/dark_mode_image_classifier.cc): a code comment picks the looser limit "to remain robust to compression artifacts that can inflate the bucket count".

**Real thresholds**

| Tool | Rule | Source |
|---|---|---|
| ImageMagick | "Palette" type if 256 or fewer exact colours; "histogram" image if 1024 or fewer. Says nothing about photo or graphic | [histogram.c](https://raw.githubusercontent.com/ImageMagick/ImageMagick/main/MagickCore/histogram.c), [attribute.c](https://raw.githubusercontent.com/ImageMagick/ImageMagick/main/MagickCore/attribute.c) |
| oxipng | Lossless switch to indexed at 256 or fewer | [color.rs](https://raw.githubusercontent.com/shssoichiro/oxipng/master/src/reduction/color.rs) |
| libwebp lossless | Palette candidate at 256 or fewer; packs pixels at 16 or fewer | [vp8l_enc.c](https://raw.githubusercontent.com/webmproject/libwebp/main/src/enc/vp8l_enc.c) |
| pngquant / libimagequant | No photo test. Builds a palette, measures the error and can refuse if below a minimum quality. Weights flat areas above noisy ones | [pngquant.c](https://raw.githubusercontent.com/kornelski/pngquant/main/pngquant.c), [image.rs](https://raw.githubusercontent.com/ImageOptim/libimagequant/main/src/image.rs) |
| zenpng | 256 or fewer: exact palette. Otherwise try a palette and keep it only if a colour-error gate passes | [indexed.rs](https://docs.rs/crate/zenpng/0.1.4/source/src/indexed.rs) |
| PageSpeed (Apache, archived) | Histogram of Sobel gradients; longest run of bins that reach 1% of the tallest bin; photo if 16 or more. Tuned on about 1,000 PNGs. **All JPEGs assumed to be photos** | [image_analysis.cc](https://raw.githubusercontent.com/apache/incubator-pagespeed-mod/master/pagespeed/kernel/image/image_analysis.cc) |
| mod_pagespeed (current vendor) | 64 or fewer: illustration. Under 256: only a "weak" candidate, to be confirmed by a low photo score. Plus edge density and 8x8 block noise | [vendor blog](https://modpagespeed.com/blog/image-content-classification-and-denoise/) (code not seen) |
| Chromium dark mode | Up to 1,000 samples, 4 bits per channel (4,096 buckets). Below about 62 buckets: not a photo. Above about 105: photo. Between: a small neural network. Greyscale uses 16 buckets and a limit of 13 | [classifier](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/third_party/blink/renderer/platform/graphics/dark_mode_image_classifier.cc) (bucket numbers computed from its ratios) |
| libaom (AV1), basic | 16x16 blocks with 2 to 4 luma values; screen content if they cover over 10% of the area | [encoder.c](https://aomedia.googlesource.com/aom/+/refs/heads/main/av1/encoder/encoder.c) |
| libaom and SVT-AV1, edge-smoothing aware | Block has 40 or fewer values; spread the most common value by one pixel to swallow smoothed edges; accept if 6 or fewer remain and variance exceeds 5. Over 40 values counts as photo, subtracted at 1/16 weight | [encoder.c](https://aomedia.googlesource.com/aom/+/refs/heads/main/av1/encoder/encoder.c), [SVT-AV1](https://gitlab.com/AOMediaCodec/SVT-AV1/-/raw/master/Source/Lib/Codec/pic_analysis_process.c) |

**Academic classifiers**
- Athitsos 1997, Table 1 (about 600 graphics and 600 photos). The colour count with a limit of 200 misjudged 13.0% of graphics and **34.6% of photos**. "Farthest neighbour" (share of pixels with a large jump to a neighbour, relative to those with any jump) did better at 13.7% overall. Combined trees at the setting used: GIF 2.4% and 17.8% error, JPEG 9.3% and 8.7%.
- Chen 2006 on about 71,000 images: 5.5% error with sorted share of the most common colours (32 levels per channel), sorted region sizes, neighbour-equality and others. About 5 ms per image on a 3.1 GHz Pentium 4. Uses AdaBoost. Misjudged photos were those with few colours or already denoised; misjudged graphics were mostly colourful cartoons and paintings.
- Patent [US7346211B2](https://patents.google.com/patent/US7346211B2/en): smooth with a 4x4 average to remove halftone noise, build a normalised histogram, then sum absolute differences between adjacent bins. Spiky means graphic, smooth means photo. Two limits with an explicit "cannot tell" zone. I did not find limit values in the text. Check its legal status before copying.

**Mixed Raster Content (scanned documents)**
- [US6987882B2](https://patents.google.com/patent/US6987882B2/en) splits pages with local minimum and maximum in 5x5 and 9x9 windows and a dynamic threshold. It uses local contrast, not a colour count. Little transfers to this problem.

### Inferences
- Every classifier here answers "graphic or photo?". None answers "damaged or not?". A photo saved as a 32-colour GIF may well be labelled a graphic. Use content type as context, never as a verdict.
- Best replacement for the exact global count: the share of blocks that are nearly flat once edge-smoothing pixels are ignored. It does not depend on the thousands of blur shades at the edges.
- Coarse buckets reduce the inflation from noise but do not remove the ambiguity. In the trap both copies should look like few-bucket graphics, which is the correct reading: *same content type, so more colours is not a gain*.

### Gaps
- Cloudinary, Cloudflare, imgix: I found no published colour-count rule. Cloudinary describes trial encodes and heuristics ([blog](https://cloudinary.com/blog/the_holy_grail_of_image_optimization_or_balancing_visual_quality_and_file_size)) without thresholds.
- Squoosh and imagemin: I did not read their code. imagemin-pngquant is a wrapper around pngquant ([readme](https://github.com/imagemin/imagemin-pngquant)).

## 4. With two aligned copies: which one was made from the other?

### Takeaway
The published framework is "try to turn each copy into the other and see which direction leaves less error", but published versions do not include palette reduction. **Many-to-one mapping, nearest-palette checks and conditional entropy all give the wrong answer on the trap if used alone.** What separates the cases is *how* the richer copy's values are arranged inside and across the flat areas of the other copy.

### Cited Findings
- *Image phylogeny* (family trees of near-duplicates). Direction comes from an asymmetric distance: d(A,B) is the smallest difference between B and a transformed A, over allowed transforms ([Dias et al., 2013](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf), section 3). Steps: register, match channel mean and variance, compress A with **B's own JPEG quantisation table**, compare.
- Allowed transforms there are resampling, cropping, affine warps, brightness and contrast, and JPEG. **Palette reduction, dithering and blur are not listed.**
- Direction errors are real: [Costa's thesis](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf) describes cases where d(B,A) < d(A,B) although A is the parent. Cost was 0.6 to 1.7 seconds per one-megapixel pair, both directions, including registration.
- *Palette consistency.* For an undithered GIF, G is the nearest-palette version of the source. GIF2Video uses this as a hard check: re-quantising a candidate source with the GIF's own palette must return the GIF ([paper](https://arxiv.org/pdf/1901.02840), sections 3.1 and 4.1). It also states this **cannot** be done exactly for dithered GIFs, as the diffusion method is unknown.
- The same paper lists what a palette does: flat regions, false contours where neighbouring regions have close colours, and colour shift in small regions that got no palette entry (section 3.1).
- *Cause and effect from discrete data.* [Peters et al., 2009](https://arxiv.org/pdf/0911.0280): if Y = f(X) + independent noise fits in one direction, it generally does not fit in the other. General statistics, not tested on image copies. Pixels are not independent samples, so its significance tests do not carry over directly.
- *False contour logic.* A false contour sits where values rise or fall steadily across it ([US20170208345A1](https://patents.google.com/patent/US20170208345A1/en)).

### Inferences

**Why the obvious pair tests fail on the trap.** Let F be the copy with few colours and R the copy with many.
- *Conditional entropy.* Away from edges, each noisy shade in R belongs to one flat colour in F. So R predicts F well, and F does not predict R. That is the same pattern as "F is a reduced version of R". Wrong answer.
- *Many-to-one mapping.* Same pattern, same wrong answer.
- *Nearest-palette (Voronoi) check.* Small noise stays near its flat colour, so mapping R to F's palette mostly gives F back. This passes too, except where R has lost detail.
- *Speckle alone.* A real photo with camera noise, posterised, also shows speckle in R over flat areas in F.

**What should separate the two stories**

| Test, for areas where F is constant | F is a reduced copy of R | R is a noisy or blurred copy of F |
|---|---|---|
| 1. Step in R across a border in F, measured a few pixels either side | Small: R runs smoothly through. **F's border is a false contour** | About the full step of F, once outside the blur width |
| 2. Spread of R inside one flat area, relative to the gap to the neighbouring colour | Wide: values fill the range up to the border. For an even spread the RMS is gap/√12, about 0.29 of the gap | Narrow: values bunch around F's colour |
| 3. Slope of R inside the flat area | Steady ramp towards the border | Near zero; what remains is speckle or ringing near edges |
| 4. Can F be rebuilt from R using F's palette? | Yes, nearly everywhere, if undithered | Fails at thin lines, corners and small text that R lost |
| 5. Can R be rebuilt from F by shrink, enlarge and JPEG? | No: F lacks the ramps | Yes, with small error |

- **Test 1 is the most important.** It asks directly whether an edge is real. Tests 2 and 3 back it up. Tests 4 and 5 are the published "transform and compare" idea, with palette reduction and blur added.
- *Expected result on the trap:* F's borders are real steps in R too (though blurred), R bunches around F's colours, thin detail cannot be rebuilt from R, and shrinking F reproduces R closely. All point to F, the 100-colour copy.
- *Expected result on photo against GIF:* many F borders have no step in R, R ramps inside the flat areas, and F cannot be turned into R. All point to R.

**Dithered case**
- If F is dithered, F alternates between a few exact colours where R is smooth, and the local average of F follows R. The difference F minus R has little low-frequency energy and much high-frequency energy.
- If R is noisy, the roles swap: R speckles in many shades where F is exactly constant.
- Working rule: *speckle made of a few exact palette colours, over an area the other copy keeps smooth, suggests dithering in the speckled copy; speckle in many close shades, over an area the other copy keeps exactly flat, suggests noise in the speckled copy.*
- Averaging both copies (for example 4x4) before tests 1 to 3 lets one test serve both cases, at the price of losing fine detail.
- A Bayer check on the *difference* image is cleaner than on the image itself, because content cancels. Look for energy at fixed fractions of the pixel rate.

**Details that would break a naive version**
- *Blur looks like a missing step.* After a 10x shrink, R's edge is spread over 10 or more pixels. Measure the step beyond the blur width, or shrink both copies to R's true resolution first. Areas narrower than the blur must be skipped, not counted as false contours.
- *Skip smoothed-edge pixels.* Even a clean vector export has in-between shades at edges.
- *Colour distance.* Palette tools may not use plain RGB distance, so test 4 needs a tolerance near cell borders, or a check that similar source colours map to one output colour.
- *Both copies damaged.* A GIF-derived JPG against another JPG can produce evidence both ways. Report "unclear" rather than force an answer.
- *Uneven evidence.* Weight by border length and area, and require a minimum amount of usable border.

**Suggested order for an engineer**
1. Compare decoded pixels. If identical, pick on file facts alone.
2. Align, and estimate the true resolution of each copy. A 10x enlarged copy should lose on lost detail before colours are considered. This alone should resolve the trap as described.
3. If one copy has far fewer exact colours, or far more nearly flat blocks, run tests 1 to 3 on its flat areas.
4. Confirm with tests 4 and 5 when 1 to 3 agree weakly.
5. Never let the raw colour count vote. Use it only to decide which copy plays F.

**When only one image is available**, the honest outputs are "few colours, looks clean", "few colours, looks reduced" (false contours along ramps, or dithering) and "cannot tell".

**Known weak spots**
- A photo with a noisy but level sky: R speckles around one flat colour in F, with no border nearby. Locally identical to the trap. Only areas with borders can decide.
- A cartoon posterised with few steps where the original also had hard steps: little evidence, and little damage.
- Logos with soft gradients saved as GIF: correct behaviour depends entirely on test 1 working at small steps. JPEG noise in R will hide steps of one or two levels.

### Gaps
- **The literature has no answer for the trap.** I found neither a paper nor a tool that decides direction between a palette-reduced copy and a noise-inflated copy.
- All five tests are my reasoning. No accuracy, threshold or speed figure exists for them. Thresholds have to be fitted on generated pairs: clean graphics and photos, each with GIF, 8-bit PNG (with and without dithering), posterising, JPG at several qualities, shrink and enlarge, and combinations.

## 5. Usable code, licences and speed

### Takeaway
No ready-made palette-damage or dither detector turned up. The useful pieces are small and simple enough to write from the published descriptions, so licences need not be a blocker.

### Cited Findings

| Code | Useful part | Licence |
|---|---|---|
| [libaom](https://aomedia.googlesource.com/aom/+/refs/heads/main/av1/encoder/encoder.c) / [SVT-AV1](https://gitlab.com/AOMediaCodec/SVT-AV1) | Per-block colour count that ignores smoothed edges | libaom: BSD-2-Clause; SVT-AV1: BSD-3-Clause-Clear; both plus the AOM patent licence (file headers) |
| [libwebp](https://github.com/webmproject/libwebp) | Fast exact count with early stop at 257 | BSD-3-Clause |
| [PageSpeed image_analysis](https://github.com/apache/incubator-pagespeed-mod) | Gradient-histogram photo score, about 100 lines | Apache-2.0, archived |
| [Chromium classifier](https://chromium.googlesource.com/chromium/src/+/refs/heads/main/third_party/blink/renderer/platform/graphics/dark_mode_image_classifier.cc) | Sampled coarse buckets | BSD-style (file header) |
| [VMAF / CAMBI](https://github.com/Netflix/vmaf) | Banding score, poor fit as explained | BSD-2-Clause-Patent |
| [oxipng](https://github.com/oxipng/oxipng) | Palette handling | MIT |
| [undither](https://github.com/kornelski/undither) | Removes Floyd-Steinberg from palette images. Two neighbours are treated as dithering only if no palette colour lies between them | GPL-3.0 |
| [libimagequant](https://github.com/ImageOptim/libimagequant) | Quantiser with noise and edge maps, useful for making test images | GPL-3.0-or-later for the main code ([COPYRIGHT](https://raw.githubusercontent.com/ImageOptim/libimagequant/main/COPYRIGHT)) |
| [gifsicle](https://github.com/kohler/gifsicle) | Making test GIFs | GPL-2.0 |

- **undither's palette rule** is the best deterministic dithering clue I found in code: averages the two colours, finds the nearest *other* palette colour to that average, and calls the pair an edge if one is close ([acc.rs](https://raw.githubusercontent.com/kornelski/undither/main/src/acc.rs)). It skips strong edges (squared Prewitt response over 256, [undither.rs](https://raw.githubusercontent.com/kornelski/undither/main/src/undither.rs)). It *assumes* dithering and needs an intact palette; it does not detect whether dithering happened.
- Published speeds: about 5 ms per image for colour and region features on a 2006 PC, after shrinking (Chen 2006); 15 full-HD frames per second for the bit-depth detector (Safonov 2022); 0.6 to 1.7 s per one-megapixel pair for phylogeny distances (Costa).

**Test data**
- [Color Quantization Database, described by Ramella 2021](https://arxiv.org/pdf/2011.12652): 25 references with 7 palette sizes (4 to 256) and 5 algorithms, 875 images with viewer scores. No dithering.
- TID2013, same source: 125 images with quantisation noise and 125 with colour quantisation plus dither, 5 levels each.
- Ramella compared nine full-reference measures. Weighted SNR, multi-scale SSIM and VSNR correlated best with viewers. They measure how bad the damage is once the original is *known*, not which copy is the original.

### Inferences
- An undither-style count, "share of alternating neighbour pairs that have no palette colour between them", would make a reasonable dithering score for images that still have an exact small palette.
- Tests 1 to 3 need connected areas and per-area sums, which is one or two passes over the pixels. That should be fast enough for a desktop app, but I have no measurement.
- Neither database contains clean graphics against noise-inflated copies, so the trap needs self-made test pairs.

### Gaps
- I did not find the BBAND code at the addresses I tried, so its licence is unknown.
- Download terms for both image databases were not checked.
- Patents: US7346211B2, US6987882B2 and US20170208345A1 are cited as sources of ideas. Their legal status was not checked.
