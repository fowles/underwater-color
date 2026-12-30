# SPDX-License-Identifier: MIT
"""hue-shift-adaptive, and the figures for its page. Run through draw.py.

The method is only proposed, so this prototype is its one implementation. If
it joins the library, its code moves to underwater_color/correct.py and this
module draws from there, as the other figure modules do."""
from __future__ import annotations

import numpy as np

import network
from common import (
    CHANNELS, EXAMPLES, INK, MUTED, as_uint8, channel_panel, dot, labels, line,
    measured, shown, spread, svg, text,
)
from underwater_color import correct

STATS_PCT = (correct.HUE_SHIFT_LOW_PCT, 50.0, correct.HUE_SHIFT_HIGH_PCT)
# Rows: black point R, G, B, then white point R, G, B. Columns: a constant, then
# the original frame's R, G, B at each STATS_PCT, then its R, G, B means.
WEIGHTS = np.array([
    [-0.0134, 0.6426, 0.1299, -0.0162, 0.0197, -0.0531, 0.0366,
     -0.0006, 0.0118, 0.0462, -0.0778, -0.0793, 0.0354],
    [0.0384, 0.0674, 0.3359, 0.1763, 0.0161, -0.1405, 0.0427,
     0.0215, 0.0198, 0.0332, 0.0172, -0.1858, -0.0173],
    [-0.0039, -0.0113, 0.2218, 0.4085, -0.0892, -0.1077, -0.0432,
     0.0847, 0.0103, 0.0202, 0.0388, -0.0981, -0.0651],
    [0.8498, 0.1364, -0.1416, 0.0057, -0.4313, -0.2238, -0.0132,
     0.5798, 0.1615, 0.0699, -0.3091, -0.1878, 0.0153],
    [0.9763, 0.2086, 0.0749, -0.0189, -0.0237, -0.1510, -0.0681,
     0.0968, 0.1846, 0.0701, -0.0606, -0.1834, -0.1054],
    [0.9579, -0.1427, 0.0094, 0.1029, -0.0598, -0.0553, -0.1189,
     0.0945, 0.1137, 0.1019, 0.0473, -0.0538, -0.1402],
])
# 10th, 50th and 90th percentile of each level over the 546 photos of
# docs/experiments/06-dicam-matrix-fit.md.
FITTED = {"black": ((3.2, 9.0, 19.5), (-0.8, 10.8, 28.9), (-12.0, 3.6, 25.8)),
          "white": ((226.0, 277.6, 322.1), (237.0, 260.5, 280.7), (244.9, 266.3, 283.8))}


