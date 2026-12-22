"""Text saved from the last completed run, used again for unchanged files (D-78, D-93).

``<output>/.dociq/extracted.jsonl`` holds what the latest completed run read. The
next run uses a file's saved records when three things hold: the reading key
below is unchanged, the file is at the same relative path with the same SHA-256,
and the saved line still matches its own checksum. Otherwise the file is read
again. Every file is still hashed on every run.

This is separate from the crash journal (``resume.jsonl``), which belongs to one
interrupted run. The saved file is rewritten whole at the end of each completed
run, so text from a file that has since left the matter does not stay in it. A
file that failed or read badly is never saved.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Mapping

from ..contracts import CONTRACT_VERSION, RunConfig, canonical_json, to_jsonable
from .reading import reading_fingerprint

__all__ = ["NOT_READING", "STORE_NAME", "load_saved", "reading_key", "save"]

STORE_NAME = "extracted.jsonl"

NOT_READING: dict[str, str] = {
    "source_root": "a file is matched by relative path and SHA-256, so a matter "
                   "folder that moved holds the same files",
    "master_index": "assigns Doc IDs after the files are read",
    "bates_pattern": "applied to pages after they are read",
    "omissions": "decide which pages are left out after they are read",
}
"""The :class:`RunConfig` fields that cannot change what a file reads as, each
with its reason. A list of what to LEAVE OUT, so a field added later stops reuse
until somebody shows it is safe."""


def reading_key(config: RunConfig) -> str | None:
    fingerprint = reading_fingerprint()
    if fingerprint is None:
        return None
    settings = to_jsonable(config, for_identity=True)
    return canonical_json({
        "contract": CONTRACT_VERSION,
        "reading": fingerprint,
        "settings": {k: v for k, v in settings.items() if k not in NOT_READING},
    })


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def load_saved(path: Path, config: RunConfig) -> dict[str, list[dict]]:
    """``{relative path: [record, ...]}`` as plain JSON objects, or empty.

    A line that does not match its checksum is skipped, and that file is read
    again. The checksum catches damage; it is not protection against somebody
    who rewrites both.
    """
    key = reading_key(config)
    if key is None or not path.is_file():
        return {}
    out: dict[str, list[dict]] = {}
    try:
        with open(path, encoding="utf-8", errors="surrogatepass", newline="\n") as fh:
            if json.loads(fh.readline() or "{}").get("key") != key:
                return {}
            for line in fh:
                digest, _, body = line.rstrip("\n").partition(" ")
                if _digest(body) != digest:
                    continue
                rec = json.loads(body)
                out[rec["source_rel_path"]] = rec["docs"]
    except (OSError, KeyError, ValueError, TypeError, AttributeError):
        return {}
    return out


def save(path: Path, config: RunConfig, by_source: Mapping[str, list]) -> str:
    """Replace the saved text with this run's. Returns "" or why it could not:
    a failure costs the next run time and never costs this run its result."""
    key = reading_key(config)
    if key is None:
        return ("the version of the reading code or of one of its libraries could "
                "not be established")
    tmp = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8", errors="surrogatepass", newline="\n") as fh:
            fh.write(json.dumps({"key": key}) + "\n")
            for rel in sorted(by_source):
                body = json.dumps(
                    {"source_rel_path": rel, "docs": [to_jsonable(d) for d in by_source[rel]]},
                    sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                fh.write(f"{_digest(body)} {body}\n")
        os.replace(tmp, path)
    except (OSError, ValueError) as exc:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return f"{type(exc).__name__}"
    return ""
