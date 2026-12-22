"""``intake_digest.md`` — what arrived, for Stacie's email (decision 16, D-61, A-27).

One page a person reads, not a data file. It reports, for this run's matter
folder:

* what arrived: documents by format, by intake folder and by document type;
* the range of document dates, from the FIRST date detected in each document,
  and how many documents carried none;
* schedule files found, by a stated extension list;
* the exact copies removed, each with the file kept in its place (D-80, A-35);
* every document the run recorded a loss on, by kind (the index's "Losses
  detected" column, counted);
* what is new, changed, moved or missing since the last run in this folder.

**It is outside the byte-identical claim on purpose.** The last section compares
against the issued-ID ledger the destination folder already holds, and the
destination is not a run input. So the digest is declared EXCLUDED in the
manifest with that reason, and the deliverables inside the claim (the index
among them) never depend on it.

Requested-against-received (D-81) is reported when an expected-items sheet was
supplied (:mod:`dociq.docid.expected`) and as "not run" when none was.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from dociq.contracts import DocumentRecord, ProcessingStatus
from dociq.docid.expected import (OUTSTANDING, POSSIBLE, RECEIVED, ExpectedItems,
                                  ItemResult, match_expected)
from dociq.docid.reconcile import IssuedIdLedger
from dociq.emit.indexbook import intake_folder, losses_detected
from dociq.emit.paths import OutputLayout, write_text_deterministic

__all__ = [
    "DIGEST_NAME",
    "SCHEDULE_EXTENSIONS",
    "LedgerChanges",
    "PictureSummary",
    "ledger_changes",
    "render_digest",
    "write_digest",
]

DIGEST_NAME = "intake_digest.md"

SCHEDULE_EXTENSIONS: tuple[str, ...] = (".xer", ".mpp", ".mpx", ".pmxml", ".pp")
"""Primavera P6 export, Microsoft Project (native and exchange), P6 XML, Asta
Powerproject. ``.xml`` is NOT in the list: a P6 or Project XML export cannot be
told from any other XML by extension, so the digest counts ``.xml`` files
separately as unclassified rather than guessing."""

NONE_LOSS = "None detected"


@dataclass(frozen=True, slots=True)
class LedgerChanges:
    """This run against the previous run's issued-ID ledger, by relative path."""

    compared: bool
    new: tuple[str, ...] = ()
    changed: tuple[str, ...] = ()
    moved: tuple[tuple[str, str], ...] = ()
    missing: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True, slots=True)
class PictureSummary:
    """What the picture stage found and did (D-84, A-28)."""

    found: int
    documents: int
    skipped: tuple[tuple[str, int], ...]
    outcome: str


def ledger_changes(
    previous: IssuedIdLedger | None, current: IssuedIdLedger
) -> LedgerChanges:
    """Classify every path as new, changed (same path, different bytes), moved
    (bytes seen before at another path) or missing (in the previous run, gone
    now). Unchanged paths are not listed.

    A hash seen at more than one previous path cannot say which one moved, so a
    new path holding such bytes is reported as new, never as a guessed move.
    """
    if previous is None:
        return LedgerChanges(
            compared=False,
            note="No earlier run in this output folder: nothing to compare against.",
        )
    if previous.is_stale():
        return LedgerChanges(
            compared=False,
            note=("The previous run's ID ledger does not match its own content "
                  "hash, so it was not used; changes since the last run are unknown."),
        )
    prev_by_path = {e.rel_path: e.sha256 for e in previous.entries}
    cur_by_path = {e.rel_path: e.sha256 for e in current.entries}
    prev_paths_by_hash: dict[str, list[str]] = {}
    for path, sha in prev_by_path.items():
        prev_paths_by_hash.setdefault(sha, []).append(path)
    cur_hashes = set(cur_by_path.values())

    new: list[str] = []
    changed: list[str] = []
    moved: list[tuple[str, str]] = []
    for path, sha in sorted(cur_by_path.items()):
        if path in prev_by_path:
            if prev_by_path[path] != sha:
                changed.append(path)
            continue
        olds = [p for p in prev_paths_by_hash.get(sha, ()) if p not in cur_by_path]
        if len(olds) == 1:
            moved.append((olds[0], path))
        else:
            new.append(path)
    moved_from = {old for old, _ in moved}
    missing = sorted(
        p for p, sha in prev_by_path.items()
        if p not in cur_by_path and p not in moved_from and sha not in cur_hashes
    )
    return LedgerChanges(True, tuple(new), tuple(changed), tuple(moved), tuple(missing))


