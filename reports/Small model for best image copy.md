# Train a small model that compares the two copies

**Answer: yes, a small model is the best route found. No ready-made one fits, so we train our own.** Nobody has published accuracy for exactly this job, so its real score is unknown until it is trained and tested.

## Why not a ready-made model

| Model | Problem |
|---|---|
| A-FINE (2025), FGResQ (2025) | Built on a 2021–2022 base, so over the 3-year limit. FGResQ's code also shrinks every image to 256x256, which destroys the traces |
| Q-Insight, EvoQuality | 7–8 billion parameters, far too heavy for this |
| Q-ReAlign Mini (2026) | Judges one image at a time. Tested here: right 64% of the time |

No model was found with published results for an original against an enlarged, WebP, AVIF or GIF copy, or for logos, charts and screenshots.

## The model to train

| Choice | Why |
|---|---|
| Looks at both copies and their difference | Comparing beat judging separately in most published tests of similar tasks |
| Same network for both, answer = one minus the other | Swapping the two files then always flips the answer (our reasoning) |
| Small crops at full size, never a shrunken image | Edited-photo detection: [0.55 on shrunken images, 0.82 at full size](https://arxiv.org/pdf/1909.06751) (0.5 is guessing) |
| No shrinking in the first layers | Raised one network from [0.877 to 0.942](https://par.nsf.gov/servlets/purl/10301784), at 15 times the computing cost |
| About 0.5 million parameters | On a similar task, 0.2–0.4 million did as well as 4 million |
| Answers: left, right, equal, can't tell | Some pairs have no right answer |

**Speed:** about 5–20 ms per 12-megapixel copy on an RTX 5090, plus opening the file (calculated from published speeds, not measured).

## How to train it

- **Make the pairs ourselves.** Take a clean picture, damage it, and the better one is always known. [Training on any two versions with mixed damage](https://arxiv.org/html/2503.13074v2) beat training on one damage type at a time (rank agreement 0.74 against 0.65).
- **Every kind of damage, every strength:** enlarging, JPG, WebP, AVIF, HEIC, GIF and 8-bit PNG, noise, sharpening, blur, and combinations. Models often come close to guessing on damage they never saw.
- **Photos and graphics from the start.** The current network saw only photos and fails on logos, icons and charts. Clean graphics are best drawn from vector files, web pages and chart code.
- **Thousands of different pictures.** Our 60 photos are far too few. A starting estimate is 5,000–10,000.

## How to test it honestly

- Test on pictures, programs and damage types it never saw in training.
- Your WebP against the enlarged BMP is a fixed test. It must pass.
- Claiming "under 1% wrong" needs 299 different pictures without a single error, for photos and for graphics separately.
- The scores to beat: the current network retrained with graphics, and "biggest file wins".

## What will still be hard

- **AI-enlarged copies.** No test on modern upscalers was found. These should go to "can't decide".
- **Noise against blur.** No rule says which is better, so "can't tell" is the honest answer.
- **Real files.** Models trained on made-up damage usually do worse on real ones.

Full notes: `research_notes/Small model for best image copy/`. The main numbers were checked in the original papers.
