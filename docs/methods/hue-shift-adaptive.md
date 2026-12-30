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

   From here on, both are given in 8-bit levels, so hue-shift's are 0 and 255.
   The black point usually sits a little above 0, which keeps some haze. The
   white point often sits above 255, so the brightest pixels clip and
   everything below them is lifted, mostly in red:

   ![Black and white points per channel against hue-shift's fixed 0 and 255. Black points mostly fall between 0 and 30, with blue also going below 0. White points mostly fall between 225 and 320 for red and 240 and 285 for green and blue. The trunkfish has the lowest black points in green and blue, and the eagle ray the highest.](figures/hue-shift-adaptive-levels.svg)

It is still one matrix and one set of levels per frame, with no spatial
filtering, so it should keep a clip-wide form for video like hue-shift's. That
has not been built.

Here are the same three frames as on the [hue-shift](hue-shift.md) page. The
photos compare hue-shift, this method, and DICAM's own output, which it was
fitted to imitate. The histograms show the frame after step 1, then the two
stretches of it.

**Very red-starved.** Black points of −5 for green and −22 for blue push the
darkest rock to black, and a red white point of 233 holds red back from the
top. All three versions end up close, with white sand and brown rock:

![The trunkfish three times. All have white sand and brown rock and are hard to tell apart.](figures/hue-shift-adaptive-trunkfish.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 7 to 233, green −5 to 244, blue −22 to 249. Against hue-shift's stretch, the adaptive one stops red short of 255 and piles some dark blue at 0.](figures/hue-shift-adaptive-trunkfish-steps.svg)

**Plenty of red.** Here it overshoots. White points above 270 make the frame
brighter than DICAM does (mean level 129, against DICAM's 119 and hue-shift's
115), and the pale background blows out: 11.5% of blue pixels clip to 255,
against 0.3% with hue-shift:

![The filefish three times, with an orange body in all of them. The adaptive version is the brightest, with a whiter background.](figures/hue-shift-adaptive-filefish.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 22 to 277, green 14 to 271, blue 3 to 273. The adaptive stretch has a tall spike at 255 in the three channels.](figures/hue-shift-adaptive-filefish-steps.svg)

**Open water.** This is where it differs most from hue-shift. Black points of
36 for green and 32 for blue keep the haze, so the water is a lighter blue
instead of navy. DICAM goes much further and turns the reef and the ray
warm. That is a miss in the predicted levels, not in the matrix: with the best
levels for this photo (red 53 to 318), the same matrix lands within 2.6 RMSE of
DICAM, against 33 here:

![The eagle ray three times. hue-shift gives deep navy water, the adaptive version a lighter blue, and DICAM a pale blue with a warm, neutral reef.](figures/hue-shift-adaptive-eagle-ray.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 17 to 245, green 36 to 245, blue 32 to 253. After the adaptive stretch no channel reaches down to 0.](figures/hue-shift-adaptive-eagle-ray-steps.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running the prototype on the full-size
photos, with [`figures/draw.py`](figures/draw.py). DICAM's output is shown at
its working size, 1024 px.*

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
- The predicted levels can miss badly, as they do on the eagle ray. The matrix
  is not what holds it back: with ideal levels for each photo, hue-shift's red
  row is 3.8 RMSE from DICAM, and the photo's own best row 3.4.
- White points above 255 clip highlights, as the filefish shows.
- It was fitted to photos shrunk to 1024 px. On these three, measuring at full
  size instead moves the levels by at most 10.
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

Not in the library, so no menu offers it. The prototype that draws this page
is `enhance` in
[`figures/hue_shift_adaptive.py`](figures/hue_shift_adaptive.py); the fit is
the `levels_stats` model in
[`closed_form.py`](../experiments/raw/06-dicam-matrix-fit/closed_form.py).
