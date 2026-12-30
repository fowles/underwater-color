# hue-shift

One global 3×3 color matrix followed by a stretch. It changes each pixel on
its own, with no spatial filtering, so it is fast and has a clip-wide closed
form for video.

## What it does

1. **Rebuild red.** Replace red with `R' = clip(a·R + b·G + c·B)`, leaving
   green and blue untouched. `(a, b, c)` is the red row of a hue rotation by
   angle `h`: the chroma plane of
   [YIQ](https://en.wikipedia.org/wiki/YIQ) (luma weights 0.299 / 0.587 /
   0.114 from [ITU-R BT.601](https://www.itu.int/rec/R-REC-BT.601)) rotated
   by `h`, with luma held fixed:

       a = 0.299 + 0.701·cos h + 0.168·sin h
       b = 0.587 − 0.587·cos h + 0.330·sin h
       c = 0.114 − 0.114·cos h − 0.497·sin h

   At `h = 0` this is the identity. At large `h`, green feeds red and blue is
   subtracted.

   ![Left: a hue circle with an arrow marking the hues that feed red. It points near red at h = 0° and swings round to between yellow and green at h = 90°, away from blue. Right: the weights a, b, and c against h. The red weight falls, the green weight rises from 0 to about 0.9, and the blue weight goes negative.](figures/hue-shift-rotation.svg)

2. **Pick the angle from the photo.** `h` is interpolated from the frame's
   mean red (`HUE_SHIFT_MEAN_RED` → `HUE_SHIFT_ANGLES`): about 90° for a
   red-starved frame, down to about 20° for one that already has red.

   ![The rotation angle against the frame's mean red: 92° at 0, a plateau near 77° from 15 to 55, then a fall to 20° at 140 and above. The three example photos below are marked: trunkfish and eagle ray at 91°, filefish at 29°.](figures/hue-shift-angle.svg)

3. **Stretch.** Map each channel's 0.4th / 99.9th percentile (measured after
   step 1) to 0 / 255.

Here are two frames from opposite ends of the table, and one of a reef fading
into open water. In each set, the photos and histograms run left to right: as shot, after step 1, and after step 3. The
dial shows the frame's own angle.

**Very red-starved.** This frame has almost no red (mean 2 of 255), so `h` is
91° and the new red is mostly green. Step 1 gives red a real spread of levels
to work with, and the stretch turns that into neutral sand and warm rock:

![A smooth trunkfish over rock and sand, three times: as shot, everything is cyan; after red is rebuilt, a softer blue; after the stretch, white sand and brown rock.](figures/hue-shift-trunkfish-stages.jpg)
![The dial's arrow has swung 91°, from red to between yellow and green. R′ = 0.46·R + 0.92·G − 0.38·B. Red starts squeezed against 0, spreads to about 100 when rebuilt, and fills the full range after the stretch.](figures/hue-shift-trunkfish-steps.svg)

**Plenty of red.** Here red already matches green and blue (mean 129), so `h`
is only 29° and the new red is nearly the old one. Step 1 changes little, and
the stretch adds some contrast:

![An orange filefish among soft corals, three times. The first two look almost the same; the third has deeper orange and more contrast.](figures/hue-shift-filefish-stages.jpg)
![The dial's arrow has moved only 29° and still points near red. R′ = 0.99·R + 0.23·G − 0.23·B. All three channels cover nearly the full range from the start.](figures/hue-shift-filefish-steps.svg)

**Open water.** This frame has as little red as the trunkfish's, so it gets the
same 91°. The ray and the nearest coral come out close to neutral, but the
water stays blue, and so does the reef behind it. One matrix for the whole
frame cannot undo the extra blue that distance adds:

![A spotted eagle ray over a reef that fades into blue water, three times: as shot, all cyan and blue; after red is rebuilt, a paler blue; after the stretch, a black and white ray against deep blue.](figures/hue-shift-eagle-ray-stages.jpg)
![The dial's arrow has swung 91°. R′ = 0.45·R + 0.93·G − 0.38·B. Red starts squeezed against 0, spreads out when rebuilt, and is stretched to the full range, but most of its pixels stay dark while most of blue's stay bright.](figures/hue-shift-eagle-ray-steps.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

Red is *synthesised* from green and blue rather than amplified, so unlike
[channel-stretch](channel-stretch.md) it needs no gain cap and stays much
cleaner on red-starved frames.

## Source

The hue-rotation matrix is the standard YIQ construction above. The angle
table and stretch percentiles are this library's own: they were fitted to 100
hand-corrected original→corrected pairs, which a free linear fit showed to be
one global matrix plus offset. On those pairs this form reaches a median RMSE
of 5.2, and 4.2 on 60 further held-out pairs. A pure per-channel stretch
scores 23–30. The fit, with its raw output and caveats, is
[experiment 03](../experiments/03-hue-shift-fit.md).

## Code

[`hue_shift` / `hue_shift_params` in `underwater_color/correct.py`](../../underwater_color/correct.py);
the video form is `hue_shift_filter` in [`video.py`](../../underwater_color/video.py).
