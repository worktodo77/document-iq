"""D-81, A-33: requested against received, from an optional sheet.

The costly error is calling an item received when it was not, so most of these
tests are about what must NOT match.
"""

from __future__ import annotations

import json

import openpyxl
import pytest

from dociq import pipeline
from dociq.contracts import ProcessingStatus, RunConfig
from dociq.docid.expected import (
    OUTSTANDING,
    POSSIBLE,
    RECEIVED,
    ExpectedItem,
    ExpectedItems,
    ExpectedItemsError,
    load_expected_items,
    match_expected,
)
from dociq.emit.digest import DIGEST_NAME, LedgerChanges, render_digest
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from dociq.verify import manifest as mf
from tests.fixtures import document, page

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")


def _one(rel_path: str, **item) -> str:
    items = ExpectedItems("s.csv", "0" * 64, (ExpectedItem(row=2, **item),))
    (got,) = match_expected(items, [document(rel_path, (page(1, "x"),), doc_id="LI-00001")])
    return got.outcome


# --- reading the sheet --------------------------------------------------------

def test_xlsx_rows_keep_the_number_the_person_sees(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Description", "File Name", "Record No."])
    ws.append(["Baseline schedule", "baseline.xer", None])
    ws.append([None, None, None])
    ws.append(["Change order log", None, 40012])
    wb.save(tmp_path / "asked.xlsx")
    got = load_expected_items(tmp_path / "asked.xlsx")
    assert got.filename == "asked.xlsx" and len(got.sha256) == 64
    assert got.items == (
        ExpectedItem(2, "Baseline schedule", "baseline.xer", ""),
        ExpectedItem(4, "Change order log", "", "40012"))


def test_a_one_column_csv_is_enough_and_leading_zeros_survive(tmp_path):
    p = tmp_path / "a.csv"
    p.write_text("Description\nDaily reports\n", encoding="utf-8")
    assert [i.description for i in load_expected_items(p).items] == ["Daily reports"]
    p.write_text("Description,Record number\nLetter,00451\n", encoding="utf-8")
    assert load_expected_items(p).items[0].record_number == "00451"


@pytest.mark.parametrize("content,match", [
    ("", "empty"),
    ("Description\n", "no items"),
    ("Baseline schedule,baseline.xer\n", "first row must name the columns"),
])
def test_an_unusable_sheet_says_what_is_wrong(tmp_path, content, match):
    p = tmp_path / "a.csv"
    p.write_text(content, encoding="utf-8")
    with pytest.raises(ExpectedItemsError, match=match):
        load_expected_items(p)


def test_a_missing_corrupt_or_unsupported_file_is_one_kind_of_error(tmp_path):
    (tmp_path / "a.xlsx").write_bytes(b"not a workbook")
    (tmp_path / "a.pdf").write_bytes(b"%PDF")
    for name in ("absent.csv", "a.xlsx", "a.pdf"):
        with pytest.raises(ExpectedItemsError):
            load_expected_items(tmp_path / name)


# --- matching -----------------------------------------------------------------

@pytest.mark.parametrize("path,name,outcome", [
    ("2026-12-01/Baseline.XER", "baseline.xer", RECEIVED),
    ("2026-12-01/Baseline.xer", "Baseline", RECEIVED),          # no extension given
    ("in/Report 5.2.pdf", "Report 5.2", RECEIVED),              # ".2" is not an extension
    ("bundle.zip/logs/daily.pdf", r"logs\daily.pdf", RECEIVED),
    ("in/baseline.pdf", "baseline.xer", OUTSTANDING),           # another format
    ("in/baseline.xer.pdf", "baseline.xer", OUTSTANDING),
    ("in/old baseline.xer", "baseline.xer", OUTSTANDING),       # a part of a name
    ("other/daily.pdf", "logs/daily.pdf", OUTSTANDING),         # another folder
])
def test_file_name_matches(path, name, outcome):
    assert _one(path, filename=name) == outcome


@pytest.mark.parametrize("path,number,outcome", [
    ("in/MV32-0001_revB.pdf", "MV32-0001", POSSIBLE),
    ("in/mv32_0001.pdf", "MV32-0001", POSSIBLE),
    ("in/MV32-00015.pdf", "MV32-0001", OUTSTANDING),            # a longer number
    ("in/letter.pdf", "MV32-0001", OUTSTANDING),
    ("MV32-0001/letter.pdf", "MV32-0001", OUTSTANDING),         # the folder's name
    ("in/Report 12.pdf", "12", OUTSTANDING),                    # too short
])
def test_record_number_matches_are_only_ever_possible(path, number, outcome):
    assert _one(path, record_number=number) == outcome


def test_a_description_alone_is_never_matched():
    assert _one("in/Baseline schedule.pdf", description="Baseline schedule") == OUTSTANDING


# --- the digest ---------------------------------------------------------------

def test_digest_lists_every_item_in_its_group():
    many = tuple(ExpectedItem(row=n, description=f"Item {n}") for n in range(10, 90))
    items = ExpectedItems("asked.xlsx", "0" * 64, (
        ExpectedItem(2, "Baseline", "baseline.xer"),
        ExpectedItem(3, "Drawing", "", "MV32-0001"),
        ExpectedItem(4, "Native file", "scan.dwg"), *many))
    docs = [document("in/baseline.xer", (page(1, "x"),), doc_id="LI-00001"),
            document("in/MV32-0001.pdf", (page(1, "y"),), doc_id="LI-00002"),
            document("in/scan.dwg", (), doc_id="LI-00003",
                     status=ProcessingStatus.UNSUPPORTED)]
    kw = dict(matter_name="M", generated_at="T", changes=LedgerChanges(False, note="n"))
    text = render_digest(docs, expected=items, **kw)
    assert "**2 received, 1 to confirm, 80 outstanding**" in text
    assert "- Row 2: Baseline (file `baseline.xer`) → `in/baseline.xer`" in text
    assert "- Row 3: Drawing (record number MV32-0001) → `in/MV32-0001.pdf`" in text
    # It arrived; that DocIQ cannot read it is said, not turned into "outstanding".
    assert "`in/scan.dwg (arrived, not read)`" in text
    assert "- Row 89: Item 89 — description only; check by hand" in text
    assert text == render_digest(docs[::-1], expected=items, **kw)
    assert "Not run: no expected-items sheet was supplied." in render_digest(docs, **kw)


# --- through the pipeline -----------------------------------------------------

def _run(tmp_path, out, sheet):
    cfg = RunConfig(source_root=str(tmp_path / "matter"), output_root=str(tmp_path / out),
                    ocr_engine_version=ex.ocr_engine_version())
    return pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False), matter_name="m",
        stamp=STAMP, expected_items_path=sheet, write_workbook=False,
        write_summary_pdf=False, write_package=False))


