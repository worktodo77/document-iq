"""The intake columns of the document index (D-61, A-26).

Stacie's receipt fields reach the index from LI's own index row; an attachment
takes its parent's; the intake folder is the first folder of the path; "Losses
detected" names every degradation marker the run recorded, and never claims
more than that; the skill-filled columns (D-72, D-82) are always written empty.
"""

from __future__ import annotations

import csv

import pytest

from dociq import pipeline
from dociq.contracts import ProcessingStatus, RunConfig
from dociq.emit.indexbook import (
    INDEX_COLUMNS,
    Received,
    build_index_rows,
    intake_folder,
    losses_detected,
    received_by_doc,
)
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from tests.fixtures import document, page
from tests.test_docid_assign import write_index

from .conftest import FIXTURES

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")

INTAKE = (
    "Date received",
    "Source received",
    "Intake folder",
    "Losses detected",
)
SKILL_FILLED = (
    "Record number (filename)",
    "Document date (filename)",
    "Type token (filename)",
    "Party",
    "Author",
    "Issue tags",
    "AI-filled fields",
)


def _cells(doc, **kw):
    return dict(zip(INDEX_COLUMNS, build_index_rows((doc,), **kw)[0].values))


# --- the columns ------------------------------------------------------------


def test_intake_columns_follow_the_existing_ones_in_order():
    """Appended, never inserted: the first seventeen columns are what every
    existing consumer reads by position, and the handoff asserts column 0."""
    assert INDEX_COLUMNS[0] == "Doc ID"
    assert INDEX_COLUMNS[16] == "Omission approved by"
    assert INDEX_COLUMNS[17:] == INTAKE + SKILL_FILLED


def test_skill_filled_columns_are_written_empty():
    doc = document("a.pdf", (page(1, "text"),), doc_id="DIQ-000001")
    cells = _cells(doc)
    assert [cells[c] for c in SKILL_FILLED] == [""] * len(SKILL_FILLED)


# --- received ---------------------------------------------------------------


class _Row:
    def __init__(self, row_number, date_received, source_received):
        self.row_number = row_number
        self.date_received = date_received
        self.source_received = source_received


def test_received_fields_come_from_the_matched_index_row():
    doc = document("a.pdf", (page(1, "x"),), doc_id="LI-00007")
    got = received_by_doc(
        (doc,), {"LI-00007": 3}, (_Row(3, " 2026-12-01 ", "Client transmittal 4 "),))
    assert got["LI-00007"] == Received("2026-12-01", "Client transmittal 4")
    cells = _cells(doc, received=got)
    assert cells["Date received"] == "2026-12-01"
    assert cells["Source received"] == "Client transmittal 4"


def test_an_attachment_takes_its_top_level_parents_received_fields():
    parent = document("mail.msg", (page(1, "x"),), doc_id="LI-00007")
    child = document("mail.msg/att.pdf", (page(1, "y"),), doc_id="LI-00007.01",
                     parent_doc_id="LI-00007", container_order=0)
    grandchild = document("mail.msg/att.zip/m.pdf", (page(1, "z"),),
                          doc_id="LI-00007.01.01", parent_doc_id="LI-00007.01",
                          container_order=0)
    got = received_by_doc((parent, child, grandchild), {"LI-00007": 3},
                          (_Row(3, "2026-12-01", "Counsel"),))
    assert got["LI-00007.01"] == got["LI-00007.01.01"] == Received("2026-12-01", "Counsel")


def test_a_document_with_no_index_row_gets_empty_received_fields():
    doc = document("loose.pdf", (page(1, "x"),), doc_id="DIQ-000001")
    assert received_by_doc((doc,), {}, ())["DIQ-000001"] == Received()
    cells = _cells(doc)
    assert cells["Date received"] == cells["Source received"] == ""


def test_received_fields_reach_the_written_index_end_to_end(tmp_path):
    """Through ``pipeline.run``: the receipt columns of LI's index land on the
    matched document's row of ``document_index.csv``."""
    index = write_index(tmp_path, [
        ["1", "13_legacy.doc", "doc", "P 495", "1", "", "Client transmittal 4",
         "2026-12-01"],
    ])
    cfg = RunConfig(
        source_root=str(FIXTURES),
        output_root=str(tmp_path / "out"),
        ocr_engine_version=ex.ocr_engine_version(),
    )
    got = pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False),
        matter_name="fixture corpus",
        master_index=index,
        stamp=STAMP,
    ))
    rows = list(csv.DictReader(
        got.layout.index_csv.read_text(encoding="utf-8").splitlines()))
    legacy = [r for r in rows if r["Relative path"] == "13_legacy.doc"]
    assert legacy and legacy[0]["Doc ID"] == "LI-00001"
    assert legacy[0]["Source received"] == "Client transmittal 4"
    assert legacy[0]["Date received"] == "2026-12-01"
    assert legacy[0]["Losses detected"] == "Not read: unsupported format"
    others = [r for r in rows if r["Relative path"] != "13_legacy.doc"]
    assert others and all(r["Date received"] == "" for r in others
                          if not r["Doc ID"].startswith("LI-00001."))


# --- intake folder ------------------------------------------------------------


@pytest.mark.parametrize("rel,expected", [
    ("2026-12-01 Delivery/a.pdf", "2026-12-01 Delivery"),
    ("2026-12-01 Delivery/sub/a.pdf", "2026-12-01 Delivery"),
    ("a.pdf", ""),
    ("2026-12-01 Delivery\\a.pdf", "2026-12-01 Delivery"),
])
def test_intake_folder_is_the_first_folder_of_the_path(rel, expected):
    assert intake_folder(rel) == expected


# --- losses detected ------------------------------------------------------------


def test_losses_detected_names_each_marker_the_run_recorded():
    doc = document("a.pdf", (page(1, "x"),), doc_id="DIQ-000001", notes=(
        f"{ex.M_IMAGE_UNREAD}: 2 page(s) carry images ...",
        f"{ex.M_OCR_PAGE} on page 3",
        f"{ex.M_IMAGE_UNREAD}: again",
    ))
    got = losses_detected(doc)
    assert ex.M_IMAGE_UNREAD in got and ex.M_OCR_PAGE in got
    assert got.count(ex.M_IMAGE_UNREAD) == 1


@pytest.mark.parametrize("marker", ex.TRANSIENT_MARKERS + ex.FINAL_MARKERS)
def test_every_marker_in_the_vocabulary_is_reported(marker):
    """Enumerated, not sampled: a marker the column ignored would be a loss
    the index reports as 'None detected'."""
    doc = document("a.pdf", (page(1, "x"),), doc_id="DIQ-000001",
                   notes=(f"prefix {marker} suffix",))
    assert marker in losses_detected(doc)


def test_a_clean_document_says_none_detected_not_full():
    doc = document("a.pdf", (page(1, "x"),), doc_id="DIQ-000001",
                   notes=("DOCX carries no page boundaries; emitted as one synthetic page",))
    assert losses_detected(doc) == "None detected"


@pytest.mark.parametrize("status,expected", [
    (ProcessingStatus.FAILED, "Not read: extraction failed"),
    (ProcessingStatus.UNSUPPORTED, "Not read: unsupported format"),
])
def test_unread_documents_are_reported_by_status(status, expected):
    doc = document("a.pdf", (), doc_id="DIQ-000001", status=status,
                   **({"error": "boom"} if status is ProcessingStatus.FAILED else {}))
    assert losses_detected(doc) == expected
