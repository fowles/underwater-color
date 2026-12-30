# SPDX-License-Identifier: MIT
"""The figures in docs/methods explain the shipped code, so they must be drawn
from it: a changed constant has to change the picture."""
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
    assert len(names) == 4  # anti-vacuity: the script still draws them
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
    assert len(shown) >= 4  # anti-vacuity: the pattern still matches images
    missing = [s for s in shown if not (METHODS / s[1]).is_file()]
    assert not missing, f"missing figure(s): {missing}"
