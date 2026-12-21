"""Run the local vision model over the collected pictures (D-84 to D-88, A-28).

**The model** is Moondream2, revision ``2025-01-09`` (D-85), loaded OFFLINE,
by name and pinned revision with ``local_files_only``, from a Hugging Face cache
folder: the one named by ``DOCIQ_VISION_MODEL_DIR`` when set (the copy shipped
with DocIQ), otherwise the user's default cache. It is loaded by name rather
than by folder path because transformers 4.49 does not copy the model's own
helper modules when its code is loaded from a path. Nothing is fetched at run
time. Every description records the model, the SHA-256 of its weights and the
device that wrote it, because the same picture can be worded differently on
another device or library version (measured: ``docs/verification/
vlm_trial_2026-12-20.md``), which is why the output sits outside the claim (D-86).

**No GPU (D-88).** The first few unique pictures are described on the CPU and
timed; the median of THOSE timings, on THIS machine, gives the estimate for the
rest, and the operator is asked through ``confirm_cpu(remaining, seconds)``.
With nobody to ask (``confirm_cpu is None``: a headless or harness run) the rest
are skipped, which is the safe end: no run silently turns into a day of CPU
time. The pictures already described are kept.

**Failures are never silent.** A missing library, missing weights or a picture
the model fails on each leave a status and a note in the output.

``torch`` and ``transformers`` are imported only inside the functions that need
them, so DocIQ imports, and runs everything else, without them.
"""

from __future__ import annotations

import hashlib
import os
import sys
import statistics
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from dociq.images.collect import Collection, ImageRef, load

__all__ = [
    "MODEL_ID",
    "MODEL_REVISION",
    "PROMPT",
    "CPU_SAMPLE",
    "VisionUnavailable",
    "Describer",
    "DescribedImage",
    "DescriptionRun",
    "gpu_available",
    "force_offline",
    "moondream_factory",
    "describe_all",
]

MODEL_ID = "vikhyatk/moondream2"
MODEL_REVISION = "2025-01-09"
PROMPT = ("Describe this image in plain sentences: what it shows, the objects, equipment, "
          "materials and structures in it, what any people are doing, and any text you can "
          "read exactly as written. Only state what is visible.")
"""The trial's neutral prompt. An earlier wording that named the documents'
subject leaked that subject into descriptions, so the prompt names none."""

CPU_SAMPLE = 3
"""Unique pictures timed on the CPU before the operator is asked."""

STATUS_DONE = "described"
STATUS_FAILED = "model failed on this picture"
STATUS_NOT_RUN = "not described"


class VisionUnavailable(RuntimeError):
    """The model cannot be loaded here: a library or the weights are missing."""


class Describer(Protocol):
    model: str
    weights_sha256: str
    device: str

    def describe(self, image: bytes) -> str: ...


@dataclass(frozen=True, slots=True)
class DescribedImage:
    ref: ImageRef
    sha256: str
    description: str
    status: str
    note: str = ""


@dataclass(frozen=True, slots=True)
class DescriptionRun:
    rows: tuple[DescribedImage, ...]
    outcome: str
    """One plain sentence for the digest and the log: what happened and why."""
    model: str = ""
    weights_sha256: str = ""
    device: str = ""
    unique_described: int = 0
    seconds: float = 0.0
    cpu_estimate_s: float | None = None


def gpu_available() -> bool:
    try:
        import torch
    except Exception:
        return False
    try:
        return bool(torch.cuda.is_available())
    except Exception:
        return False


PINNED_WEIGHTS_SHA256 = "23e2e6498a058d12832e119dc97a1d2f14936b4ccf77b8492bc0fefba49ea8bb"
"""SHA-256 of ``model.safetensors`` at revision 2025-01-09 (D-85, D-89). The
loader refuses any other weights, so a description's label always names the
weights that wrote it, and a damaged installer copy is caught, not used."""

BUNDLED_MODEL_SUBDIR = ("models", "vision")
"""Where the installer puts the staged hub cache, under the frozen bundle (D-89)."""


