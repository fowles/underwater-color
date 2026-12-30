# SPDX-License-Identifier: MIT
"""What the method figures share: the example photos, the SVG primitives, the
channel histogram panel, and the photo strips. Run draw.py to draw them."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
MEASURED = HERE / "samples" / "measured.json"
# (name, heading): one frame with almost no red, one with plenty, and one of a
# reef fading into open water.
EXAMPLES = (("trunkfish", "Very red-starved"),
            ("filefish", "Plenty of red"),
            ("eagle-ray", "Open water"))


def shown(name: str) -> str:
    """A photo's file name as a label."""
    return name.replace("-", " ")


# Close-ups, as (left, top, size) fractions of the frame.
SUBJECT = {"trunkfish": (0.47, 0.29, 0.36), "filefish": (0.42, 0.22, 0.36),
           "eagle-ray": (0.44, 0.36, 0.36)}
# Where amplified noise shows: dark rock, a shadow, and plain water.
NOISY = {"trunkfish": (0.03, 0.55, 0.14), "filefish": (0.03, 0.55, 0.14),
         "eagle-ray": (0.78, 0.25, 0.14)}
HAZE = (0.28, 0.02, 0.36)  # the eagle ray's distant reef

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
RED, GREEN, BLUE = "#ec4647", "#008a17", "#257de0"
CHANNELS = (("R", RED), ("G", GREEN), ("B", BLUE))
WIDTH = 960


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


def load(name: str) -> np.ndarray:
    with Image.open(HERE / "samples" / f"{name}.jpg") as im:
        return np.asarray(im.convert("RGB"))


def measured() -> dict:
    return json.loads(MEASURED.read_text(encoding="utf-8"))


def spread(counts: list[int], lo: float, hi: float) -> np.ndarray:
    """64-bin histogram of ``counts`` after [lo, hi] is stretched to [0, 255],
    each level drawn across the width it was stretched to.

    Binning the stretched pixels themselves zigzags: their levels are 255 /
    (hi - lo) apart, so neighboring bins catch different numbers of them. That
    pattern belongs to the bin width, not to the photo."""
    edges = (np.arange(257) - 0.5 - lo) * (255.0 / (hi - lo))
    total = np.concatenate([[0], np.cumsum(counts)])
    at = np.interp(np.linspace(-0.5, 255.5, 65), edges, total)
    at[0], at[-1] = 0, total[-1]  # what the stretch clips lands in the end bins
    return np.diff(at)


def channel_panel(left: float, top: float, width: float, title: str,
                  channels: dict[str, tuple]) -> list[str]:
    """One histogram panel: ``channels`` maps R/G/B to (64 counts, lo, hi). The
    bars below run from lo to hi."""
    bottom = top + 142

    def px(v: float) -> float:
        return left + 18 + v / 255 * (width - 36)

    out = [text(px(0), top - 22, title, size=16, fill=INK, weight=600),
           line(px(0), bottom, px(255), bottom, AXIS)]
    for k, (name, color) in enumerate(CHANNELS):
        counts, lo, hi = channels[name]
        # Each curve is scaled to its own peak: the figure is about where a
        # channel sits, not how many pixels share a level.
        out.append(path([(px(i * 4 + 2), bottom - c / counts.max() * (bottom - top))
                         for i, c in enumerate(counts)], color))
        y = bottom + 42 + k * 18
        out.append(text(px(0) - 6, y + 4, name, fill=INK, anchor="end"))
        out.append(line(px(0), y, px(255), y))
        out.append(line(px(lo), y, px(hi), y, color, 6, 'stroke-linecap="round"'))
    out += [text(px(v), bottom + 20, str(v), anchor="middle") for v in (0, 128, 255)]
    return out


def panel_notes(y: float, photo: dict, lo_pct: float, hi_pct: float) -> list[str]:
    width, height = photo["size"]
    return [text(18, y, f"Bars: each channel from its {lo_pct}th to its {hi_pct}th "
                 "percentile. Curves are each scaled to their own peak. "
                 f"Measured at {width} × {height}."),
            text(18, y + 18, "Stretched curves draw each 8-bit level across the width it "
                 "was stretched to; the stretched photo itself has gaps between levels.")]


def labels(titles: list[str]) -> str:
    """A row of column titles, to sit under a photo strip."""
    step = (WIDTH + 36) / len(titles)
    return svg(34, ", ".join(titles),
               [text(n * step + (step - 36) / 2, 21, t, size=15, fill=INK,
                     anchor="middle", weight=600) for n, t in enumerate(titles)])


def crop(frame: np.ndarray, box: tuple[float, float, float]) -> np.ndarray:
    h, w = frame.shape[:2]
    x, y, size = box
    return frame[round(y * h):round((y + size) * h), round(x * w):round((x + size) * w)]


def gray(plane: np.ndarray) -> np.ndarray:
    """A 0-1 map as a grayscale picture: white is 1."""
    return np.repeat(as_uint8(plane * 255)[..., None], 3, axis=2)


def as_uint8(frame: np.ndarray) -> np.ndarray:
    return np.rint(np.clip(frame, 0, 255)).astype(np.uint8)


def strip(frames: list[np.ndarray]) -> Image.Image:
    """Frames side by side on the page's grid, aligned with labels() and, for
    three, with the histogram panels."""
    scale = 2  # sharp on a high-density screen
    step = (WIDTH + 36) * scale // len(frames)
    w = step - 36 * scale
    h = round(w * frames[0].shape[0] / frames[0].shape[1])
    sheet = Image.new("RGB", (WIDTH * scale, h), "white")
    for n, frame in enumerate(frames):
        sheet.paste(Image.fromarray(frame).resize((w, h), Image.LANCZOS), (n * step, 0))
    return sheet
