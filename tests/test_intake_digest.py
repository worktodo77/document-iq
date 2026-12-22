"""The intake digest (D-61, A-27): what arrived, what was lost, what changed.

The digest is the one intake artifact OUTSIDE the byte-identical claim: its
"since the last run" section reads the destination's previous ledger, which is
not a run input. These tests pin what it reports and that the manifest says so.
"""

from __future__ import annotations

import dataclasses
import json

from dociq import pipeline
from dociq.contracts import CONTRACT_VERSION, ProcessingStatus, RunConfig, content_hash
from dociq.docid.reconcile import IssuedIdLedger, LedgerEntry
from dociq.emit.digest import (
    DIGEST_NAME,
    LedgerChanges,
    ledger_changes,
    render_digest,
)
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from dociq.verify import manifest as mf
from tests.fixtures import document, page

from .conftest import FIXTURES

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")
NO_COMPARE = LedgerChanges(compared=False, note="No earlier run.")


def _ledger(*entries: tuple[str, str, str]) -> IssuedIdLedger:
    es = tuple(LedgerEntry(doc_id=d, sha256=s, rel_path=p, li_file_no=None)
               for d, s, p in entries)
    draft = IssuedIdLedger(snapshot=None, entries=es,
                           contract_version=CONTRACT_VERSION)
    return dataclasses.replace(draft, content_sha256=content_hash(draft))


# --- since the last run -------------------------------------------------------

def test_no_previous_ledger_is_reported_as_not_compared():
    got = ledger_changes(None, _ledger(("LI-00001", "a", "x.pdf")))
    assert not got.compared and "nothing to compare" in got.note


def test_a_stale_previous_ledger_is_not_used():
    prev = dataclasses.replace(_ledger(("LI-00001", "a", "x.pdf")),
                               content_sha256="tampered")
    got = ledger_changes(prev, _ledger(("LI-00001", "a", "x.pdf")))
    assert not got.compared and "not used" in got.note


def test_new_changed_moved_and_missing_are_each_classified():
    prev = _ledger(("LI-00001", "a", "same.pdf"),
                   ("LI-00002", "b", "edited.pdf"),
                   ("LI-00003", "c", "old/name.pdf"),
                   ("LI-00004", "d", "gone.pdf"))
    cur = _ledger(("LI-00001", "a", "same.pdf"),
                  ("LI-00002", "B", "edited.pdf"),
                  ("LI-00003", "c", "new/name.pdf"),
                  ("LI-00005", "e", "fresh.pdf"))
    got = ledger_changes(prev, cur)
    assert got.compared
    assert got.new == ("fresh.pdf",)
    assert got.changed == ("edited.pdf",)
    assert got.moved == (("old/name.pdf", "new/name.pdf"),)
    assert got.missing == ("gone.pdf",)


def test_bytes_seen_at_two_old_paths_are_new_not_a_guessed_move():
    prev = _ledger(("LI-00001", "a", "one.pdf"), ("LI-00002", "a", "two.pdf"))
    cur = _ledger(("LI-00001", "a", "three.pdf"))
    got = ledger_changes(prev, cur)
    assert got.new == ("three.pdf",) and got.moved == ()
    # Their bytes are still present, so neither old path is "missing" either.
    assert got.missing == ()


# --- the rendered digest -----------------------------------------------------

def _docs():
    return [
        document("2026-12-01 Client/report.pdf", (page(1, "a"),), doc_id="LI-00001",
                 detected_dates=("2019-04-02", "2018-01-01")),
        document("2026-12-01 Client/copy.pdf", (page(1, "a"),), doc_id="LI-00002",
                 sha256="f" * 64),
        document("2026-12-09 Owner/dup.pdf", (page(1, "b"),), doc_id="LI-00003",
                 sha256="f" * 64, detected_dates=("2021-07-30",)),
        document("2026-12-09 Owner/baseline.xer", (page(1, "c"),), doc_id="LI-00004"),
        document("2026-12-09 Owner/export.xml", (page(1, "d"),), doc_id="LI-00005"),
        document("2026-12-09 Owner/scan.pdf", (page(1, "e"),), doc_id="LI-00006",
                 notes=(ex.M_IMAGE_UNREAD,)),
        document("loose.doc", (), doc_id="LI-00007",
                 status=ProcessingStatus.UNSUPPORTED),
    ]


