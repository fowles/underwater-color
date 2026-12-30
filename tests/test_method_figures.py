# SPDX-License-Identifier: MIT
"""The figures in docs/methods explain the shipped code, so they must be drawn
from it: a changed constant has to change the picture."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

METHODS = Path(__file__).resolve().parents[1] / "docs" / "methods"
FIGURES = METHODS / "figures"
SCRIPT = FIGURES / "hue_shift.py"


def test_the_committed_hue_shift_figures_are_fresh(tmp_path):
    subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], check=True)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert len(names) == 6  # anti-vacuity: the script still draws them
    stale = []
    for name in names:
        fresh, committed = tmp_path / name, FIGURES / name
        if name.endswith(".svg"):
            same = fresh.read_bytes() == committed.read_bytes()
        else:  # JPEG bytes vary with the encoder's version; pixels barely do
            a, b = (np.asarray(Image.open(p)).astype(int) for p in (fresh, committed))
            same = a.shape == b.shape and np.abs(a - b).mean() < 1
        if not same:
            stale.append(name)
    assert not stale, (f"stale figures {stale}: run "
                       "`uv run python docs/methods/figures/hue_shift.py`")


def test_every_figure_a_method_doc_shows_exists():
    shown = [(page.name, target) for page in METHODS.glob("*.md")
             for target in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", page.read_text())]
    assert len(shown) >= 6  # anti-vacuity: the pattern still matches images
    missing = [s for s in shown if not (METHODS / s[1]).is_file()]
    assert not missing, f"missing figure(s): {missing}"


def test_the_measured_photos_still_match_the_code():
    """The graphs come from counts of full-size originals that are not in the
    repo. Green and blue only pass through the stretch, so their counts can be
    replayed level by level: a changed percentile, stretch, or rounding means
    the originals must be measured again."""
    from underwater_color import correct

    photos = json.loads((FIGURES / "samples" / "hue-shift-measured.json").read_text())
    assert set(photos) == {"trunkfish", "filefish"}  # anti-vacuity
    for photo in photos.values():
        w, h = photo["size"]
        assert w * h > 10_000_000  # full size, not the 1200 px copies
        for name in "GB":
            before, after = (np.array(photo["stages"][s][name]["counts"])
                             for s in ("original", "stretched"))
            assert before.sum() == after.sum() == w * h
            plane = np.repeat(np.arange(256, dtype=np.uint8), before)
            arr = np.repeat(plane[:, None, None], 3, axis=2)
            replayed = np.bincount(correct.hue_shift(arr)[..., 1].ravel(), minlength=256)
            assert np.array_equal(replayed, after), (
                "measure the originals again: see docs/methods/figures/hue_shift.py")


def test_spreading_levels_moves_no_pixels():
    """The stretched curves are drawn with each level spread over its new
    width. That may only fill gaps: no stretch changes nothing, and a real
    stretch keeps every pixel, within one level of where the code puts it."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("hue_shift_figures", SCRIPT)
    fig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fig)

    counts = np.random.default_rng(3).integers(0, 1000, 256)
    assert np.allclose(fig.spread(counts, 0, 255), counts.reshape(64, 4).sum(axis=1))
    for photo in fig.measured().values():
        for name in "RGB":
            rebuilt = photo["stages"]["red rebuilt"][name]
            drawn = fig.spread(rebuilt["counts"], *rebuilt["span"])
            real = np.reshape(photo["stages"]["stretched"][name]["counts"], (64, 4)).sum(axis=1)
            assert np.isclose(drawn.sum(), real.sum())
            # mean distance pixels were moved, in levels
            moved = np.abs(np.cumsum(drawn - real)).sum() * 4 / real.sum()
            assert moved < 1, (name, moved)
