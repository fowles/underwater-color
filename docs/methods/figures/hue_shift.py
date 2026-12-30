# SPDX-License-Identifier: MIT
"""Figures for docs/methods/hue-shift.md. Run through draw.py."""
from __future__ import annotations

import math

import numpy as np

from common import (
    AXIS, BLUE, CHANNELS, EXAMPLES, GREEN, GRID, INK, MUTED, RED, arrow, channel_panel, dot,
    line, measured, panel_notes, path, shown, spread, svg, text,
)
from underwater_color import correct

STAGES = ("original", "red rebuilt", "stretched")

# RGB -> (I, Q), the chroma plane of YIQ.
IQ = np.array([[0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
# How R is read back out of (I, Q): R = Y + 0.956 I + 0.621 Q.
RED_READOUT = np.array([0.956, 0.621])


def hue_circle(cx: float, cy: float, radius: float, *,
               labels: bool = True) -> list[str]:
    """The six primaries and secondaries at their angles in the YIQ plane."""
    out = [f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{AXIS}"/>']
    hues = (("red", (1, 0, 0), RED), ("yellow", (1, 1, 0), "#f2a600"),
            ("green", (0, 1, 0), GREEN), ("cyan", (0, 1, 1), "#00b8c4"),
            ("blue", (0, 0, 1), BLUE), ("magenta", (1, 0, 1), "#d94fc4"))
    for name, rgb, color in hues:
        i, q = IQ @ np.array(rgb, dtype=float)
        theta = math.atan2(q, i)
        ux, uy = math.cos(theta), -math.sin(theta)
        out.append(dot(cx + ux * radius, cy + uy * radius, color, 8 if labels else 6))
        if labels:
            anchor = "start" if ux > 0.2 else ("end" if ux < -0.2 else "middle")
            out.append(text(cx + ux * (radius + 17), cy + uy * (radius + 17) + 4,
                            name, fill=INK, anchor=anchor))
    return out


def rotation() -> str:
    """Left: which hues feed red as h grows. Right: the resulting weights."""
    out = [text(30, 30, "Which hues feed red", size=16, fill=INK, weight=600),
           text(30, 50, "Hue circle (YIQ chroma plane). Hues near the arrow add to R′,"),
           text(30, 67, "hues on the far side subtract from it.")]
    cx, cy, radius = 235.0, 252.0, 125.0
    out += hue_circle(cx, cy, radius)

    # Rotating the colors by +h is the same as turning the readout by -h.
    start = math.atan2(RED_READOUT[1], RED_READOUT[0])
    end = start - math.radians(90)
    arc_r = 52
    out.append(
        f'<path d="M{cx + arc_r * math.cos(start):.1f} {cy - arc_r * math.sin(start):.1f}'
        f'A{arc_r} {arc_r} 0 0 1 {cx + arc_r * math.cos(end):.1f} '
        f'{cy - arc_r * math.sin(end):.1f}" fill="none" stroke="{MUTED}" '
        f'stroke-width="1.5" stroke-dasharray="4 3"/>')
    mid = (start + end) / 2
    out.append(text(cx + 62 * math.cos(mid), cy - 62 * math.sin(mid) + 5, "h",
                    size=15, fill=INK, weight=600))
    out += [arrow(cx, cy, start, 104, AXIS), arrow(cx, cy, end, 104, INK),
            dot(cx, cy, INK, 4),
            text(cx + 38, cy - 52, "h = 0°", anchor="middle"),
            text(cx + 14, cy + 82, "h = 90°", fill=INK, anchor="end", weight=600)]

    left, right, top, bottom = 550.0, 850.0, 90.0, 380.0

    def px(h: float) -> float:
        return left + h / 100 * (right - left)

    def py(v: float) -> float:
        return bottom - (v + 0.5) / 1.5 * (bottom - top)

    out += [text(510, 30, "The weights that result", size=16, fill=INK, weight=600),
            text(510, 50, "R′ = a·R + b·G + c·B")]
    for v in (-0.5, 0.0, 0.5, 1.0):
        out.append(line(left, py(v), right, py(v), AXIS if v == 0 else GRID))
        out.append(text(left - 8, py(v) + 4, f"{v:.1f}".replace("-", "−"),
                        anchor="end"))
    for h in (0, 20, 40, 60, 80, 100):
        out.append(text(px(h), bottom + 20, f"{h}°", anchor="middle"))
    out.append(text((left + right) / 2, bottom + 40, "rotation angle h",
                    anchor="middle"))
    rows = [correct._hue_shift_row(h) for h in range(101)]
    names = ("a (from red)", "b (from green)", "c (from blue)")
    for k, (name, (_, color)) in enumerate(zip(names, CHANNELS)):
        out.append(path([(px(h), py(r[k])) for h, r in enumerate(rows)], color))
        out.append(dot(px(100), py(rows[100][k]), color))
        out.append(text(px(100) + 10, py(rows[100][k]) + 4, name, fill=INK))
    return svg(435, "Rotating the hue makes green feed red and subtracts blue", out)


def angle() -> str:
    """The mean-red -> h lookup table."""
    left, right, top, bottom = 90.0, 900.0, 60.0, 260.0

    def px(m: float) -> float:
        return left + m / 160 * (right - left)

    def py(h: float) -> float:
        return bottom - h / 100 * (bottom - top)

    out = [text(30, 30, "Less red in the frame, more rotation", size=16, fill=INK,
                weight=600)]
    for h in (0, 25, 50, 75, 100):
        out.append(line(left, py(h), right, py(h), AXIS if h == 0 else GRID))
        out.append(text(left - 8, py(h) + 4, f"{h}°", anchor="end"))
    for m in range(0, 161, 20):
        out.append(text(px(m), bottom + 20, str(m), anchor="middle"))
    out.append(text((left + right) / 2, bottom + 40,
                    "mean red of the frame (0–255)", anchor="middle"))
    out.append(text(left, top - 8, "rotation angle h"))
    knots = list(zip(correct.HUE_SHIFT_MEAN_RED, correct.HUE_SHIFT_ANGLES))
    # np.interp clamps past the last knot.
    out.append(path([(px(m), py(h)) for m, h in [*knots, (160, knots[-1][1])]], BLUE))
    out += [dot(px(m), py(h), BLUE) for m, h in knots]
    out += [text(px(20), py(77) + 28, "red-starved: green rebuilds red"),
            text(px(136), py(20) + 24, "already red: small rotation",
                 anchor="middle")]
    marked: dict[str, list] = {}  # photos at the same angle share one label
    for name, _ in EXAMPLES:
        m = measured()[name]["mean_red"]
        h = correct._hue_shift_angle(m)
        marked.setdefault(f"{h:.0f}°", []).append((m, h, shown(name)))
    for angle_, photos in marked.items():
        out += [dot(px(m), py(h), INK, 7) for m, h, _ in photos]
        m, h, _ = max(photos)
        out.append(text(px(m) + 12, py(h) - 8,
                        f"{' and '.join(n for *_, n in photos)}, {angle_}", fill=INK,
                        weight=600))
    return svg(315, "Hue rotation angle as a function of mean red", out)


def stages(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The frame as shot, after the red row, and after the stretch."""
    row, _, _ = correct.hue_shift_params(arr)
    return arr, np.rint(correct._mix_red(arr, row)).astype(np.uint8), correct.hue_shift(arr)


def dial(heading: str, photo: dict) -> list[str]:
    """The frame's own angle, on a small copy of the hue circle."""
    m = photo["mean_red"]
    h = correct._hue_shift_angle(m)
    a, b, c = correct._hue_shift_row(h)
    cx, cy = 88.0, 84.0
    start = math.atan2(RED_READOUT[1], RED_READOUT[0])
    equation = f"R′ = {a:.2f}·R + {b:.2f}·G − {abs(c):.2f}·B"
    assert b > 0 > c  # the signs written into the equation
    return [*hue_circle(cx, cy, 62, labels=False),
            arrow(cx, cy, start, 50, AXIS),
            arrow(cx, cy, start - math.radians(h), 50, INK), dot(cx, cy, INK, 4),
            text(190, 52, f"{heading}: mean red {m:.0f}", size=16, fill=INK, weight=600),
            text(190, 88, f"h = {h:.0f}°", size=26, fill=INK, weight=600),
            text(190, 116, equation, size=15, fill=INK)]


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
    """The frame's angle, then per-channel histograms of each stage with the
    percentile span below."""
    top = 216.0
    out = dial(heading, photo)
    for n, (title, stage) in enumerate(zip(("Original", "1. Red rebuilt", "3. Stretched"),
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
    return svg(501, f"{heading}: rotation angle and channel histograms", out)


def graphs() -> dict[str, str]:
    return {"hue-shift-rotation": rotation(), "hue-shift-angle": angle(),
            **{f"hue-shift-{name}-steps": histograms(heading, measured()[name])
               for name, heading in EXAMPLES}}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    return {f"hue-shift-{name}-stages": list(stages(arr))}
