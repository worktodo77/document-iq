"""``document_index.csv`` and ``document_index.xlsx`` — the §5 deliverable.

§5 calls the index "a first-class deliverable, not a by-product", so the two
formats have different jobs and different guarantees:

* **CSV** is machine-readable and *is* inside the byte-identical claim. Written
  by hand rather than through :mod:`csv`'s writer so the line terminator cannot
  be platform-dependent.
* **XLSX** is the formatted, LI-styled copy for humans, and is explicitly
  **outside** the byte-identical claim: the format embeds a creation timestamp
  in its package metadata, so two runs cannot produce identical bytes. The
  freeze document states that split, and so does the hash manifest.

The reconciliation report (§5) is a separate tab of the workbook, and a separate
CSV beside the main one so the machine-readable half is not lost.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from dociq.contracts import (
    Disposition,
    DocumentRecord,
    ProcessingStatus,
    document_sort_key,
)
from dociq.docid.reconcile import ReconciliationReport
from dociq.emit.paths import OutputLayout, write_text_deterministic
from dociq.identify.bates import BatesRange
from dociq.sections.apply import SectionDropEntry

__all__ = [
    "INDEX_COLUMNS",
    "RECONCILIATION_COLUMNS",
    "IndexRow",
    "Received",
    "build_index_rows",
    "intake_folder",
    "losses_detected",
    "received_by_doc",
    "render_index_csv",
    "write_index_csv",
    "write_reconciliation_csv",
    "write_index_xlsx",
    "LI_NAVY",
    "LI_BLUE",
]

LI_NAVY = "0E4D80"
LI_BLUE = "2E9FD4"
"""D-07's ruled palette. Hex without the leading '#' because that is openpyxl's
form."""

INDEX_COLUMNS = (
    "Doc ID",
    "LI File No",
    "Filename",
    "Relative path",
    "Format",
    "Date (detected)",
    "Document type",
    "Page count",
    "Bates start",
    "Bates end",
    "SHA-256",
    "Parent doc",
    "Processing status",
    "Sections recognized",
    "Recognition tier",
    "Sections dropped",
    "Omission approved by",
    # --- intake release (D-61, A-26) ---------------------------------------
    "Date received",
    "Source received",
    "Intake folder",
    "Losses detected",
    # Filled AFTER the run by a Claude skill outside DocIQ (D-72, D-82); DocIQ
    # always writes them empty, and "AI-filled fields" carries the skill's
    # provenance and status ("AI, unverified" until a person checks).
    "Record number (filename)",
    "Document date (filename)",
    "Type token (filename)",
    "Party",
    "Author",
    "Issue tags",
    "AI-filled fields",
)
"""§5's field list, in §5's order. "Relative path" is the one addition: without
it the reconciliation tab's folder-side entries cannot be located on disk, and
every consumer of the index otherwise has to re-derive it.

**Three more were added when the taxonomy landed**, and each answers a question
"Sections dropped" raises and cannot settle. A count of omissions is unreadable
without the recognition it came out of — a document showing 0 dropped is either
a document nothing was recognized in or a document an expert chose to keep whole,
and those are different facts. "Recognition tier" carries §5.4/A-18 to the
artifact a reviewer actually opens: the document's own outline and a page-class
rule are not equally strong evidence, and an index that renders them identically
is what §3 calls the quiet lie in this feature. "Omission approved by" carries
D-34 the same way — the name is a person who acted, and an empty cell means
nothing was omitted rather than that nobody is answerable.

