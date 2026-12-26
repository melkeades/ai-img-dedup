# Keep the copy that can remake the other

**There is no complete answer yet. A fast, reliable decision looks realistic for some kinds of damage, but nobody has published how often any method picks the better of two copies.** What is published is how often one kind of damage is *detected*, almost always on photos.

- **Good answer exists:** identical pixels (exact), and a JPEG saved as PNG or BMP at the same size (finding it is proven on photos). Strong smooth enlarging is well covered too, but only by this project's own small test.
- **Probably, but untested:** JPEG that was enlarged afterwards; WebP, AVIF or HEIC saved as PNG or BMP without further changes; JPEG damage in flat graphics; palette reduction; blur.
- **No reliable answer:** AI enlarging, whether noise was added or removed, sharpened against blurred in general, how strongly a hidden AVIF or HEIC was compressed, and most traces after a picture was shrunk.

The best rule found is strict: keep A only if A can remake B almost exactly, B clearly cannot remake A, and nothing in B stays unexplained. Otherwise the app says "cannot decide". This is a design. It has not been tested.

**How to read the claims.** A link means published. "Measured here" means this project's own test on 20 generated flat graphics. "Calculation" and "reasoning" mean neither. "False alarms" are clean pictures wrongly flagged.

## What changed since the first report

1. **Making each copy from the other is less proven than stated.** The "91–99%" came from groups of images built from 50 photos. A larger study found the source in [about 70% of groups with plain pixel error and about 90% with a better measure](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf). Neither figure is for a single pair.
2. **"The smaller leftover difference wins" is unsafe.** It can pick the noisy copy. The strict rule above replaces it.
3. **Hidden WebP, AVIF and HEIC are no longer "unsolved".** A strong method is published for JPEG and should carry over. Nobody seems to have tested it on the newer formats.
4. **JPEG followed by enlarging now has real numbers,** but only for mild enlarging of photos.
5. **At 10x, the small picture can probably be recovered almost exactly** (calculation).
6. **"Perfectly flat areas mean a clean copy" is weak evidence.** JPEG blocks that no edge touches stay flat at any quality.
7. **The test for sharpening halos does survive later JPEG saving,** contrary to the first notes.
8. **AI enlarging is the most dangerous case,** because it can fool the central rule.

## Your logo example, worked through again

The clean file is a 2000x1400 lossless WebP of 29 KB. The other is an 8.2 MB BMP, made by shrinking the logo to 200x140, saving it as JPG and enlarging it 10 times. **The WebP is the one to keep.**

**File size says nothing.** An uncompressed BMP of these dimensions is always a little over 8 MB. Only 28,000 real pixel positions were left to fill 2.8 million, about 1% (arithmetic).

**The simplest check already works.** Shrink each file to 10% and enlarge it again. The BMP hardly changes, because it holds no finer detail. The WebP loses its edges. On pairs damaged this way, the check was right 98% of the time and never wrong; the rest got no answer (measured here).

**New idea: recover the small picture, then test it for JPEG. Everything in these four steps is calculation or reasoning, not proof.**

1. Find the enlarging factor and method by trying the common ones. The right one should remake the BMP down to rounding error.
2. Solve the enlargement backwards instead of merely shrinking. At 10x, rounding should disturb the recovered pixels by only 0.03–0.14 brightness levels out of 255, depending on the method. Below 0.5, each pixel rounds to its original whole number. At 2x the error is often too large.
3. Check that the recovered pixels beside edges really land on whole numbers. That would support "enlarged from a 200x140 picture".
4. Run the ordinary JPEG tests on that small picture. It has only about 450 JPEG blocks, and in a logo many are flat and say nothing.