def model_cache_dir() -> str | None:
    """The hub cache to load from: the operator's override, else the copy shipped
    in the installer, else None (the user's own hub cache, a development checkout)."""
    env = os.environ.get("DOCIQ_VISION_MODEL_DIR")
    if env:
        return env
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        shipped = Path(bundle).joinpath(*BUNDLED_MODEL_SUBDIR)
        if shipped.is_dir():
            return str(shipped)
    return None


def _weights_dir() -> Path:
    env = model_cache_dir()
    if env:
        if not Path(env).is_dir():
            raise VisionUnavailable(f"DOCIQ_VISION_MODEL_DIR names no folder: {env}")
        # Every hub client in the process, the tokenizer's included, reads here.
        os.environ["HF_HUB_CACHE"] = env
        os.environ["HUGGINGFACE_HUB_CACHE"] = env
        try:
            import huggingface_hub.constants as hub_constants

            hub_constants.HF_HUB_CACHE = env
            hub_constants.HUGGINGFACE_HUB_CACHE = env
        except Exception:
            pass
    try:
        from huggingface_hub import snapshot_download

        return Path(snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_files_only=True,
                                      cache_dir=env or None))
    except Exception as exc:
        raise VisionUnavailable(
            f"the {MODEL_ID} weights (revision {MODEL_REVISION}) are not on this "
            f"machine ({type(exc).__name__})") from exc


def _hash_weights(folder: Path) -> str:
    h = hashlib.sha256()
    files = sorted(folder.glob("*.safetensors"))
    if not files:
        raise VisionUnavailable(f"no .safetensors weights in {folder}")
    for f in files:
        with f.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 22), b""):
                h.update(chunk)
    return h.hexdigest()


