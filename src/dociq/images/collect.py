"""Find the pictures to describe, and where each one sits (D-84, A-28).

**What is covered.** Every document of the matter, top-level files and the
children of a container alike (A-31): an archive member or an email attachment is
read by re-expanding its parent with the walker's own expander and taking the
member at the child's ``container_order``, so a picture in an attachment is
found the same way as one in a file on disk:

* a standalone picture file (``.jpg``, ``.jpeg``, ``.png``, ``.tif``, ``.tiff``,
  ``.bmp``) — one picture, no page;
* the pictures embedded in a PDF, each with its 1-based page;
* the pictures in a Word file (no page: a ``.docx`` has none until it is laid out);
* the pictures on each PowerPoint slide, with the slide number as the page.

A container child whose parent cannot be found or re-expanded to the same
member (same position, same SHA-256 as the walker recorded) is counted under
:data:`SKIP_CONTAINER` rather than guessed at.

**What is deliberately skipped, and counted.** A picture whose short side is
under :data:`MIN_SIDE_PX` pixels (logos, icons, rule lines), and a PDF picture
covering at least :data:`SCAN_SHARE` of a page that OCR read (a scanned page:
its words are already in the clean text, and a description of "a page of text"
finds nothing). A page outside the document's record (dropped by an approved
omission) is skipped too: its content is not part of the record.

Collection is lazy: a :class:`ImageRef` carries a locator, and :func:`load`
reads the bytes only when the describer needs them, so a matter with thousands
of pictures is never held in memory at once.
"""

from __future__ import annotations

import hashlib
import io
import posixpath
import re
import zipfile
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Sequence
from xml.etree import ElementTree

from dociq.contracts import Disposition, DocumentRecord, PageKind, ProcessingStatus

__all__ = [
    "IMAGE_FILE_EXTENSIONS",
    "MIN_SIDE_PX",
    "SCAN_SHARE",
    "SKIP_CONTAINER",
    "SKIP_SCAN",
    "SKIP_SMALL",
    "SKIP_UNREADABLE",
    "SKIP_DROPPED_PAGE",
    "ImageRef",
    "Collection",
    "collect_images",
    "load",
]

IMAGE_FILE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp")
MIN_SIDE_PX = 128
SCAN_SHARE = 0.85

SKIP_SMALL = f"smaller than {MIN_SIDE_PX} px on its short side (logo, icon or rule)"
SKIP_SCAN = "a full-page scan already read by OCR"
SKIP_CONTAINER = "inside an attachment or archive that could not be re-opened"
SKIP_UNREADABLE = "could not be opened as a picture"
SKIP_DROPPED_PAGE = "on a page outside the record (approved omission)"

_REL_NS = "{http://schemas.openxmlformats.org/package/2006/relationships}"


@dataclass(frozen=True, slots=True)
class ImageRef:
    """One picture at one place in one document."""

    doc_id: str
    rel_path: str
    page: int | None
    index: int
    """1-based position of the picture within its document, in reading order."""
    width: int
    height: int
    kind: str
    """``file``, ``pdf`` or ``zip`` — which :func:`load` path reads it."""
    locator: str = field(compare=False)
    """The PDF xref, or the zip member name; empty for a standalone file."""
    container: str = field(default="", compare=False)
    """For a container child: the parent's ``rel_path`` (the child's own path,
    ``parent/member``, is not a file on disk). Empty for a top-level document."""
    member: int = field(default=-1, compare=False)
    """For a container child: its ``container_order`` within the parent."""
    member_sha256: str = field(default="", compare=False)
    """For a container child: the SHA-256 the walker recorded for it, checked on
    every re-expansion so a changed parent can never yield another member."""


@dataclass(frozen=True, slots=True)
class Collection:
    refs: tuple[ImageRef, ...]
    skipped: Counter[str]
    documents_with_pictures: int
    scratch_dir: Path | None = None
    """Where an Outlook ``.msg`` is expanded (the library needs a real file):
    the walker's own scratch folder, so §10's working-folder rule holds here too."""


