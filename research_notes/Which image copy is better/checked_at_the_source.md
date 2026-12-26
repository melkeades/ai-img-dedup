# Checked at the source by the coordinator, 2026-12-26

Opened and read directly, not taken from the other notes:

- **Li et al. 2015 (TIFS), Table III, read from the page image:** 100.00% of earlier JPGs found at 1% false positives at every tested quality (50, 75, 85, 90, 95, 98, 99, 100) on 256x256 and 128x128 grey photos; 99.87-100% at 64x64; 99.13-100% at 32x32. Thresholds C0 = 0.0833 (never compressed), C1 = 0.0638. **Stated limit, same paper, conclusion:** "limited to discriminating uncompressed images from decompressed ones which have not undergone post-processing"; resized decompressed JPEGs are named as future work. So it does not apply directly to a JPG that was enlarged afterwards. The rival block-edge method (Lai) got 69.10% at quality 95 and below 1% at 99-100. https://oar.a-star.edu.sg/communities-collections/articles/13117
- **Dias et al. 2013, sec. 5.3-5.4 and Table A.3:** root found in 98.6% (Oriented Kruskal), 90.9% (Best Prim), 99.3% (optimum branching); resampling only 90%-110%. https://www.ic.unicamp.br/~siome/papers/Dias-JVCI-2013.pdf
- **Kennedy and Chang patent US8849058B2:** on average 92% precision and 71% recall for the existence of parent-child relationships.
- **Athitsos et al. 1997:** "JPEG images have thousands of colors regardless of whether they are photographs or graphics, because of the way JPEG compression works."
- **ZERO (IPOL 2021), sec. 3.5:** blocks constant along one direction are problematic and need a special fix.
- **Tool source code, current main branches:** Immich `suggestDuplicate` keeps the largest `fileSizeInByte`, then most EXIF. dupeGuru `scanner.py` `_key_func` returns `-dupe.size` (largest first). Hydrus default scores: higher file size 10/20, higher resolution 20/50, JPEG quality 10/20. AntiDupl `adHintSetter.cpp` gives a hint only for the same type, unturned, when size, area and blockiness all point one way.

## Results already measured in this project (small, own test files; not published evidence)

Deterministic checks on 20 generated flat graphics (right / wrong for the original; the rest is no answer):
- Shrink-and-enlarge test, each file judged alone: motivating case 98% / 0%; resized, enlarged or blurred 99% / 0%; same-size JPG 13% / 0%; noise or sharpening 0% / 0%.
- Block-edge JPEG marks: same-size JPG 82% / 5%; JPG hidden in PNG or a better JPG 92% / 5%; on the motivating case 30% / 28%.
- Colour count (256 or fewer): right on 95-100% of GIF and 8-bit PNG copies, 0% wrong, but it picked the bad copy for one graphic that has 100 colours by nature.
- Fixed order, first answer wins (colour count, shrink test, bands, JPEG marks): 12 wrong and 50 unanswered of 414 pairs; 6 of the 12 wrong came from that one 100-colour graphic.
- A trained network used in the current app fails on flat graphics; it was trained only on photos.
- No test of the two-way reproduction idea on the motivating case beyond two single images has been done.
