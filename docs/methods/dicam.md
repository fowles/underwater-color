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
3. takes the per-pixel ratio of DICAM's output to its input, which is
   smooth, scales that ratio map back up to full resolution, and multiplies
   it into the original.

The result keeps the original's full-resolution detail. It also has DICAM's
color, unless a channel is so dark that it needs more than 10× (`RATIO_CLIP`).
The cap is there because a ratio over a value near zero is mostly noise.

![The median multiplier per channel. For the filefish, all three are near 0.9×. For the trunkfish, green and blue are near 1× and red sits at the 10× limit.](figures/dicam-ratios.svg)

**Plenty of red.** The filefish photo shows the method working as intended. The
ratio is close to 1× everywhere, the result matches DICAM's own output, and
the close-up is sharper than the small image DICAM produced:

![The filefish photo at DICAM's working size, DICAM's output with a little more contrast, and a ratio map that is close to mid-gray.](figures/dicam-filefish-steps.jpg)
![Left to right: step 1 shrunk photo, step 2 DICAM's output, step 3 ratio (gray is 1×).](figures/dicam-steps-labels.svg)
![The full-size filefish result, a soft close-up of DICAM's own output, and the same close-up of the result with fine detail.](figures/dicam-filefish-closeup.jpg)
![Left to right: result, close-up of DICAM's output, close-up of the result.](figures/dicam-closeup-labels.svg)

**Very red-starved.** The trunkfish photo shows the limit. DICAM itself
corrects it well (step 2), but that takes about 60× on red for a typical pixel.
The cap stops it at 10×, so the full-size result stays cyan:

![The trunkfish photo at DICAM's working size, DICAM's output with white sand and brown rock, and a ratio map that is red all over.](figures/dicam-trunkfish-steps.jpg)
![Left to right: step 1 shrunk photo, step 2 DICAM's output, step 3 ratio (gray is 1×).](figures/dicam-steps-labels.svg)
![The full-size trunkfish result, still cyan; a soft close-up of DICAM's neutral output; and a sharp but cyan close-up of the result.](figures/dicam-trunkfish-closeup.jpg)
![Left to right: result, close-up of DICAM's output, close-up of the result.](figures/dicam-closeup-labels.svg)

*Photos: trunkfish by Matthew Kulukundis, filefish by Delia Kulukundis. The
figures are made by running this library on the full-size photos, with
[`figures/draw.py`](figures/draw.py).*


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