class _Expander:
    """Re-open container children, one parent at a time.

    The parent is expanded with the SAME function the walker used, so member
    positions match ``container_order``. Only the last parent is kept: children
    of one parent are consecutive in both collection and description order, so
    this reads each parent once without holding a whole matter in memory.
    """

    def __init__(self, root: Path, scratch_dir: Path | None) -> None:
        self._root = root
        self._scratch = scratch_dir
        self._key: str | None = None
        self._members: dict[int, bytes] = {}

    def member(self, parent_rel: str, order: int, sha256: str) -> bytes | None:
        if parent_rel != self._key:
            self._key, self._members = parent_rel, {}
            try:
                from dociq.ingest import extract as ex

                raw = (self._root / parent_rel).read_bytes()
                ext = Path(parent_rel).suffix.lower()
                if ext == ".zip":
                    exp = ex.expand_zip(raw)
                elif ext == ".msg":
                    exp = ex.expand_msg_attachments(raw, self._scratch)
                elif ext in (".eml", ".email"):
                    exp = ex.expand_eml_attachments(raw)
                else:
                    return None
                self._members = {m.order: m.raw for m in exp.members}
            except Exception:
                return None
        data = self._members.get(order)
        if data is None or hashlib.sha256(data).hexdigest() != sha256:
            return None
        return data


def _pil_size(data: bytes) -> tuple[int, int] | None:
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return None


def _keep(w: int, h: int, skipped: Counter[str]) -> bool:
    if min(w, h) < MIN_SIDE_PX:
        skipped[SKIP_SMALL] += 1
        return False
    return True


def _from_file(doc: DocumentRecord, data: bytes, skipped: Counter[str]) -> list[ImageRef]:
    size = _pil_size(data)
    if size is None:
        skipped[SKIP_UNREADABLE] += 1
        return []
    if not _keep(*size, skipped):
        return []
    return [ImageRef(doc.doc_id, doc.rel_path, None, 1, size[0], size[1], "file", "")]


def _from_pdf(doc: DocumentRecord, data: bytes, skipped: Counter[str]) -> list[ImageRef]:
    import fitz  # PyMuPDF

    kinds = {p.page_no: p.kind for p in doc.pages if p.disposition is Disposition.KEEP}
    out: list[ImageRef] = []
    with fitz.open(stream=data, filetype="pdf") as pdf:
        for pno, page in enumerate(pdf, start=1):
            seen: set[int] = set()
            area = abs(page.rect) or 1.0
            for info in page.get_images(full=True):
                xref, w, h = info[0], info[2], info[3]
                if xref in seen:
                    continue
                seen.add(xref)
                if pno not in kinds:
                    skipped[SKIP_DROPPED_PAGE] += 1
                    continue
                if not _keep(w, h, skipped):
                    continue
                try:
                    share = sum(abs(r) for r in page.get_image_rects(xref)) / area
                except Exception:
                    share = 0.0
                if kinds[pno] is PageKind.OCR and share >= SCAN_SHARE:
                    skipped[SKIP_SCAN] += 1
                    continue
                out.append(ImageRef(doc.doc_id, doc.rel_path, pno, len(out) + 1, w, h,
                                    "pdf", str(xref)))
    return out


