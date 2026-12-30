# SPDX-License-Identifier: MIT
"""Figures for hue-shift-clarity and hue-shift-clarity-near. Run through draw.py."""
from __future__ import annotations

import cv2
import numpy as np

from common import (
    AXIS, BLUE, EXAMPLES, GRID, HAZE, INK, MUTED, SUBJECT, crop, dot, gray, labels, line,
    measured, path, shown, svg, text,
)
from underwater_color import correct

PROFILE_ROW, PROFILE_X = 0.46, (0.42, 0.86)  # a line across the trunkfish


def _energy(prep: correct._ClarityPrep) -> np.ndarray:
    """The fine-detail energy prep.texture is ramped from."""
    h, w = prep.L.shape
    fine_sigma = max(max(h, w) * correct.CLARITY_FINE_SIGMA_FRAC, 1.0)
    return prep.pool(np.abs(prep.L - cv2.GaussianBlur(prep.L, (0, 0), sigmaX=fine_sigma)))


def _warmth(prep: correct._ClarityPrep) -> tuple[np.ndarray, np.ndarray]:
    bstar = prep.pool(prep.lab[..., 2])
    lo, hi = correct.CLARITY_NEAR_B_LO, correct.CLARITY_NEAR_B_HI
    return bstar, np.clip((bstar - lo) / (hi - lo), 0, 1)


def measure(arr: np.ndarray) -> dict:
    prep = correct._ClarityPrep(arr)
    bstar, _ = _warmth(prep)
    h, w = prep.L.shape
    cols = slice(round(PROFILE_X[0] * w), round(PROFILE_X[1] * w))
    row = round(PROFILE_ROW * h)
    light, blur, gate = (p[row, cols] for p in (prep.L, prep.bl, prep.texture))
    after = np.clip(light + correct.CLARITY_AMOUNT * gate * (light - blur), 0, 100)
    n = 220
    profile = {key: [round(float(part.mean()), 2) for part in np.array_split(p, n)]
               for key, p in (("before", light), ("blur", blur), ("after", after))}
    pct = (10, 50, 90)
    return {"energy": np.percentile(_energy(prep), pct).tolist(),
            "bstar": np.percentile(bstar, pct).tolist(), "profile": profile}


def ramp(title: str, axis: str, ticks: tuple, lo: float, hi: float, key: str,
         below: str, above: str) -> str:
    """A 0-to-1 gate, and where each example photo sits along it."""
    left, right, top, bottom = 90.0, 900.0, 74.0, 214.0

    def px(v: float) -> float:
        return left + (v - ticks[0]) / (ticks[-1] - ticks[0]) * (right - left)

    def py(v: float) -> float:
        return bottom - v * (bottom - top)

    out = [text(30, 30, title, size=16, fill=INK, weight=600), text(left, top - 10, "gate")]
    for v in (0, 0.5, 1):
        out += [line(left, py(v), right, py(v), AXIS if v == 0 else GRID),
                text(left - 8, py(v) + 4, f"{v:g}", anchor="end")]
    out += [text(px(t), bottom + 20, f"{t:g}".replace("-", "−"), anchor="middle") for t in ticks]
    out.append(text((left + right) / 2, bottom + 40, axis, anchor="middle"))
    out += [path([(left, py(0)), (px(lo), py(0)), (px(hi), py(1)), (right, py(1))], BLUE),
            dot(px(lo), py(0), BLUE), dot(px(hi), py(1), BLUE),
            text(px(lo) - 10, py(0) - 12, below, anchor="end"),
            text(px(hi) + 10, py(1) + 22, above)]
    for n, (name, _) in enumerate(EXAMPLES):
        y = bottom + 72 + n * 26
        low, mid, high = measured()[name]["clarity"][key]
        out += [text(left - 8, y + 4, shown(name), fill=INK, anchor="end"),
                line(left, y, right, y),
                line(px(low), y, px(high), y, MUTED, 6, 'stroke-linecap="round"'),
                dot(px(mid), y, INK, 7)]
    out.append(text(left, bottom + 76 + 26 * len(EXAMPLES),
                    "Bars: the middle 80% of each photo. Dots: its median."))
    return svg(306 + 26 * len(EXAMPLES), title, out)


