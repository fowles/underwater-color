# hue-shift

One global 3×3 color matrix followed by a stretch. It changes each pixel on
its own, with no spatial filtering, so it is fast and has a clip-wide closed
form for video.

## What it does

1. **Rebuild red.** Replace red with `R' = clip(a·R + b·G + c·B)`, leaving
   green and blue untouched. The weights are interpolated from the frame's
   mean red (`HUE_SHIFT_MEAN_RED` → `HUE_SHIFT_ROWS`). In a red-starved frame,
   green feeds red and blue is subtracted. A frame that already has red keeps
   nearly all of its own. The weights always sum to 1, so gray stays gray.

   ![The three weights against the frame's mean red. At 0, red's weight is 0.36, green's 1.15 and blue's −0.51. By 140, red's has risen to 0.95 and the other two are close to 0. The three example photos below are marked: trunkfish and eagle ray at 2, filefish at 129.](figures/hue-shift-mix.svg)

2. **Stretch.** Map each channel's 0.4th / 99.9th percentile (measured after
   step 1) to 0 / 255.

Here are two frames from opposite ends of the chart, and one of a reef fading
into open water. In each set, the photos and histograms run left to right: as
shot, after step 1, and after step 2. The formula is the frame's own.

**Very red-starved.** This frame has almost no red (mean 2 of 255), so the new
red is mostly green, less half of blue. Step 1 gives red a real spread of
levels to work with, and the stretch turns that into neutral sand and warm
rock:

![A smooth trunkfish over rock and sand, three times: as shot, everything is cyan; after red is rebuilt, a softer blue; after the stretch, white sand and brown rock.](figures/hue-shift-trunkfish-stages.jpg)
![R′ = 0.41·R + 1.09·G − 0.50·B. Red starts squeezed against 0, spreads to about 100 when rebuilt, and fills the full range after the stretch.](figures/hue-shift-trunkfish-steps.svg)

**Plenty of red.** Here red already matches green and blue (mean 129), so the
new red is nearly the old one. Step 1 changes little, and the stretch adds some
contrast:

![An orange filefish among soft corals, three times. The first two look almost the same; the third has deeper orange and more contrast.](figures/hue-shift-filefish-stages.jpg)
![R′ = 0.92·R + 0.09·G − 0.01·B. All three channels cover nearly the full range from the start.](figures/hue-shift-filefish-steps.svg)

**Open water.** This frame has as little red as the trunkfish's, so it gets
nearly the same weights. The ray and the nearest coral come out close to
neutral, but the water stays blue, and so does the reef behind it. One matrix
for the whole frame cannot undo the extra blue that distance adds:

![A spotted eagle ray over a reef that fades into blue water, three times: as shot, all cyan and blue; after red is rebuilt, a paler blue; after the stretch, a black and white ray against deep blue.](figures/hue-shift-eagle-ray-stages.jpg)
![R′ = 0.40·R + 1.10·G − 0.50·B. Red starts squeezed against 0, spreads out when rebuilt, and is stretched to the full range, but most of its pixels stay dark while most of blue's stay bright.](figures/hue-shift-eagle-ray-steps.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

Red is *synthesised* from green and blue rather than amplified, so unlike
[channel-stretch](channel-stretch.md) it needs no gain cap and stays much
cleaner on red-starved frames.

## Source

Original to this library. The form came from the Dive+ app: a free linear fit
to 100 of its corrections showed one global matrix plus offset, with red
rebuilt from green and blue. The stretch percentiles were fitted to those pairs
([experiment 03](../experiments/03-hue-shift-fit.md)).

The weights were fitted to [DICAM](dicam.md)'s own output on 1,541 photos
([experiment 06](../experiments/06-dicam-matrix-fit.md)). On 523 photos with a
Dive+ correction, which the fit never used, the result is a median RMSE of 4.9
from Dive+. Until 2026-12-30 the weights came from a hue-rotation matrix whose
angle was fitted to Dive+ itself; that scored 6.0 on the same photos.

## Code

[`hue_shift` / `hue_shift_params` in `underwater_color/correct.py`](../../underwater_color/correct.py);
the video form is `hue_shift_filter` in [`video.py`](../../underwater_color/video.py).