def _natural(name: str) -> list[object]:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def _pptx_slide_of(z: zipfile.ZipFile) -> dict[str, int]:
    """media member -> the first slide that shows it."""
    slide_of: dict[str, int] = {}
    slides = sorted((n for n in z.namelist()
                     if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=_natural)
    for s in slides:
        number = int(re.search(r"(\d+)\.xml$", s).group(1))  # type: ignore[union-attr]
        rels = f"ppt/slides/_rels/{posixpath.basename(s)}.rels"
        if rels not in z.namelist():
            continue
        for rel in ElementTree.fromstring(z.read(rels)).iter(f"{_REL_NS}Relationship"):
            target = rel.get("Target", "")
            if "/media/" in target or target.startswith("media/"):
                member = posixpath.normpath(posixpath.join("ppt/slides", target))
                slide_of.setdefault(member, number)
    return slide_of


def _from_zip(doc: DocumentRecord, data: bytes, media_dir: str,
              skipped: Counter[str]) -> list[ImageRef]:
    out: list[ImageRef] = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        slide_of = _pptx_slide_of(z) if media_dir.startswith("ppt/") else {}
        members = [n for n in z.namelist() if n.startswith(media_dir) and not n.endswith("/")]
        members.sort(key=lambda n: (slide_of.get(n, 10**9), _natural(n)))
        for name in members:
            size = _pil_size(z.read(name))
            if size is None:
                skipped[SKIP_UNREADABLE] += 1
                continue
            if not _keep(*size, skipped):
                continue
            out.append(ImageRef(doc.doc_id, doc.rel_path, slide_of.get(name), len(out) + 1,
                                size[0], size[1], "zip", name))
    return out


def _parent_of(doc: DocumentRecord, by_id: dict[str, DocumentRecord],
               by_path: dict[str, DocumentRecord]) -> DocumentRecord | None:
    """The container a child came from. ``parent_doc_id`` holds the parent's
    rendered Doc ID after Stage 3b and its ``rel_path`` before it; both are tried."""
    key = doc.parent_doc_id or ""
    return by_id.get(key) or by_path.get(key)


def collect_images(source_root: str | Path, documents: Sequence[DocumentRecord], *,
                   scratch_dir: Path | None = None) -> Collection:
    """Every picture worth describing in ``documents``, in document then reading order."""
    root = Path(source_root)
    skipped: Counter[str] = Counter()
    refs: list[ImageRef] = []
    with_pictures = 0
    by_id = {d.doc_id: d for d in documents if d.doc_id and d.parent_doc_id is None}
    by_path = {d.rel_path: d for d in documents if d.parent_doc_id is None}
    expander = _Expander(root, scratch_dir)
    for doc in sorted(documents, key=lambda d: (d.rel_path, d.doc_id)):
        if doc.status is ProcessingStatus.FAILED:
            continue
        ext = doc.ext.lower()
        if ext not in IMAGE_FILE_EXTENSIONS + (".pdf", ".docx", ".pptx"):
            continue
        container, member = "", -1
        if doc.parent_doc_id is not None:
            parent = _parent_of(doc, by_id, by_path)
            data = (expander.member(parent.rel_path, doc.container_order, doc.sha256)
                    if parent is not None and doc.container_order is not None else None)
            if data is None:
                skipped[SKIP_CONTAINER] += 1
                continue
            container, member = parent.rel_path, doc.container_order  # type: ignore[union-attr]
        else:
            try:
                data = (root / doc.rel_path).read_bytes()
            except OSError:
                skipped[SKIP_UNREADABLE] += 1
                continue
        try:
            if ext in IMAGE_FILE_EXTENSIONS:
                got = _from_file(doc, data, skipped)
            elif ext == ".pdf":
                got = _from_pdf(doc, data, skipped)
            elif ext == ".docx":
                got = _from_zip(doc, data, "word/media/", skipped)
            else:
                got = _from_zip(doc, data, "ppt/media/", skipped)
        except Exception:
            skipped[SKIP_UNREADABLE] += 1
            continue
        if container:
            got = [replace(r, container=container, member=member, member_sha256=doc.sha256)
                   for r in got]
        if got:
            with_pictures += 1
            refs.extend(got)
    return Collection(tuple(refs), skipped, with_pictures, scratch_dir)


_LOAD_EXPANDER: _Expander | None = None


def _document_bytes(source_root: str | Path, ref: ImageRef,
                    scratch_dir: Path | None) -> bytes:
    global _LOAD_EXPANDER
    root = Path(source_root)
    if not ref.container:
        return (root / ref.rel_path).read_bytes()
    if _LOAD_EXPANDER is None or _LOAD_EXPANDER._root != root:
        _LOAD_EXPANDER = _Expander(root, scratch_dir)
    data = _LOAD_EXPANDER.member(ref.container, ref.member, ref.member_sha256)
    if data is None:
        raise OSError(f"{ref.rel_path}: its container no longer yields the same member")
    return data


def load(source_root: str | Path, ref: ImageRef, *,
         scratch_dir: Path | None = None) -> tuple[bytes, str]:
    """``(image bytes, sha256)``. PDF pictures are re-encoded as PNG, so the hash
    is of the picture as shown, not of the PDF's internal stream encoding."""
    doc_data = _document_bytes(source_root, ref, scratch_dir)
    if ref.kind == "file":
        data = doc_data
    elif ref.kind == "zip":
        with zipfile.ZipFile(io.BytesIO(doc_data)) as z:
            data = z.read(ref.locator)
    else:
        import fitz

        with fitz.open(stream=doc_data, filetype="pdf") as pdf:
            pix = fitz.Pixmap(pdf, int(ref.locator))
            if pix.colorspace is not None and pix.colorspace.n > 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            if pix.alpha:
                pix = fitz.Pixmap(pix, 0)
            data = pix.tobytes("png")
    return data, hashlib.sha256(data).hexdigest()