Two published halves support this: [a test that proves an enlargement impossible from its rounding errors](https://web.archive.org/web/20210511222649/https://gpsc.uvigo.es/sites/default/files/publications/wifs13_dvazquez_pcomesan_fperez.pdf), tried on one-dimensional signals only, and [exact recovery of JPEG data from pixels](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf). No paper found joins them. A second rounding, clipped colours or sharpening after the enlargement could break it.

The JPEG proof would explain the BMP's past, not change the winner. To choose, it is enough that the WebP can make the BMP and the BMP cannot make the WebP. If the original shrinking method cannot be matched closely enough, the strict rule would still say "cannot decide" here. That is why it is the first thing to test.

**The grid of coloured squares is a separate example.** The clean copy has 100 colours, the enlarged one 233,412 in the part compared (measured here). More colours meant more damage, and "few colours means palette damage" picked the wrong copy. The question to ask is where the extra colours sit: clean edges contain only straight mixes of the two colours they separate.

## What works for each kind of damage

"Proven on photos" refers to detecting the damage, not to choosing the copy.

| Damage | Best deterministic method | Published accuracy | What breaks it | Status |
|---|---|---|---|---|
| Strong smooth enlarging | Shrink and enlarge each copy; the one that loses nothing has less real detail. | None for this test. Measured here: 99% right, 0% wrong on resized, enlarged or blurred copies. | Later noise or sharpening; naturally soft pictures; AI enlarging. | Well founded; small test only |
| Small resize | Look for the repeating pattern resizing leaves. | [99.8% at 1% false alarms](https://doi.org/10.36227/techrxiv.174235422.29936668/v1); about 40% after JPEG quality 80. | Later JPEG or noise. Shows "resized", not "worse". | Proven on photos |
| JPEG saved as PNG or BMP, same size | Repeat JPEG's 8x8 block calculation and see how close the results are to whole numbers. | [100% at 1% false alarms](https://oar.a-star.edu.sg/communities-collections/articles/13117) for quality 50–100, grey photos of 128x128 and up. | Any later resize or edit; probably flat blocks. | Proven on photos |
| How strong that JPEG was | Find the step sizes the block values cluster on. | Main steps [96.6–99.2% exact](https://yang-jq.github.io/pdfs/paper.pdf); all steps in colour [88% at quality 95, 30% at 50](https://oar.a-star.edu.sg/communities-collections/articles/13116). | Flat areas, tiny pictures. | Proven on photos for the main steps |
| JPEG, then enlarged | Undo the enlargement, then run the JPEG tests at the old size. | At 1.2x, nearly lossless last save: [84–96% if the factor is known, 40–82% if guessed](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf). | Unknown method, last save at quality 80 or below. Tested only from 0.5x to 1.5x. | Mild: proven on photos. 10x: untested |
| JPEG, then shrunk | Same, but part of the evidence is gone for good. | [63–71% if known, 13–20% if guessed](https://web.archive.org/web/20200601234120/https://www.openaccessrepository.it/record/23066/files/fulltext.pdf) at 0.6–0.9x (read from a chart, last save at quality 90). | Shrinking to half or less. | Mostly unsolved |
| WebP, AVIF, HEIC saved as PNG or BMP | Check whether the picture uses only colours such a decoder can produce, and whether colour detail was stored at half size. | JPEG only: half-size colour found in [93–100% at 512x512, 1% false alarms](https://doi.org/10.1109/OJSP.2021.3075917). | Any resize, colour-profile change or JPEG save; few colours; grey pictures. | Well founded but untested |
| How strong that WebP, AVIF or HEIC was | Compress again at every setting and look for a sharp dip in change. | HEIC only: [weak at high quality](https://www.mdpi.com/1424-8220/24/16/5103/pdf). | High quality, a different encoder, slow. | Unsolved |
| JPEG damage in flat graphics and text | In blocks crossed by an edge, look for colours that are not straight mixes of the two neighbouring colours. | None. Block-edge marks: 82% right, 5% wrong on same-size JPGs (measured here). | Coloured text smoothing, gradients, pure black and white, cleaned-up copies. | Well founded but untested |
| Palette reduction (GIF, 8-bit PNG) | Check whether each colour border in one copy is a real step in the other; average dither dots first. | None found. | Later shrinking or JPEG; both copies damaged. | Well founded but untested |
| Blur | Blur one copy to get the other; the reverse should fail badly. | None for pairs. | Very mild blur, noise, later JPEG. | Well founded but untested |
| Sharpening | Look for bright and dark halos beside the same edges in both copies. | One picture alone: [95% found at 10% false alarms](https://web.archive.org/web/2020id_/http://mepro.bjtu.edu.cn/zhaoyao/pdf/3.pdf) on pictures scaled to 500 pixels high. | Weak or halo-free sharpening, outlines in drawings. | Finding halos proven on photos; order unsolved |
| Noise | See whether noise continues inside pure white or black areas. Editor noise can; camera noise is cut off there. | None for pairs. [About 80% at under 0.4% false alarms](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf) for noise added to an earlier JPEG. | No pure white or black areas; weak noise. | Mostly unsolved |
| Brightness or contrast edit | Check whether levels were merged or cut off. | [99% at about 3% false alarms](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf), uncompressed photos. | Flat graphics, later JPEG, reversible edits. | Proven on photos for "was edited" |
| AI enlarging | Look for a regular peak pattern in the picture's frequencies. It can only accuse, never clear. | [81–93% found at about 11% false alarms](https://github.com/polimi-ispl/beyond-spectral-peaks/blob/main/additional_results_real_laundered.pdf), on photos only passed through three AI image generators. | Any compression or resize. Nothing found for ESRGAN, waifu2x or Topaz. | Unsolved |

**Hidden WebP, AVIF and HEIC.** Lossy formats usually store brightness and colour separately. Turning that back into red, green and blue can produce only some colours. For JPEG, [about 75% of all possible colours can never appear](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf). The effect is easy to see: after JPEG at quality 90, a colour had [at most 19 of its 26 nearest neighbour colours in the picture, while over 99% of untouched bitmaps had all 26](http://www.cs.ox.ac.uk/andrew.ker/docs/ADK11B.pdf). Resizing to 95% erased the trace.

WebP [uses a narrower number range](https://raw.githubusercontent.com/webmproject/libwebp/main/src/dsp/yuv.h), so its trace should be even stronger and could tell it apart from JPEG (reasoning). A clean logo also has few neighbouring colours, so the test must answer "cannot tell" on few-colour pictures. A positive result means "this passed through a format of this type". It does not mean "this is the worse copy".

**Flat graphics and screenshots.** Formulas that compare a copy with a *known* original [agree well with people](https://arxiv.org/pdf/2008.05396), but they do not say which copy is the original. One score built on photo statistics dropped to [near random on screenshots](https://www.mdpi.com/2079-9292/15/16/3725). Large flat areas prove little, so the app should look at the blocks an edge crosses. The mixed-colour idea comes from [compression patents](https://patents.google.com/patent/US20090290790A1/en) and [tracing software](https://github.com/zavants/VectorFree/blob/main/engine/src/palette.rs). Using it to judge damage is new and untested. One related patent is listed as active until June 2027.

## Proposed decision procedure (a design, still to be tested)

1. **Compare the pixels.** If they are identical, quality is equal, and file facts may choose.
2. **Prepare both copies the same way.** Align them and match colour profiles. Treating only one copy [can create a false difference](https://adni.loni.usc.edu/adni-publications/Yushkevich_NeuroImage_2009%20epub.pdf). Stop if there is too little detail.
3. **Describe what happened to each file:** enlarged, was a JPEG, has halos, and so on. These findings help choose settings for the next step. They do not pick the winner.
4. **Try to remake each copy from the other.** Use a short list of steps that lose information: shrinking and enlarging, JPEG, WebP, AVIF, HEIC, palette reduction, blur, merged brightness levels. Allow simple reversible colour changes in both directions. Choose settings on half of the picture and score on the other half.
5. **Apply the strict rule.**

| Result | Answer |
|---|---|
| A remakes B almost exactly, B clearly fails to remake A, nothing in B is unexplained | Keep A |
| Both succeed | Equal; use file facts |
| Neither succeeds | Cannot decide |
| A succeeds overall, but some area of B is unexplained (a caption, a sharper edge) | Cannot decide; show that area |
| A match needs an implausible or very complicated step | Cannot decide |

"Almost exactly" means the leftover is no larger than rounding and compression would cause.

**Why these rules**

- **Processing cannot add information** about the original ([theory](https://home.ttic.edu/~madhurt/courses/infotheory2025/l3.pdf)). If A can remake B, deleting B loses nothing.
- **Success must be judged against the expected error, not only against the other direction.** An [astronomy program](https://github.com/acbecker/hotpants/blob/master/alard.c) already does this when matching two sky photos. It tries both directions and divides the leftover by the expected noise.
- **"Smaller error wins" fails on noise** (reasoning). Suppose B is A plus noise of strength 5. Making B from A always leaves an error of about 5. Slightly blurring B gets closer to A than 5. The noisy copy wins.
- **More freedom can hurt.** More flexible colour matching [lowered accuracy in 7 of 8 comparisons on single groups](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf), for example from 90.0% to 85.6%. If "sharpen" were an allowed step, blur would look reversible.
- **One unexplained area is enough to keep both.** Manuscript scholars [use the same logic](https://wiki.helsinki.fi/xwiki/bin/view/stemmatology/Eliminatio%20codicum%20descriptorum/) before discarding a copy.

**The danger from AI enlarging.** Suppose A is a small genuine original and B its AI enlargement. Shrinking B can give A back, while A cannot make B. The rule would then confidently keep B, with its invented detail.

Usually the match is imperfect: 4x results of one AI method differed from their source by [37–39 dB](https://arxiv.org/pdf/2111.03649), about 3–4 brightness levels, against 0.3 for rounding alone (calculation). But if the small copy was saved as JPEG, its own errors hide that difference, and [any AI enlarger can be forced to match its source exactly](https://arxiv.org/pdf/1912.01839).

So when the winner has fine detail that a smaller or enlarged copy lacks, the app should state what it knows: "This copy has extra detail that the other can neither confirm nor refute." It should suggest, not delete by itself. **This applies to your logo pair too:** the app can suggest the WebP, but pixels alone cannot prove its sharp edges are the original ones.

**Two separate questions.** "What happened to this file?" often has no answer in the pixels; [published theory confirms](https://drum.lib.umd.edu/bitstream/1903/17010/1/Chu_umd_0117E_16454.pdf) that some histories cannot be told apart. "Which copy should I keep?" may still have one. New halos in one copy are a visible fault even if nobody can say which copy came first. Where the strict rule gives no verdict, the app can show such findings as hints.

File size, pixel dimensions, colour count and general sharpness must never decide quality. A fixed order where the first answer wins gave 12 wrong and 50 unanswered out of 414 pairs (measured here).

## What to test first, and when to stop

Create the damage with different software than the app uses to test it. The limits below are proposals.

| Order | Test | Stop if |
|---|---|---|
| 1 | **Remake test on easy cases.** The 20 existing graphics plus some photos, enlarged 4x and 10x with and without JPEG. Use a *slightly wrong* enlarging method on purpose. Compare the good direction's leftover with the bad direction's. | The two ranges overlap, or the good direction rarely gets close enough. Then the central rule does not work, or only ever says "cannot decide". |
| 2 | **Traps.** A handful of AI enlargements, added noise, denoised copies, and pairs where both copies are damaged. | The app gives a confident wrong answer. If only AI copies cause this, pairs with different real detail must always go to the user. |
| 3 | **Recovering the small picture** at 2, 3, 4 and 10x from common programs. Include small PNGs enlarged with no JPEG, and clean vector art. | Whole-number pixels do not come back at 10x, or never-JPEG pictures are flagged. Then drop the JPEG proof and keep only the shrink check. |
| 4 | **Hidden WebP, AVIF and HEIC.** About 200 never-compressed pictures, including drawings, saved in each format and then as PNG. | Clean drawings are flagged, or most WebP copies are missed. Then drop this test. |
| 5 | **Flat graphics:** JPEG, palette with and without dithering, coloured text smoothing. | Clean graphics with naturally few colours lose. |
| 6 | **Everything else, on pictures never used for tuning:** blur, tone edits, mild resizing (1.1x, 1.5x), JPEG quality 90 and up. Measure speed too. | Wrong choices exceed your limit for a damage type. Switch that type to "cannot decide". |

Count wrong choices separately from "cannot decide". Zero errors on 20 graphics still allows a true failure rate of up to about 14%. Claiming fewer than 1% needs about 300 independent pictures without an error (standard statistics).

## Existing tools do not solve this

None of the tools whose code was read tests whether one copy can be made from the other. By their published rules, [dupeGuru](https://github.com/arsenetar/dupeguru/blob/master/core/scanner.py), [Immich](https://github.com/immich-app/immich/blob/main/server/src/utils/duplicate.ts), [digiKam](https://invent.kde.org/graphics/digikam/-/blob/master/core/libs/database/haar/haariface.cpp) and the [score Hydrus displays](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/ClientOptions.py) would all keep the big BMP, mainly because it is larger. No tool was run on your files.

## What is still unknown

- **How often the strict rule is right, and how often it refuses to answer.** No published margins exist.
- **How the methods behave on logos, text and screenshots.** No published error rates were found for JPEG detection there.
- **How fast the whole procedure is.** Single checks can be quick: one resize detector took [0.1 seconds for a 512x512 picture](https://web.archive.org/web/20170706063020/http://ws.binghamton.edu/kirchner/papers/2008_MMSec.pdf). Exact JPEG recovery took [30 seconds to 30 minutes per picture](https://www.cl.cam.ac.uk/techreports/UCAM-CL-TR-813.pdf) on 2 GHz processors, so it is unsuitable for routine use.
- **Whether browsers, Windows, macOS and Photoshop leave the same colour traces** as the open-source decoders.

**Papers that could not be read in full**

| Topic | Papers |
|---|---|
| JPEG, then resized | [Niu and Chen 2026](https://doi.org/10.1016/j.jvcir.2026.104767), the most relevant by its title; [Luo et al. 2021](https://doi.org/10.1016/j.image.2021.116223); [IEEE Transactions on Cybernetics 2021](https://doi.org/10.1109/TCYB.2021.3069999); [Zhang et al. 2024](https://link.springer.com/article/10.1007/s11042-024-19376-5) |
| Compression strength of video-type formats from pixels | [Søgaard et al. 2015](https://orbit.dtu.dk/en/publications/no-reference-video-quality-assessment-using-codec-analysis/); [Huang et al. 2017](https://doi.org/10.1016/j.jvcir.2017.01.002) |
| Which copy came first | [De Rosa et al. 2010](https://doi.org/10.1117/12.840235); [Milani et al. 2016](https://doi.org/10.1109/ICASSP.2016.7472038) |
| Added noise | [Cao et al. 2014](https://doi.org/10.1117/1.jei.23.2.023004) |

## Conclusion

The useful promise is not "this is the original" but "deleting this copy loses nothing". It can be checked, and when the app cannot remake a copy, it keeps both. AI enlarging is the known exception, so it should stay a question for the user.

Test 1 decides whether the idea survives, and it needs only a small set of files. If it passes, start with enlarged copies and same-size JPEGs. Add hidden WebP and palettes once their own tests pass.
