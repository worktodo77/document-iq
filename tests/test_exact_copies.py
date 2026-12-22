"""D-70, D-80, A-35: an exact copy is listed in the index and not extracted.

The costly error is removing a file whose text then exists nowhere, so most of
these tests are about what must NOT be removed.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile

import pytest

from dociq import pipeline
from dociq.contracts import ProcessingStatus, RunConfig, RunResult
from dociq.docid.copies import split_copies
from dociq.emit.digest import DIGEST_NAME
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from dociq.verify import accounting
from dociq.verify import manifest as mf
from tests.fixtures import document, page

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")
SHA = "a" * 64


def _doc(rel_path, doc_id, text="same", **kw):
    kw = {"sha256": SHA, "size_bytes": 10, **kw}
    return document(rel_path, (page(1, text),) if text else (), doc_id=doc_id, **kw)


def _copies(*docs):
    return {d.doc_id: d.duplicate_of for d in split_copies(docs).copies}


# --- which copy is kept -------------------------------------------------------

def test_an_li_number_is_kept_before_a_diq_one_then_the_lowest():
    assert _copies(_doc("a.txt", "DIQ-000001"), _doc("b.txt", "LI-00009"),
                   _doc("c.txt", "LI-00007")) == {
        "DIQ-000001": "LI-00007", "LI-00009": "LI-00007"}
    # By number, not as text: a wider ID sorts first as a string.
    assert _copies(_doc("a.txt", "LI-100000"), _doc("b.txt", "LI-20000")) == {
        "LI-100000": "LI-20000"}


def test_the_split_loses_no_record_and_ignores_input_order():
    docs = [_doc("a.txt", "DIQ-000001"), _doc("b.txt", "DIQ-000002"),
            _doc("c.txt", "DIQ-000003", sha256="b" * 64)]
    got = split_copies(docs)
    assert got == split_copies(docs[::-1])
    assert len(got.kept) + len(got.copies) == len(docs) and not got.warnings


# --- what must not be removed -------------------------------------------------

@pytest.mark.parametrize("change", [
    {"text": "read differently"},
    {"status": ProcessingStatus.FAILED, "error": "x"},
])
def test_the_same_bytes_read_differently_are_both_kept_and_named(change):
    got = split_copies([_doc("a.csv", "LI-00001"), _doc("b.txt", "LI-00002", **change)])
    assert not got.copies
    (warning,) = got.warnings
    assert "LI-00001 (a.csv)" in warning and "LI-00002 (b.txt)" in warning


def test_empty_files_are_never_copies_of_each_other():
    assert not _copies(*(
        _doc(f"{n}.pdf", f"LI-0000{n}", text="", size_bytes=0,
             status=ProcessingStatus.FAILED, error="empty file") for n in (1, 2)))


def test_a_container_stays_while_any_member_stays():
    def bundle(n, member_text):
        zid = f"LI-0000{n}"
        return [_doc(f"{n}.zip", zid, text=""),
                _doc(f"{n}.zip/in.zip", f"{zid}.01", text="",
                     sha256="b" * 64, parent_doc_id=zid, container_order=0),
                _doc(f"{n}.zip/in.zip/x.txt", f"{zid}.01.01", text=member_text,
                     sha256="c" * 64, parent_doc_id=f"{zid}.01", container_order=0)]

    assert _copies(*bundle(1, "same"), *bundle(2, "same")) == {
        "LI-00002": "LI-00001", "LI-00002.01": "LI-00001.01",
        "LI-00002.01.01": "LI-00001.01.01"}
    assert _copies(*bundle(1, "same"), *bundle(2, "other")) == {}


# --- the gate -----------------------------------------------------------------

def test_the_gate_refuses_a_copy_whose_original_is_missing_or_different():
    cfg = RunConfig(source_root="s", output_root="o")
    kept, twin = _doc("a.txt", "LI-00001"), _doc("b.txt", "LI-00002", duplicate_of="LI-00001")

    def kinds(documents, copy):
        rep = accounting.check(RunResult(config=cfg, documents=documents, copies=(copy,)))
        return [d.kind for d in rep.discrepancies]

    assert kinds((kept,), twin) == []
    assert kinds((), twin) == ["copy-without-original"]
    assert kinds((kept,), _doc("b.txt", "LI-00002", text="z", duplicate_of="LI-00001")) == [
        "copy-differs"]


# --- through the pipeline -----------------------------------------------------

def _run(tmp_path, out="out", **kw):
    cfg = RunConfig(source_root=str(tmp_path / "matter"), output_root=str(tmp_path / out),
                    ocr_engine_version=ex.ocr_engine_version())
    return pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False), matter_name="m",
        stamp=STAMP, write_workbook=False, **kw))


@pytest.fixture
def matter(tmp_path):
    root = tmp_path / "matter"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("letter.txt", "NOTICE OF DELAY")
    for folder in ("2026-11-01", "2026-12-01"):
        (root / folder).mkdir(parents=True)
        (root / folder / "bundle.zip").write_bytes(buf.getvalue())
        (root / folder / "old.doc").write_bytes(b"\xd0\xcf\x11\xe0 legacy")
    (root / "2026-12-01" / "letter.txt").write_text("NOTICE OF DELAY", encoding="utf-8")
    (root / "2026-12-01" / "other.txt").write_text("SOMETHING ELSE", encoding="utf-8")
    return tmp_path


def test_a_run_lists_every_copy_and_writes_its_text_once(matter):
    got = _run(matter)
    assert got.ok, got.accounting.render()
    root = got.layout.root
    rows = list(csv.DictReader((root / "document_index.csv").open(encoding="utf-8")))
    by_path = {r["Relative path"]: r for r in rows}
    assert len(rows) == len(by_path) == 8
    marked = {p: r["Processing status"] for p, r in by_path.items()
              if r["Processing status"].startswith("Duplicate of ")}
    ids = {p: r["Doc ID"] for p, r in by_path.items()}
    first_letter = next(p for p in ids if p.startswith("2026-11-01") and p.endswith("letter.txt"))
    assert marked == {
        "2026-12-01/bundle.zip": f"Duplicate of {ids['2026-11-01/bundle.zip']}",
        first_letter.replace("11-01", "12-01", 1): f"Duplicate of {ids[first_letter]}",
        "2026-12-01/letter.txt": f"Duplicate of {ids[first_letter]}",
        "2026-12-01/old.doc": f"Duplicate of {ids['2026-11-01/old.doc']}",
    }
    # No text, no sources entry, for any of them; the notice is written once.
    gone = {ids[p] for p in marked}
    sources = json.loads((root / "sources.json").read_text(encoding="utf-8"))
    assert not gone & set(sources)
    texts = {p.stem: p.read_text(encoding="utf-8") for p in (root / "clean_text").glob("*.txt")}
    assert not gone & set(texts)
    assert sum("NOTICE OF DELAY" in t for t in texts.values()) == 1
    # Counted apart from the pages an expert left out.
    assert got.result.pages_dropped == 0 and got.result.pages_in_copies == 2
    content = got.log.content
    assert content["accounting"]["exact_copies_removed"] == 4
    assert content["accounting"]["pages_in_exact_copies"] == 2
    assert {e["doc_id"]: e["duplicate_of"] for e in content["exact_copies"]} == {
        ids[p]: s.removeprefix("Duplicate of ") for p, s in marked.items()}
    # The ledger still holds every identifier issued.
    issued = (root / "doc_ids_issued.json")
    assert all(i in issued.read_text(encoding="utf-8") for i in ids.values()) \
        if issued.is_file() else got.layout.issued_ids.is_file()
    digest = (root / DIGEST_NAME).read_text(encoding="utf-8")
    assert "**4 exact copies removed** (2 pages)" in digest
    readme = (root / "upload_package" / "README_START_HERE.txt").read_text(encoding="utf-8")
    assert "4 exact copies of other files are listed" in readme


def test_two_runs_with_copies_are_byte_identical(matter):
    a, b = (json.loads((_run(matter, o).layout.root / mf.MANIFEST_NAME)
                       .read_text(encoding="utf-8")) for o in ("one", "two"))
    assert a["deterministic"] == b["deterministic"]


def test_the_waterfall_shows_copies_in_the_tools_own_locked_row(matter):
    from dociq.adapter import _estimate, _plan
    from dociq.gui.pipeline import LEVER_AUTOMATIC

    result = _run(matter).result
    before = _estimate(result.tokens_before, "before-reduction")
    after = _estimate(result.tokens_after, "after-reduction")
    plan = _plan(result, before)
    (row,) = plan.levers
    assert row.kind == LEVER_AUTOMATIC and row.locked and row.pages == 2
    assert plan.expert_tokens == 0 and plan.pages_dropped == 0
    assert plan.remaining_tokens == after.structural_tokens
    assert plan.with_toggled(row.key) == plan


def test_a_refused_run_records_the_same_copies_as_a_published_one(matter, monkeypatch):
    published = _run(matter, "ok").log
    real = accounting.check

    def red(result):
        rep = real(result)
        rep.discrepancies.append(accounting.Discrepancy("x", "forced", "forced"))
        return rep

    monkeypatch.setattr("dociq.pipeline.accounting.check", red)
    refused = _run(matter, "refused")
    assert not refused.published
    log = json.loads((refused.incomplete_dir / "processing_log.json").read_text(encoding="utf-8"))
    assert len(log["content"]["exact_copies"]) == 4
    assert log["content_sha256"] == published.content_sha256
    # The rebuilt log must agree by itself, not by falling back on the staged one.
    assert "log_content_projection_drift" not in json.dumps(log["run"])
