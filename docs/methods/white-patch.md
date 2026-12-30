# white-patch

The other textbook white balance: assume the brightest thing in the frame is
white, and gain each channel until it is. It is here as a classical baseline
to compare against, not as a recommendation.

## What it does

1. Decode the sRGB values to linear light.
2. For each of R, G and B separately, find the 99th percentile value
   (`WHITE_PATCH_PCT`). Using a percentile rather than the maximum keeps a
   few hot pixels from setting the white point.
3. Divide that channel by its 99th percentile, clip, and re-encode to sRGB.

The gains are applied in linear light because the model is about light. The
99th percentile maps to white either way, but sRGB's curve is not a pure
power law, so scaling the encoded values distorts every other level. On a
strong blue-green scene that leaves red about 12% short.

It is a pure per-channel gain: black stays black. Unlike `channel-stretch`,
it does not move the low end, so a hazy frame keeps its haze. There is no
gain cap. A red channel whose 99th percentile is only a few levels above zero
gets a very large gain, and it amplifies that channel's noise into speckle.
When nothing in the frame is actually white, as with a blue-water background
and no bright subject, the result is pushed toward whatever the brightest
region happens to be.

![Each channel's 99th percentile in linear light, with a dashed line at white. For the trunkfish, red is close to 0 and needs 412×, green 1.64×, blue 1×. For the filefish, all three need between 1.04× and 1.10×. For the eagle ray, red needs 272×, green 1.97×, blue 1.13×.](figures/white-patch-gains.svg)

**Very red-starved.** Even the brightest red in the trunkfish photo is close
to black, so white-patch gives it 412×. The sand comes out white, but the rock
goes green, the shadows go red, and the close-up is mostly amplified noise:

![The trunkfish photo, then the white-patch result with white sand, green rock, and red shadows, then a close-up of dark rock covered in red speckle.](figures/white-patch-trunkfish.jpg)
![Left to right: original, white-patch, close-up of the result.](figures/white-patch-labels.svg)

**Plenty of red.** The filefish photo has bright sand behind the fish, which
is just what the method assumes. All three gains are at most 1.1×, so the
photo gets slightly brighter and little else changes:

![The filefish photo, a slightly brighter white-patch result, and a clean close-up.](figures/white-patch-filefish.jpg)
![Left to right: original, white-patch, close-up of the result.](figures/white-patch-labels.svg)

**Open water.** Nothing in this frame is white and lit without a cast, so there
is no good reference. Red gets 272×, green nearly doubles, and the photo
washes out to pale cyan, with lilac bands where the water's red noise is
amplified:

![The eagle ray photo, then the pale cyan white-patch result with lilac bands across the water, then a close-up of the blocky water.](figures/white-patch-eagle-ray.jpg)
![Left to right: original, white-patch, close-up of the result.](figures/white-patch-labels.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

It is photo-only and never in `DEFAULT_VARIANTS`. When photogen used it, it
was approved in 15% of the photos where it was shown (0% on noise-prone
frames) across 141 consensus labels, and it was never the only approved
variant on any photo. It was removed on that evidence and later restored as
an opt-in comparison. Those labels judged the earlier version, which balanced the
sRGB-encoded values; the linear-light version here has not been relabeled.

## Source

E. H. Land and J. J. McCann, "Lightness and Retinex Theory," *Journal of the
Optical Society of America* 61(1):1–11, 1971.
[doi:10.1364/JOSA.61.000001](https://doi.org/10.1364/JOSA.61.000001)

In Retinex, each of the three cone systems computes lightness from ratios
of light across the scene, and the area with the highest lightness in each
waveband is the reference white. This "max-RGB" white patch is the
simplified global form of that idea: it skips the spatial ratio paths and
normalizes each linear channel to its brightest value, which comes to the
same thing when the brightest area sets the white point. The percentile in
place of the maximum is specific to this library.

## Code

[`white_patch` in `underwater_color/correct.py`](../../underwater_color/correct.py)