def _table(rows: Iterable[tuple[str, int]], head: tuple[str, str]) -> list[str]:
    out = [f"| {head[0]} | {head[1]} |", "|---|---:|"]
    out.extend(f"| {k or '(none)'} | {v:,} |" for k, v in rows)
    return out


def _paths(title: str, items: Sequence[str], limit: int = 50) -> list[str]:
    out = [f"**{title}: {len(items):,}**", ""]
    out.extend(f"- `{p}`" for p in items[:limit])
    if len(items) > limit:
        out.append(f"- … and {len(items) - limit:,} more (full list in "
                   "`document_index.csv`)")
    out.append("")
    return out


def _expected_section(
    expected: ExpectedItems | None, documents: Sequence[DocumentRecord]
) -> list[str]:
    """Requested against received. Every item is listed, with no cap: the
    outstanding list is what gets sent back to the client, and it exists nowhere
    else."""
    out = ["## Requested against received", ""]
    if expected is None:
        return out + ["Not run: no expected-items sheet was supplied.", ""]
    results = match_expected(expected, documents)

    def group(outcome: str) -> list[ItemResult]:
        return [r for r in results if r.outcome == outcome]

    def line(r: ItemResult) -> str:
        i = r.item
        ids = "; ".join(filter(None, (
            f"file `{i.filename}`" if i.filename and i.filename != i.label else "",
            f"record number {i.record_number}"
            if i.record_number and i.record_number != i.label else "")))
        text = f"- Row {i.row}: {' '.join(i.label.split())}" + (f" ({ids})" if ids else "")
        if r.files:
            text += " → " + ", ".join(f"`{f}`" for f in r.files[:5])
            if len(r.files) > 5:
                text += f" and {len(r.files) - 5:,} more"
        return text + (f" — {r.reason}" if r.reason else "")

    got, maybe, owed = group(RECEIVED), group(POSSIBLE), group(OUTSTANDING)
    out += [f"Compared with `{expected.filename}` ({len(results):,} item(s)): "
            f"**{len(got):,} received, {len(maybe):,} to confirm, "
            f"{len(owed):,} outstanding**.", "",
            "Only file names are compared, never a document's contents. "
            "\"Outstanding\" means no file name matched, which is not proof that the "
            "item did not arrive under another name.", ""]
    for title, items in (
        ("Outstanding", owed),
        ("To confirm (the record number appears in a file name)", maybe),
        ("Received (a file with the expected name)", got),
    ):
        out += [f"**{title}: {len(items):,}**", ""]
        out += [line(r) for r in items]
        out += [""] if items else []
    return out


