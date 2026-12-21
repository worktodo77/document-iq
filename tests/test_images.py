"""Picture descriptions (D-84 to D-88, A-28).

Every test here uses a FAKE describer: no model is loaded, so the suite stays
fast and runs where torch or the weights are absent. The real model is checked
by ``test_real_model_describes_a_picture``, which skips when either is missing.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import pytest
from PIL import Image

from dociq import pipeline
from dociq.contracts import Disposition, PageKind, RunConfig
from dociq.emit.digest import DIGEST_NAME
from dociq.images import collect as col
from dociq.images import describe as dsc
from dociq.images.write import COLUMNS, DESCRIPTIONS_NAME, write_descriptions
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from dociq.verify import manifest as mf
from tests.fixtures import document, ocr_page, page

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")


# --- helpers ------------------------------------------------------------------

def _jpeg(color, size=(400, 300)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "JPEG")
    return buf.getvalue()


def _png(color, size=(400, 300)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def _pdf_with_picture(path: Path, *, full_page=False, pages=1, color=(200, 30, 30)):
    import fitz

    doc = fitz.open()
    for _ in range(pages):
        pg = doc.new_page(width=600, height=800)
        rect = pg.rect if full_page else fitz.Rect(100, 100, 400, 325)
        pg.insert_image(rect, stream=_png(color, size=(600, 800) if full_page else (400, 300)))
        pg.insert_text((72, 760), "Some page text so the page has a text layer.")
    doc.save(path)


def _docx_with_picture(path: Path, color=(10, 120, 200)):
    from docx import Document
    from docx.shared import Inches

    d = Document()
    d.add_paragraph("Report with a site photo.")
    d.add_picture(io.BytesIO(_png(color)), width=Inches(3))
    d.save(path)


def _pptx_with_pictures(path: Path):
    from pptx import Presentation
    from pptx.util import Inches

    p = Presentation()
    for color in ((0, 200, 0), (200, 200, 0)):
        s = p.slides.add_slide(p.slide_layouts[6])
        s.shapes.add_picture(io.BytesIO(_png(color)), Inches(1), Inches(1))
    p.save(path)


class Fake:
    """A describer that never loads a model. Records what it was asked."""

    model = "fake-model@test"
    weights_sha256 = "0" * 64

    def __init__(self, device, fail_on=None):
        self.device = device
        self.calls: list[str] = []
        self.fail_on = fail_on

    def describe(self, image: bytes) -> str:
        import hashlib

        sha = hashlib.sha256(image).hexdigest()
        self.calls.append(sha)
        if self.fail_on is not None and len(self.calls) == self.fail_on:
            raise RuntimeError("model choked")
        return f"a picture {sha[:8]}"


def _factory(store):
    def make(device):
        store.append(Fake(device))
        return store[-1]
    return make


# --- collection ---------------------------------------------------------------

def test_collects_files_pdf_docx_pptx_with_pages(tmp_path):
    (tmp_path / "photo.jpg").write_bytes(_jpeg("red"))
    (tmp_path / "icon.png").write_bytes(_png("blue", size=(40, 40)))
    _pdf_with_picture(tmp_path / "report.pdf", pages=2)
    _docx_with_picture(tmp_path / "memo.docx")
    _pptx_with_pictures(tmp_path / "deck.pptx")
    docs = [
        document("photo.jpg", doc_id="LI-00001"),
        document("icon.png", doc_id="LI-00002"),
        document("report.pdf", (page(1, "a"), page(2, "b")), doc_id="LI-00003"),
        document("memo.docx", (page(1, "c"),), doc_id="LI-00004"),
        document("deck.pptx", (page(1, "d"), page(2, "e")), doc_id="LI-00005"),
    ]
    got = col.collect_images(tmp_path, docs)
    where = [(r.doc_id, r.page, r.index) for r in got.refs]
    assert ("LI-00001", None, 1) in where
    assert ("LI-00003", 1, 1) in where and ("LI-00003", 2, 2) in where
    assert ("LI-00004", None, 1) in where
    assert ("LI-00005", 1, 1) in where and ("LI-00005", 2, 2) in where
    assert all(r.doc_id != "LI-00002" for r in got.refs)
    assert got.skipped[col.SKIP_SMALL] == 1
    assert got.documents_with_pictures == 4


def test_a_full_page_scan_read_by_ocr_is_skipped_but_a_photo_on_a_text_page_is_not(tmp_path):
    _pdf_with_picture(tmp_path / "scan.pdf", full_page=True)
    _pdf_with_picture(tmp_path / "photo_page.pdf", full_page=True)
    docs = [document("scan.pdf", (ocr_page(1, "scanned words", 0.9),), doc_id="LI-00001"),
            document("photo_page.pdf", (page(1, "caption"),), doc_id="LI-00002")]
    got = col.collect_images(tmp_path, docs)
    assert [r.doc_id for r in got.refs] == ["LI-00002"]
    assert got.skipped[col.SKIP_SCAN] == 1


def test_a_dropped_page_and_an_orphaned_child_are_counted_not_collected(tmp_path):
    _pdf_with_picture(tmp_path / "r.pdf", pages=2)
    dropped = page(2, "omitted", disposition=Disposition.DROP, drop_rule="approved",
                   section="Appendix")
    docs = [document("r.pdf", (page(1, "a"), dropped), doc_id="LI-00001"),
            # Its parent is not among the documents: nothing to re-open.
            document("m.msg/att.pdf", (page(1, "x"),), doc_id="LI-00002.01",
                     parent_doc_id="LI-00002", container_order=0)]
    got = col.collect_images(tmp_path, docs)
    assert [(r.doc_id, r.page) for r in got.refs] == [("LI-00001", 1)]
    assert got.skipped[col.SKIP_DROPPED_PAGE] == 1
    assert got.skipped[col.SKIP_CONTAINER] == 1


def _zip_matter(tmp_path) -> tuple[Path, list]:
    """bundle.zip holding a photo and a PDF with a picture, plus the records the
    walker would make for them (positions from the walker's own expander)."""
    pdf = tmp_path / "_inner.pdf"
    _pdf_with_picture(pdf, color=(30, 160, 60))
    photo = _jpeg("purple")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("notes.txt", "not a picture")
        z.writestr("site/photo.jpg", photo)
        z.writestr("site/report.pdf", pdf.read_bytes())
    pdf.unlink()
    (tmp_path / "bundle.zip").write_bytes(buf.getvalue())
    members = {m.name: m for m in ex.expand_zip(buf.getvalue()).members}
    import hashlib

    def child(name, pages, doc_id):
        m = members[name]
        return document(f"bundle.zip/{name}", pages, doc_id=doc_id,
                        sha256=hashlib.sha256(m.raw).hexdigest(),
                        parent_doc_id="LI-00001", container_order=m.order)

    docs = [document("bundle.zip", doc_id="LI-00001"),
            child("site/photo.jpg", (), "LI-00001.0002"),
            child("site/report.pdf", (page(1, "p"),), "LI-00001.0003")]
    return tmp_path, docs


def test_pictures_inside_an_archive_are_collected_and_load_back(tmp_path):
    root, docs = _zip_matter(tmp_path)
    got = col.collect_images(root, docs)
    where = sorted((r.doc_id, r.rel_path, r.page) for r in got.refs)
    assert where == [("LI-00001.0002", "bundle.zip/site/photo.jpg", None),
                     ("LI-00001.0003", "bundle.zip/site/report.pdf", 1)]
    assert all(r.container == "bundle.zip" for r in got.refs)
    assert got.skipped[col.SKIP_CONTAINER] == 0
    photo = next(r for r in got.refs if r.kind == "file")
    data, _ = col.load(root, photo)
    with zipfile.ZipFile(root / "bundle.zip") as z:
        assert data == z.read("site/photo.jpg")
    pdf_pic, _ = col.load(root, next(r for r in got.refs if r.kind == "pdf"))
    assert pdf_pic.startswith(b"\x89PNG")


def test_a_parent_changed_since_the_walk_is_never_read_as_another_member(tmp_path):
    """The child's recorded SHA-256 is checked on every re-expansion. A parent
    rewritten since the walk would otherwise hand back a different picture under
    the child's Doc ID."""
    root, docs = _zip_matter(tmp_path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("notes.txt", "not a picture")
        z.writestr("site/photo.jpg", _jpeg("orange"))   # same place, other picture
        z.writestr("site/report.pdf", b"%PDF-1.4 truncated")
    (root / "bundle.zip").write_bytes(buf.getvalue())
    got = col.collect_images(root, docs)
    assert got.refs == ()
    assert got.skipped[col.SKIP_CONTAINER] == 2


def test_load_hashes_the_picture_and_pdf_pictures_come_back_as_png(tmp_path):
    (tmp_path / "a.jpg").write_bytes(_jpeg("red"))
    _pdf_with_picture(tmp_path / "r.pdf")
    got = col.collect_images(tmp_path, [document("a.jpg", doc_id="LI-1"),
                                        document("r.pdf", (page(1, "t"),), doc_id="LI-2")])
    data_jpg, sha_jpg = col.load(tmp_path, got.refs[0])
    data_pdf, _ = col.load(tmp_path, got.refs[1])
    assert data_jpg == (tmp_path / "a.jpg").read_bytes() and len(sha_jpg) == 64
    assert data_pdf[:8] == b"\x89PNG\r\n\x1a\n"


# --- describing ---------------------------------------------------------------

def _collection(tmp_path, n_unique, dup_of_first=False):
    docs = []
    for i in range(n_unique):
        (tmp_path / f"p{i}.jpg").write_bytes(_jpeg((i * 20 % 256, 50, 90)))
        docs.append(document(f"p{i}.jpg", doc_id=f"LI-{i + 1:05d}"))
    if dup_of_first:
        (tmp_path / "z_copy.jpg").write_bytes((tmp_path / "p0.jpg").read_bytes())
        docs.append(document("z_copy.jpg", doc_id="LI-09999"))
    return col.collect_images(tmp_path, docs)


def test_gpu_path_describes_each_unique_picture_once(tmp_path):
    made: list[Fake] = []
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 3, dup_of_first=True),
                           factory=_factory(made), has_gpu=lambda: True)
    assert made[0].device == "cuda" and len(made[0].calls) == 3
    assert len(run.rows) == 4 and all(r.status == dsc.STATUS_DONE for r in run.rows)
    copy = next(r for r in run.rows if r.ref.rel_path == "z_copy.jpg")
    first = next(r for r in run.rows if r.ref.rel_path == "p0.jpg")
    assert copy.description == first.description and copy.sha256 == first.sha256
    assert run.unique_described == 3 and "3 unique picture(s) described on the CUDA" in run.outcome


