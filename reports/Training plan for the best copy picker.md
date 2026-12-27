# Training plan for the best copy picker

26 December 2026. **Update, same day:** the model is trained, tested and in the app as the setting "MLP best pick". Results are in `README.md`, the rules it was held to in `bench/picker/PASS.md`. What follows is the plan as it was before.

## Does it work? The canary

**Yes for copies that were saved again or resized. Not yet for copies somebody edited.**

A network of 0.5 million parameters looked at both copies at full detail. It was trained on pieces of 42 photos and on drawn graphics, and tested on 18 other photos, with other programs doing the damage. "Together" adds the scores of two such networks and of the MLP on 24 measured numbers.

| Original picked, photos | MLP alone | Networks alone | Together |
|---|---|---|---|
| **Saved again, resized or fewer colors:** 2 copies | 95.3% | 99.4% | **99.7%** |
| 5 copies | 89.2% | 98.2% | **99.1%** |
| 10 copies | 82.9% | 96.3% | **98.9%** |
| **Edited copies in the group too:** 2 copies | 92.3% | 95.6% | 96.8% |
| 10 copies | 60.7% | 68.8% | 76.3% |

- Your case (lossless original against its 10% JPG enlarged 10 times to BMP): 100% right in every valid run.
- The split into the two halves of this table was made after seeing the results. My strict pass rules, written before, were **not** all met: edited copies failed them.
- The weak spots are strong denoising (58-60% right) and light sharpening (86-88%). Adding more examples of denoising barely helped.
- These are 18 test photos. That is enough to go on, not enough to promise a percentage.

## So, an MLP?

Both. The MLP on measured numbers alone loses too often once there are many copies. The network that sees the pixels does most of the work, and the numbers help it where it is weak. **In the final model the 24 numbers go into the network's last layers, so there is one model and one answer.**

## What the app's code means for the training

- **A group can hold any number of copies.** The app compares every copy with every other and keeps the one whose worst comparison is strongest. One wrong comparison loses the group, so training and tests use whole groups of 2 to 20.
- **Copies have different sizes.** The app lays them on each other, which moves one by part of a pixel and softens it. Before this was in the training, photos fell from 97% to 81-83%. Now they stay at 93-94%. Copies of the same size should not be moved at all.
- **There is a "Can't decide" tab.** The model has to be able to answer "equal" and "can't tell", not only left or right.

## Dataset

About 85% photos, 15% graphics.

| What | Used for | Download |
|---|---|---|
| [Flickr2K](https://huggingface.co/datasets/yangtao9009/Flickr2K) | 2,650 photos, lossless | 11.6 GB |
| [DIV2K](https://huggingface.co/datasets/deepinv/DIV2K) | 900 photos, lossless; its 100 validation photos are only for the final test | 4.0 GB |
| [svg-stack](https://huggingface.co/datasets/starvector/svg-stack), 1 of its 14 files | 1,000 real vector drawings | 0.24 GB |
| Our own drawing script | 440 charts, text pages, maps, screens | none |

Downloaded: **15.9 GB**, in `G:\ai-img-dedup-models\datasets`, all four files match their checksums. The photos were published for research, and the vector collection's page names no licence: fine for training a private tool, to be checked before publishing the model.

**Made from it** (20 GB, same folder):

| Set | Families | Photos | Graphics | Copies in each |
|---|---|---|---|---|
| Training | 7,177 | 5,986 families from 2,993 photos | 1,191 | 8 |
| Limits for Sure and Likely | 193 | 148 | 45 | 8 |
| Final test | 452 | 349 | 103 | 24 |

- **A family** is the original, copies made from it, and copies made from those, so we know which is better without anyone labelling. Copies that can't be ranked are never used as a right or wrong answer.
- **No picture is in two sets.** 60 photos were left out because another one looked the same.
- **The final test uses other programs** than the training, with 23 different copies of each picture, your case included.
- **Damage in training:** JPG, WebP, AVIF, really smaller files, enlarged ones (1.4 to 12 times), fewer colors, noise, sharpening, blur, three ways of denoising, and mixes of them.
- **The 24 measured numbers** are stored for every pair, measured on each copy's own file as in the app.
- **Checked:** 52 random families rebuilt from scratch are identical to the ones on disk.
- **File size is no shortcut:** the original is the biggest file in only 24% of the training families, and never in the test.

## Training

1. **Memory test first**, with the largest batch. The canary needed 8.2 GB; the pieces add about 12 GB, which fits on the 5090.
2. **Train on whole families**, with four answers: left, right, equal, can't tell. Both copies always go through together in random order. (My first run was void because the order gave the answer away.)
3. **40,000 steps** instead of 6,000: about 35 minutes per network at the measured speed. Two networks at once, one per card.
4. **Leave one kind of damage out**, one short run each. This shows what happens with damage it never saw, which is where the canary failed.
5. **Set the limits for Sure and Likely** on photos kept out of the training.

## When it may go into the app

On photos and programs never used in training:

- Your WebP against the big BMP: right every time.
- Saved again and resized photos: at least 99% right with 2 to 10 copies.
- Everything it marks "Sure": at least 99% right, edited copies included. The rest goes to "Can't decide".
- At least 300 independent test photos with no wrong "Sure" before claiming "under 1% wrong".
- Better than what the app does today, on the same groups.
