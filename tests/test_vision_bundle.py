"""D-89: the picture model ships inside the installer, and only the pinned one.

Uses a tiny fake hub cache. The real 3.85 GB copy is exercised by the build's
``--describe-probe`` on the built artifact, not here.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging"))

import vision_bundle  # noqa: E402

from dociq.images import describe as dsc  # noqa: E402

MODEL_COMMIT = "a" * 40
TOK_COMMIT = "b" * 40
WEIGHTS = b"not really weights"


def _fake_cache(root: Path, *, with_tokenizer=True, extra_model_file=True) -> Path:
    repo = root / vision_bundle.REPO_DIR
    (repo / "refs").mkdir(parents=True)
    (repo / "refs" / "2025-01-09").write_text(MODEL_COMMIT)
    snap = repo / "snapshots" / MODEL_COMMIT
    snap.mkdir(parents=True)
    for name in vision_bundle.REQUIRED["2025-01-09"]:
        (snap / name).write_bytes(WEIGHTS if name == "model.safetensors" else b"x")
    if extra_model_file:
        (snap / "layers.py").write_text("# imported by the model's own code")
    if with_tokenizer:
        (repo / "refs" / "2024-08-26").write_text(TOK_COMMIT)
        tok = repo / "snapshots" / TOK_COMMIT
        tok.mkdir(parents=True)
        (tok / "tokenizer.json").write_text("{}")
    return root


PIN = hashlib.sha256(WEIGHTS).hexdigest()


def test_stages_both_revisions_and_every_model_file(tmp_path):
    cache = _fake_cache(tmp_path / "hub")
    out = vision_bundle.stage(tmp_path / "out", hub_cache=cache, pinned_sha256=PIN)
    repo = out / vision_bundle.REPO_DIR
    assert (repo / "refs" / "2025-01-09").read_text() == MODEL_COMMIT
    assert (repo / "refs" / "2024-08-26").read_text() == TOK_COMMIT
    assert (repo / "snapshots" / TOK_COMMIT / "tokenizer.json").is_file()
    # A sibling module the model's code imports is kept although no list names it.
    assert (repo / "snapshots" / MODEL_COMMIT / "layers.py").is_file()
    assert (repo / "snapshots" / MODEL_COMMIT / "model.safetensors").read_bytes() == WEIGHTS


def test_refuses_weights_that_are_not_the_pinned_ones(tmp_path):
    cache = _fake_cache(tmp_path / "hub")
    with pytest.raises(vision_bundle.BundleError, match="pins"):
        vision_bundle.stage(tmp_path / "out", hub_cache=cache, pinned_sha256="0" * 64)


def test_refuses_without_the_tokenizer_revision(tmp_path):
    """The failure D-89 exists to prevent: an installer that loads the model on
    the build machine only."""
    cache = _fake_cache(tmp_path / "hub", with_tokenizer=False)
    with pytest.raises(vision_bundle.BundleError, match="2024-08-26"):
        vision_bundle.stage(tmp_path / "out", hub_cache=cache, pinned_sha256=PIN)


def test_the_installed_app_loads_from_its_own_copy(monkeypatch, tmp_path):
    shipped = tmp_path.joinpath(*dsc.BUNDLED_MODEL_SUBDIR)
    shipped.mkdir(parents=True)
    monkeypatch.delenv("DOCIQ_VISION_MODEL_DIR", raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert dsc.model_cache_dir() == str(shipped)
    monkeypatch.setenv("DOCIQ_VISION_MODEL_DIR", str(tmp_path / "override"))
    assert dsc.model_cache_dir() == str(tmp_path / "override")


def test_a_checkout_uses_the_users_own_cache(monkeypatch):
    monkeypatch.delenv("DOCIQ_VISION_MODEL_DIR", raising=False)
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    assert dsc.model_cache_dir() is None


def test_the_pin_matches_the_trial_record():
    """D-85's weights, as hashed when D-89 was recorded."""
    assert dsc.PINNED_WEIGHTS_SHA256 == (
        "23e2e6498a058d12832e119dc97a1d2f14936b4ccf77b8492bc0fefba49ea8bb")