def test_a_picture_the_model_fails_on_is_marked_not_dropped(tmp_path):
    def make(device):
        return Fake(device, fail_on=2)
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 3), factory=make,
                           has_gpu=lambda: True)
    failed = [r for r in run.rows if r.status == dsc.STATUS_FAILED]
    assert len(failed) == 1 and "model choked" in failed[0].note
    assert "the model failed on 1" in run.outcome


def test_missing_model_leaves_every_picture_listed_and_says_why(tmp_path):
    def make(device):
        raise dsc.VisionUnavailable("the weights are not on this machine")
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 2), factory=make,
                           has_gpu=lambda: False)
    assert len(run.rows) == 2 and all(r.status == dsc.STATUS_NOT_RUN for r in run.rows)
    assert all("weights are not on this machine" in r.note for r in run.rows)
    assert run.outcome.startswith("Pictures were not described")


class Clock:
    def __init__(self, step):
        self.t, self.step = 0.0, step

    def __call__(self):
        self.t += self.step
        return self.t


def test_cpu_with_nobody_to_ask_stops_after_the_sample_and_records_why(tmp_path):
    made: list[Fake] = []
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 6), factory=_factory(made),
                           has_gpu=lambda: False, confirm_cpu=None, clock=Clock(40.0))
    assert len(made[0].calls) == dsc.CPU_SAMPLE
    rest = [r for r in run.rows if r.status == dsc.STATUS_NOT_RUN]
    assert len(rest) == 3 and "no operator to ask" in rest[0].note
    # Each timed call spans one clock step (40 s), so 3 remaining = 120 s.
    assert run.cpu_estimate_s == pytest.approx(120.0)


