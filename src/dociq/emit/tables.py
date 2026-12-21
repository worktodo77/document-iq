"""``tables/<doc_id>.csv`` and ``tables.json`` (amendment A-32; D-83, D-91).

One CSV per document that has a table or worksheet on a kept page, one row per
non-empty value, each carrying its page, table and cell address. The clean text
stays the citation record and points to the CSV from each table's header line;
this file is where a figure can be cited by its row and column.

``tables.json`` maps each such Doc ID to its CSV. It is a separate map rather
than entries in ``sources.json`` because Expert Assist reads ``sources.json`` as
``{Doc ID: clean-text path}`` and checks every quote against those files (D-91).

Both sit inside the byte-identical claim: they are derived from the same page
records as the clean text, written in canonical order, LF-only.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from dociq.contracts import Disposition, DocumentRecord, canonical_json, document_sort_key
from dociq.emit.paths import OutputLayout, write_text_deterministic

__all__ = ["TABLES_JSON_NAME", "COLUMNS", "TablesResult", "write_tables", "table_csv_rel"]

TABLES_JSON_NAME = "tables.json"

COLUMNS = ("Doc ID", "Page", "Table", "Kind", "Name", "Row", "Column", "Cell", "Value")


def table_csv_rel(layout: OutputLayout, doc_id: str) -> str:
    """The CSV's path relative to the matter root, as the clean text names it."""
    return layout.tables_file(doc_id).relative_to(layout.root).as_posix()


@dataclass(frozen=True, slots=True)
class TablesResult:
    paths: tuple[Path, ...]
    """Every file written: each CSV, then ``tables.json``."""
    tables: int
    cells: int


def _csv_text(doc: DocumentRecord) -> tuple[str, int, int]:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    n_tables = n_cells = 0
    for page in doc.pages:
        if page.disposition is Disposition.DROP:
            continue
        for t in page.tables:
            n_tables += 1
            for c in sorted(t.cells, key=lambda c: (c.row, c.col)):
                w.writerow((doc.doc_id, page.page_no, t.number, t.kind, t.name,
                            c.row, c.col, t.address(c), c.value))
                n_cells += 1
    return buf.getvalue(), n_tables, n_cells


def write_tables(documents: Sequence[DocumentRecord], layout: OutputLayout) -> TablesResult:
    """Write the CSVs and ``tables.json``. ``tables.json`` is always written, as
    ``{}`` when no document has a table, so a consumer can rely on it existing."""
    paths: list[Path] = []
    mapping: dict[str, str] = {}
    n_tables = n_cells = 0
    for doc in sorted(documents, key=document_sort_key):
        if not any(p.tables for p in doc.pages if p.disposition is not Disposition.DROP):
            continue
        text, t, c = _csv_text(doc)
        path = layout.tables_file(doc.doc_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        paths.append(write_text_deterministic(path, text))
        mapping[doc.doc_id] = table_csv_rel(layout, doc.doc_id)
        n_tables += t
        n_cells += c
    paths.append(write_text_deterministic(layout.root / TABLES_JSON_NAME,
                                          canonical_json(mapping) + "\n"))
    return TablesResult(tuple(paths), n_tables, n_cells)
