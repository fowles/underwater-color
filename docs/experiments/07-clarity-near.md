# 07 · Is `hue-shift-clarity-near` worth its own place?

*2026-12-30.*

## Question

Two choices are independent: the stretch (full, as in
[`hue-shift`](../methods/hue-shift.md), or
adaptive, from [06](06-dicam-matrix-fit.md)) and the clarity pass (none,
[everywhere](../methods/hue-shift-clarity.md), or "near": `hue-shift-clarity`
with its gate also closed where the corrected frame is still blue, from full
at b\* = 0 to none at −25). That makes six methods. Which of them differ enough
to be worth asking people about?

## Data and measure

The 1,940 photos of [06](06-dicam-matrix-fit.md), at most 1024 px. Each pair of
results was shrunk to 512 px, roughly what the eye averages, and compared with
the CIEDE2000 color difference (ΔE). "Visible" means ΔE over 2, roughly what
can be noticed side by side. For scale, the last row compares a photo with
itself after WebP compression at quality 80, the kind a website serves.

## Results

| pair | median ΔE | photos where > 10% of the frame visibly differs |
| --- | ---: | ---: |
| full vs adaptive stretch | 6.16 | 100% |
| full: no clarity vs clarity | 2.08 | 90% |
| adaptive: no clarity vs clarity | 2.11 | 87% |
| **full: clarity vs near** | **0.30** | **23%** |
| **adaptive: clarity vs near** | **0.23** | **15%** |
| WebP compression | 2.10 | 95% |

- **Near is close to a duplicate of clarity.** Half of all photos have under
  2% of the frame visibly different. On the eight photos where they differ
  most, near looks like a milder clarity.
- **Clarity does the same thing to both stretches.** The two lightness changes
  correlate at 0.99, so a verdict on clarity should carry over from one stretch
  to the other.
- **The stretch changes every photo**, so that choice needs human judgment.

On 36 random photos at full size, clarity against near was the same (0.31),
though compression cost less there (0.60).

## Decision

`hue-shift-clarity-near` is removed, and no near version of the adaptive
stretch will be made. The adaptive stretch itself was then dropped after a
blinded comparison ([06](06-dicam-matrix-fit.md), section 7).

## Caveats

- This measures whether methods differ, not which looks better.
- The only human evidence favored near's gate: in a blinded, single-rater
  comparison of 12 photos, it was preferred on 5 and the plain gate on 1.
- The ΔE threshold is a convention, not something measured on this library's
  viewers.
- The adaptive stretch was fitted to most of these photos. That matters little
  for how far apart two methods are.

## Provenance

Script and output: [`raw/07-clarity-near/`](raw/07-clarity-near/).