def test_cpu_asks_the_operator_with_remaining_count_and_estimate(tmp_path):
    asked = []

    def confirm(remaining, seconds):
        asked.append((remaining, seconds))
        return False
    made: list[Fake] = []
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 5), factory=_factory(made),
                           has_gpu=lambda: False, confirm_cpu=confirm, clock=Clock(60.0))
    assert asked == [(2, pytest.approx(120.0))]
    assert len(made[0].calls) == 3
    assert "the operator chose not to spend" in run.outcome


def test_cpu_runs_to_the_end_when_the_operator_agrees(tmp_path):
    made: list[Fake] = []
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 5), factory=_factory(made),
                           has_gpu=lambda: False, confirm_cpu=lambda n, s: True,
                           clock=Clock(1.0))
    assert len(made[0].calls) == 5 and all(r.status == dsc.STATUS_DONE for r in run.rows)


def test_the_csv_header_says_the_description_is_not_evidence(tmp_path):
    from dociq.emit.paths import OutputLayout

    made: list[Fake] = []
    run = dsc.describe_all(tmp_path, _collection(tmp_path, 1), factory=_factory(made),
                           has_gpu=lambda: True)
    out = write_descriptions(run, OutputLayout.at(tmp_path / "out").ensure())
    rows = list(csv.reader(out.read_text(encoding="utf-8").splitlines()))
    assert tuple(rows[0]) == COLUMNS and "not evidence" in rows[0][7]
    assert rows[1][0] == "LI-00001" and rows[1][10] == "fake-model@test" and rows[1][12] == "cuda"


