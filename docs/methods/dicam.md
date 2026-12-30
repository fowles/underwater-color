# dicam

The one learned method: the DICAM convolutional network, with its published
weights.

## What it does

The network processes each color channel separately with Inception-style
multi-scale convolution blocks, reweights their features with channel-wise
attention, then merges and reduces them back to RGB. It never downsamples,
so memory grows with image size. This library therefore:

1. shrinks the photo so its long side is at most 1024 px (`WORK_LONGEST`);
2. runs DICAM on that;
3. compares DICAM's output with its input, scales that color change up to full
   resolution, and applies it to the original photo. Where DICAM darkens a
   channel, the original is multiplied. Where it brightens one, the difference
   is added.

Brightening is added because underwater red is often close to zero. Reaching
DICAM's red by multiplying would take a gain of about 60× on the trunkfish
photo below, and that would mostly amplify noise. The added color is blurry,
since it comes from the small image, so it is scaled by how bright each pixel
is compared with its surroundings. The result has DICAM's color and the
original's detail.

![The average change per channel. The trunkfish photo gains about 115 levels of red and loses about 15 of blue. The filefish photo loses 10 to 14 levels in every channel and gains almost nothing. The eagle ray photo gains about 95 levels of red and loses about 29 of blue.](figures/dicam-changes.svg)

**Very red-starved.** Nearly all of the correction is added red. The full-size
result matches DICAM's color, and its close-up is sharper than the small image
DICAM produced:

![The trunkfish photo at DICAM's working size, DICAM's output with white sand and brown rock, and the red that is added.](figures/dicam-trunkfish-steps.jpg)
![Left to right: step 1 shrunk photo, step 2 DICAM's output, step 3 color to add.](figures/dicam-steps-labels.svg)
![The full-size trunkfish result with white sand and brown rock; a soft close-up of DICAM's output; and the same close-up of the result with fine detail.](figures/dicam-trunkfish-closeup.jpg)
![Left to right: result, close-up of DICAM's output, close-up of the result.](figures/dicam-closeup-labels.svg)

**Plenty of red.** DICAM only darkens this photo a little, so there is almost no
color to add and the map is black:

![The filefish photo at DICAM's working size, DICAM's slightly darker output, and an almost entirely black map of color to add.](figures/dicam-filefish-steps.jpg)
![Left to right: step 1 shrunk photo, step 2 DICAM's output, step 3 color to add.](figures/dicam-steps-labels.svg)
![The full-size filefish result, a soft close-up of DICAM's own output, and the same close-up of the result with fine detail.](figures/dicam-filefish-closeup.jpg)
![Left to right: result, close-up of DICAM's output, close-up of the result.](figures/dicam-closeup-labels.svg)

**Open water.** DICAM adds red by place. The reef and the ray get a lot and
turn neutral, while the open water gets little and stays blue. It also takes
away more blue here than from the trunkfish:

![The eagle ray photo at DICAM's working size, DICAM's output with a neutral reef against blue water, and a map of added red that is bright on the reef and dark over the water.](figures/dicam-eagle-ray-steps.jpg)
![Left to right: step 1 shrunk photo, step 2 DICAM's output, step 3 color to add.](figures/dicam-steps-labels.svg)
![The full-size eagle ray result, a soft close-up of the ray in DICAM's output, and the same close-up of the result with crisp spots.](figures/dicam-eagle-ray-closeup.jpg)
![Left to right: result, close-up of DICAM's output, close-up of the result.](figures/dicam-closeup-labels.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*


**On the web page** the network runs through onnxruntime-web at 512 px
instead of 1024, because the browser cannot allocate enough memory for
more. The page marks it "approximate": it differs from the library's
output by about 1.4 levels on average (7 at the 99th percentile).

## Source

H. Farhadi Tolie, J. Ren and E. Elyan, "DICAM: Deep Inception and
Channel-wise Attention Modules for underwater image enhancement,"
*Neurocomputing* 584:127585, 2024.
[doi:10.1016/j.neucom.2024.127585](https://doi.org/10.1016/j.neucom.2024.127585)

The network code is vendored, and the checkpoint downloaded, from the
authors' MIT-licensed repository,
[hfarhaditolie/DICAM](https://github.com/hfarhaditolie/DICAM) (commit
`c0dba84`). That checkpoint was trained on UIEB: C. Li et al., "An
Underwater Image Enhancement Benchmark Dataset and Beyond," *IEEE
Transactions on Image Processing* 29:4376–4389, 2020,
[doi:10.1109/TIP.2019.2955241](https://doi.org/10.1109/TIP.2019.2955241).

## Code

[`underwater_color/dicam.py`](../../underwater_color/dicam.py) and the
vendored network in
[`underwater_color/vendor/dicam/`](../../underwater_color/vendor/dicam/).
Needs the `[dicam]` extra and a one-off `underwater-color init`.
