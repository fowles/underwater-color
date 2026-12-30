# SPDX-License-Identifier: MIT
"""Figures for ancuti-fusion. Run through draw.py."""
from __future__ import annotations

import numpy as np

from common import (
    AXIS, BLUE, EXAMPLES, GRID, INK, as_uint8, dot, gray, labels, line, measured, path, shown,
    svg, text,
)
from underwater_color import correct


def measure(arr: np.ndarray) -> dict:
    return {"mean": arr.reshape(-1, 3).mean(axis=0).tolist()}


def lift() -> str:
    """Red after compensation, against the pixel's own green."""
    left, right, top, bottom = 90.0, 760.0, 60.0, 260.0

    def px(v: float) -> float:
        return left + v / 255 * (right - left)

    def py(v: float) -> float:
        return bottom - v / 160 * (bottom - top)

    out = [text(30, 30, "Red is lifted most where green is strong", size=16, fill=INK,
                weight=600), text(left, top - 8, "red after compensation")]
    for v in (0, 40, 80, 120, 160):
        out += [line(left, py(v), right, py(v), AXIS if v == 0 else GRID),
                text(left - 8, py(v) + 4, str(v), anchor="end")]
    out += [text(px(v), bottom + 20, str(v), anchor="middle") for v in (0, 64, 128, 192, 255)]
    out.append(text((left + right) / 2, bottom + 40, "the pixel's green (0–255)",
                    anchor="middle"))
    ends = []
    for (name, _), color in zip(EXAMPLES, (BLUE, "#f47230", "#4a3aa7"), strict=True):
        r, g, _ = (v / 255 for v in measured()[name]["fusion"]["mean"])
        points = [(px(x), py(255 * (r + correct.RED_COMPENSATION_ALPHA * (g - r) * (1 - r)
                                    * x / 255))) for x in (0, 255)]
        out += [path(points, color), dot(*points[-1], color)]
        ends.append((points[-1][1], f"{shown(name)}, red {r * 255:.0f}"))
    y = 0.0
    for end, label in sorted(ends):  # keep labels a line apart where the lines meet
        y = max(end, y + 17)
        out.append(text(px(255) + 12, y + 4, label, fill=INK))
    out.append(text(px(24), py(5), "where green is dark, red stays dark"))
    return svg(315, "Ancuti red compensation as a function of local green", out)


def graphs() -> dict[str, str]:
    return {"ancuti-fusion-lift": lift(),
            "ancuti-fusion-inputs-labels": labels(["Original", "2. White balanced",
                                                   "3a. Sharpened"]),
            "ancuti-fusion-fused-labels": labels(["3b. Gamma 2",
                                                  "4. Weight (white = 3a)",
                                                  "5. Fused"])}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    balanced = correct._white_balance(arr)
    sharp, dark = correct._sharpen(balanced), correct._gamma_correct(balanced)
    w_sharp, w_dark = correct._weight_maps(sharp), correct._weight_maps(dark)
    return {
        f"ancuti-fusion-{name}-inputs": [arr, as_uint8(balanced), as_uint8(sharp)],
        f"ancuti-fusion-{name}-fused": [as_uint8(dark), gray(w_sharp / (w_sharp + w_dark)),
                                        correct.ancuti_fusion(arr)],
    }
