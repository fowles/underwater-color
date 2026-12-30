# SPDX-License-Identifier: MIT
"""Figures for dicam. Its photos need the checkpoint (`underwater-color init`).
Run through draw.py."""
from __future__ import annotations

import math
import threading

import cv2
import numpy as np

from common import (
    AXIS, EXAMPLES, GRID, INK, CHANNELS, SUBJECT, as_uint8, crop, dot, labels, line,
    measured, svg, text,
)
from underwater_color import dicam

_TRANSFER = dicam.transfer
_SPYING = threading.Lock()  # run() swaps a module attribute
FULL_SCALE = 10.0  # the ratio drawn as white; its inverse is black


def run(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(DICAM's own small output, the ratio map as applied, the result)."""
    seen = {}

    def spy(full, small, out):
        seen.update(small=small, out=out)
        return _TRANSFER(full, small, out)

    with _SPYING:
        dicam.transfer = spy
        try:
            result = dicam.enhance(arr)
        finally:
            dicam.transfer = _TRANSFER
    ratio = np.clip((seen["out"] + dicam.RATIO_EPS) / (seen["small"] + dicam.RATIO_EPS),
                    0.0, dicam.RATIO_CLIP)
    return as_uint8(seen["out"] * 255), ratio, result


def measure(arr: np.ndarray) -> dict:
    _, ratio, _ = run(arr)
    return {"ratio": np.median(ratio.reshape(-1, 3), axis=0).tolist()}


def ratios() -> str:
    """The median multiplier per channel, on a log scale around 1."""
    left, right = 150.0, 900.0

    def px(v: float) -> float:
        return left + math.log(v / 0.5) / math.log(FULL_SCALE / 0.5) * (right - left)

    out = [text(30, 30, "What DICAM multiplies each channel by", size=16, fill=INK, weight=600)]
    for t in (0.5, 1, 2, 5, 10):
        out += [line(px(t), 56, px(t), 122, AXIS if t == 1 else GRID),
                text(px(t), 142, f"{t:g}×", anchor="middle")]
    for n, (name, _) in enumerate(EXAMPLES):
        y = 74.0 + n * 32
        out += [text(left - 14, y + 4, name, fill=INK, anchor="end"), line(left, y, right, y)]
        values = measured()[name]["network"]["ratio"]
        out += [dot(px(v), y, color, 8) for v, (_, color) in zip(values, CHANNELS)]
    for n, (label, color) in enumerate((("red", CHANNELS[0][1]), ("green", CHANNELS[1][1]),
                                        ("blue", CHANNELS[2][1]))):
        out += [dot(660 + n * 80, 26, color, 6), text(672 + n * 80, 30, label, fill=INK)]
    out.append(text(left, 168, "Median over the photo, log scale. 1× leaves the channel alone; "
                    f"{dicam.RATIO_CLIP:.0f}× is the most the library allows."))
    return svg(184, "DICAM's median per-channel ratio", out)


def graphs() -> dict[str, str]:
    return {"dicam-ratios": ratios(),
            "dicam-steps-labels": labels(["1. Shrunk photo", "2. DICAM's output",
                                          "3. Ratio (gray = 1×)"]),
            "dicam-closeup-labels": labels(["Result", "Close-up: DICAM's output",
                                            "Close-up: result"])}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    small, ratio, result = run(arr)
    # Log scale, so halving and doubling sit equally far from mid-gray.
    shown = as_uint8(127.5 * (1 + np.log(np.maximum(ratio, 1e-3)) / math.log(FULL_SCALE)))
    shrunk = as_uint8(dicam.work_input(arr) * 255)
    h, w = arr.shape[:2]
    enlarged = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    box = (SUBJECT[name][0], SUBJECT[name][1], 0.16)
    return {f"dicam-{name}-steps": [shrunk, small, shown],
            f"dicam-{name}-closeup": [result, crop(enlarged, box), crop(result, box)]}
