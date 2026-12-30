# SPDX-License-Identifier: MIT
import threading
import numpy as np
import pytest

torch = pytest.importorskip("torch")
import underwater_color.dicam as dc


@pytest.fixture(autouse=True)
def _clean():
    dc.reset_singleton_for_test()
    yield
    dc.reset_singleton_for_test()


class _IdentityNet(torch.nn.Module):
    def forward(self, x):
        return x


def test_preflight_missing_checkpoint_hard_fails(monkeypatch, tmp_path):
    # point at a path that does not exist -> _build_and_load must raise
    ckpt = tmp_path / "absent.pth"
    monkeypatch.setattr(dc, "checkpoint_path", lambda: ckpt)
    with pytest.raises(RuntimeError) as e:
        dc.preflight()
    msg = str(e.value)
    assert "download_checkpoint" in msg and "checkpoint" in msg.lower()
    assert str(ckpt) in msg  # message must name the actual checkpoint path


def test_preflight_corrupt_checkpoint_names_path(monkeypatch, tmp_path):
    # a present-but-corrupt checkpoint fails inside torch.load (not FileNotFound);
    # the RuntimeError must still name the path so the user knows which file.
    ckpt = tmp_path / "DICAM_60.pt"
    ckpt.write_bytes(b"not a real checkpoint")
    monkeypatch.setattr(dc, "checkpoint_path", lambda: ckpt)
    with pytest.raises(RuntimeError) as e:
        dc.preflight()
    assert str(ckpt) in str(e.value) and "download_checkpoint" in str(e.value)


def test_enhance_shape_dtype_with_fake_model(monkeypatch):
    monkeypatch.setattr(dc, "_build_and_load", lambda: _IdentityNet().eval())
    arr = (np.random.rand(30, 47, 3) * 255).astype(np.uint8)
    out = dc.enhance(arr)
    assert out.shape == arr.shape and out.dtype == np.uint8


def test_model_loaded_once(monkeypatch):
    calls = {"n": 0}
    def _load():
        calls["n"] += 1
        return _IdentityNet().eval()
    monkeypatch.setattr(dc, "_build_and_load", _load)
    arr = (np.random.rand(16, 16, 3) * 255).astype(np.uint8)
    dc.enhance(arr); dc.enhance(arr)
    assert calls["n"] == 1


def test_enhance_serialized_under_lock(monkeypatch):
    monkeypatch.setattr(dc, "_build_and_load", lambda: _IdentityNet().eval())
    assert isinstance(dc._LOCK, type(threading.Lock()))


def test_download_checkpoint_skips_when_present(monkeypatch, tmp_path):
    dest = tmp_path / "DICAM_60.pt"
    dest.write_bytes(b"already here")
    monkeypatch.setattr(dc, "checkpoint_path", lambda: dest)
    monkeypatch.setattr(dc, "_verify_sha256", lambda p: True)
    def _boom(*a, **k):
        raise AssertionError("should not download when present + valid")
    monkeypatch.setattr(dc, "_fetch", _boom)
    assert dc.download_checkpoint(log=lambda *a: None) == dest


def test_download_checkpoint_fetches_when_absent(monkeypatch, tmp_path):
    dest = tmp_path / "DICAM_60.pt"
    monkeypatch.setattr(dc, "checkpoint_path", lambda: dest)
    calls = {"n": 0}
    def _fetch(url, out):
        calls["n"] += 1
        out.write_bytes(b"downloaded")
    monkeypatch.setattr(dc, "_fetch", _fetch)
    monkeypatch.setattr(dc, "_verify_sha256", lambda p: True)
    dc.download_checkpoint(log=lambda *a: None)
    assert calls["n"] == 1 and dest.exists()


def test_transfer_rounds_rather_than_truncates():
    """Truncating would darken every photo by about half a level."""
    arr = np.random.default_rng(9).integers(20, 180, size=(64, 64, 3), dtype=np.uint8)
    small = dc.work_input(arr)
    out_small = small * 0.837
    exact = arr * ((out_small + dc.GAIN_EPS) / (small + dc.GAIN_EPS))
    error = dc.transfer(arr, small, out_small) - exact
    assert np.abs(error).max() <= 0.501
    assert abs(error.mean()) < 0.02


def test_transfer_reproduces_the_network_when_nothing_was_shrunk():
    """At the working size there is no detail to add back, so the result is
    DICAM's own output, however large the change."""
    rng = np.random.default_rng(3)
    arr = rng.integers(0, 256, size=(40, 60, 3), dtype=np.uint8)
    arr[..., 0] //= 64  # almost no red
    out_small = rng.random((40, 60, 3), dtype=np.float32)
    got = dc.transfer(arr, dc.work_input(arr), out_small)
    assert np.abs(got - out_small * 255).max() <= 1.0


def _red_starved(noise: int):
    """A gray scene seen through water that took all but a trace of red, with
    pixel-level texture, and the neutral picture DICAM would make of it."""
    rng = np.random.default_rng(5)
    gray = np.tile(np.linspace(60, 180, 512), (512, 1)) + rng.normal(0, 12, (512, 512))
    arr = np.stack([rng.integers(0, noise + 1, gray.shape), gray, gray], axis=2)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    small = dc.work_input(arr, longest=128)
    return arr, small, np.repeat(small[..., 1:2], 3, axis=2)


def test_transfer_restores_a_channel_that_is_nearly_zero():
    """Any capped gain on red's 0-3 levels would leave the photo cyan."""
    arr, small, neutral = _red_starved(noise=3)
    means = dc.transfer(arr, small, neutral).reshape(-1, 3).mean(axis=0)
    assert abs(means[0] - means[1]) < 2


def test_transfer_takes_added_color_detail_from_brightness_not_noise():
    """The rebuilt red follows the scene's texture; amplified, red's own noise
    would swamp it."""
    arr, small, neutral = _red_starved(noise=3)
    out = dc.transfer(arr, small, neutral).astype(float)
    red, green = (out[..., k] - out[..., k].mean(axis=0) for k in (0, 1))
    assert np.corrcoef(red.ravel(), green.ravel())[0, 1] > 0.95
    assert np.abs(out[..., 0] - out[..., 1]).max() < 30
