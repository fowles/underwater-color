# SPDX-License-Identifier: MIT
"""hue-shift-adaptive, and the figures for its page. Run through draw.py.

The method is only proposed, so this prototype is its one implementation. If
it joins the library, its code moves to underwater_color/correct.py and this
module draws from there, as the other figure modules do."""
from __future__ import annotations

import json
import math

import numpy as np

import network
from common import (
    AXIS, CHANNELS, EXAMPLES, GRID, HERE, INK, MUTED, as_uint8, channel_panel, dot, labels, line,
    measured, path, shown, spread, svg, text,
)
from underwater_color import correct

# The fitted numbers: the red mix by mean red, and the network that picks the
# levels. docs/experiments/06-dicam-matrix-fit.md says how they were fitted.
FIT = {k: np.array(v) for k, v in
       json.loads((HERE / "hue_shift_adaptive.json").read_text(encoding="utf-8")).items()}
STATS_PCT = (0.4, 5, 25, 50, 75, 95, 99.9)
KNEE = 225.0  # output above this rolls off toward 255 instead of clipping
# 10th, 50th and 90th percentile of each level over the experiment's 1,940 photos.
FITTED = {"black": ((-1.2, 7.2, 24.0), (-0.7, 7.3, 32.2), (-11.6, 0.8, 36.5)),
          "white": ((219.7, 283.9, 335.2), (231.9, 262.4, 296.3), (241.3, 261.8, 301.7))}


def red_row(mean_red: float) -> np.ndarray:
    """(a, b, c) of R' = a*R + b*G + c*B; they sum to 1, so gray stays gray."""
    row = np.array([1.0, *(np.interp(mean_red, correct.HUE_SHIFT_MEAN_RED, FIT["mix"][:, k])
                           for k in (0, 1))])
    return row / row.sum()


