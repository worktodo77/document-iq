"""Stage the picture-description model for the installer (D-89).

The bundle is a minimal Hugging Face hub cache holding exactly two revisions of
``vikhyatk/moondream2``:

* ``2025-01-09`` (D-85), the model: its code, config and one weights file;
* ``2024-08-26``, which the model's OWN code asks for to load its tokenizer.
  Without it a frozen DocIQ would report the model unavailable on every
  machine but the one it was built on, which is the failure this module exists
  to prevent.

It is copied out of the build machine's hub cache, never downloaded: the build
must not depend on reaching huggingface.co through the office proxy. The
weights are checked against the hash pinned in ``dociq.images.describe`` before
anything is copied, so the installer cannot ship weights the descriptions'
labels do not name.

Stdlib only, and importable without torch: the build driver and the tests both
call it.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

REPO_DIR = "models--vikhyatk--moondream2"
# revision -> the files that revision must provide
REQUIRED = {
    "2025-01-09": ("config.json", "model.safetensors", "hf_moondream.py",
                   "moondream.py", "config.py"),
    "2024-08-26": ("tokenizer.json",),
}


class BundleError(SystemExit):
    """A build-stopping fault. A SystemExit so a build cannot carry on past it."""


def default_hub_cache() -> Path:
    if os.environ.get("HF_HUB_CACHE"):
        return Path(os.environ["HF_HUB_CACHE"])
    home = Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface")
    return home / "hub"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def stage(dest: Path, *, hub_cache: Path | None = None, pinned_sha256: str) -> Path:
    """Copy the two revisions into ``dest`` (a fresh hub cache). Returns ``dest``."""
    src = (hub_cache or default_hub_cache()) / REPO_DIR
    if not src.is_dir():
        raise BundleError(f"the vision model is not in this machine's hub cache: {src}")
    if dest.exists():
        shutil.rmtree(dest)
    out = dest / REPO_DIR
    (out / "refs").mkdir(parents=True)
    for revision, needed in REQUIRED.items():
        ref = src / "refs" / revision
        if not ref.is_file():
            raise BundleError(f"revision {revision} is not cached (no {ref})")
        commit = ref.read_text(encoding="utf-8").strip()
        snap = src / "snapshots" / commit
        missing = [n for n in needed if not (snap / n).is_file()]
        if missing:
            raise BundleError(f"revision {revision} ({commit}) lacks {missing}")
        if revision == "2025-01-09":
            got = sha256_file(snap / "model.safetensors")
            if got != pinned_sha256:
                raise BundleError(
                    f"model.safetensors hashes {got}, but DocIQ pins {pinned_sha256}")
        (out / "refs" / revision).write_text(commit, encoding="utf-8")
        target = out / "snapshots" / commit
        target.mkdir(parents=True)
        # The tokenizer revision contributes its one file; the model revision
        # contributes every file in its snapshot (its code imports siblings,
        # such as layers.py, that no list here would keep up with).
        files = needed if revision == "2024-08-26" else sorted(
            p.name for p in snap.iterdir() if p.is_file())
        for name in files:
            shutil.copy2(snap / name, target / name)
    return dest
