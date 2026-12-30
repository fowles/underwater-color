# SPDX-License-Identifier: MIT
"""Draw the figures in docs/methods/hue-shift.md from the shipped constants
and functions in underwater_color.correct, so they cannot drift from the code.

    uv run python docs/methods/figures/hue_shift.py [OUT_DIR]

Writes into this directory by default. The committed files must match a fresh
run (tests/test_method_figures.py).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from underwater_color import correct

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parents[2] / "web" / "samples" / "snapper.jpg"

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
RED, GREEN, BLUE = "#ec4647", "#008a17", "#257de0"
CHANNELS = (("R", RED), ("G", GREEN), ("B", BLUE))
WIDTH = 960

# RGB -> (I, Q), the chroma plane of YIQ.
IQ = np.array([[0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
# How R is read back out of (I, Q): R = Y + 0.956 I + 0.621 Q.
RED_READOUT = np.array([0.956, 0.621])


def text(x: float, y: float, s: str, *, size: int = 13, fill: str = MUTED,
         anchor: str = "start", weight: int = 400) -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def line(x1: float, y1: float, x2: float, y2: float, stroke: str = GRID,
         width: float = 1, extra: str = "") -> str:
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{width}" {extra}/>')


def path(points: list[tuple[float, float]], stroke: str) -> str:
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    return (f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="2" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


def dot(x: float, y: float, fill: str, r: float = 5) -> str:
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" '
            f'stroke="#ffffff" stroke-width="2"/>')


def svg(height: int, title: str, body: list[str]) -> str:
    # An opaque white ground: GitHub shows the same file in its dark theme.
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" '
        f'font-family="system-ui, -apple-system, \'Segoe UI\', sans-serif">',
        f"<title>{title}</title>",
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        *body, "</svg>", ""])


def arrow(cx: float, cy: float, angle: float, length: float, color: str) -> str:
    """An arrow from (cx, cy) at ``angle`` radians, counter-clockwise from +x."""
    ux, uy = math.cos(angle), -math.sin(angle)
    tx, ty = cx + ux * length, cy + uy * length
    bx, by = tx - ux * 13, ty - uy * 13
    head = (f"{tx:.1f},{ty:.1f} {bx - uy * 6:.1f},{by + ux * 6:.1f} "
            f"{bx + uy * 6:.1f},{by - ux * 6:.1f}")
    return (line(cx, cy, bx, by, color, 3)
            + f'<polygon points="{head}" fill="{color}"/>')


def rotation() -> str:
    """Left: which hues feed red as h grows. Right: the resulting weights."""
    out = [text(30, 30, "Which hues feed red", size=16, fill=INK, weight=600),
           text(30, 50, "Hue circle (YIQ chroma plane). Hues near the arrow add to R′,"),
           text(30, 67, "hues on the far side subtract from it.")]
    cx, cy, radius = 235.0, 252.0, 125.0
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
               f'stroke="{AXIS}"/>')
    hues = (("red", (1, 0, 0), RED), ("yellow", (1, 1, 0), "#f2a600"),
            ("green", (0, 1, 0), GREEN), ("cyan", (0, 1, 1), "#00b8c4"),
            ("blue", (0, 0, 1), BLUE), ("magenta", (1, 0, 1), "#d94fc4"))
    for name, rgb, color in hues:
        i, q = IQ @ np.array(rgb, dtype=float)
        angle = math.atan2(q, i)
        x, y = cx + math.cos(angle) * radius, cy - math.sin(angle) * radius
        out.append(dot(x, y, color, 8))
        lx, ly = cx + math.cos(angle) * (radius + 17), cy - math.sin(angle) * (radius + 17)
        anchor = "start" if math.cos(angle) > 0.2 else (
            "end" if math.cos(angle) < -0.2 else "middle")
        out.append(text(lx, ly + 4, name, fill=INK, anchor=anchor))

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
    out += [text(px(20), py(77) + 28, "red-starved: green rebuilds red", fill=INK),
            text(px(136), py(20) + 24, "already red: small rotation", fill=INK,
                 anchor="middle")]
    return svg(315, "Hue rotation angle as a function of mean red", out)


def stages() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The sample frame as shot, after the red row, and after the stretch."""
    with Image.open(SAMPLE) as im:
        arr = np.asarray(im.convert("RGB"))
    row, _, _ = correct.hue_shift_params(arr)
    return arr, correct._mix_red(arr, row).astype(np.uint8), correct.hue_shift(arr)


def histograms(frames: tuple[np.ndarray, ...]) -> str:
    """Per-channel histograms of each stage, with the percentile span below."""
    titles = ("Original", "1. Red rebuilt", "3. Stretched")
    lo_pct, hi_pct = correct.HUE_SHIFT_LOW_PCT, correct.HUE_SHIFT_HIGH_PCT
    panel, gap, top, bottom = 296.0, 36.0, 48.0, 190.0
    out = []
    for n, (title, frame) in enumerate(zip(titles, frames)):
        left = n * (panel + gap)

        def px(v: float) -> float:
            return left + 18 + v / 255 * (panel - 36)

        out.append(text(px(0), 26, title, size=16, fill=INK, weight=600))
        out.append(line(px(0), bottom, px(255), bottom, AXIS))
        los, his = correct._percentile_bounds(frame, lo_pct, hi_pct)
        for k, (name, color) in enumerate(CHANNELS):
            counts, _ = np.histogram(frame[..., k], bins=64, range=(0, 256))
            # Each curve is scaled to its own peak: the figure is about where
            # a channel sits, not how many pixels share a level.
            pts = [(px(i * 4 + 2), bottom - c / counts.max() * (bottom - top))
                   for i, c in enumerate(counts)]
            out.append(path(pts, color))
            y = bottom + 42 + k * 18
            out.append(text(px(0) - 6, y + 4, name, fill=INK, anchor="end"))
            out.append(line(px(0), y, px(255), y))
            out.append(line(px(los[k]), y, px(his[k]), y, color, 6,
                            'stroke-linecap="round"'))
        for v in (0, 128, 255):
            out.append(text(px(v), bottom + 20, str(v), anchor="middle"))
    out.append(text(18, bottom + 112,
                    f"Bars: each channel from its {lo_pct}th to its {hi_pct}th "
                    "percentile. Curves are each scaled to their own peak."))
    return svg(315, "Channel histograms before, during, and after hue-shift", out)


def strip(frames: tuple[np.ndarray, ...]) -> Image.Image:
    """The three stages side by side, aligned with the histogram panels."""
    scale = 2  # sharp on a high-density screen
    w, step = 296 * scale, 332 * scale
    h = round(w * frames[0].shape[0] / frames[0].shape[1])
    sheet = Image.new("RGB", (WIDTH * scale, h), "white")
    for n, frame in enumerate(frames):
        sheet.paste(Image.fromarray(frame).resize((w, h), Image.LANCZOS), (n * step, 0))
    return sheet


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = stages()
    (out_dir / "hue-shift-rotation.svg").write_text(rotation(), encoding="utf-8")
    (out_dir / "hue-shift-angle.svg").write_text(angle(), encoding="utf-8")
    (out_dir / "hue-shift-histograms.svg").write_text(histograms(frames), encoding="utf-8")
    strip(frames).save(out_dir / "hue-shift-stages.jpg", quality=88)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
