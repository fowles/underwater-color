# SPDX-License-Identifier: MIT
"""The figures in docs/methods explain the shipped code, so they must be drawn
from it: a changed method has to change its pictures."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

METHODS = Path(__file__).resolve().parents[1] / "docs" / "methods"
FIGURES = METHODS / "figures"
REDRAW = "uv run python docs/methods/figures/draw.py"
PHOTOS = ("trunkfish", "filefish", "eagle-ray")
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


@pytest.fixture
def figures(monkeypatch):
    """The figure modules, which import each other by bare name."""
    monkeypatch.syspath_prepend(str(FIGURES))
    import common
    import draw
    return common, draw


def _measured() -> dict:
    photos = json.loads((FIGURES / "samples" / "measured.json").read_text())
    assert set(photos) == set(PHOTOS)  # anti-vacuity
    return photos


def test_the_committed_graphs_are_fresh(tmp_path):
    subprocess.run([sys.executable, str(FIGURES / "draw.py"), str(tmp_path)], check=True)
    fresh = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert len(fresh) > 20  # anti-vacuity: the script still draws them
    committed = {p.name: p.read_bytes() for p in FIGURES.glob("*.svg")}
    stale = sorted(n for n in fresh.keys() | committed.keys()
                   if fresh.get(n) != committed.get(n))
    assert not stale, f"stale figures {stale}: run `{REDRAW}`"


@pytest.mark.parametrize("name", PHOTOS)
def test_the_photos_were_made_by_the_current_methods(figures, name):
    """The photo strips come from originals that are not in the repo. Each
    method's result on the small committed copy was recorded when they were
    made; if it moves, they show an older method."""
    _, draw = figures
    then, now = _measured()[name]["digest"], draw.digest(name)
    assert len(now) >= 7  # anti-vacuity: every method but dicam
    assert then.keys() == now.keys()
    moved = [m for m in now if not np.allclose(then[m], now[m], atol=0.02)]
    assert not moved, f"{moved} changed: run `{REDRAW} --originals ...` (see draw.py)"


def test_every_method_doc_shows_every_photo_and_every_figure_is_used():
    from underwater_color.correct import GENERATED_METHODS

    used = set()
    # hue-shift-adaptive is documented and drawn, but only proposed.
    for method in (*GENERATED_METHODS, "hue-shift-adaptive"):
        shown = IMAGE.findall((METHODS / f"{method}.md").read_text())
        assert all(alt.strip() for alt, _ in shown), f"{method}: figure with no alt text"
        targets = {target for _, target in shown}
        missing = [t for t in targets if not (METHODS / t).is_file()]
        assert not missing, f"{method}: missing figure(s) {missing}"
        for photo in PHOTOS:
            assert any(photo in t for t in targets), f"{method} does not show the {photo}"
        used |= {Path(t).name for t in targets}
    drawn = {p.name for p in FIGURES.iterdir() if p.suffix in (".svg", ".jpg")}
    assert drawn == used, f"figures no doc shows: {sorted(drawn - used)}"


def test_the_measured_photos_still_match_the_code():
    """The graphs come from counts of full-size originals that are not in the
    repo. Green and blue only pass through the stretch, so their counts can be
    replayed level by level: a changed percentile, stretch, or rounding means
    the originals must be measured again."""
    from underwater_color import correct

    for photo in _measured().values():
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
                f"measure the originals again: `{REDRAW} --originals ...`")


def test_spreading_levels_moves_no_pixels(figures):
    """The stretched curves are drawn with each level spread over its new
    width. That may only fill gaps: no stretch changes nothing, and a real
    stretch keeps every pixel, within one level of where the code puts it."""
    fig, _ = figures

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
