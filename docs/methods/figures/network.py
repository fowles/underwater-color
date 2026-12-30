# SPDX-License-Identifier: MIT
"""Figures for dicam. Its photos need the checkpoint (`underwater-color init`).
Run through draw.py."""
from __future__ import annotations

import threading

import cv2
import numpy as np

from common import (
    AXIS, CHANNELS, EXAMPLES, GRID, INK, SUBJECT, as_uint8, crop, labels, line, measured,
    svg, text,
)
from underwater_color import dicam

_TRANSFER = dicam.transfer
_SPYING = threading.Lock()  # run() swaps a module attribute


def run(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(DICAM's small input, its small output, the full-size result); the
    small ones are floats in [0, 1]."""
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
    return seen["small"], seen["out"], result


def measure(arr: np.ndarray) -> dict:
    small, out, _ = run(arr)
    change = (out - small).reshape(-1, 3) * 255
    return {"darker": np.minimum(change, 0).mean(axis=0).tolist(),
            "brighter": np.maximum(change, 0).mean(axis=0).tolist()}


def changes() -> str:
    """How far DICAM moves each channel on average, down and up."""
    top, zero = 78.0, 160.0
    scale = 280.0 / 150  # px per level

    out = [text(30, 30, "What DICAM changes in each channel", size=16, fill=INK, weight=600)]
    for n, (name, heading) in enumerate(EXAMPLES):
        x0 = zero + n * 460
        out.append(text(x0 - 90, top - 16, f"{heading} ({name})", fill=INK, size=15, weight=600))
        for t in (-30, 0, 50, 100, 150):
            x = x0 + t * scale
            out += [line(x, top, x, top + 108, AXIS if t == 0 else GRID),
                    text(x, top + 126, f"{t:+d}".replace("-", "−") if t else "0",
                         anchor="middle")]
        change = measured()[name]["network"]
        for k, (channel, color) in enumerate(CHANNELS):
            y = top + 22 + k * 32
            down, up = change["darker"][k] * scale, change["brighter"][k] * scale
            out += [text(x0 - 74, y + 5, channel, fill=INK, anchor="end"),
                    f'<rect x="{x0 + down:.1f}" y="{y - 9:.1f}" width="{up - down:.1f}" '
                    f'height="18" fill="{color}"/>']
    out.append(text(70, top + 156, "Average levels taken away (left of 0, done by multiplying) "
                    "and added (right of 0)."))
    return svg(248, "Average change DICAM makes to each channel", out)


def graphs() -> dict[str, str]:
    return {"dicam-changes": changes(),
            "dicam-steps-labels": labels(["1. Shrunk photo", "2. DICAM's output",
                                          "3. Color to add"]),
            "dicam-closeup-labels": labels(["Result", "Close-up: DICAM's output",
                                            "Close-up: result"])}


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    small, out, result = run(arr)
    h, w = arr.shape[:2]
    enlarged = cv2.resize(as_uint8(out * 255), (w, h), interpolation=cv2.INTER_LINEAR)
    box = (SUBJECT[name][0], SUBJECT[name][1], 0.16)
    return {f"dicam-{name}-steps": [as_uint8(small * 255), as_uint8(out * 255),
                                    as_uint8((out - small) * 255)],
            f"dicam-{name}-closeup": [result, crop(enlarged, box), crop(result, box)]}
