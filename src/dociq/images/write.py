"""``image_descriptions.csv`` — one row per picture at each place it appears (A-28).

Outside the byte-identical claim (D-86): the manifest declares it EXCLUDED. The
description column's own header says what it is, because the CSV will be read
by people and tools that never saw this docstring.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from dociq.emit.paths import OutputLayout, write_text_deterministic
from dociq.images.describe import DescriptionRun

__all__ = ["DESCRIPTIONS_NAME", "COLUMNS", "write_descriptions"]

DESCRIPTIONS_NAME = "image_descriptions.csv"

COLUMNS = (
    "Doc ID",
    "Relative path",
    "Page",
    "Picture no.",
    "Picture SHA-256",
    "Width (px)",
    "Height (px)",
    "Description (AI-written finding aid; not evidence; cite the page)",
    "Status",
    "Note",
    "Model",
    "Weights SHA-256",
    "Device",
)


def write_descriptions(run: DescriptionRun, layout: OutputLayout) -> Path:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    for r in run.rows:
        w.writerow((
            r.ref.doc_id, r.ref.rel_path, "" if r.ref.page is None else r.ref.page,
            r.ref.index, r.sha256, r.ref.width, r.ref.height, r.description, r.status, r.note,
            run.model, run.weights_sha256, run.device,
        ))
    return write_text_deterministic(layout.root / DESCRIPTIONS_NAME, buf.getvalue())