**The intake columns (A-26).** "Date received" and "Source received" come from
the row of LI's own index the document matched (an attachment or archive member
takes its top-level parent's), so they are Stacie's values, never inferred.
"Intake folder" is the first folder of the document's relative path, which is
how the matter folder is filed (decision 3 of 2026-12-19). "Losses detected"
names every degradation marker the run recorded on the document
(:data:`dociq.ingest.extract.TRANSIENT_MARKERS` and ``FINAL_MARKERS``); it
reports what DocIQ noticed, not that the rest was read faithfully, which is why
it is not headed "Coverage". The seven columns after it are carried empty for
the skill that fills them outside DocIQ (D-72, D-82). "New since last run" is
deliberately NOT a column: it depends on the previous run's ledger in the
destination folder, which is outside the run identity, and this file is inside
the byte-identical claim. It is in the intake digest instead."""

_EMPTY_AI_COLUMNS = 7
"""The skill-filled columns at the end of :data:`INDEX_COLUMNS`."""


@dataclass(frozen=True, slots=True)
class Received:
    """Stacie's receipt fields for one document, from LI's index row."""

    date_received: str = ""
    source_received: str = ""


def received_by_doc(
    documents: Sequence[DocumentRecord],
    row_number_by_doc_id: Mapping[str, int],
    index_rows: Sequence[object],
) -> dict[str, Received]:
    """Map each Doc ID to its receipt fields.

    ``row_number_by_doc_id`` is the assignment's ``doc_id -> index_row_number``
    for documents matched to LI's index; ``index_rows`` are the loaded
    :class:`~dociq.docid.masterindex.MasterIndexRow` objects. A document with no
    row of its own (an attachment, an archive member) takes the fields of the
    nearest ancestor that has one; a document with none gets empty fields.
    """
    by_row = {getattr(r, "row_number"): r for r in index_rows}
    parent = {d.doc_id: d.parent_doc_id for d in documents}
    own: dict[str, Received] = {}
    for doc_id, row_no in row_number_by_doc_id.items():
        row = by_row.get(row_no)
        if row is not None:
            own[doc_id] = Received(
                date_received=(getattr(row, "date_received", None) or "").strip(),
                source_received=(getattr(row, "source_received", None) or "").strip(),
            )
    out: dict[str, Received] = {}
    for doc in documents:
        cur: str | None = doc.doc_id
        seen: set[str] = set()
        while cur is not None and cur not in own and cur not in seen:
            seen.add(cur)
            cur = parent.get(cur)
        out[doc.doc_id] = own.get(cur, Received()) if cur is not None else Received()
    return out


def intake_folder(rel_path: str) -> str:
    """The first folder of a relative path, or ``""`` for a file at the root."""
    parts = [p for p in rel_path.replace("\\", "/").split("/") if p]
    return parts[0] if len(parts) > 1 else ""


def losses_detected(doc: DocumentRecord) -> str:
    """Every degradation marker on the document, in vocabulary order.

    A FAILED or UNSUPPORTED document is reported by status, since it carries no
    text at all. ``"None detected"`` is the empty answer: it means no marker
    fired, not that the document was read faithfully.
    """
    from dociq.ingest.extract import FINAL_MARKERS, TRANSIENT_MARKERS

    if doc.status is ProcessingStatus.FAILED:
        return "Not read: extraction failed"
    if doc.status is ProcessingStatus.UNSUPPORTED:
        return "Not read: unsupported format"
    text = "\n".join(doc.notes)
    found = [m for m in (*TRANSIENT_MARKERS, *FINAL_MARKERS) if m in text]
    return "; ".join(dict.fromkeys(found)) if found else "None detected"

RECONCILIATION_COLUMNS = (
    "Category",
    "Doc ID",
    "LI File No",
    "Filename",
    "Path",
    "Match method",
    "Field",
    "Folder value",
    "Index value",
    "Detail",
)


@dataclass(frozen=True, slots=True)
class IndexRow:
    """One row of the index deliverable, already stringified.

    Stringified at construction so the CSV and the workbook cannot disagree
    about how a value renders — a number formatted one way in one output and
    another way in the other is the kind of discrepancy that costs an afternoon.
    """

    values: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.values) != len(INDEX_COLUMNS):
            raise ValueError(
                f"index row has {len(self.values)} values, expected "
                f"{len(INDEX_COLUMNS)}"
            )


def _status_label(doc: DocumentRecord) -> str:
    if doc.duplicate_of:
        return f"Duplicate of {doc.duplicate_of}"
    return {
        ProcessingStatus.FULL: "Full",
        ProcessingStatus.PARTIAL_OCR_FLAGGED: "Partial-OCR-flagged",
        ProcessingStatus.UNSUPPORTED: "Unsupported",
        ProcessingStatus.FAILED: "Failed",
    }[doc.status]


def build_index_rows(
    documents: Sequence[DocumentRecord],
    *,
    bates_ranges: Mapping[tuple[str, str, int], BatesRange] | None = None,
    drops: Sequence[SectionDropEntry] = (),
    received: Mapping[str, Received] | None = None,
) -> tuple[IndexRow, ...]:
    """Build the index rows in canonical document order.

    ``drops`` supplies the "Omission approved by" column and has to be passed
    in: the approver is deliberately NOT on :class:`PageRecord`. A page records
    which rule dropped it (``drop_rule``, ``template_id:family_id``); the person
    who approved the omission lives on the :class:`ApprovedOmission` in the
    matter folder, because D-34 makes an approval a matter-scoped act by a named
    human rather than a property of a page. Deriving a name from ``drop_rule``
    would print a template id under a column headed "approved by", which is the
    class of misdescription D-35 exists to remove.
    """
    ranges = bates_ranges or {}
    approvers_by_doc: dict[str, set[str]] = {}
    for entry in drops:
        approvers_by_doc.setdefault(entry.doc_id, set()).add(entry.approved_by)
    rows: list[IndexRow] = []
    for doc in sorted(documents, key=document_sort_key):
        rng = ranges.get(document_sort_key(doc))
        dropped_sections = {
            p.section or p.drop_rule or ""
            for p in doc.pages
            if p.disposition is Disposition.DROP
        }
        recognized = {p.section for p in doc.pages if p.section is not None}
        # Tiers are rendered strongest-first and de-duplicated, not counted: a
        # document is commonly placed by its outline in one part and by a
        # page-class rule in another, and a reader needs to know BOTH were used
        # rather than which was used more.
        tiers = sorted(
            {p.section_tier.value for p in doc.pages if p.section_tier is not None}
        )
        approvers = sorted(approvers_by_doc.get(doc.doc_id, ()))
        rec = (received or {}).get(doc.doc_id, Received())
        rows.append(
            IndexRow(
                (
                    doc.doc_id,
                    doc.li_file_no or "",
                    doc.filename,
                    doc.rel_path,
                    doc.ext.lstrip("."),
                    "; ".join(doc.detected_dates),
                    doc.doc_type or "",
                    str(doc.pages_in),
                    (rng.start if rng else None) or "",
                    (rng.end if rng else None) or "",
                    doc.sha256,
                    doc.parent_doc_id or "",
                    _status_label(doc),
                    str(len(recognized)),
                    "; ".join(tiers),
                    str(len(dropped_sections)),
                    "; ".join(approvers),
                    rec.date_received,
                    rec.source_received,
                    intake_folder(doc.rel_path),
                    losses_detected(doc),
                    *("",) * _EMPTY_AI_COLUMNS,
                )
            )
        )
    return tuple(rows)


# ---------------------------------------------------------------------------
# CSV
# ---------------------------------------------------------------------------


def _csv_field(value: str) -> str:
    """RFC 4180 quoting, applied by hand.

    :mod:`csv` would do this too, but its writer takes its line terminator from
    the dialect and its file handle from the caller, which is two more ways for
    a CRLF to reach a file that is inside the byte-identical claim.
    """
    text = value.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
    if any(c in text for c in (',', '"', "\n")):
        return '"' + text.replace('"', '""') + '"'
    return text


def _csv_line(values: Sequence[str]) -> str:
    return ",".join(_csv_field(v) for v in values) + "\n"


def render_index_csv(rows: Sequence[IndexRow]) -> str:
    out = [_csv_line(INDEX_COLUMNS)]
    out.extend(_csv_line(r.values) for r in rows)
    return "".join(out)


def write_index_csv(rows: Sequence[IndexRow], layout: OutputLayout) -> Path:
    return write_text_deterministic(layout.index_csv, render_index_csv(rows))


def _reconciliation_rows(report: ReconciliationReport) -> tuple[tuple[str, ...], ...]:
    """Flatten the §5 report into rows.

    A matched pair with three discrepancies becomes three rows, one per field,
    because a spreadsheet reader filters by column and a packed "3 problems"
    cell cannot be filtered.
    """
    out: list[tuple[str, ...]] = []
    for pair in report.matched:
        if not pair.discrepancies:
            out.append(
                (
                    "In both",
                    pair.doc_id,
                    pair.li_file_no,
                    "",
                    pair.rel_path,
                    pair.match_method,
                    "",
                    "",
                    "",
                    "",
                )
            )
            continue
        for d in pair.discrepancies:
            out.append(
                (
                    "In both — discrepancy",
                    pair.doc_id,
                    pair.li_file_no,
                    "",
                    pair.rel_path,
                    pair.match_method,
                    d.field,
                    d.folder_value,
                    d.index_value,
                    d.detail or "",
                )
            )
    for entry in report.folder_only:
        out.append(
            (
                "In folder, not in index",
                entry.doc_id,
                "",
                entry.filename,
                entry.rel_path,
                "",
                "",
                f"{entry.size_bytes} bytes",
                "",
                entry.reason,
            )
        )
    for entry in report.index_only:
        # A quarantined row gets its own category and an empty "LI File No"
        # cell. Reusing the ordinary category would tell the operator the
        # client failed to send a numbered document; the truth is that the
        # index cell itself is unusable, and the fix is in the spreadsheet.
        out.append(
            (
                "In index, unusable row" if entry.quarantined
                else "In index, not in folder",
                "",
                entry.li_file_no,
                entry.filename or f"(index row {entry.index_row_number})",
                entry.filepath,
                "",
                "",
                "",
                f"{entry.size_kb} KB" if entry.size_kb is not None else "",
                entry.reason or "",
            )
        )
    return tuple(out)


def write_reconciliation_csv(
    report: ReconciliationReport, layout: OutputLayout
) -> Path:
    rows = _reconciliation_rows(report)
    text = _csv_line(RECONCILIATION_COLUMNS) + "".join(_csv_line(r) for r in rows)
    return write_text_deterministic(layout.root / "reconciliation.csv", text)


# ---------------------------------------------------------------------------
# XLSX
# ---------------------------------------------------------------------------


def _style_header(ws, columns: Sequence[str]) -> None:
    from openpyxl.styles import Alignment, Font, PatternFill

    fill = PatternFill("solid", fgColor=LI_NAVY)
    font = Font(color="FFFFFF", bold=True, name="Calibri", size=11)
    for col, name in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=col, value=name)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.freeze_panes = "A2"


def _autosize(ws, columns: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    from openpyxl.utils import get_column_letter

    for col, name in enumerate(columns, start=1):
        widest = max(
            [len(name)] + [len(r[col - 1]) for r in rows if col - 1 < len(r)] or [len(name)]
        )
        # Capped, and the cap is stated: a 64-character SHA-256 column would
        # otherwise push every other column off the screen.
        ws.column_dimensions[get_column_letter(col)].width = min(max(widest + 2, 10), 48)


def write_index_xlsx(
    rows: Sequence[IndexRow],
    layout: OutputLayout,
    report: ReconciliationReport | None = None,
    *,
    matter_name: str = "",
) -> Path:
    """Write the LI-styled workbook.

    Outside the byte-identical claim by construction — the xlsx container
    records a creation time. That is stated here, in the freeze document, and in
    the hash manifest, rather than left for someone to discover by diffing two
    runs.
    """
    try:
        import openpyxl
    except ImportError as exc:  # pragma: no cover - declared dependency
        raise RuntimeError(
            "Writing document_index.xlsx requires openpyxl, a declared "
            "dependency of DocIQ; the installation is incomplete."
        ) from exc

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Document Index"
    _style_header(ws, INDEX_COLUMNS)
    body = [r.values for r in rows]
    for r, values in enumerate(body, start=2):
        for c, value in enumerate(values, start=1):
            ws.cell(row=r, column=c, value=value)
    _autosize(ws, INDEX_COLUMNS, body)
    if body:
        from openpyxl.utils import get_column_letter

        last_col = get_column_letter(len(INDEX_COLUMNS))
        ws.auto_filter.ref = f"A1:{last_col}{len(body) + 1}"

    if report is not None:
        rec = wb.create_sheet("Reconciliation")
        _style_header(rec, RECONCILIATION_COLUMNS)
        rec_rows = _reconciliation_rows(report)
        for r, values in enumerate(rec_rows, start=2):
            for c, value in enumerate(values, start=1):
                rec.cell(row=r, column=c, value=value)
        _autosize(rec, RECONCILIATION_COLUMNS, rec_rows)

        notes = wb.create_sheet("Reconciliation notes")
        _style_header(notes, ("Item", "Value"))
        summary: list[tuple[str, str]] = [
            ("Matter", matter_name),
            ("Master index", report.snapshot.filename if report.snapshot else ""),
            ("Master index SHA-256", report.snapshot.sha256 if report.snapshot else ""),
            ("Master index rows", str(report.snapshot.row_count) if report.snapshot else ""),
            ("Folder root aligned at", report.root_prefix or "(index root)"),
        ]
        summary.extend((k.replace("_", " ").title(), str(v)) for k, v in report.totals.items())
        summary.extend(("Warning", w) for w in report.warnings)
        for r, (k, v) in enumerate(summary, start=2):
            notes.cell(row=r, column=1, value=k)
            notes.cell(row=r, column=2, value=v)
        _autosize(notes, ("Item", "Value"), [(k, v) for k, v in summary])

    layout.root.mkdir(parents=True, exist_ok=True)
    wb.save(layout.index_xlsx)
    return layout.index_xlsx
