# hue-shift-clarity

[hue-shift](hue-shift.md) for color, then a local-contrast ("clarity") pass
that changes brightness only and skips flat open water. It leads the default
menu: in 198 blinded labels it was approved 77% of the times it was shown and
picked as favorite 24 times, ahead of hue-shift's 73% and 4.

## What it does

1. Run [hue-shift](hue-shift.md).
2. Convert to [CIELAB](https://en.wikipedia.org/wiki/CIELAB_color_space).
   The rest of the method touches only lightness **L**; a\* and b\* pass
   through, so the color is exactly hue-shift's.
3. **Clarity.** An unsharp mask on L with a wide Gaussian (σ = 1/60 of the
   long side, about 20 px at 1200 px) at strength 0.35:
   `L' = L + 0.35 · gate · (L − blur(L))`.

   ![Lightness along a line across the trunkfish. Where the photo is brighter than its local average, the result is brighter still; where it is darker, darker still. On flat sand at the right, all three lines nearly meet.](figures/hue-shift-clarity-profile.svg)

4. **Texture gate.** Measure fine-detail energy (|L − a σ ≈ 1/600 blur of
   L|, pooled over the same wide window) and ramp the gate from 0 at 0.4 to 1
   at 1.2. Flat water, faint 8-bit banding and backscatter get no clarity,
   which keeps them from sharpening into visible contour rings. Textured reef
   and subjects get the full amount.

   ![The gate against fine-detail energy: 0 up to 0.4, rising to 1 at 1.2. Half of the trunkfish photo and nearly all of the filefish photo is at full strength. The eagle ray photo runs from fully closed to far past 1.2.](figures/hue-shift-clarity-gate.svg)

**Very red-starved.** The gate is black over the smooth sand behind the
trunkfish and white over the fish and rock, so only those gain contrast. The
spots and the shell's plates stand out more, and the color is unchanged:

![The trunkfish after hue-shift, the gate as a black and white map, and the clarity result.](figures/hue-shift-clarity-trunkfish.jpg)
![Left to right: hue-shift, gate (white is full), hue-shift-clarity.](figures/hue-shift-clarity-labels.svg)
![Close-up of the trunkfish. With clarity, the blacks are deeper and the white spots are brighter.](figures/hue-shift-clarity-trunkfish-closeup.jpg)
![Left: hue-shift. Right: hue-shift-clarity.](figures/hue-shift-clarity-closeup-labels.svg)

**Plenty of red.** Nearly all of the filefish photo is textured, so the gate is
open everywhere except the pale, smooth background in the top right corner:

![The filefish after hue-shift, a gate that is almost entirely white, and the clarity result.](figures/hue-shift-clarity-filefish.jpg)
![Left to right: hue-shift, gate (white is full), hue-shift-clarity.](figures/hue-shift-clarity-labels.svg)
![Close-up of the filefish's head. With clarity, the soft corals behind it separate more clearly.](figures/hue-shift-clarity-filefish-closeup.jpg)
![Left: hue-shift. Right: hue-shift-clarity.](figures/hue-shift-clarity-closeup-labels.svg)

**Open water.** The gate closes over the smooth water and stays open over the
whole reef, however far away. The ray's spots and the near coral get crisper,
but so does the hazy reef in the distance. A version that left distant, still-blue
areas alone was removed: on most photos it looked the same
([experiment 07](../experiments/07-clarity-near.md)).

![The eagle ray after hue-shift, a gate that is white over all of the reef and black over the open water, and the clarity result.](figures/hue-shift-clarity-eagle-ray.jpg)
![Left to right: hue-shift, gate (white is full), hue-shift-clarity.](figures/hue-shift-clarity-labels.svg)
![Close-up of the eagle ray. With clarity, its spots and the coral behind it have more contrast.](figures/hue-shift-clarity-eagle-ray-closeup.jpg)
![Left: hue-shift. Right: hue-shift-clarity.](figures/hue-shift-clarity-closeup-labels.svg)

*Photos: trunkfish and eagle ray by Matthew Kulukundis, filefish by Delia
Kulukundis. The figures are made by running this library on the full-size
photos, with [`figures/draw.py`](figures/draw.py).*

## Source

This method is original to this library. It borrows one idea from
[ancuti-fusion](ancuti-fusion.md): Ancuti et al.'s σ = 20 sharpening input
really works as a clarity pass, and it was what labelers liked about that
method. Its white balance and gamma input, which labelers disliked, are not
borrowed. The unsharp mask is the standard one; see Gonzalez and Woods,
*Digital Image Processing*, 4th ed., §3.6 ("Unsharp Masking and Highboost
Filtering", p. 206).

## Code

[`hue_shift_clarity` / `_ClarityPrep` in `underwater_color/correct.py`](../../underwater_color/correct.py)
