# Checked at the source by the coordinator, 2026-12-26 (second round)

Opened and read directly:

- **Lewis, UCAM-CL-TR-813, sec. 4.4.1:** "Around 74.6 percent of all RGB triples are associated with an empty set, as the decompressor can never output them." JPEG only. Exact recovery: 68% of blocks at quality 90; the search is often infeasible above 88.
- **Ker 2005, "maximum neighbours":** 3,000 bitmaps after JPEG quality 90: most common value 10, highest 19. "Roughly the same performance" at any quality including 100, with or without chroma subsampling. In the original 3,000 bitmaps, **or in JPEG images resampled to 95%**, over 99% have the full 26. So the trace is specific to unmodified JPEG output, and any resize erases it. The paper is about hidden messages, not about image quality. It did not test flat graphics: a clean graphic with few colours also has few neighbouring colours and would look like a JPEG (coordinator's reasoning), so this test must answer "cannot tell" for pictures with few colours.
- **libwebp `src/dsp/yuv.h`:** the conversion expects Y in 16-235 and U/V in 16-240, with fixed integer coefficients (19077, 26149, 6419, 13320, 33050). This confirms the limited-range arithmetic for WebP. No published test of the colour trace on WebP, AVIF or HEIC was found.
- **Bianchi and Piva 2012, Tables I-III (factor 1.2, false alarms under 1%):** with a last save at quality 99, found 0.792-0.822 (factor guessed, first qualities 50-70 read) and 0.836-0.932 (factor known or prior variants, first qualities 50-70 read). Consistent with the notes' 40-82% and 84-96%. Factors tested only 0.5-1.5.
- **Costa's thesis, Table B.1:** plain pixel error, one family: source found 0.707 (several cameras) and 0.696 (one camera). The 0.889 / 0.900 for the edge-based mutual information measure was taken from the notes, not re-read.
- **Kumawat and Pankajakshan 2021:** reports detection at 1% false alarms for JPEG only; no mention of WebP or HEIC found in the text.

## Corrections to the first report

1. "91-99%" for finding the original by two-way comparison must not be used as a general expectation. It came from families built from 50 photos with 90-110% resizing. A larger study found about 70% with plain pixel error and about 90% with an edge-based measure. Neither is for a single pair.
2. "The smaller leftover error wins" is unsafe. The stricter three-part rule in two_way_reproduction.md replaces it (untested design).
3. Hidden WebP, AVIF and HEIC in PNG: "unsolved" becomes "a well-founded method exists for JPEG and should carry over; untested".
4. "Perfectly flat means clean" is weak evidence: JPEG blocks that no edge touches stay flat at any quality.
5. The logo pair (29 KB WebP, 8.2 MB BMP) and the grid graphic (100 against 233,412 colours) are two different test graphics.
6. Cao 2011 (sharpening) does keep working after JPEG quality 40, contrary to the first notes.
