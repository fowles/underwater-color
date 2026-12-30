# SPDX-License-Identifier: MIT
"""Figures for docs/methods/hue-shift.md. Run through draw.py."""
from __future__ import annotations

import math

import numpy as np

from common import (
    AXIS, CHANNELS, EXAMPLES, GRID, INK, channel_panel, dot, line, measured, panel_notes, path,
    shown, spread, svg, text,
)
from underwater_color import correct

STAGES = ("original", "red rebuilt", "stretched")

WEIGHTS = ("a (from red)", "b (from green)", "c (from blue)")


def mix() -> str:
    """The red row's three weights against the frame's mean red."""
    left, right, top, bottom = 90.0, 790.0, 92.0, 338.0

    def px(m: float) -> float:
        return left + m / 160 * (right - left)

    def py(v: float) -> float:
        return bottom - (v + 0.75) / 2.25 * (bottom - top)

    out = [text(30, 30, "How much of each channel goes into the new red", size=16, fill=INK,
                weight=600),
           text(30, 50, "R′ = a·R + b·G + c·B. The less red in the frame, the more comes "
                "from green, and the more blue is subtracted.")]
    for v in (-0.5, 0.0, 0.5, 1.0, 1.5):
        out += [line(left, py(v), right, py(v), AXIS if v == 0 else GRID),
                text(left - 8, py(v) + 4, signed(v, 1), anchor="end")]
    out += [text(px(m), bottom + 20, str(m), anchor="middle") for m in range(0, 161, 20)]
    out.append(text((left + right) / 2, bottom + 40, "mean red of the frame (0–255)",
                    anchor="middle"))
    marked: dict[int, list] = {}  # photos too close to tell apart share one label
    for name, _ in EXAMPLES:
        m = measured()[name]["mean_red"]
        out.append(line(px(m), top, px(m), bottom, INK, 1.5, 'stroke-dasharray="4 3"'))
        marked.setdefault(round(m / 5), []).append((m, shown(name)))
    for photos in marked.values():
        out.append(text(px(max(photos)[0]) + 6, top + 4, " and ".join(n for _, n in photos),
                        fill=INK, weight=600))
    # np.interp clamps past the last knot.
    knots = [*zip(correct.HUE_SHIFT_MEAN_RED, correct.HUE_SHIFT_ROWS),
             (160, correct.HUE_SHIFT_ROWS[-1])]
    y = -math.inf
    for k, name in enumerate(WEIGHTS):
        color = CHANNELS[k][1]
        out.append(path([(px(m), py(row[k])) for m, row in knots], color))
        out += [dot(px(m), py(row[k]), color) for m, row in knots[:-1]]
        y = max(py(knots[-1][1][k]) + 4, y + 18)  # apart where the lines meet
        out.append(text(right + 12, y, name, fill=color, weight=600))
    return svg(393, "The weights that rebuild red, against the frame's mean red", out)


def signed(v: float, places: int = 2) -> str:
    return f"{v:.{places}f}".replace("-", "−")


def stages(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The frame as shot, after the red row, and after the stretch."""
    row, _, _ = correct.hue_shift_params(arr)
    return arr, np.rint(correct._mix_red(arr, row)).astype(np.uint8), correct.hue_shift(arr)


def equation(heading: str, photo: dict) -> list[str]:
    """The frame's mean red, and the red row it gets."""
    m = photo["mean_red"]
    a, b, c = correct._hue_shift_row(m)
    sign = "−" if c < 0 else "+"
    return [text(18, 32, f"{heading}: mean red {m:.0f}", size=16, fill=INK, weight=600),
            text(18, 60, f"R′ = {signed(a)}·R + {signed(b)}·G {sign} {abs(c):.2f}·B", size=15,
                 fill=INK)]


def measure(arr: np.ndarray) -> dict:
    """What the graphs need from a full-size photo: its mean red, and per
    stage and channel the 256 level counts and the percentile span."""
    frames = {}
    for stage, frame in zip(STAGES, stages(arr)):
        los, his = correct._percentile_bounds(
            frame, correct.HUE_SHIFT_LOW_PCT, correct.HUE_SHIFT_HIGH_PCT)
        frames[stage] = {
            name: {"span": [float(los[k]), float(his[k])],
                   "counts": np.bincount(frame[..., k].ravel(), minlength=256).tolist()}
            for k, (name, _) in enumerate(CHANNELS)}
    _, los, his = correct.hue_shift_params(arr)
    for k, (name, _) in enumerate(CHANNELS):
        # What the stretch really used: measured before red was rounded.
        frames["red rebuilt"][name]["span"] = [float(los[k]), float(his[k])]
    return {"mean_red": float(arr[..., 0].mean()), "stages": frames}


def histograms(heading: str, photo: dict) -> str:
    """The frame's red row, then per-channel histograms of each stage with the
    percentile span below."""
    top = 124.0
    out = equation(heading, photo)
    for n, (title, stage) in enumerate(zip(("Original", "1. Red rebuilt", "2. Stretched"),
                                           STAGES)):
        channels = {}
        for name, _ in CHANNELS:
            channel = photo["stages"][stage][name]
            if stage == "stretched":
                rebuilt = photo["stages"]["red rebuilt"][name]
                counts = spread(rebuilt["counts"], *rebuilt["span"])
            else:
                counts = np.reshape(channel["counts"], (64, 4)).sum(axis=1)
            channels[name] = (counts, *channel["span"])
        out += channel_panel(n * 332.0, top, 296.0, title, channels)
    out += panel_notes(top + 254, photo, correct.HUE_SHIFT_LOW_PCT,
                       correct.HUE_SHIFT_HIGH_PCT)
    return svg(409, f"{heading}: red row and channel histograms", out)


def graphs() -> dict[str, str]:
    return {"hue-shift-mix": mix(),
            **{f"hue-shift-{name}-steps": histograms(heading, measured()[name])
               for name, heading in EXAMPLES}}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    return {f"hue-shift-{name}-stages": list(stages(arr))}
