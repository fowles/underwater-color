# channel-stretch

A per-channel percentile contrast stretch: the simplest correction here, and
the baseline the others are measured against.

## What it does

1. For each of R, G and B separately, find the 0.5th and 99.5th percentile
   values (`LOW_PCT`, `HIGH_PCT`).
2. Map that range linearly onto 0–255, clipping anything outside it.

The per-channel gain is `255 / (high - low)`, capped at `MAX_CHANNEL_GAIN`
(6.0). Underwater, red is often almost gone: a red channel that spans only a
handful of the 256 levels has no signal left to recover. That narrow span is
sensor and compression noise, so stretching it to full range would turn
±1 level of noise into heavy red speckle. The cap stops this, at the cost of
leaving very red-starved photos still somewhat blue.

![Gain against the levels a channel spans. The gain rises as the span shrinks, then stays flat at 6× below about 43 levels. The trunkfish's and the eagle ray's red sit on the flat part, and the filefish's red is at 1.2×.](figures/channel-stretch-gain.svg)

**Very red-starved.** The trunkfish's red spans only 11 levels, so filling the
range would take 23×. The cap holds it to 6×, and red still covers only
about the bottom quarter. The photo gains contrast but stays cyan:

![The trunkfish photo as shot and after channel-stretch: more contrast, but still cyan.](figures/channel-stretch-trunkfish.jpg)
![Channel histograms before and after. Green and blue fill the range; red still covers only the bottom quarter.](figures/channel-stretch-trunkfish-steps.svg)

Here is why the cap exists, in a close-up of the dark rock on the left. Without
it, red's noise turns into speckle:

![A close-up of dark rock three times. The original and the capped result are smooth; the uncapped result is covered in red speckle.](figures/channel-stretch-cap.jpg)
![Left to right: original, with the cap, without it.](figures/channel-stretch-cap-labels.svg)

**Plenty of red.** All three of the filefish's channels are already wide, so
each needs only about 1.2×. The cap never comes into it, and the result is a
clean increase in contrast:

![The filefish photo as shot and after channel-stretch, with deeper blacks and richer orange.](figures/channel-stretch-filefish.jpg)
![Channel histograms before and after. All three channels start wide and end up filling the range.](figures/channel-stretch-filefish-steps.svg)

**Open water.** The eagle ray photo's red spans only 19 levels, so it hits the
cap too and ends up covering less than half the range. The haze lifts and the
ray stands out, but the frame keeps its blue-green cast:

![The eagle ray photo as shot and after channel-stretch: much more contrast, but still blue-green.](figures/channel-stretch-eagle-ray.jpg)
![Channel histograms before and after. Green and blue fill the range; red covers a little under half of it, with most pixels still near 0.](figures/channel-stretch-eagle-ray-steps.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

It has a clip-wide closed form (ffmpeg `colorlevels`), so it is one of the
two methods offered for video.

## Source

Percentile contrast stretching is a standard intensity transformation. See
R. C. Gonzalez and R. E. Woods, *Digital Image Processing*, 4th ed.,
Pearson, 2018, §3.2 ("Contrast Stretching", p. 143). Running it on each
channel independently turns it into a crude white balance. The gain cap is
specific to this library.

## Code

[`channel_stretch` / `channel_gains` in `underwater_color/correct.py`](../../underwater_color/correct.py)
