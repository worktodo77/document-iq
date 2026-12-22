"""Which exact copies a run removes, and which one it keeps (D-70, D-80, A-35).

A file whose bytes are already in the matter is listed in the index as
``Duplicate of <kept Doc ID>`` and produces no clean text. This runs right after
Stage 3b, because "which one is kept" is a statement about Doc IDs.

**Nothing is lost by a removal, and that is checked rather than assumed.** The
same bytes can be read two ways: an archive too deeply nested to open at one
path opens at another, and a file named ``.csv`` is laid out differently from the
same bytes named ``.txt``. So a copy is removed only when what the run read from
it is what it read from the kept one: same status, same page texts, same tables.
A copy that reads differently stays, with a warning.

Two more cases stay on purpose:

* an **empty file**. All empty files are "the same bytes", and calling a file that
  failed to copy a duplicate of an unrelated one would hide the failure;
* a **container with a member that stays**. The member's identifier, its index row
  and its pictures all lead back to the container it arrived in.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Sequence

from dociq.contracts import DocumentRecord, document_sort_key
from dociq.docid.ids import IdNamespace, parse_doc_id

__all__ = ["CopySplit", "split_copies"]


@dataclass(frozen=True, slots=True)
class CopySplit:
    """The inventory, divided. ``kept`` + ``copies`` is every record given."""

    kept: tuple[DocumentRecord, ...]
    copies: tuple[DocumentRecord, ...]
    """Each carries ``duplicate_of``, the Doc ID of a record in ``kept``."""
    warnings: tuple[str, ...] = ()


def _preference(doc: DocumentRecord) -> tuple[bool, int, tuple[int, ...], tuple]:
    """LI-numbered before ``DIQ-``, then the lowest number, then path order."""
    namespace, base, children = parse_doc_id(doc.doc_id)
    return (namespace is not IdNamespace.LI, base, children, document_sort_key(doc))


def _reading(doc: DocumentRecord) -> tuple:
    """What the run read from the file, for telling two readings apart."""
    return (doc.status, tuple((p.text, p.tables) for p in doc.pages))


def split_copies(documents: Sequence[DocumentRecord]) -> CopySplit:
    """Divide an inventory whose Doc IDs are assigned into kept and copies.

    Both halves come back in canonical document order.
    """
    by_hash: dict[str, list[DocumentRecord]] = defaultdict(list)
    for doc in documents:
        if doc.sha256 and doc.size_bytes > 0:
            by_hash[doc.sha256].append(doc)

    copy_of: dict[str, str] = {}
    warnings: list[str] = []
    for _, group in sorted(by_hash.items()):
        if len(group) < 2:
            continue
        kept_readings: list[DocumentRecord] = []
        for doc in sorted(group, key=_preference):
            match = next((k for k in kept_readings if _reading(k) == _reading(doc)), None)
            if match is None:
                kept_readings.append(doc)
            else:
                copy_of[doc.doc_id] = match.doc_id
        if len(kept_readings) > 1:
            warnings.append(
                "the same bytes were read differently at "
                + ", ".join(f"{d.doc_id} ({d.rel_path})" for d in kept_readings)
                + "; none of these was removed as an exact copy of another")

    # A container stays while any member stays. Un-removing one can only make its
    # own container stay too, so this ends.
    parent_of = {d.doc_id: d.parent_doc_id for d in documents}
    for doc in documents:
        if doc.doc_id in copy_of:
            continue
        parent = parent_of.get(doc.doc_id)
        while parent is not None and copy_of.pop(parent, None) is not None:
            parent = parent_of.get(parent)

    ordered = sorted(documents, key=document_sort_key)
    return CopySplit(
        kept=tuple(d for d in ordered if d.doc_id not in copy_of),
        copies=tuple(replace(d, duplicate_of=copy_of[d.doc_id])
                     for d in ordered if d.doc_id in copy_of),
        warnings=tuple(warnings),
    )
