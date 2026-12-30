# hue-shift-adaptive

**Proposed, not in the library.** [hue-shift](hue-shift.md) refitted to imitate
[DICAM](dicam.md): a slightly different red mix, and a stretch whose black and
white points depend on the photo. On dives it never saw, it lands three times
closer to DICAM than hue-shift does. No one has labeled its results yet.

## What it does

1. **Rebuild red** as hue-shift does, `R' = clip(a·R + b·G + c·B)`, with new
   weights looked up from the frame's mean red. They always sum to 1, so gray
   stays gray. Very red-starved frames take a little more from green than
   hue-shift; frames with more red take less, and subtract less blue:

   ![The weights a, b and c against mean red, for both methods. At mean red 0 the new green weight is 1.15 against hue-shift's 0.94. From about 15 up the new green and blue weights are closer to zero than hue-shift's, and both reach about 0 at 140.](figures/hue-shift-adaptive-mix.svg)

2. **Measure the photo.** Seven percentiles (0.4, 5, 25, 50, 75, 95 and 99.9)
   of each original channel and of the rebuilt red: 28 numbers.

3. **Pick six levels** from them, a black point and a white point for each
   channel. A small neural network does this: 28 inputs, one hidden layer of
   32, six outputs. It sees only the 28 numbers and never touches a pixel.

   ![Black and white points per channel against hue-shift's fixed 0 and 255. Most black points fall between −12 and 37, most white points between 220 and 335. The eagle ray's black points, all above 40, are the highest of the three examples.](figures/hue-shift-adaptive-levels.svg)

4. **Stretch** each channel's 0.4th / 99.9th percentile, measured after step 1,
   to its black and white points. hue-shift always uses 0 and 255. A black
   point above 0 keeps some haze; a white point above 255 brightens.

5. **Roll off the highlights.** Levels above 225 bend smoothly toward 255
   instead of clipping there:
   `v' = 255 − 30 · exp(−(v − 225) / 30)`.

Every pixel gets the same matrix, stretch and curve, with no spatial
filtering, so it should keep a clip-wide form for video like hue-shift's. That
has not been built.

Here are the same three frames as on the [hue-shift](hue-shift.md) page,
beside hue-shift and DICAM's own output. The histograms show the
same three results, in the same order.

**Very red-starved.** hue-shift already looks similar here. The new version holds
all three channels back from the top, as DICAM does, so the sand is slightly
darker and keeps more detail:

![The trunkfish three times, with white sand and brown rock in each. The adaptive and DICAM versions have slightly darker sand than hue-shift.](figures/hue-shift-adaptive-trunkfish.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 6 to 227, green −2 to 236, blue −11 to 251. In the histograms, hue-shift's channels all reach 255, while red and green stop short of it in both the adaptive and DICAM results.](figures/hue-shift-adaptive-trunkfish-steps.svg)

**Plenty of red.** The frame is a little brighter than hue-shift's, matching
DICAM's. The white points are above 255, but the roll-off keeps the pale
background from clipping:

![The filefish three times. The body is orange in all of them; hue-shift's is the most saturated.](figures/hue-shift-adaptive-filefish.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 9 to 274, green 8 to 264, blue −8 to 263. In all three histograms the bright background is a tall peak near the top; in the adaptive and DICAM results it stops just below 255.](figures/hue-shift-adaptive-filefish-steps.svg)

**Open water.** The biggest change. hue-shift turns the water navy. Black
points above 40 keep the haze, and a red white point of 328 brings the reef
and the ray back to neutral, close to DICAM:

![The eagle ray three times. hue-shift gives deep navy water and a blue reef; the adaptive and DICAM versions both give pale blue water and a neutral reef.](figures/hue-shift-adaptive-eagle-ray.jpg)
![Left to right: hue-shift, hue-shift-adaptive, DICAM (the target).](figures/hue-shift-adaptive-labels.svg)
![Levels: red 41 to 328, green 45 to 306, blue 42 to 256. In the histograms, hue-shift's channels start at 0. The adaptive and DICAM ones start well above it, with DICAM's a little higher still.](figures/hue-shift-adaptive-eagle-ray-steps.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running the prototype on the full-size
photos, with [`figures/draw.py`](figures/draw.py). DICAM's output is shown at
its working size, 1024 px.*

RMSE from DICAM on these three, in 8-bit levels at 1024 px. "Held out" uses a
fit that never saw the photo's dive; the figures use the final one, which was
trained on the trunkfish photo and on the other two photos' dives:

| | hue-shift | final fit | held out |
| --- | ---: | ---: | ---: |
| trunkfish | 15.1 | 3.5 | 3.7 |
| filefish | 7.8 | 6.5 | 6.7 |
| eagle ray | 46.7 | 10.4 | 10.7 |

(Held-out figures are without step 5, which changes them little.)

## Known limits

- **It imitates DICAM, and nothing yet shows that people prefer that.**
- DICAM's haze comes with it. Open water is paler and flatter than
  hue-shift's, which is a matter of taste.
- It is weakest on the most red-starved photos: 6.5 median RMSE for mean red
  under 10, where ideal levels would give 2.8.
- The network's numbers have no individual meaning, unlike hue-shift's angle
  table.
- It was fitted to photos shrunk to 1024 px. Measuring at full size moves the
  levels by 2 or less on the trunkfish and filefish, but by up to 27 on the
  eagle ray's white points, where a few bright specks set the top percentile.
- It was fitted to one photo library.

## Source

Original to this library, fitted to the output of [DICAM](dicam.md)'s network.
On 399 photos from 14 dives kept out of all fitting and choosing, its median
RMSE from DICAM is 5.3 before the roll-off, against 15.5 for hue-shift and 3.4
if each photo had ideal levels. It is closer than hue-shift on 96% of them.
The fit and the alternatives tried are in
[experiment 06](../experiments/06-dicam-matrix-fit.md).

## Code

Not in the library, so no menu offers it. The prototype is `enhance` in
[`figures/hue_shift_adaptive.py`](figures/hue_shift_adaptive.py), with its
fitted numbers in
[`figures/hue_shift_adaptive.json`](figures/hue_shift_adaptive.json).
