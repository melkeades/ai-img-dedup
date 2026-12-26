# How to tell which copy is better

**Partly yes: a fast deterministic answer exists for some kinds of damage, but not for all of them, and nobody has published a complete method.** The soundest approach is to try to make each copy from the other. If shrinking, compressing or recolouring copy A gives copy B, and nothing turns B back into A, then B holds nothing that A lacks, and A is the one to keep. This should work well for strong enlarging, for JPEG at the same size, and for tone edits in lossless files. It is promising but unproven for palette reduction and blur. It cannot work in general for noise (added or removed?), sharpening against blurring, or AI enlarging, so there the app must be able to say "cannot decide". File size, number of colours, pixel dimensions and general sharpness scores must never decide alone. In your example the WebP is clearly the better file.

**How sure we are.** We are confident about the principle, because [processing cannot add information about the original](https://home.ttic.edu/~madhurt/courses/infotheory2025/l3.pdf). We are confident about JPEG detection on photos that were not edited afterwards. We are not yet sure about error rates on flat graphics, since nearly all published figures come from photos.

**How to read the claims.** A link means published. "Measured here" means this project's own small test on 20 generated flat graphics. "Reasoning" means neither.

## Your example: the 29 KB WebP wins

Two test graphics are used here, both damaged the same way: a **logo** (29 KB WebP against an 8.2 MB BMP) and a **grid of coloured squares** (100 colours in the clean copy, 233,412 in the enlarged one, counted on the part we compared).

The BMP was made by shrinking the graphic to 200x140, saving it as JPG and enlarging it 10 times. Only 28,000 real pixel positions were left to fill 2.8 million, about 1% (arithmetic). The BMP is large because an uncompressed BMP of that size is always about 8 MB, whatever it shows.

**What shows the WebP is better**

1. **Shrink each file to 10% and enlarge it again.** The BMP survives almost unchanged, because it never held finer detail. The WebP loses its sharp edges. On pairs damaged like yours, this check was right 98% of the time and never wrong; the rest got no answer (measured here).
2. **Try to make each file from the other.** Shrinking, compressing and enlarging the WebP should give nearly the BMP, while no simple operation restores the WebP's edges (reasoning). So far this has been tried on only two single images.
3. **Look at the colour borders.** If the WebP were a palette-reduced copy, many of its borders would cut through areas where the BMP runs smoothly. In the grid graphic each border should also be a real, though blurred, step in the enlarged copy. So 100 colours is simply what that graphic has (reasoning).

This does not prove history. Someone could have redrawn a poor picture cleanly. The WebP would still be the one to keep.

**What gets it wrong or gives no answer**

| Popular measurement | Result here | Why |
|---|---|---|
| File size | Picks the BMP | It measures storage, not content. |
| Number of colours | Picks the enlarged copy (grid graphic) | Resizing [greatly increases the number of colours](https://www.cecs.uci.edu/~papers/icme06/pdfs/0000973.pdf), and JPEG gives graphics [thousands of colours](https://crystal.uta.edu/~athitsos/publications/athitsos_cbaivl1997.pdf). |
| "Few colours means palette damage" | Picks the enlarged copy (grid graphic) | It picked the bad copy for this one graphic, which naturally has only 100 colours (measured here). |
| Pixel dimensions, lossless format | Tie | Both are 2000x1400 and both are stored without loss. |
| JPEG marks at 8-pixel block edges | Coin flip | 30% right, 28% wrong on this kind of pair (measured here). The old blocks are now 80 pixels wide. |
| JPEG rounding test (explained below) | Not valid | Its authors [limit it to pictures not processed after decompression](https://oar.a-star.edu.sg/communities-collections/articles/13117). Perfectly flat areas could even make the clean WebP look compressed (reasoning). |
| The app's trained network | Unreliable | It was trained only on photos and fails on flat graphics (measured here). |

A sharpness score would probably choose correctly here, but it is not safe in general. On 10,824 real and fake 4K images, scores taking up to about 80 seconds per image were right [only 75–85% of the time](https://ece.uwaterloo.ca/~z70wang/publications/icassp21_realFake4K.pdf), even with the best possible threshold.

## Each kind of damage needs its own test

"Proven" means tested with published numbers, **on photos only**. "Suggested" means the logic is sound but no accuracy is known for this use. "Unsolved" means no reliable deterministic method was found.

| Damage | Best method, in one sentence | Published accuracy | What breaks it | Status |
|---|---|---|---|---|
| Strong smooth enlarging (about 2x and up; this limit is reasoning) | Shrink and enlarge each copy, and see which one loses nothing. | None found for this exact test, nor for any method above about 3x. Measured here: 99% right, 0% wrong on resized, enlarged or blurred copies. | Noise or sharpening added later; naturally soft pictures if only one copy is examined. | Suggested, strong |
| Small resize (0.6–1.6x) | Look for the repeating pattern that resizing leaves in the picture's frequencies. | [99.8% found at 1% false alarms](https://doi.org/10.36227/techrxiv.174235422.29936668/v1); 76.9% after JPEG quality 90, about 40% after quality 80. | Later JPEG, noise, careful shrinking. It shows that a copy was resized, not that it is worse. Slow on large images. | Proven for "was resized" |
| Enlarging by repeating pixels | Look for equal-colour squares on one regular grid. | None found. | Pixel art looks like this by design. | Suggested |
| JPEG hidden in PNG or BMP, same size | Repeat JPEG's 8x8 block calculation and measure how close the results are to whole numbers. | [100% found at 1% false alarms](https://oar.a-star.edu.sg/communities-collections/articles/13117), quality 50–100, grey photos of 128x128 and up. | Any later resize or edit; a crop, unless the block position is found first; probably flat areas (reasoning). | Proven for "was a JPG" |
| How strong a hidden JPEG was | Find the rounding steps that the block values cluster on, and compare them between copies. | First 20 steps after the block average: [96.6–99.2% exact](https://yang-jq.github.io/pdfs/paper.pdf) on grey photos. All steps, in colour: [88% at quality 95, 30% at 50](https://oar.a-star.edu.sg/communities-collections/articles/13116). | Flat areas, tiny images, later edits. | Proven for the main steps |
| Two JPG files | Compare the rounding tables stored in the files, then check that the pixels do not show an older, coarser save. | Older save found: [15% when qualities differ by 5, 94% by 20](https://farid.berkeley.edu/downloads/publications/tifs09.pdf). | The file describes only its last save; a harsher last save erases older traces. | Table: exact. History: partly proven |
| JPEG, then resized | Undo the resize, then run the JPEG tests at the old size. | [Described in 2012](https://ieeexplore.ieee.org/document/6412637/); we could not read its figures. Nothing near 10x found. | Unknown resize method, small images, mild resizing. | Suggested |
| WebP, AVIF, HEIC, original file present | Read from the file whether it is lossy, and whether colour is stored at reduced resolution. | These are facts, not estimates. No study found on ranking files by their quality setting. | Settings [do not compare across encoders](https://raw.githubusercontent.com/AOMediaCodec/libavif/main/src/codec_aom.c); a lossless file may hold an already damaged picture. | Facts exact; ranking suggested |
| WebP, AVIF, HEIC hidden in PNG or JPG | Compress again at every setting and look for the one that changes almost nothing. | HEIC only, for finding an earlier save: [good when it was much stronger, near guessing at high quality](https://www.mdpi.com/1424-8220/24/16/5103/pdf). | Different encoder, high quality; about 100 compressions per image. | HEIC: weak. WebP, AVIF: unsolved |
| GIF or 8-bit PNG, no dithering | Check whether each colour border in the few-colour copy is a real step in the other copy. | None found. | Blur wider than the colour area, very small steps, both copies damaged. | Suggested |
| GIF or 8-bit PNG, dithered | Average small areas: dither dots made of a few exact colours blend into the other copy's smooth tone. | None found for comparing copies. | Shrinking or JPEG removes the dots; hand-drawn dithering. | Suggested |
| Added noise | Compare fine variation in the same smooth areas of both copies. | Noise level measured [to within about 0.3–0.6 grey levels](https://www.ipol.im/pub/art/2013/45/article.pdf) on average, but unreliable for noise below about 2 levels. | Texture. Adding noise and perfectly removing it can leave identical pairs (reasoning). | Amount proven; direction unsolved |
| Sharpening | Look for bright and dark halos beside edges that only one copy has. | None verified for a rule without training. | JPEG, weak sharpening, outlines in drawings. | Suggested |
| Blur | Compare fine detail at the same edges in both copies. | None found for pairs. | Noise and halos imitate detail; blurring and sharpening are mirror images. | Suggested |
| Tone edit, lossless files | Check whether several brightness levels were merged into one, or cut off at black or white. | Single photo: [99% found at about 3% false alarms](http://sig.umd.edu/publications/Stamm_TIFS_201009.pdf). | Flat graphics; reversible edits such as inverting; later JPEG. | Proven for "was edited"; comparing copies suggested |
| Tone edit, then JPEG | Look for areas cut off to black or white in only one copy. | None found; [still hard even for trained methods](https://arxiv.org/pdf/1910.07992). | JPEG hides most level traces. | Unsolved |
| AI enlarging | None. | None found; one enlargement detector says the result is [indistinguishable from a native image](https://github.com/0x09/resdet). | Invented detail looks like real detail. | Unsolved |

"Edited" also does not always mean "worse". In a 2026 study with 28 people, viewers on average [preferred a slightly sharpened version](https://arxiv.org/pdf/2608.13989) to the original.

## Proposed decision procedure (a design, still to be tested)

The central rule is to let proof decide and let clues only vote. Stopping at the first check that answers is a poor substitute, because a later, stronger check can never correct an early mistake. That approach gave **12 wrong and 50 unanswered out of 414 pairs**, and 6 of the 12 came from the colour count on one graphic (measured here).

1. **Compare the decoded pixels.** If they are identical, quality is equal, and file facts may choose. For example, a JPG beats a PNG with the same pixels, because the PNG is [almost certainly the derived copy](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesComparisonStatements.py).
2. **Prepare the pair.** Align the copies and match colour profile and transparency. Turn off any test that does not suit the content, such as JPEG tests on flat blocks.
3. **Estimate the real size of each copy** with the shrink-and-enlarge check.
4. **Try to make each copy from the other**, using shrink and enlarge, JPEG, palette reduction, blur, tone change, and pairs of these.
5. **Run the tests for specific damage** and explain any conflict. If "few colours" speaks against one copy, check whether palette reduction of the other really produces it. If not, drop that objection.
6. **Decide, or say "cannot decide".**

| Evidence | Power | Reason |
|---|---|---|
| Identical pixels | Decides: equal quality | It is exact. |
| One copy can be made from the other, clearly not the reverse, and nothing contradicts it | May decide alone, once tested | It directly shows what would be lost. The same idea found the original in [91–99% of photo families](https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf), but with resizing of only 90–110% and without noise, blur, sharpening or palettes. |
| Shrink-and-enlarge check on one file | Strong vote | It was never wrong here, but a naturally soft photo can look enlarged. |
| JPEG rounding test, rounding steps | Strong vote, unresized copies only | It shows a JPEG past, not which copy is worse. |
| Merged or cut-off levels | Strong vote on photos, weak on graphics | On a flat graphic, JPEG speckle around each colour can look like merged levels in the clean copy (reasoning). |
| Halos, noise, block edges, sharpness | Weak vote | Each has a common innocent cause. Even a clean picture enlarged 2x showed a false JPEG grid in [72% of tested windows](https://www.ipol.im/pub/art/2020/283/article.pdf). |
| File size, pixel dimensions, colour count, date | No vote on quality | They may only settle a tie between equal copies. |

Checks with the same cause should count once: enlarging alone produces blur, extra colours and shifted JPEG blocks (reasoning).

**The answer must be "cannot decide" when:**

- neither copy can be made from the other, so each may hold something unique;
- the evidence conflicts and the conflict cannot be explained;
- the only difference is noise, or sharpening against blur, with no further clue;
- AI enlarging is possible;
- there are too few usable edges or areas;
- one copy is HDR or 10-bit and the other is 8-bit.

There is precedent for this caution. A Columbia University patent names a parent only when all its checks agree, and treats a contradiction as "neither came from the other". It reports [92% precision and 71% recall](https://patents.google.com/patent/US8849058B2/en), meaning it was usually right when it answered but missed many links.

**Speed.** Most of these checks need only a few passes over the pixels, so they should be fast (reasoning). Published research code for two-way comparison took [0.6–1.7 seconds per one-megapixel pair](https://www.ic.unicamp.br/~zanoni/students/doutorado/fcosta/tese.pdf). Trying every compression setting is far slower and belongs only in tie-breaks on a small crop.

## Existing tools mostly keep the bigger file

None of the tools whose code was read tests whether one copy can be made from the other. The results below follow from their published rules; no tool was run on your files.

| Tool | How it chooses | In your example |
|---|---|---|
| [dupeGuru](https://github.com/arsenetar/dupeguru/blob/master/core/scanner.py) | Largest file | **Wrong: BMP** |
| [Immich](https://github.com/immich-app/immich/blob/main/server/src/utils/duplicate.ts) | Largest file, then most photo metadata | **Wrong: BMP** |
| [digiKam](https://invent.kde.org/graphics/digikam/-/blob/master/core/libs/database/haar/haariface.cpp) | Most pixels, then largest file, then oldest | **Wrong: BMP** |
| [Hydrus](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/ClientOptions.py), displayed score | Points for file size, resolution, JPEG quality | **Wrong: BMP** |
| [Hydrus](https://github.com/hydrusnetwork/hydrus/blob/master/hydrus/client/duplicates/ClientDuplicatesAutoResolution.py), automatic rule | All conditions must hold, including same file type | No action |
| [AntiDupl](https://github.com/ermig1979/AntiDupl/blob/master/src/AntiDupl/adHintSetter.cpp) | Same type only; size, area and blockiness must agree | No hint |
| [ImageDup](https://github.com/atiburzi/ImageDup#quality-ranking) | Weighted sum, including sharpness and noise | Probably right, through sharpness |
| [Czkawka](https://github.com/qarmin/czkawka/blob/master/krokiet/src/connect_select/mod.rs) | The user picks a rule, such as biggest or smallest | Depends on the rule |
| [VisiPics](https://web.archive.org/web/2015/http://www.visipics.info/index.php?title=Main_Page) | Higher resolution, space-saving type or smaller file | Right by luck, if it opens WebP |
| [imagededup](https://github.com/idealo/imagededup/blob/master/imagededup/utils/general_utils.py), [fastdup](https://github.com/visual-layer/fastdup/blob/main/fastdup/__init__.py) | First file in the list | Arbitrary |
| PhotoSweeper, Apple Photos, Google Photos | Full rules not published | Unknown |

Users have noticed the gap. A Hydrus user [asked for blur detection](https://github.com/hydrusnetwork/hydrus/issues/1677) because larger, badly enlarged copies keep turning up. The request has been open since February 2025.

## What must be tested before trusting it

**Not known.** We found no published test of "pick the better of two copies" with mixed damage, and no paper or tool that solves your exact case. We also found no accuracy figures for flat graphics, screenshots or text.

**Not verified.** Several papers could be read only as summaries, including the main ones on sharpening halos and on JPEG followed by resizing. The speed of the full procedure has not been measured.

**The project's own numbers are small.** Zero errors on 20 graphics still allows a true failure rate of up to about 14% of graphics (standard statistics, treating each graphic as one independent case). To claim fewer than 1% wrong choices, you need about 300 independent pictures with no errors.

| Test on your own files | What it must show |
|---|---|
| Flat graphics with 2, 16, 100, 256 and thousands of natural colours, against enlarged and JPG copies | That few colours never counts as damage |
| The same graphics and photos saved as GIF and 8-bit PNG, with and without dithering | That real palette damage is still found |
| Enlarging by 1.1, 1.5, 2, 4 and 10 times with several resize methods, with JPEG before, after or absent | Where the shrink check stops working, and whether the JPEG tests survive undoing a resize |
| JPG quality 50–100 saved as PNG, on graphics, text and screenshots | The false alarm rate of the JPEG rounding test on flat areas |
| WebP, AVIF and HEIC copies saved as PNG | Whether two-way comparison works where no specific test exists |
| Noise, denoising, blur, sharpening and tone edits, alone and combined with JPEG | That the app says "cannot decide" instead of guessing |
| Naturally soft photos, pixel art, gradients, film grain | That good originals are not punished |
| A small clean original against a larger enlarged copy | That pixel dimensions do not win |
| Pairs where both copies are damaged differently, and AI-enlarged copies | That nothing is deleted automatically |

Set the thresholds on one group of pictures and measure on another. Count wrong choices separately from "cannot decide", because a wrong deletion costs far more than a question.

## Conclusion

The useful question is not "which file is the original?" but "what would be lost if this copy were deleted?" The first often has no answer in the pixels. The second often does, and it does not reward a file for being large, colourful or noisy.

The best next step is a narrow one: test two-way comparison plus the shrink-and-enlarge check on flat graphics, enlarged copies and JPG copies. If wrong choices stay near zero there, add palette damage next. Leave noise, sharpening and AI enlarging as "cannot decide" until your own files show otherwise.
