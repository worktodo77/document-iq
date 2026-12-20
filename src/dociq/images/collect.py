"""Find the pictures to describe, and where each one sits (D-84, A-28).

**What is covered in this slice.** Top-level files of the matter folder:

* a standalone picture file (``.jpg``, ``.jpeg``, ``.png``, ``.tif``, ``.tiff``,
  ``.bmp``) — one picture, no page;
* the pictures embedded in a PDF, each with its 1-based page;
* the pictures in a Word file (no page: a ``.docx`` has none until it is laid out);
* the pictures on each PowerPoint slide, with the slide number as the page.

Pictures inside an attachment or an archive member are NOT collected yet; each
such container child is counted under :data:`SKIP_CONTAINER`, so the gap is a
number in the digest rather than a silent omission.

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
from dataclasses import dataclass, field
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
SKIP_CONTAINER = "inside an attachment or archive (not yet covered)"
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


@dataclass(frozen=True, slots=True)
class Collection:
    refs: tuple[ImageRef, ...]
    skipped: Counter[str]
    documents_with_pictures: int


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


def _from_file(doc: DocumentRecord, path: Path, skipped: Counter[str]) -> list[ImageRef]:
    size = _pil_size(path.read_bytes())
    if size is None:
        skipped[SKIP_UNREADABLE] += 1
        return []
    if not _keep(*size, skipped):
        return []
    return [ImageRef(doc.doc_id, doc.rel_path, None, 1, size[0], size[1], "file", "")]


def _from_pdf(doc: DocumentRecord, path: Path, skipped: Counter[str]) -> list[ImageRef]:
    import fitz  # PyMuPDF

    kinds = {p.page_no: p.kind for p in doc.pages if p.disposition is Disposition.KEEP}
    out: list[ImageRef] = []
    with fitz.open(path) as pdf:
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


def _from_zip(doc: DocumentRecord, path: Path, media_dir: str,
              skipped: Counter[str]) -> list[ImageRef]:
    out: list[ImageRef] = []
    with zipfile.ZipFile(path) as z:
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


def collect_images(source_root: str | Path, documents: Sequence[DocumentRecord]) -> Collection:
    """Every picture worth describing in ``documents``, in document then reading order."""
    root = Path(source_root)
    skipped: Counter[str] = Counter()
    refs: list[ImageRef] = []
    with_pictures = 0
    for doc in sorted(documents, key=lambda d: (d.rel_path, d.doc_id)):
        if doc.status is ProcessingStatus.FAILED:
            continue
        ext = doc.ext.lower()
        if ext not in IMAGE_FILE_EXTENSIONS + (".pdf", ".docx", ".pptx"):
            continue
        if doc.parent_doc_id is not None:
            skipped[SKIP_CONTAINER] += 1
            continue
        path = root / doc.rel_path
        try:
            if ext in IMAGE_FILE_EXTENSIONS:
                got = _from_file(doc, path, skipped)
            elif ext == ".pdf":
                got = _from_pdf(doc, path, skipped)
            elif ext == ".docx":
                got = _from_zip(doc, path, "word/media/", skipped)
            else:
                got = _from_zip(doc, path, "ppt/media/", skipped)
        except Exception:
            skipped[SKIP_UNREADABLE] += 1
            continue
        if got:
            with_pictures += 1
            refs.extend(got)
    return Collection(tuple(refs), skipped, with_pictures)


def load(source_root: str | Path, ref: ImageRef) -> tuple[bytes, str]:
    """``(image bytes, sha256)``. PDF pictures are re-encoded as PNG, so the hash
    is of the picture as shown, not of the PDF's internal stream encoding."""
    path = Path(source_root) / ref.rel_path
    if ref.kind == "file":
        data = path.read_bytes()
    elif ref.kind == "zip":
        with zipfile.ZipFile(path) as z:
            data = z.read(ref.locator)
    else:
        import fitz

        with fitz.open(path) as pdf:
            pix = fitz.Pixmap(pdf, int(ref.locator))
            if pix.colorspace is not None and pix.colorspace.n > 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            if pix.alpha:
                pix = fitz.Pixmap(pix, 0)
            data = pix.tobytes("png")
    return data, hashlib.sha256(data).hexdigest()
