# SPDX-License-Identifier: MIT
"""Figures for channel-stretch, gray-world, and white-patch: the methods that
are one gain per channel. Run through draw.py."""
from __future__ import annotations

import numpy as np

from common import (
    AXIS, BLUE, CHANNELS, EXAMPLES, GRID, INK, MUTED, NOISY, as_uint8, channel_panel, crop,
    dot, labels, line, measured, panel_notes, path, shown, spread, svg, text,
)
from underwater_color import correct


def measure(arr: np.ndarray) -> dict:
    gains, los = correct.channel_gains(arr)
    lin = correct._srgb_to_linear(np.arange(256) / 255.0)
    out = {"channel_stretch": {"gains": gains.tolist(), "los": los.tolist(),
                               "span": [float(np.subtract(*np.percentile(
                                   arr[..., k], [correct.HIGH_PCT, correct.LOW_PCT])))
                                   for k in range(3)]}}
    counts = [np.bincount(arr[..., k].ravel(), minlength=256) for k in range(3)]
    out["linear_mean"] = [float((c * lin).sum() / c.sum()) for c in counts]
    out["linear_white"] = [
        float(lin[int(np.percentile(arr[..., k], correct.WHITE_PATCH_PCT))])
        for k in range(3)]
    return out


def gain_curve() -> str:
    """Gain against how much of the range a channel spans, with the cap."""
    left, right, top, bottom = 90.0, 900.0, 60.0, 260.0
    cap = correct.MAX_CHANNEL_GAIN

    def px(span: float) -> float:
        return left + span / 255 * (right - left)

    def py(gain: float) -> float:
        return bottom - gain / 10 * (bottom - top)

    out = [text(30, 30, "The narrower the channel, the bigger the gain, up to the cap",
                size=16, fill=INK, weight=600), text(left, top - 8, "gain")]
    for g in (0, 2, 4, 6, 8, 10):
        out += [line(left, py(g), right, py(g), AXIS if g == 0 else GRID),
                text(left - 8, py(g) + 4, f"{g}×", anchor="end")]
    out += [text(px(v), bottom + 20, str(v), anchor="middle") for v in (0, 50, 100, 150, 200, 255)]
    out.append(text((left + right) / 2, bottom + 40,
                    f"levels the channel spans ({correct.LOW_PCT}th to {correct.HIGH_PCT}th "
                    "percentile)", anchor="middle"))
    knee = 255 / cap
    uncapped = [(px(s), py(255 / s)) for s in np.linspace(25.5, knee, 30)]
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in uncapped)
    out += [f'<path d="{d}" fill="none" stroke="{MUTED}" stroke-width="1.5" '
            f'stroke-dasharray="6 4"/>',
            text(px(33), py(9), "without the cap"),
            path([(px(0), py(cap)), *[(px(s), py(255 / s)) for s in np.linspace(knee, 255, 80)]],
                 BLUE)]
    # Every other channel crowds the right-hand end, so only red, the channel
    # the cap is about, is named. The capped ones share one label.
    capped = []
    for name, _ in EXAMPLES:
        m = measured()[name]["channel_stretch"]
        x, y = px(m["span"][0]), py(m["gains"][0])
        out.append(dot(x, y, INK, 7))
        if m["gains"][0] >= cap:
            capped.append((x, name))
            continue
        out.append(text(x - 6, y - 13, f"{shown(name)} red, {m['gains'][0]:.1f}×", fill=INK,
                        weight=600))
    names = " and\n".join(shown(name) for _, name in capped)
    for n, words in enumerate(f"{names} red, {cap:.1f}×".split("\n")):
        out.append(text(min(x for x, _ in capped) - 6, py(cap) + 24 + n * 18, words,
                        fill=INK, weight=600))
    return svg(315, "channel-stretch gain as a function of channel span", out)


