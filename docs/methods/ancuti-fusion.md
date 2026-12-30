# ancuti-fusion

The classical color-balance-and-fusion method of Ancuti et al.: correct the
color, derive two differently enhanced versions of the photo, and blend them
pixel by pixel wherever each one looks better.

## What it does

1. **Red compensation.** Lift red in proportion to the local green, per
   pixel (channels in 0–1, α = 1):
   `Rc = R + α · (mean(G) − mean(R)) · (1 − R) · G`.
   The `(1 − R) · G` factor matters: dark shadows, whose red is only noise,
   are barely touched instead of being amplified into red speckle.

   ![Red after compensation against the pixel's green, for a pixel with each photo's average red. For the trunkfish it climbs from 2 to about 118 as green rises, and for the eagle ray from 2 to about 125. For the filefish it stays near 130.](figures/ancuti-fusion-lift.svg)

2. **White balance.** Gray-world illuminant estimate in linear RGB,
   excluding the top and bottom 5% of pixels.
3. **Two inputs.** A sharpened copy (unsharp mask, σ = 20) and a gamma-2
   copy, which darkens and reduces the washed-out look.
4. **Weight maps** for each input: Laplacian contrast + saturation +
   saliency.
5. **Multi-scale fusion.** Blend the inputs using a 5-level Laplacian
   pyramid of each input and a Gaussian pyramid of its normalized weight.

**Very red-starved.** Compensation and white balance (steps 1 and 2) do most of
the work here, taking the trunkfish photo from cyan to nearly gray. The weight
map shows where the sharpened copy counts for more. It is mostly mid-gray, so
the result is close to an even blend, and the gamma copy leaves it darker than
the white-balanced photo:

![The trunkfish photo as shot, white balanced to gray and olive, and sharpened.](figures/ancuti-fusion-trunkfish-inputs.jpg)
![Left to right: original, step 2 white balanced, step 3a sharpened.](figures/ancuti-fusion-inputs-labels.svg)
![The dark gamma copy, a mostly gray weight map that is brighter along edges, and the fused result.](figures/ancuti-fusion-trunkfish-fused.jpg)
![Left to right: step 3b gamma 2, step 4 weight (white favors 3a), step 5 fused.](figures/ancuti-fusion-fused-labels.svg)

**Plenty of red.** The filefish photo's channels already agree, so steps 1 and
2 barely change it. What the method adds is contrast and a darker overall look:

![The filefish photo as shot, white balanced with little change, and sharpened.](figures/ancuti-fusion-filefish-inputs.jpg)
![Left to right: original, step 2 white balanced, step 3a sharpened.](figures/ancuti-fusion-inputs-labels.svg)
![The dark gamma copy, the weight map, and the fused result, darker and with more contrast than the original.](figures/ancuti-fusion-filefish-fused.jpg)
![Left to right: step 3b gamma 2, step 4 weight (white favors 3a), step 5 fused.](figures/ancuti-fusion-fused-labels.svg)

**Open water.** Steps 1 and 2 again take the cast out of the whole frame, and
here that includes the water, which turns from blue to a flat gray-mauve while
the reef goes olive. The method has no notion of water that ought to stay blue:

![The eagle ray photo as shot, white balanced to an olive reef and gray-mauve water, and sharpened.](figures/ancuti-fusion-eagle-ray-inputs.jpg)
![Left to right: original, step 2 white balanced, step 3a sharpened.](figures/ancuti-fusion-inputs-labels.svg)
![The dark gamma copy, a weight map that is brightest on the near reef, and the fused result with a low-contrast olive reef and gray-mauve water.](figures/ancuti-fusion-eagle-ray-fused.jpg)
![Left to right: step 3b gamma 2, step 4 weight (white favors 3a), step 5 fused.](figures/ancuti-fusion-fused-labels.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

## Source

C. O. Ancuti, C. Ancuti, C. De Vleeschouwer and P. Bekaert, "Color Balance
and Fusion for Underwater Image Enhancement," *IEEE Transactions on Image
Processing* 27(1):379–393, 2018.
[doi:10.1109/TIP.2017.2759252](https://doi.org/10.1109/TIP.2017.2759252)

One deliberate departure: the paper's sharpened input adds a
histogram-equalized detail layer. On a flat region, histogram equalization
turns rounding noise into speckle, so open-water backgrounds came out noisy.
This implementation uses a plain unsharp mask, which leaves flat regions
unchanged.

## Code

[`ancuti_fusion` in `underwater_color/correct.py`](../../underwater_color/correct.py)
