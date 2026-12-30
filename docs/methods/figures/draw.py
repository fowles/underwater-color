# SPDX-License-Identifier: MIT
"""Draw every figure in docs/methods from the shipped code, so none can drift
from it.

    uv run python docs/methods/figures/draw.py [OUT_DIR]

draws the graphs, from the library's constants and samples/measured.json. The
committed ones must match a fresh run (tests/test_method_figures.py).

The photos and their measurements come from full-size originals that are not
in this repo. After changing a method, run it on them again (about a minute;
needs the DICAM checkpoint from `underwater-color init`):

    uv run python docs/methods/figures/draw.py --originals \\
        trunkfish=ORIGINAL filefish=ORIGINAL eagle-ray=ORIGINAL
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import Future
from pathlib import Path

import numpy as np

import classical
import clarity
import common
import fusion
import hue_shift
import hue_shift_adaptive
import network
from underwater_color import correct
from underwater_color._imageio import open_image
from underwater_color._pool import interruptible_pool

MODULES = (hue_shift, hue_shift_adaptive, classical, clarity, fusion, network)


def digest(name: str) -> dict[str, list[float]]:
    """Every method's mean and spread on the small committed copy of a photo:
    recorded beside the measurements, so a changed method shows up as stale
    without the originals. DICAM is left out: it needs its checkpoint."""
    arr = common.load(name)
    out = {}
    methods = {**correct.GENERATED_METHODS, "hue-shift-adaptive": hue_shift_adaptive.enhance}
    for method, run in methods.items():
        if method != "dicam":
            result = run(arr).reshape(-1, 3)
            out[method] = [round(float(v), 3) for v in
                           (*result.mean(axis=0), *result.std(axis=0))]
    return out


def from_original(name: str, path: str) -> dict:
    arr = np.asarray(open_image(Path(path)).convert("RGB"))
    for module in MODULES:
        for stem, frames in module.pictures(name, arr).items():
            common.strip(frames).save(common.HERE / f"{stem}.jpg", quality=88)
    return {"size": [arr.shape[1], arr.shape[0]], "digest": digest(name),
            **hue_shift.measure(arr), **classical.measure(arr),
            "adaptive": hue_shift_adaptive.measure(arr),
            "clarity": clarity.measure(arr), "fusion": fusion.measure(arr),
            "network": network.measure(arr)}


def from_originals(paths: dict[str, str]) -> None:
    names = [name for name, _ in common.EXAMPLES]
    if sorted(paths) != sorted(names):
        raise SystemExit(f"--originals needs exactly these photos: {names}")
    with interruptible_pool(len(names)) as pool:
        jobs: dict[str, Future] = {n: pool.submit(from_original, n, paths[n]) for n in names}
        out = {n: job.result() for n, job in jobs.items()}
    common.MEASURED.write_text(json.dumps(out) + "\n", encoding="utf-8")


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for module in MODULES:
        for stem, drawing in module.graphs().items():
            (out_dir / f"{stem}.svg").write_text(drawing, encoding="utf-8")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--originals"]:
        from_originals(dict(a.split("=", 1) for a in args[1:]))
        args = []
    main(Path(args[0]) if args else common.HERE)