def force_offline() -> None:
    """No network, ever (D-87). Set BEFORE huggingface_hub reads its settings, and
    on its constants too in case something imported it earlier in this process.
    Needed because the model's own code asks the hub for a tokenizer from a
    second revision (2024-08-26): online it would download it; offline it reads
    the cached copy or fails loudly."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    try:
        import huggingface_hub.constants as hub_constants

        hub_constants.HF_HUB_OFFLINE = True
    except Exception:
        pass


class _Moondream:
    def __init__(self, device: str) -> None:
        force_offline()
        try:
            import torch
            from transformers import AutoModelForCausalLM
        except Exception as exc:
            raise VisionUnavailable(f"the vision libraries are not installed ({exc})") from exc
        folder = _weights_dir()
        self.weights_sha256 = _hash_weights(folder)
        if self.weights_sha256 != PINNED_WEIGHTS_SHA256:
            raise VisionUnavailable(
                "the model weights on this machine are not the pinned ones "
                f"(SHA-256 {self.weights_sha256[:12]}..., expected "
                f"{PINNED_WEIGHTS_SHA256[:12]}...)")
        self.model = f"{MODEL_ID}@{MODEL_REVISION}"
        self.device = device
        dtype = torch.float16 if device == "cuda" else torch.float32
        try:
            self._m = AutoModelForCausalLM.from_pretrained(
                MODEL_ID, revision=MODEL_REVISION, trust_remote_code=True,
                local_files_only=True, cache_dir=model_cache_dir(),
                torch_dtype=dtype, device_map={"": device}).eval()
        except Exception as exc:
            raise VisionUnavailable(f"the model would not load ({type(exc).__name__}: {exc})"[:300]) from exc

    def describe(self, image: bytes) -> str:
        import io

        from PIL import Image

        with Image.open(io.BytesIO(image)) as im:
            rgb = im.convert("RGB")
        return " ".join(str(self._m.query(rgb, PROMPT)["answer"]).split())


def moondream_factory(device: str) -> Describer:
    return _Moondream(device)


def describe_all(
    source_root: str | Path,
    collection: Collection,
    *,
    factory: Callable[[str], Describer] = moondream_factory,
    has_gpu: Callable[[], bool] = gpu_available,
    confirm_cpu: Callable[[int, float], bool] | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> DescriptionRun:
    refs = collection.refs
    if not refs:
        return DescriptionRun((), "No pictures to describe.")
    device = "cuda" if has_gpu() else "cpu"
    t0 = clock()
    try:
        describer = factory(device)
    except VisionUnavailable as exc:
        return DescriptionRun(_not_run(source_root, refs, str(exc), collection.scratch_dir),
                              f"Pictures were not described: {exc}.", device=device)

    by_hash: dict[str, DescribedImage] = {}
    timings: list[float] = []
    rows: list[DescribedImage] = []
    stop_reason = ""
    estimate: float | None = None
    for ref in refs:
        try:
            data, sha = load(source_root, ref, scratch_dir=collection.scratch_dir)
        except Exception as exc:
            rows.append(DescribedImage(ref, "", "", STATUS_NOT_RUN,
                                       f"the picture could not be read ({type(exc).__name__})"))
            continue
        if sha in by_hash:
            first = by_hash[sha]
            rows.append(DescribedImage(ref, sha, first.description, first.status, first.note))
            continue
        if stop_reason:
            row = DescribedImage(ref, sha, "", STATUS_NOT_RUN, stop_reason)
        else:
            t = clock()
            try:
                row = DescribedImage(ref, sha, describer.describe(data), STATUS_DONE)
            except Exception as exc:
                row = DescribedImage(ref, sha, "", STATUS_FAILED,
                                     f"{type(exc).__name__}: {exc}"[:200])
            timings.append(clock() - t)
            if device == "cpu" and len(timings) == CPU_SAMPLE:
                remaining = _unique_remaining(source_root, refs, by_hash, sha, ref,
                                              collection.scratch_dir)
                if remaining:
                    estimate = statistics.median(timings) * remaining
                    if confirm_cpu is None:
                        stop_reason = (f"no GPU on this machine and no operator to ask; "
                                       f"{remaining} more would take about {_hours(estimate)}")
                    elif not confirm_cpu(remaining, estimate):
                        stop_reason = (f"no GPU; the operator chose not to spend about "
                                       f"{_hours(estimate)} on {remaining} more on the CPU")
        by_hash[sha] = row
        rows.append(row)
    described = sum(1 for r in by_hash.values() if r.status == STATUS_DONE)
    failed = sum(1 for r in by_hash.values() if r.status == STATUS_FAILED)
    outcome = (f"{described} unique picture(s) described on the {device.upper()} "
               f"by {describer.model}")
    if failed:
        outcome += f"; the model failed on {failed}"
    if stop_reason:
        outcome += f"; the rest were not described: {stop_reason}"
    return DescriptionRun(tuple(rows), outcome + ".", describer.model, describer.weights_sha256,
                          device, described, round(clock() - t0, 1), estimate)


def _unique_remaining(source_root: str | Path, refs: Iterable[ImageRef],
                      done: dict[str, DescribedImage], current: str, upto: ImageRef,
                      scratch_dir: Path | None = None) -> int:
    """Unique pictures after ``upto`` not yet described. Reads their bytes to hash
    them, which costs seconds, against the hours being estimated."""
    seen = set(done) | {current}
    after = False
    n = 0
    for r in refs:
        if after:
            try:
                _, sha = load(source_root, r, scratch_dir=scratch_dir)
            except Exception:
                continue
            if sha not in seen:
                seen.add(sha)
                n += 1
        elif r is upto:
            after = True
    return n


def _not_run(source_root: str | Path, refs: Iterable[ImageRef], why: str,
             scratch_dir: Path | None = None) -> tuple[DescribedImage, ...]:
    out = []
    for r in refs:
        try:
            _, sha = load(source_root, r, scratch_dir=scratch_dir)
        except Exception:
            sha = ""
        out.append(DescribedImage(r, sha, "", STATUS_NOT_RUN, why))
    return tuple(out)


def _hours(seconds: float) -> str:
    if seconds < 90 * 60:
        return f"{max(1, round(seconds / 60))} minute(s)"
    return f"{seconds / 3600:.1f} hour(s)"