def levels(pcts: np.ndarray, red_pcts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(black points, white points) per channel, in 8-bit levels, from the
    original's STATS_PCT percentiles (7 x RGB) and the rebuilt red's (7)."""
    stats = np.concatenate([np.ravel(pcts), red_pcts]) / 255
    x = np.clip((stats - FIT["mean"]) / FIT["std"], -4, 4)
    h = FIT["w1"] @ x + FIT["b1"]
    h *= [0.5 * (1 + math.erf(v / math.sqrt(2))) for v in h]  # GELU
    out = (FIT["w2"] @ h + FIT["b2"]) * 255
    return out[:3], out[3:]


def roll_off(v: np.ndarray) -> np.ndarray:
    room = 255 - KNEE
    return np.where(v > KNEE, 255 - room * np.exp(-np.maximum(v - KNEE, 0) / room), v)


def rebuilt(arr: np.ndarray) -> np.ndarray:
    return correct._mix_red(arr, tuple(red_row(float(arr[..., 0].mean()))))


def enhance(arr: np.ndarray) -> np.ndarray:
    """uint8 HxWx3 in and out."""
    mixed = rebuilt(arr)
    black, white = levels(np.percentile(arr.reshape(-1, 3), STATS_PCT, axis=0),
                          np.percentile(mixed[..., 0], STATS_PCT))
    los, his = correct._percentile_bounds(mixed, STATS_PCT[0], STATS_PCT[-1])
    return as_uint8(roll_off(black + (mixed - los) * (white - black) / (his - los)))


def measure(arr: np.ndarray) -> dict:
    """What the graphs need beyond hue-shift's measurements: this method's own
    rebuilt red, the levels it picks, and DICAM's output at its working size."""
    mixed = rebuilt(arr)
    red = np.percentile(mixed[..., 0], STATS_PCT)
    black, white = levels(np.percentile(arr.reshape(-1, 3), STATS_PCT, axis=0), red)
    target = as_uint8(network.run(arr)[1] * 255)
    return {"red": np.bincount(as_uint8(mixed[..., 0]).ravel(), minlength=256).tolist(),
            "red_span": [float(red[0]), float(red[-1])],
            "black": black.tolist(), "white": white.tolist(),
            "dicam": {name: {"counts": np.bincount(target[..., k].ravel(),
                                                   minlength=256).tolist(),
                             "span": np.percentile(target[..., k],
                                                   (STATS_PCT[0], STATS_PCT[-1])).tolist()}
                      for k, (name, _) in enumerate(CHANNELS)}}


def photo_levels(photo: dict) -> tuple[np.ndarray, np.ndarray]:
    return np.array(photo["adaptive"]["black"]), np.array(photo["adaptive"]["white"])


def mix_chart() -> str:
    """The new red mix against hue-shift's, over mean red."""
    left, right, top, bottom = 90.0, 790.0, 84.0, 330.0

    def px(m: float) -> float:
        return left + m / 160 * (right - left)

    def py(v: float) -> float:
        return bottom - (v + 0.75) / 2.25 * (bottom - top)

    out = [text(30, 30, "How much of each channel goes into the new red", size=16, fill=INK,
                weight=600),
           text(30, 50, "R′ = a·R + b·G + c·B. Solid: hue-shift-adaptive. Dashed: hue-shift.")]
    for v in (-0.5, 0.0, 0.5, 1.0, 1.5):
        out += [line(left, py(v), right, py(v), AXIS if v == 0 else GRID),
                text(left - 8, py(v) + 4, f"{v:.1f}".replace("-", "−"), anchor="end")]
    out += [text(px(m), bottom + 20, str(m), anchor="middle") for m in range(0, 161, 20)]
    out.append(text((left + right) / 2, bottom + 40, "mean red of the frame (0–255)",
                    anchor="middle"))
    new = [red_row(m) for m in range(161)]
    old = [correct._hue_shift_row(correct._hue_shift_angle(m)) for m in range(161)]
    for k, (name, (_, color)) in enumerate(zip(
            ("a (from red)", "b (from green)", "c (from blue)"), CHANNELS)):
        out.append(path([(px(m), py(r[k])) for m, r in enumerate(old)], color).replace(
            "/>", ' stroke-dasharray="3 6" stroke-opacity="0.7"/>'))
        out += [path([(px(m), py(r[k])) for m, r in enumerate(new)], color)]
    ends = sorted(range(3), key=lambda k: -new[-1][k])
    y = -1e9
    for k in ends:  # the solid lines' names, kept apart where they converge
        y = max(py(new[-1][k]) + 4, y + 18)
        out.append(text(right + 12, y, ("a (from red)", "b (from green)", "c (from blue)")[k],
                        fill=CHANNELS[k][1], weight=600))
    return svg(385, "The red mix against mean red, for both methods", out)


def signed(v: float) -> str:
    return f"{v:.0f}".replace("-", "−")


def level_chart() -> str:
    """Where the black and white points land, against hue-shift's 0 and 255."""
    top, row = 112.0, 88.0
    out = [text(30, 30, "Where each channel’s black and white points land", size=16,
                fill=INK, weight=600),
           text(30, 50, "Pale bars: the middle 80% of the 1,940 photos in the experiment, "
                "with a tick at the median. Dots: the three example photos.")]
    bottom = top + 3 * row - 10
    for title, key, left, lo, hi, fixed, step in (
            ("Black point", "black", 70.0, -20, 60, 0, 20),
            ("White point", "white", 540.0, 220, 340, 255, 20)):
        def px(v: float) -> float:
            return left + (v - lo) / (hi - lo) * 380

        out.append(text(left, top - 32, title, size=15, fill=INK, weight=600))
        for t in range(lo, hi + 1, step):
            out += [line(px(t), top, px(t), bottom), text(px(t), bottom + 20, signed(t),
                                                         anchor="middle")]
        out += [line(px(fixed), top - 6, px(fixed), bottom, INK, 1.5, 'stroke-dasharray="4 3"'),
                text(px(fixed), top - 10, f"hue-shift: {fixed}", fill=INK, anchor="middle")]
        for k, (channel, color) in enumerate(CHANNELS):
            y = top + 22 + k * row
            p10, mid, p90 = FITTED[key][k]
            out += [text(left - 16, y + 5, channel, fill=INK, anchor="end", weight=600),
                    f'<rect x="{px(p10):.1f}" y="{y - 8:.1f}" width="{px(p90) - px(p10):.1f}" '
                    f'height="16" rx="3" fill="{color}" fill-opacity="0.2"/>',
                    line(px(mid), y - 8, px(mid), y + 8, color, 2)]
            last = [-1e9] * 3  # right edge of the last label on each line
            points = sorted((float(photo_levels(measured()[n])[key == "white"][k]), shown(n))
                            for n, _ in EXAMPLES)
            for v, name in points:
                half = len(name) * 3.4
                n = next((i for i in (0, 1) if px(v) - half > last[i]), 2)
                last[n] = px(v) + half + 6
                out += [dot(px(v), y, color, 6),
                        # a white halo, so the dashed line does not cross the name
                        text(px(v), y + 24 + n * 14, name, size=12, fill=MUTED,
                             anchor="middle").replace("<text ", '<text stroke="#ffffff" '
                                                      'stroke-width="4" paint-order="stroke" ')]
    return svg(int(bottom + 40), "Black and white points per channel", out)


def carried(counts: list[int], lo: float, hi: float, black: float, white: float) -> np.ndarray:
    """common.spread, for a stretch to [black, white] with the roll-off."""
    edges = roll_off(black + (np.arange(257) - 0.5 - lo) * (white - black) / (hi - lo))
    total = np.concatenate([[0], np.cumsum(counts)])
    at = np.interp(np.linspace(-0.5, 255.5, 65), edges, total)
    at[0], at[-1] = 0, total[-1]
    return np.diff(at)


def histograms(heading: str, photo: dict) -> str:
    """The three results, in the order of the photos above them."""
    black, white = photo_levels(photo)
    stages, own = photo["stages"]["red rebuilt"], photo["adaptive"]
    plain, adaptive, target = {}, {}, {}
    for k, (name, _) in enumerate(CHANNELS):
        counts, (lo, hi) = stages[name]["counts"], stages[name]["span"]
        plain[name] = (spread(counts, lo, hi), 0, 255)
        if name == "R":
            counts, (lo, hi) = own["red"], own["red_span"]
        adaptive[name] = (carried(counts, lo, hi, black[k], white[k]),
                          max(black[k], 0), float(roll_off(white[k])))
        target[name] = (np.reshape(own["dicam"][name]["counts"], (64, 4)).sum(axis=1),
                        *own["dicam"][name]["span"])
    out = [text(18, 32, f"{heading}: the levels hue-shift-adaptive picks", size=16, fill=INK, weight=600)]
    for k, (name, color) in enumerate(CHANNELS):
        x = 24 + k * 200
        out += [dot(x, 57, color), text(x + 14, 62, f"{name}: {signed(black[k])} to "
                                        f"{signed(white[k])}", size=15, fill=INK)]
    top = 128.0
    for n, (title, channels) in enumerate((("hue-shift", plain),
                                           ("hue-shift-adaptive", adaptive),
                                           ("DICAM (the target)", target))):
        out += channel_panel(n * 332.0, top, 296.0, title, channels)
    width, height = photo["size"]
    out += [text(18, top + 254, "Bars: each channel from its 0.4th to its 99.9th percentile. "
                 f"Curves are each scaled to their own peak. Measured at {width} × {height}, "
                 "DICAM at 1024 px."),
            text(18, top + 272, "The first two graphs draw each 8-bit level across the width it was "
                 "stretched to; the photos themselves have gaps between levels.")]
    return svg(413, f"{heading}: channel histograms of all three results", out)


def graphs() -> dict[str, str]:
    return {"hue-shift-adaptive-mix": mix_chart(),
            "hue-shift-adaptive-levels": level_chart(),
            "hue-shift-adaptive-labels": labels(["hue-shift", "hue-shift-adaptive",
                                                 "DICAM (the target)"]),
            **{f"hue-shift-adaptive-{name}-steps": histograms(heading, measured()[name])
               for name, heading in EXAMPLES}}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    _, target, _ = network.run(arr)
    return {f"hue-shift-adaptive-{name}": [correct.hue_shift(arr), enhance(arr),
                                           as_uint8(target * 255)]}