def test_digest_reports_arrival_dates_schedules_copies_and_losses():
    text = render_digest(_docs(), matter_name="M", generated_at="T",
                         changes=NO_COMPARE)
    assert "| 2026-12-01 Client | 2 |" in text
    assert "| 2026-12-09 Owner | 4 |" in text
    assert "| (none) | 1 |" in text  # a file at the top of the matter folder
    # Range is over each document's FIRST date, not every date in it.
    assert "From **2019-04-02** to **2021-07-30**" in text
    assert "**5 document(s) carried no date**" in text
    assert "`2026-12-09 Owner/baseline.xer`" in text
    assert "1 `.xml` file(s) not classified" in text
    # None was marked as a copy, so none may be called removed (A-35).
    assert "**0 exact copies removed**" in text
    assert "**1 group(s) of byte-identical files kept**" in text
    assert f"| {ex.M_IMAGE_UNREAD} | 1 |" in text
    assert "| Not read: unsupported format | 1 |" in text
    assert "1 are in a format DocIQ inventories but does not read" in text
    assert "No earlier run." in text
    assert "Requested against received" in text


def test_digest_lists_changes_when_a_ledger_was_compared():
    changes = LedgerChanges(True, new=("a.pdf",), moved=(("b.pdf", "c.pdf"),))
    text = render_digest(_docs(), matter_name="M", generated_at="T",
                         changes=changes)
    assert "**New: 1**" in text and "- `a.pdf`" in text
    assert "- `b.pdf → c.pdf`" in text
    assert "**Missing (in the last run, not in this one): 0**" in text


def test_digest_text_does_not_depend_on_input_order():
    docs = _docs()
    a = render_digest(docs, matter_name="M", generated_at="T", changes=NO_COMPARE)
    b = render_digest(docs[::-1], matter_name="M", generated_at="T",
                      changes=NO_COMPARE)
    assert a == b


# --- through the pipeline -----------------------------------------------------

def _run(tmp_path, **kw):
    cfg = RunConfig(
        source_root=str(FIXTURES),
        output_root=str(tmp_path / "out"),
        ocr_engine_version=ex.ocr_engine_version(),
    )
    return pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False),
        matter_name="fixture corpus",
        stamp=STAMP,
        **kw,
    ))


def test_the_pipeline_writes_the_digest_and_the_manifest_excludes_it(tmp_path):
    got = _run(tmp_path, write_workbook=False, write_summary_pdf=False,
               write_package=False)
    digest = got.layout.root / DIGEST_NAME
    first = digest.read_text(encoding="utf-8")
    assert "# Intake digest — fixture corpus" in first
    assert "No earlier run in this output folder" in first
    man = json.loads((got.layout.root / mf.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert DIGEST_NAME in man["excluded"]
    assert DIGEST_NAME not in json.dumps(man.get("deterministic", {}))

    # A second run into the same folder compares against the first one's ledger.
    again = _run(tmp_path, write_workbook=False, write_summary_pdf=False,
                 write_package=False)
    second = (again.layout.root / DIGEST_NAME).read_text(encoding="utf-8")
    assert "**New: 0**" in second and "**Changed (same path, different contents): 0**" in second


def test_the_digest_can_be_switched_off(tmp_path):
    got = _run(tmp_path, write_workbook=False, write_summary_pdf=False,
               write_package=False, write_digest=False)
    assert not (got.layout.root / DIGEST_NAME).exists()
