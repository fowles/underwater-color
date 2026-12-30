# 06 · Fitting `hue-shift` to raw DICAM

*2026-12-30.*

## Question

[`hue-shift`](../methods/hue-shift.md) was fitted to the Dive+ app
([03](03-hue-shift-fit.md)). Does [DICAM](../methods/dicam.md) contain a
better color matrix, and can a closed form predict it?

## Data

546 photos: up to 8 un-culled stills from each of 69 dives
(`random.Random(0)`). Each was shrunk to at most 1024 px and run through the
network. The target is **the network's own output at that size**;
`dicam.transfer()`, which carries the color back to full resolution, is not
involved. Matrices were fitted between the shrunk photo and that output.

RMSE is over all three channels in 8-bit levels, on sampled pixels.

## Results

**1. DICAM is nearly one global matrix per photo.** Fitted to each photo
separately (`model_class.py`):

| model of raw DICAM | median RMSE | p90 |
| --- | ---: | ---: |
| none (original) | 38.3 | 59.8 |
| `channel-stretch` | 23.1 | 48.2 |
| `hue-shift` | 15.9 | 31.3 |
| `hue-shift`, best angle for each photo | 13.3 | 29.0 |
| per-channel gain + offset | 7.3 | 20.0 |
| free red row, diagonal green and blue | 3.4 | 6.4 |
| **global 3×3 matrix + offset** | **2.8** | **5.9** |
| matrix + position in frame | 2.8 | 5.7 |
| matrix, then per-channel curve | 1.9 | 3.0 |

Its shape is `hue-shift`'s: red is rebuilt from green with blue subtracted,
and the other rows are close to diagonal, apart from about 0.19 of green
added to blue. For mean red under 10, the median red row is
0.97 R + 1.98 G − 0.93 B.

**2. A new matrix barely helps; the stretch levels do.** Each closed form was
fitted on four fifths of the dives and scored on the rest (`closed_form.py`).
"Fixed levels" are one output black and white point per channel. "Adaptive
levels" predict them linearly from the photo's 0.4 / 50 / 99.9 percentiles
and channel means.

| red row | stretch | median RMSE | p90 | to Dive+ (n = 148) |
| --- | --- | ---: | ---: | ---: |
| today's | 0–255 (`hue-shift`) | 16.1 | 32.0 | 6.2 |
| refitted angle table | 0–255 | 14.6 | 31.8 | 6.0 |
| free, by mean red | 0–255 | 14.7 | 31.6 | 5.3 |
| free, by all statistics | 0–255 | 14.3 | 31.6 | 5.2 |
| today's | fixed levels | 13.1 | 27.9 | 8.3 |
| **today's** | **adaptive levels** | **8.8** | **17.1** | **8.6** |
| free, by mean red | adaptive levels | 8.7 | 16.8 | 8.8 |
| full 3×3 | adaptive levels | 8.7 | 16.5 | 9.3 |
| free, by all statistics | adaptive levels | 8.6 | 16.6 | 9.0 |

(`hue-shift` reads 16.1 here and 15.9 above because its percentiles are
measured on sampled pixels here.) Bootstrapped over dives, the 95% interval
for the change in median from `hue-shift` is −2.2 to −1.0 for the best new
row alone, and −8.2 to −6.1 for adaptive levels alone. With adaptive levels,
today's row beats `hue-shift` on 88% of held-out photos.

DICAM does not stretch each photo to full black and white, and its output is
brighter on average (mean red 99 against 86).

**3. Labels do not show that DICAM is the better target.** On the 198 photos
of [round 2](05-label-round-2.md) that showed both (`labels.py`):

| mean red | photos | `dicam` approved | `hue-shift` approved | only `dicam` | only `hue-shift` |
| --- | ---: | ---: | ---: | ---: | ---: |
| under 10 | 52 | 18 | 40 | 6 | 28 |
| 10–30 | 16 | 9 | 12 | 3 | 6 |
| 30 and up | 130 | 86 | 93 | 21 | 28 |

The low-red rows judged the old `transfer()`, which left those photos cyan, so
they say little about DICAM itself. At mean red 30 and up that defect should
matter much less, and there DICAM is not ahead (21–28, sign test p = 0.39).

## Decision

None: `hue-shift` is unchanged. Its matrix is about as good as one that can be
predicted from these statistics. Adaptive levels are a candidate for a
labeling round. They are still one matrix plus per-channel levels, so they
could keep a clip-wide form for video.

## Caveats

- **This measures resemblance to DICAM, not quality.** Moving toward DICAM
  with adaptive levels also moves away from Dive+ (6.2 → 8.6).
- About 6 levels of RMSE remain between the best closed form (8.6) and each
  photo's own matrix (2.8). A stronger predictor might recover some of it.
- All the alternatives were compared on the same held-out folds, so the small
  differences between them (8.6–8.8) should not be used to pick one.
- The matrices in table 1 are fitted and scored on the same pixels, but with
  12 parameters against 30,000 pixels, overfitting is negligible.
- The adaptive levels use 13 correlated statistics; the individual weights
  are not interpretable.

## Provenance

Raw output and scripts: [`raw/06-dicam-matrix-fit/`](raw/06-dicam-matrix-fit/).
In `closed_form.txt`, `levels_stats` is today's row with adaptive levels, and
`rowpred_stats` is the row predicted from all statistics.
`closed_form_tables.txt` holds the fitted tables for the simpler models. The
photos and the cached DICAM pairs are not committed.
