# 06 · Fitting `hue-shift` to raw DICAM

*2026-12-30.*

## Question

[`hue-shift`](../methods/hue-shift.md) was fitted to the Dive+ app
([03](03-hue-shift-fit.md)). Does [DICAM](../methods/dicam.md) contain a
better color matrix, and can a closed form predict it?

## Data

Sections 1–3 use 546 photos: up to 8 un-culled stills from each of 69 dives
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

**3. With the levels out of the way, today's matrix is already close.** Each
photo is given its own ideal levels, so what is left is the red row's error
(`matrix_only.py`; predicted rows are held out by dive):

| red row, with ideal levels | all channels | red channel | red channel, mean red 60–100 |
| --- | ---: | ---: | ---: |
| today's | 3.8 | 4.7 | 6.3 |
| new, by mean red | 3.6 | 4.0 | 4.3 |
| new, by all statistics | 3.6 | 3.9 | 4.4 |
| the photo's own | 3.4 | 3.4 | 3.9 |

A new row is a real but small improvement, and only on photos with mean red
above 30. Below that, today's row is as good as any predicted one.

**4. A second round predicts the levels much better.** Sections 1–3 showed
that the levels were the weak part, so round 2 took the new red row by mean red
and searched for a better predictor. **14 dives were locked away first**, and
used neither to fit nor to choose. Searching on the 546 photos (cross-validated
over the other 55 dives, `round2.py`):

| red row | levels predicted from | by | median RMSE | p90 |
| --- | --- | --- | ---: | ---: |
| today's | none (`hue-shift`) | — | 16.2 | 30.3 |
| today's | 12 statistics | linear, as in section 2 | 9.0 | 16.7 |
| new | 12 statistics | linear | 7.6 | 15.1 |
| new | 12 statistics | network, 32 hidden | 6.7 | 12.5 |
| new | 28 percentiles | network, 32 hidden | 5.4 | 10.4 |
| new | 46 statistics | network, 32 hidden | 5.3 | 9.7 |

Setting each channel's mean and spread instead of its percentile levels was
worse with a linear fit (8.8 against 7.6) and no better with a network.

DICAM was then run on more photos, up to about 32 per dive and 1,940 in all.
More data gave little: a quarter, half and all of it gave 5.5, 5.3 and 5.2.
The 28-percentile network was chosen; 64 hidden units (5.1) or 46 statistics
(5.0) gained too little to justify.

**Result on the 399 photos of the locked dives**, scored once (`locked.py`):

| | median RMSE | p90 |
| --- | ---: | ---: |
| `hue-shift` | 15.5 | 32.3 |
| section 2's adaptive levels | 8.8 | 17.4 |
| **round 2** | **5.3** | **9.4** |
| ideal levels for each photo | 3.4 | 5.3 |

Bootstrapped over the 14 dives, the change in median is −12.5 to −8.5 against
`hue-shift`. Round 2 is closer to DICAM than `hue-shift` on 96% of photos.

**5. Highlights should roll off, not clip.** Round 2 clipped 1.5% of values to
255, where DICAM almost never does. On held-out photos of the search dives
(600 at random, `clip.py`), bending levels above 225 toward 255 cut that to
0.01% and moved the median from 5.16 to 5.00. Capping the white point at 270
instead raised it to 7.61.

**6. The new red row alone is a better `hue-shift`.** Keep the 0–255 stretch and
change only the red row, to the one round 2 uses, fitted to the 1,541 photos
outside the locked dives and rounded to three decimals (`mixcheck.py`,
`nums.py`). Dive+ corrections played no part in that fit:

| | old row: median / p90 | new row: median / p90 | new row closer |
| --- | ---: | ---: | ---: |
| to DICAM, 399 photos of the locked dives | 15.5 / 32.2 | 15.5 / 31.8 | 51% |
| **to Dive+, all 523 photos with a correction** | **6.0 / 18.1** | **4.9 / 17.9** | **77%** |
| to Dive+, the 92 of those in the locked dives | 7.0 / 15.7 | 6.3 / 15.4 | 71% |

Bootstrapped over the 28 dives with a Dive+ correction, the change in median is
−1.3 to −0.7. The gain is largest above mean red 60 (5.8 to 4.3 for 60–100),
where the old angle table had been extended by hand. The two versions differ by
a median of 2.0 levels and are hard to tell apart by eye. So DICAM and Dive+
largely agree on how to rebuild red, and disagree about the stretch.

**7. In a blinded comparison, the adaptive levels did not win.** The author
compared `hue-shift` with round 2 plus the roll-off, side by side and unnamed,
on 20 photos from 20 dive sites (`blind.py`, `blindpage.py`, `blind.txt`). Both had
the clarity pass, both were rendered from the full-size photo, and the levels
came from a fit that never saw the photo's dive. Photos the author had already
seen labeled were left out. Ten photos were at least 40% open water, and ten
were drawn at random from the rest:

| | adaptive | `hue-shift` | no preference |
| --- | ---: | ---: | ---: |
| open water | 6 | 2 | 2 |
| other | 2 | 4 | 4 |
| **all** | **8** | **6** | **6** |

The rule set beforehand was that adaptive needed about three quarters of the
pairs with a preference. It got 8 of 14 (one-sided sign test p = 0.40). The
lean toward it in open water (p = 0.14) is a hint, not a result.

## Decision

`hue-shift` takes the new red row (section 6), and so do the clarity variants
built on it. Everywhere above, "today's" row and `hue-shift` mean the angle
table it replaced.

The adaptive levels are not adopted (section 7). Using them only in open water
was not pursued: it would need a second comparison, and a rule for detecting
open water. The prototype and its fitted numbers are kept as
`hue_shift_adaptive.py` and `.json` in the raw files.

## Caveats

- **This measures resemblance to DICAM, not quality.** Moving toward DICAM
  with adaptive levels also moves away from Dive+ (6.2 → 8.6).
- **No label says whether DICAM is a better target than Dive+.** Every
  existing `dicam` vote ([04](04-scorer-and-removal.md),
  [05](05-label-round-2.md)) judged output from before the 2026-12-30 fix to
  `dicam.transfer()`, so none of them counts for or against it.
- The roll-off was chosen after the locked dives were scored, and on the
  search dives only, so the locked result does not include it.
- The Dive+ pairs in section 6 include photos whose DICAM output helped fit the
  row, and some that the old angle table was itself fitted to. The second
  favors the old row.
- All the alternatives were compared on the same held-out folds, so the small
  differences between them (8.6–8.8) should not be used to pick one.
- The matrices in table 1 are fitted and scored on the same pixels, but with
  12 parameters against 30,000 pixels, overfitting is negligible.
- Section 2's row of the locked table was fitted to some of the locked photos,
  which if anything flatters it.
- The locked dives are from the same library as the rest: same photographers,
  cameras and often the same sites.

- Section 7 is one rater, 20 photos, and that rater had already seen the two
  looks compared by name on other photos.

## Provenance

Raw output and scripts: [`raw/06-dicam-matrix-fit/`](raw/06-dicam-matrix-fit/).
In `closed_form.txt`, `levels_stats` is today's row with adaptive levels, and
`rowpred_stats` is the row predicted from all statistics.
`closed_form_tables.txt` holds the fitted tables for the simpler models. The
photos and the cached DICAM pairs are not committed. `round2_search.txt` holds
every round-2 candidate.