def test_pipeline_reports_the_sheet_without_moving_the_claim(tmp_path):
    (tmp_path / "matter").mkdir()
    (tmp_path / "matter" / "log.txt").write_text("a daily log", encoding="utf-8")
    sheet = tmp_path / "asked.csv"
    sheet.write_text("Description,File name\nLog,log.txt\nPhotos,\n", encoding="utf-8")
    on, off = _run(tmp_path, "on", str(sheet)), _run(tmp_path, "off", None)
    text = (on.layout.root / DIGEST_NAME).read_text(encoding="utf-8")
    assert "**1 received, 0 to confirm, 1 outstanding**" in text
    assert on.log.run["expected_items"]["filename"] == "asked.csv"
    assert off.log.run["expected_items"] is None
    a, b = (json.loads((r.layout.root / mf.MANIFEST_NAME).read_text(encoding="utf-8"))
            for r in (on, off))
    assert a["deterministic"] == b["deterministic"]


def test_an_unusable_sheet_stops_the_run_before_the_walk(tmp_path, monkeypatch):
    (tmp_path / "matter").mkdir()
    monkeypatch.setattr(walker, "run", lambda *a, **k: pytest.fail("the walk started"))
    with pytest.raises(ExpectedItemsError):
        _run(tmp_path, "out", str(tmp_path / "absent.csv"))
