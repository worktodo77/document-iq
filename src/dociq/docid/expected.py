"""The optional expected-items sheet: requested against received (D-81, A-33).

Stacie may supply a list of what was asked for, as Excel or CSV: a description,
and optionally a file name or a record number. This module reads it and compares
it with what arrived. The result goes to the intake digest only, which is outside
the byte-identical claim, so the sheet is not part of the run identity.

The expensive mistake here is saying an item arrived when it did not, so the
three outcomes keep different evidence apart:

* RECEIVED: a file with the expected name arrived;
* POSSIBLE: the record number appears in a file's name. A letter that cites a
  drawing can carry the drawing's number, so a person confirms it;
* OUTSTANDING: nothing matched. An item with only a description lands here with
  that reason, because descriptions are never compared with anything.

No near match, no scoring, no reading of document text.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from dociq.contracts import DocIQError, DocumentRecord, ProcessingStatus
from dociq.docid.masterindex import cell_text, file_sha256, normalize_header, read_grid

__all__ = [
    "COLUMN_ALIASES",
    "ExpectedItem",
    "ExpectedItems",
    "ExpectedItemsError",
    "ItemResult",
    "MIN_RECORD_NUMBER_CHARS",
    "OUTSTANDING",
    "POSSIBLE",
    "RECEIVED",
    "load_expected_items",
    "match_expected",
]

RECEIVED = "received"
POSSIBLE = "possible"
OUTSTANDING = "outstanding"

MIN_RECORD_NUMBER_CHARS = 4
"""A shorter record number ("12") turns up in file names by chance."""

COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "description": ("description", "item description", "document description",
                    "expected item", "requested item", "item", "document", "title"),
    "filename": ("filename", "file name", "file", "document name", "doc name"),
    "record_number": ("record number", "record no", "record #", "document number",
                      "document no", "document #", "doc number", "doc no", "doc #",
                      "reference number", "reference no", "reference", "ref no", "ref"),
}


class ExpectedItemsError(DocIQError):
    """The sheet cannot be read as a list of expected items. The message says
    what to change."""


@dataclass(frozen=True, slots=True)
class ExpectedItem:
    row: int
    """The row in the sheet as the person sees it, the header being row 1."""
    description: str = ""
    filename: str = ""
    record_number: str = ""

    @property
    def label(self) -> str:
        return self.description or self.filename or self.record_number


@dataclass(frozen=True, slots=True)
class ExpectedItems:
    filename: str
    sha256: str
    items: tuple[ExpectedItem, ...]


@dataclass(frozen=True, slots=True)
class ItemResult:
    item: ExpectedItem
    outcome: str
    files: tuple[str, ...] = ()
    """Relative paths of the matching files, sorted. A file that arrived but
    could not be read still arrived, and says so."""
    reason: str = ""


def load_expected_items(path: str | Path) -> ExpectedItems:
    p = Path(path)
    if not p.is_file():
        raise ExpectedItemsError(f"Expected-items sheet not found: {p}")
    try:
        _, grid = read_grid(p)
        sha = file_sha256(p)
    except Exception as exc:
        raise ExpectedItemsError(
            f"{p.name}: the expected-items sheet could not be read ({exc}). "
            "Supply it as .xlsx, .xls or .csv, and close it in Excel first.") from exc

    rows = [(n, row) for n, row in enumerate(grid, start=1)
            if any(cell_text(c) for c in row)]
    if not rows:
        raise ExpectedItemsError(f"{p.name}: the expected-items sheet is empty.")
    headers = [normalize_header(h) for h in rows[0][1]]
    columns: dict[str, int] = {}
    for name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in headers:
                columns[name] = headers.index(alias)
                break
    if not columns:
        seen = ", ".join(repr(h) for h in headers if h)
        raise ExpectedItemsError(
            f"{p.name}: the first row must name the columns. Expected 'Description', "
            f"and optionally 'File name' or 'Record number'. Found: {seen}.")

    items: list[ExpectedItem] = []
    for n, row in rows[1:]:
        got = {name: (cell_text(row[col]) or "") if col < len(row) else ""
               for name, col in columns.items()}
        if any(got.values()):
            items.append(ExpectedItem(row=n, **got))
    if not items:
        raise ExpectedItemsError(
            f"{p.name}: the expected-items sheet has a header row and no items.")
    return ExpectedItems(p.name, sha, tuple(items))


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("\\", "/")
    return re.sub(r"\s+", " ", text).strip().casefold()


def _tokens(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[^\W_]+", _norm(text)))


_HAS_EXTENSION = re.compile(r"\.[a-z][a-z0-9]{1,5}$")
"""``report 5.2`` has no extension; ``report.pdf`` does."""


def _name_matches(expected: str, rel_path: str) -> bool:
    want, path = _norm(expected).lstrip("/"), _norm(rel_path)
    if path == want or path.endswith("/" + want):
        return True
    # Only a sheet name WITHOUT an extension may ignore the file's own.
    if _HAS_EXTENSION.search(want):
        return False
    stem = re.sub(r"\.[^./]+$", "", path)
    return stem == want or stem.endswith("/" + want)


def _contains(needle: tuple[str, ...], hay: tuple[str, ...]) -> bool:
    n = len(needle)
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def match_expected(
    expected: ExpectedItems, documents: Sequence[DocumentRecord]
) -> tuple[ItemResult, ...]:
    """One result per item, in the sheet's order. The order ``documents``
    arrives in does not matter."""
    docs = sorted(documents, key=lambda d: d.rel_path)

    def shown(doc: DocumentRecord) -> str:
        unread = doc.status in (ProcessingStatus.FAILED, ProcessingStatus.UNSUPPORTED)
        return doc.rel_path + (" (arrived, not read)" if unread else "")

    names = [_tokens(d.filename) for d in docs]
    out: list[ItemResult] = []
    for item in expected.items:
        if item.filename:
            hits = tuple(shown(d) for d in docs if _name_matches(item.filename, d.rel_path))
            if hits:
                out.append(ItemResult(item, RECEIVED, hits))
                continue
        number = _tokens(item.record_number)
        usable = sum(map(len, number)) >= MIN_RECORD_NUMBER_CHARS
        if usable:
            hits = tuple(shown(d) for d, name in zip(docs, names) if _contains(number, name))
            if hits:
                out.append(ItemResult(item, POSSIBLE, hits))
                continue
        if item.filename or usable:
            reason = ("no file with this name" if item.filename
                      else "record number not in any file name")
            if item.filename and usable:
                reason += ", and the record number is not in any file name"
        elif item.record_number:
            reason = "record number too short to match safely; check by hand"
        else:
            reason = "description only; check by hand"
        out.append(ItemResult(item, OUTSTANDING, (), reason))
    return tuple(out)
