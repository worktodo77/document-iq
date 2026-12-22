"""The fingerprint of everything that decides what text a file yields (D-93, A-34).

Text saved by an earlier run may be used again only while this is unchanged. It
covers what :class:`~dociq.contracts.RunConfig` cannot: the reading code itself,
the libraries it calls and the Python that runs it. A fix to an extractor
therefore stops reuse without anybody having to remember to raise a number.

It fails toward re-reading. If any part cannot be established the fingerprint is
``None``, and nothing is saved or reused.
"""

from __future__ import annotations

import hashlib
import importlib.util
import platform
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from types import CodeType

__all__ = ["READING_LIBRARIES", "READING_MODULES", "code_digest", "reading_fingerprint"]

READING_MODULES: tuple[str, ...] = (
    "dociq",
    "dociq.contracts",
    "dociq.identify",
    "dociq.identify.bates",
    "dociq.ingest",
    "dociq.ingest.dating",
    "dociq.ingest.extract",
    "dociq.ingest.pagemodel",
    "dociq.ingest.reading",
    "dociq.ingest.reuse",
    "dociq.ingest.walker",
    "dociq.runstate",
    "dociq.sections",
    "dociq.sections.model",
    "dociq.sections.normalize",
    "dociq.sections.resolve",
    "dociq.sections.tier1_outline",
    "dociq.sections.tier3_pageclass",
)
"""Every DocIQ module the walk imports, directly or not. ``tests/test_reuse.py``
derives this list from the source and fails if one is missing."""

READING_LIBRARIES: tuple[tuple[str, str], ...] = (
    ("fitz", "pymupdf"),
    ("pypdf", "pypdf"),
    ("docx", "python-docx"),
    ("openpyxl", "openpyxl"),
    ("pptx", "python-pptx"),
    ("xlrd", "xlrd"),
    ("extract_msg", "extract-msg"),
    ("olefile", "olefile"),
    ("lxml", "lxml"),
    ("rapidocr_onnxruntime", "rapidocr-onnxruntime"),
    ("onnxruntime", "onnxruntime"),
    ("cv2", "opencv-python-headless"),
    ("numpy", "numpy"),
    ("PIL", "pillow"),
    ("pyclipper", "pyclipper"),
    ("shapely", "shapely"),
)
"""``(import name, distribution name)``. A library that is not installed counts
as "absent": pypdf is a fallback, so gaining or losing it changes readings."""


def _feed(h: "hashlib._Hash", value: object) -> None:
    if isinstance(value, CodeType):
        h.update(b"code")
        # Not the file name or line numbers: they move with the checkout and
        # with comments, and change nothing about what the code does.
        for part in (value.co_code, value.co_exceptiontable):
            h.update(len(part).to_bytes(8, "little") + part)
        for item in (value.co_name, value.co_names, value.co_varnames, value.co_freevars,
                     value.co_cellvars, value.co_flags, value.co_argcount,
                     value.co_posonlyargcount, value.co_kwonlyargcount, value.co_consts):
            _feed(h, item)
    elif isinstance(value, tuple):
        h.update(f"tuple{len(value)}".encode())
        for item in value:
            _feed(h, item)
    elif isinstance(value, frozenset):
        # Iteration order varies between processes; the members do not.
        _feed(h, tuple(sorted(repr(v) for v in value)))
    else:
        text = f"{type(value).__name__}:{value!r}".encode("utf-8", "surrogatepass")
        h.update(len(text).to_bytes(8, "little") + text)


def code_digest(code: CodeType) -> str:
    h = hashlib.sha256()
    _feed(h, code)
    return h.hexdigest()


def _module_digest(name: str) -> str | None:
    """From the module's compiled code, so it works in the packaged app too,
    where there are no source files."""
    try:
        spec = importlib.util.find_spec(name)
        code = spec.loader.get_code(name)  # type: ignore[union-attr]
    except Exception:
        return None
    return code_digest(code) if isinstance(code, CodeType) else None


def _library_version(module: str, dist: str) -> str | None:
    try:
        return version(dist)
    except PackageNotFoundError:
        pass
    try:
        present = importlib.util.find_spec(module) is not None
    except Exception:
        present = True
    # Importable but of unknown version: an upgrade would go unnoticed.
    return None if present else "absent"


@lru_cache(maxsize=1)
def reading_fingerprint() -> str | None:
    """64 hex characters, or ``None`` when it cannot be established."""
    from . import extract as ex

    parts: list[tuple[str, str]] = [("python", platform.python_version())]
    for name in READING_MODULES:
        got = _module_digest(name)
        if got is None:
            return None
        parts.append((name, got))
    for module, dist in READING_LIBRARIES:
        got = _library_version(module, dist)
        if got is None:
            return None
        parts.append((dist, got))
    # An environment setting that can change text and is not in EffectiveLimits.
    parts.append(("mixed_max_regions", str(ex._MIXED_MAX_REGIONS)))
    return hashlib.sha256(repr(parts).encode()).hexdigest()