def levels(pcts: np.ndarray, means: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(black points, white points) per channel, in 8-bit levels, from the
    original frame's STATS_PCT percentiles (3 x RGB) and channel means."""
    out = WEIGHTS @ np.concatenate([[1.0], np.ravel(pcts) / 255, np.ravel(means) / 255])
    return out[:3] * 255, out[3:] * 255


def enhance(arr: np.ndarray) -> np.ndarray:
    """uint8 HxWx3 in and out."""
    flat = arr.reshape(-1, 3)
    black, white = levels(np.percentile(flat, STATS_PCT, axis=0), flat.mean(axis=0))
    row, los, his = correct.hue_shift_params(arr)
    return as_uint8(black + (correct._mix_red(arr, row) - los) * (white - black) / (his - los))


def percentile(counts: list[int], pct: float) -> float:
    """np.percentile of the pixels whose 256 level counts these are."""
    total = np.cumsum(counts)
    at = pct / 100 * (total[-1] - 1)
    below, above = np.searchsorted(total, [np.floor(at), np.ceil(at)], side="right")
    return float(below + (at - np.floor(at)) * (above - below))


def photo_levels(photo: dict) -> tuple[np.ndarray, np.ndarray]:
    counts = [photo["stages"]["original"][c]["counts"] for c, _ in CHANNELS]
    return levels(np.array([[percentile(c, p) for c in counts] for p in STATS_PCT]),
                  np.array([np.average(np.arange(256), weights=c) for c in counts]))


def signed(v: float) -> str:
    return f"{v:.0f}".replace("-", "−")


def level_chart() -> str:
    """Where the black and white points land, against hue-shift's 0 and 255."""
    top, row = 112.0, 74.0
    out = [text(30, 30, "Where each channel’s black and white points land", size=16,
                fill=INK, weight=600),
           text(30, 50, "Pale bars: the middle 80% of the 546 photos it was fitted to, "
                "with a tick at the median. Dots: the three example photos.")]
    bottom = top + 3 * row - 10
    for title, key, left, lo, hi, fixed, step in (
            ("Black point", "black", 70.0, -30, 40, 0, 10),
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
            last = [-1e9, -1e9]  # right edge of the last label on each line
            points = sorted((float(photo_levels(measured()[n])[key == "white"][k]), shown(n))
                            for n, _ in EXAMPLES)
            for v, name in points:
                half = len(name) * 3.4
                n = 0 if px(v) - half > last[0] else 1
                last[n] = px(v) + half + 6
                out += [dot(px(v), y, color, 6),
                        # a white halo, so the dashed line does not cross the name
                        text(px(v), y + 24 + n * 14, name, size=12, fill=MUTED,
                             anchor="middle").replace("<text ", '<text stroke="#ffffff" '
                                                      'stroke-width="4" paint-order="stroke" ')]
    return svg(int(bottom + 40), "Black and white points per channel", out)


def histograms(heading: str, photo: dict) -> str:
    """The rebuilt frame, then hue-shift's stretch of it beside this one's."""
    black, white = photo_levels(photo)
    rebuilt, plain, adaptive = {}, {}, {}
    for k, (name, _) in enumerate(CHANNELS):
        counts, (lo, hi) = (photo["stages"]["red rebuilt"][name][f] for f in ("counts", "span"))
        rebuilt[name] = (np.reshape(counts, (64, 4)).sum(axis=1), lo, hi)
        plain[name] = (spread(counts, lo, hi), 0, 255)
        scale = (hi - lo) / (white[k] - black[k])
        zero = lo - black[k] * scale  # the input level this stretch sends to 0
        adaptive[name] = (spread(counts, zero, zero + 255 * scale),
                          max(black[k], 0), min(white[k], 255))
    out = [text(18, 32, f"{heading}: levels for this photo", size=16, fill=INK, weight=600)]
    for k, (name, color) in enumerate(CHANNELS):
        x = 24 + k * 200
        out += [dot(x, 57, color), text(x + 14, 62, f"{name}: {signed(black[k])} to "
                                        f"{signed(white[k])}", size=15, fill=INK)]
    top = 128.0
    for n, (title, channels) in enumerate((("1. Red rebuilt", rebuilt),
                                           ("hue-shift’s stretch", plain),
                                           ("4. Adaptive stretch", adaptive))):
        out += channel_panel(n * 332.0, top, 296.0, title, channels)
    width, height = photo["size"]
    out += [text(18, top + 254, "Bars: each channel from its 0.4th to its 99.9th percentile. "
                 f"Curves are each scaled to their own peak. Measured at {width} × {height}."),
            text(18, top + 272, "A spike at either end is pixels clipped to 0 or 255. "
                 "Stretched curves draw each 8-bit level across the width it was stretched to.")]
    return svg(413, f"{heading}: channel histograms under both stretches", out)


def graphs() -> dict[str, str]:
    return {"hue-shift-adaptive-levels": level_chart(),
            "hue-shift-adaptive-labels": labels(["hue-shift", "hue-shift-adaptive",
                                                 "DICAM (the target)"]),
            **{f"hue-shift-adaptive-{name}-steps": histograms(heading, measured()[name])
               for name, heading in EXAMPLES}}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    _, target, _ = network.run(arr)
    return {f"hue-shift-adaptive-{name}": [correct.hue_shift(arr), enhance(arr),
                                           as_uint8(target * 255)]}