def profile() -> str:
    """Lightness along one line of the trunkfish photo, before and after."""
    p = measured()["trunkfish"]["clarity"]["profile"]
    left, right, top, bottom = 90.0, 900.0, 84.0, 284.0

    def points(values: list[float]) -> list[tuple[float, float]]:
        return [(left + i / (len(values) - 1) * (right - left),
                 bottom - v / 100 * (bottom - top)) for i, v in enumerate(values)]

    out = [text(30, 30, "Clarity pushes lightness away from its local average", size=16,
                fill=INK, weight=600)]
    for v in (0, 25, 50, 75, 100):
        y = bottom - v / 100 * (bottom - top)
        out += [line(left, y, right, y, AXIS if v == 0 else GRID),
                text(left - 8, y + 4, str(v), anchor="end")]
    series = (("before", "before (L)", "#84b9f3"), ("blur", "local average (blur)", "#f47230"),
              ("after", "after (L′)", INK))
    for n, (key, label, color) in enumerate(series):
        x = left + n * 170
        out += [path(points(p[key]), color), line(x, 58, x + 22, 58, color, 3),
                text(x + 30, 62, label, fill=INK)]
    out.append(text((left + right) / 2, bottom + 26,
                    "position along a line across the trunkfish", anchor="middle"))
    return svg(326, "Lightness along a line, before and after clarity", out)


def graphs() -> dict[str, str]:
    return {
        "hue-shift-clarity-profile": profile(),
        "hue-shift-clarity-gate": ramp(
            "Only textured areas get clarity", "fine-detail energy (levels of L)",
            (0, 1, 2, 3, 4, 5, 6), correct.CLARITY_GATE_LO, correct.CLARITY_GATE_HI, "energy",
            "flat", "textured: full clarity"),
        "hue-shift-clarity-labels": labels(["hue-shift", "Gate (white = full)",
                                            "hue-shift-clarity"]),
        "hue-shift-clarity-closeup-labels": labels(["Close-up: hue-shift",
                                                    "Close-up: hue-shift-clarity"]),
        "hue-shift-clarity-near-gate": ramp(
            "Areas that are still blue get less", "b* after hue-shift (blue ← 0 → yellow)",
            tuple(range(-70, 21, 10)), correct.CLARITY_NEAR_B_LO,
            correct.CLARITY_NEAR_B_HI, "bstar", "still blue", "neutral or warm: full"),
        "hue-shift-clarity-near-gates-labels": labels(["Texture gate", "Warmth", "Both combined"]),
        "hue-shift-clarity-near-labels": labels(["hue-shift-clarity", "hue-shift-clarity-near"]),
        "hue-shift-clarity-near-haze-labels": labels(["Distant reef: hue-shift-clarity",
                                                      "Distant reef: hue-shift-clarity-near"]),
    }


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    prep = correct._ClarityPrep(arr)
    _, warmth = _warmth(prep)
    plain, full = correct.hue_shift(arr), correct.hue_shift_clarity(arr)
    near = correct.hue_shift_clarity_near(arr)
    out = {
        f"hue-shift-clarity-{name}": [plain, gray(prep.texture), full],
        f"hue-shift-clarity-{name}-closeup": [crop(f, SUBJECT[name]) for f in (plain, full)],
        f"hue-shift-clarity-near-{name}-gates": [gray(prep.texture), gray(warmth),
                                                 gray(prep.texture * warmth)],
        f"hue-shift-clarity-near-{name}": [full, near],
    }
    if name == "eagle-ray":  # the photo where the two visibly differ
        out[f"hue-shift-clarity-near-{name}-haze"] = [crop(f, HAZE) for f in (full, near)]
    return out
