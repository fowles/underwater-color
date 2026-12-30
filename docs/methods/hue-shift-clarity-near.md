# hue-shift-clarity-near

[hue-shift-clarity](hue-shift-clarity.md) with the clarity also limited to
regions the color correction actually warmed up. In practice that means near
subjects, while distant blue water and haze are left alone.

## What it does

Everything in hue-shift-clarity, with one extra factor on the gate: the
CIELAB **b\*** (blue↔yellow) of the hue-shifted frame, pooled over the same
wide window, ramps from 0 at b\* = −25 (still blue) to 1 at b\* = 0 (neutral
or warm).

The global matrix in [hue-shift](hue-shift.md) can only rebuild red where
some signal survives. A near subject comes out neutral or warm. The water
column and distant scenery have lost their red entirely, so they stay blue
whatever the matrix does. "Still blue after correction" is therefore a free
proxy for distance. It lets the gate ask whether the correction succeeded at
each spot: if so, add local contrast; if not, leave the haze unsharpened.

![The warmth gate against b*: 0 below −25, rising to 1 at 0. Most of both photos falls between −10 and +9, on the upper part of the ramp.](figures/hue-shift-clarity-near-gate.svg)

Both example photos are close-ups with little open water, so neither reaches
the "still blue" end and the two methods differ only slightly.

**Very red-starved.** After hue-shift, the trunkfish and rock are close to
neutral and keep most of their clarity. The bluer sand gets less, though the
texture gate had already closed over much of it:

![Three maps of the trunkfish photo. Texture is white over the fish and rock; warmth is white over the rock and gray over the sand; the combination is slightly darker than texture alone.](figures/hue-shift-clarity-near-trunkfish-gates.jpg)
![Left to right: texture gate, warmth, both combined.](figures/hue-shift-clarity-near-gates-labels.svg)
![The trunkfish with hue-shift-clarity and hue-shift-clarity-near. They look almost the same.](figures/hue-shift-clarity-near-trunkfish.jpg)
![Left: hue-shift-clarity. Right: hue-shift-clarity-near.](figures/hue-shift-clarity-near-labels.svg)

**Plenty of red.** The texture gate alone treats the filefish and the corals
the same. Warmth separates them: the orange fish keeps full clarity, while the
bluish corals behind it get less:

![Three maps of the filefish photo. Texture is almost all white; warmth shows the fish as a white shape on gray; the combination keeps that shape.](figures/hue-shift-clarity-near-filefish-gates.jpg)
![Left to right: texture gate, warmth, both combined.](figures/hue-shift-clarity-near-gates-labels.svg)
![The filefish with hue-shift-clarity and hue-shift-clarity-near. The corals are slightly softer in the second.](figures/hue-shift-clarity-near-filefish.jpg)
![Left: hue-shift-clarity. Right: hue-shift-clarity-near.](figures/hue-shift-clarity-near-labels.svg)

*Photos: trunkfish by Matthew Kulukundis, filefish by Delia Kulukundis. The
figures are made by running this library on the full-size photos, with
[`figures/draw.py`](figures/draw.py).*

## Source

This method is original to this library. On real frames the texture gate in
hue-shift-clarity turned out to be effectively on/off. In a blinded 12-photo
comparison of alternative gates (dark-channel transmission, warmth, Weber
contrast), warmth was preferred on 5 photos and the plain gate on 1. The
building blocks are the same as hue-shift-clarity's.

## Code

[`hue_shift_clarity_near` in `underwater_color/correct.py`](../../underwater_color/correct.py)
