# hue-shift-adaptive

**Proposed, not implemented.** [hue-shift](hue-shift.md) with the same matrix,
but a stretch that adapts to the photo instead of always filling the full
range. No one has labeled its results yet.

## What it does

1. **Rebuild red**, exactly as [hue-shift](hue-shift.md) does: `h` from the
   frame's mean red, then `R' = clip(a·R + b·G + c·B)`.

2. **Measure the photo.** Twelve numbers from the original frame, before
   step 1, each divided by 255: every channel's 0.4th, 50th and 99.9th
   percentile, and its mean.

3. **Predict six output levels**, a black point and a white point for each
   channel. Each is a constant plus a weighted sum of the twelve numbers
   (weights [below](#weights)).

4. **Stretch to those levels.** With `lo` and `hi` a channel's 0.4th / 99.9th
   percentile after step 1, as in hue-shift:

       out = clip(255 · (black + (white − black) · (v − lo) / (hi − lo)))

   Black = 0 and white = 1 would give hue-shift exactly.

What the levels do in practice, over the 546 photos it was fitted to
(in 8-bit levels, where hue-shift always uses 0 and 255):

| channel | black point: p10 / median / p90 | white point: p10 / median / p90 |
| --- | ---: | ---: |
| red | 3 / 9 / 19 | 226 / 278 / 322 |
| green | −1 / 11 / 29 | 237 / 261 / 281 |
| blue | −12 / 4 / 26 | 245 / 266 / 284 |

- **A black point above 0 keeps some haze.** Open water stays lighter where
  hue-shift would push it to deep navy.
- **A white point above 255 brightens.** The brightest pixels clip and
  everything below them is lifted, mostly in red.

It is still one matrix and one set of levels per frame, with no spatial
filtering, so it should keep a clip-wide form for video like hue-shift's. That
has not been built.

## Weights

Fitted to all 546 photos. Rows are the outputs, columns the inputs.

| | constant | 0.4% R | 0.4% G | 0.4% B | 50% R | 50% G | 50% B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| black R | −0.013 | 0.643 | 0.130 | −0.016 | 0.020 | −0.053 | 0.037 |
| black G | 0.038 | 0.067 | 0.336 | 0.176 | 0.016 | −0.141 | 0.043 |
| black B | −0.004 | −0.011 | 0.222 | 0.408 | −0.089 | −0.108 | −0.043 |
| white R | 0.850 | 0.136 | −0.142 | 0.006 | −0.431 | −0.224 | −0.013 |
| white G | 0.976 | 0.209 | 0.075 | −0.019 | −0.024 | −0.151 | −0.068 |
| white B | 0.958 | −0.143 | 0.009 | 0.103 | −0.060 | −0.055 | −0.119 |

| | 99.9% R | 99.9% G | 99.9% B | mean R | mean G | mean B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| black R | −0.001 | 0.012 | 0.046 | −0.078 | −0.079 | 0.035 |
| black G | 0.021 | 0.020 | 0.033 | 0.017 | −0.186 | −0.017 |
| black B | 0.085 | 0.010 | 0.020 | 0.039 | −0.098 | −0.065 |
| white R | 0.580 | 0.162 | 0.070 | −0.309 | −0.188 | 0.015 |
| white G | 0.097 | 0.185 | 0.070 | −0.061 | −0.183 | −0.105 |
| white B | 0.095 | 0.114 | 0.102 | 0.047 | −0.054 | −0.140 |

The inputs are strongly correlated, so a single weight means little by itself.

## Known limits

- It aims to match DICAM, and nothing yet shows that people prefer that.
- It inherits hue-shift's matrix, so very red-starved photos can stay bluer
  than DICAM makes them.
- It does not always follow DICAM: some frames come out greener, or darker and
  more orange.
- Twelve inputs for six outputs is probably more than it needs. A smaller set
  has not been tried.

## Source

Original to this library. The levels were fitted to the output of
[DICAM](dicam.md)'s network on photos shrunk to 1024 px. On dives left out of
the fit, its median RMSE from DICAM is 8.8, against 16.1 for hue-shift and 2.8
for a matrix fitted to each photo. Refitting the matrix as well gained almost
nothing (8.6). The full comparison is
[experiment 06](../experiments/06-dicam-matrix-fit.md).

## Code

None in the library yet. The experiment's version is the `levels_stats` model
in [`closed_form.py`](../experiments/raw/06-dicam-matrix-fit/closed_form.py).