def stretch_histograms(heading: str, photo: dict) -> str:
    m = photo["channel_stretch"]
    before, after = {}, {}
    for k, (name, _) in enumerate(CHANNELS):
        counts = photo["stages"]["original"][name]["counts"]
        lo, gain, span = m["los"][k], m["gains"][k], m["span"][k]
        before[name] = (np.reshape(counts, (64, 4)).sum(axis=1), lo, lo + span)
        after[name] = (spread(counts, lo, lo + 255 / gain), 0, min(255, span * gain))
    top = 82.0
    gains = ", ".join(f"{n} {g:.1f}×" for (n, _), g in zip(CHANNELS, m["gains"]))
    return svg(367, f"{heading}: channel histograms before and after channel-stretch", [
        text(18, 26, f"{heading}. Gains: {gains}", size=16, fill=INK, weight=600),
        *channel_panel(0, top, 462, "Original", before),
        *channel_panel(498, top, 462, "Stretched", after),
        *panel_notes(top + 254, photo, correct.LOW_PCT, correct.HIGH_PCT)])


def gain_bars(title: str, axis: str, key: str, target_label: str) -> str:
    """Per photo, one linear-light value per channel, the target they are all
    moved to, and the gain that takes."""
    out = [text(30, 30, title, size=16, fill=INK, weight=600)]
    for n, (name, heading) in enumerate(EXAMPLES):
        values = measured()[name][key]
        target = sum(values) / 3 if key == "linear_mean" else 1.0
        top_value = 0.6 if key == "linear_mean" else 1.0
        left, right, top = 40.0 + n * 322, 230.0 + n * 322, 96.0

        def px(v: float) -> float:
            return left + v / top_value * (right - left)

        out.append(text(left - 10, top - 34, f"{heading} ({shown(name)})", fill=INK, size=15, weight=600))
        for t in np.linspace(0, top_value, 3):
            out += [line(px(t), top, px(t), top + 108, AXIS if t == 0 else GRID),
                    text(px(t), top + 126, f"{t:.3g}", anchor="middle")]
        out.append(text(right + 22, top + 126, "gain"))
        for k, (channel, color) in enumerate(CHANNELS):
            y = top + 22 + k * 32
            gain = target / max(values[k], 1e-6)
            out += [text(left - 10, y + 5, channel, fill=INK, anchor="end"),
                    f'<path d="M{left:.1f} {y - 9:.1f}H{max(px(values[k]) - 4, left):.1f}'
                    f'q4 0 4 4v10q0 4 -4 4H{left:.1f}z" fill="{color}"/>',
                    text(right + 22, y + 5,
                         f"{gain:.0f}×" if gain >= 10 else f"{gain:.2f}×",
                         fill=INK, size=15, weight=600)]
        out += [line(px(target), top - 4, px(target), top + 108, MUTED, 1.5,
                     'stroke-dasharray="6 4"'),
                text(px(target), top - 10, f"{target_label} {target:.2f}", anchor="middle")]
    out.append(text(30, 254, axis))
    return svg(268, title, out)


def graphs() -> dict[str, str]:
    return {
        "channel-stretch-gain": gain_curve(),
        **{f"channel-stretch-{name}-steps": stretch_histograms(heading, measured()[name])
           for name, heading in EXAMPLES},
        "channel-stretch-cap-labels": labels(["Original", "With the cap", "Without it"]),
        "gray-world-gains": gain_bars(
            "Every channel's mean is moved to the same gray",
            "Mean of each channel, in linear light (0 to 1).", "linear_mean", "gray"),
        "white-patch-gains": gain_bars(
            "The bright end of every channel is moved to white",
            f"{correct.WHITE_PATCH_PCT:.0f}th percentile of each channel, in linear light "
            "(0 to 1).", "linear_white", "white"),
        "gray-world-labels": labels(["Original", "gray-world", "Close-up of the result"]),
        "white-patch-labels": labels(["Original", "white-patch", "Close-up of the result"]),
    }


def pictures(name: str, arr: np.ndarray) -> dict[str, list[np.ndarray]]:
    los, his = correct._percentile_bounds(arr, correct.LOW_PCT, correct.HIGH_PCT)
    stretched = correct.channel_stretch(arr)
    out = {f"channel-stretch-{name}": [arr, stretched]}
    if name == "trunkfish":  # the filefish never reaches the cap
        uncapped = as_uint8((arr.astype(np.float32) - los) * (255.0 / (his - los)))
        out["channel-stretch-cap"] = [crop(f, NOISY[name]) for f in (arr, stretched, uncapped)]
    for method, run in (("gray-world", correct.gray_world), ("white-patch", correct.white_patch)):
        result = run(arr)
        out[f"{method}-{name}"] = [arr, result, crop(result, NOISY[name])]
    return out