def render_digest(
    documents: Sequence[DocumentRecord],
    *,
    matter_name: str,
    generated_at: str,
    changes: LedgerChanges,
    pictures: PictureSummary | None = None,
    expected: ExpectedItems | None = None,
) -> str:
    """The digest's Markdown text. ``documents`` is the whole inventory
    (extracted and unsupported); the order it arrives in does not matter."""
    docs = sorted(documents, key=lambda d: (d.rel_path, d.doc_id))
    top = [d for d in docs if d.parent_doc_id is None]
    lines = [
        f"# Intake digest — {matter_name}",
        "",
        f"Generated {generated_at}. {len(top):,} file(s) in the matter folder; "
        f"{len(docs) - len(top):,} more recovered from inside them (attachments, "
        "archive members, embedded documents).",
        "",
        "## What arrived",
        "",
    ]
    lines += _table(sorted(Counter(intake_folder(d.rel_path) for d in top).items()),
                    ("Intake folder", "Files"))
    lines += [""]
    lines += _table(sorted(Counter(d.ext.lstrip(".") or "(no extension)"
                                   for d in docs).items()),
                    ("Format", "Documents"))
    lines += [""]
    typed = Counter(d.doc_type for d in docs if d.doc_type)
    if typed:
        lines += _table(sorted(typed.items()), ("Document type", "Documents"))
        lines += [""]
    lines += [f"{sum(1 for d in docs if not d.doc_type):,} document(s) have no "
              "document type.", ""]

    firsts = sorted(d.detected_dates[0] for d in docs if d.detected_dates)
    undated = len(docs) - len(firsts)
    lines += ["## Document dates", ""]
    if firsts:
        lines += [f"From **{firsts[0]}** to **{firsts[-1]}**, taking the first date "
                  "found in each document (a proxy for the document's date, not a "
                  "ruling on it)."]
    lines += [f"**{undated:,} document(s) carried no date** and belong in an "
              "undated group in any chronological view.", ""]

    lines += ["## Schedule files", ""]
    sched = [d.rel_path for d in docs if d.ext.lower() in SCHEDULE_EXTENSIONS]
    lines += _paths(f"Schedule files ({', '.join(SCHEDULE_EXTENSIONS)})", sched)
    xml = sum(1 for d in docs if d.ext.lower() == ".xml")
    if xml:
        lines += [f"{xml:,} `.xml` file(s) not classified: an XML schedule "
                  "export cannot be told from other XML by its extension.", ""]

    copies = [d for d in docs if d.duplicate_of]
    path_of = {d.doc_id: d.rel_path for d in docs}
    lines += ["## Exact copies", "",
              f"**{len(copies):,} exact copies removed** "
              f"({sum(d.pages_in for d in copies):,} pages). Each keeps its Doc ID "
              "and its row in the index, marked \"Duplicate of\" the file that was "
              "kept, and has no clean text of its own. Files that only share a "
              "record number are never removed."]
    lines += [f"- {d.doc_id} `{d.rel_path}` = {d.duplicate_of} "
              f"`{path_of.get(d.duplicate_of or '', '')}`" for d in copies[:50]]
    if len(copies) > 50:
        lines += [f"- … and {len(copies) - 50:,} more (full list in "
                  "`document_index.csv`)"]
    alike: dict[str, list[str]] = {}
    for d in docs:
        if d.sha256 and not d.duplicate_of:
            alike.setdefault(d.sha256, []).append(d.rel_path)
    left = sorted(sorted(v) for v in alike.values() if len(v) > 1)
    if left:
        lines += ["", f"**{len(left):,} group(s) of byte-identical files kept**, "
                      "because they are empty, were read differently, or are "
                      "containers with a member that was kept:"]
        lines += [f"- {' = '.join(f'`{p}`' for p in g)}" for g in left[:50]]
        if len(left) > 50:
            lines += [f"- … and {len(left) - 50:,} more groups"]
    lines += [""]

    lines += ["## What the run could not read", "",
              "Counted from the index's *Losses detected* column. It reports what "
              "DocIQ noticed; a document listed as \"None detected\" was not "
              "thereby proven to have been read completely. An exact copy is "
              "counted once, under the file that was kept.", ""]
    docs = [d for d in docs if not d.duplicate_of]
    loss_kinds: Counter[str] = Counter()
    lossy: list[str] = []
    for d in docs:
        got = losses_detected(d)
        if got != NONE_LOSS:
            lossy.append(d.rel_path)
            loss_kinds.update(got.split("; "))
    lines += _table(sorted(loss_kinds.items()), ("Loss", "Documents"))
    lines += [""]
    lines += _paths("Documents with a loss recorded", lossy)
    failed = sum(1 for d in docs if d.status is ProcessingStatus.FAILED)
    unsupported = sum(1 for d in docs if d.status is ProcessingStatus.UNSUPPORTED)
    lines += [f"{failed:,} failed to read; {unsupported:,} are in a format DocIQ "
              "inventories but does not read.", ""]

    if pictures is not None:
        lines += ["## Pictures", "",
                  f"**{pictures.found:,} picture(s)** to describe in "
                  f"{pictures.documents:,} document(s). {pictures.outcome}", ""]
        if pictures.skipped:
            lines += _table(pictures.skipped, ("Not described because", "Pictures"))
            lines += [""]
        lines += ["Descriptions are written by a model and are a finding aid, "
                  "not evidence: they can be wrong, including dates and numbers. "
                  "Cite the page itself.", ""]

    lines += ["## Since the last run", ""]
    if not changes.compared:
        lines += [changes.note, ""]
    else:
        lines += _paths("New", changes.new)
        lines += _paths("Changed (same path, different contents)", changes.changed)
        lines += _paths("Moved or renamed (same contents)",
                        [f"{a} → {b}" for a, b in changes.moved])
        lines += _paths("Missing (in the last run, not in this one)", changes.missing)

    lines += _expected_section(expected, documents)
    return "\n".join(lines).rstrip("\n") + "\n"


def write_digest(text: str, layout: OutputLayout) -> Path:
    return write_text_deterministic(layout.root / DIGEST_NAME, text)