# --- through the pipeline -----------------------------------------------------

def _matter(tmp_path) -> Path:
    src = tmp_path / "matter"
    src.mkdir()
    (src / "site photo.jpg").write_bytes(_jpeg("green"))
    _pdf_with_picture(src / "report.pdf")
    _docx_with_picture(src / "memo.docx")
    return src


def _run(src, out, **kw):
    cfg = RunConfig(source_root=str(src), output_root=str(out),
                    ocr_engine_version=ex.ocr_engine_version())
    return pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False), matter_name="m",
        stamp=STAMP, write_workbook=False, write_summary_pdf=False, write_package=False, **kw))


def test_pipeline_writes_descriptions_outside_the_claim(tmp_path):
    src = _matter(tmp_path)
    made: list[Fake] = []
    got = _run(src, tmp_path / "on", describe_images=True, image_describer=_factory(made),
               image_has_gpu=lambda: True)
    rows = list(csv.DictReader((got.layout.root / DESCRIPTIONS_NAME)
                               .read_text(encoding="utf-8").splitlines()))
    assert sorted(r["Relative path"] for r in rows) == ["memo.docx", "report.pdf", "site photo.jpg"]
    pdf = next(r for r in rows if r["Relative path"] == "report.pdf")
    assert pdf["Page"] == "1" and pdf["Status"] == dsc.STATUS_DONE
    man = json.loads((got.layout.root / mf.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert DESCRIPTIONS_NAME in man["excluded"]
    assert DESCRIPTIONS_NAME not in json.dumps(man["deterministic"])
    assert "image_descriptions" in got.log.run
    digest = (got.layout.root / DIGEST_NAME).read_text(encoding="utf-8")
    assert "## Pictures" in digest and "**3 picture(s)**" in digest and "not evidence" in digest

    # The claim does not move: the same matter with descriptions OFF gives the
    # same corpus hash.
    off = _run(src, tmp_path / "off")
    assert off.manifest.corpus_sha256 == got.manifest.corpus_sha256
    assert not (off.layout.root / DESCRIPTIONS_NAME).exists()
    assert "switched off for this run" in (off.layout.root / DIGEST_NAME).read_text(encoding="utf-8")


def test_pipeline_describes_pictures_in_an_archive_and_an_email(tmp_path):
    """End to end through the real walker: a zip member and an email attachment
    are described and cited at their container path."""
    from email.message import EmailMessage

    src = tmp_path / "matter"
    src.mkdir()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("photos/crane.jpg", _jpeg("yellow"))
    (src / "photos.zip").write_bytes(buf.getvalue())
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "a@example.com", "b@example.com", "site"
    msg.set_content("Photo attached.")
    msg.add_attachment(_png("teal"), maintype="image", subtype="png", filename="pour.png")
    (src / "site.eml").write_bytes(msg.as_bytes())
    made: list[Fake] = []
    got = _run(src, tmp_path / "out", describe_images=True, image_describer=_factory(made),
               image_has_gpu=lambda: True)
    rows = list(csv.DictReader((got.layout.root / DESCRIPTIONS_NAME)
                               .read_text(encoding="utf-8").splitlines()))
    paths = sorted(r["Relative path"] for r in rows)
    assert paths == ["photos.zip/photos/crane.jpg", "site.eml/pour.png"], paths
    assert all(r["Status"] == dsc.STATUS_DONE for r in rows)
    # Cited by the child's own Doc ID, which is parent-derived (D-04).
    ids = {d.rel_path: d.doc_id for d in got.result.documents + got.result.unsupported}
    assert {r["Doc ID"] for r in rows} == {ids["photos.zip/photos/crane.jpg"],
                                           ids["site.eml/pour.png"]}


def test_a_rerun_with_descriptions_off_removes_the_old_csv(tmp_path):
    src = _matter(tmp_path)
    out = tmp_path / "out"
    made: list[Fake] = []
    _run(src, out, describe_images=True, image_describer=_factory(made), image_has_gpu=lambda: True)
    assert (out / DESCRIPTIONS_NAME).exists()
    _run(src, out)
    assert not (out / DESCRIPTIONS_NAME).exists()


# --- the real model, when this machine has it --------------------------------

def test_real_model_describes_a_picture(tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("transformers")
    if not dsc.gpu_available():
        pytest.skip("no GPU: the real-model check would take minutes on the CPU")
    try:
        d = dsc.moondream_factory("cuda")
    except dsc.VisionUnavailable as exc:
        pytest.skip(str(exc))
    img = Image.new("RGB", (512, 384), "white")
    from PIL import ImageDraw

    ImageDraw.Draw(img).rectangle((100, 100, 400, 300), fill=(220, 30, 30))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    text = d.describe(buf.getvalue())
    assert text and "red" in text.lower()
    assert len(d.weights_sha256) == 64 and d.model == f"{dsc.MODEL_ID}@{dsc.MODEL_REVISION}"


def test_loading_forces_the_hub_offline_before_anything_can_fetch(monkeypatch):
    """D-87: the model's own code asks the hub for a tokenizer from a second
    revision; online, that is a download at run time. Offline mode must be set
    on the hub's constants, not only in the environment, because the hub reads
    the environment once, at import."""
    hub = pytest.importorskip("huggingface_hub.constants")
    monkeypatch.setattr(hub, "HF_HUB_OFFLINE", False)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    dsc.force_offline()
    assert hub.HF_HUB_OFFLINE is True
    import os

    assert os.environ["HF_HUB_OFFLINE"] == "1"
