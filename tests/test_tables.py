"""A-32 (D-83, D-91): every table and worksheet value is recorded with its cell.

Each extractor test builds a real file with the same library the extractor
reads it with, so the expected address is the one the source file holds, not
one the test computed the same way the code does.
"""

from __future__ import annotations

import csv
import io
import json
import sys
import types

import docx
import openpyxl
import pytest
from pptx import Presentation
from pptx.util import Inches

from dociq import pipeline
from dociq.contracts import (
    CONTRACT_VERSION,
    ContractViolation,
    Disposition,
    PageKind,
    RecognitionTier,
    RunConfig,
    TableCell,
    TableRecord,
    column_letters,
    to_jsonable,
)
from dociq.emit import cleantext
from dociq.emit.paths import OutputLayout
from dociq.emit.tables import COLUMNS, TABLES_JSON_NAME, write_tables
from dociq.ingest import extract as ex
from dociq.ingest import walker
from dociq.operator import OperatorStamp
from dociq.verify import manifest as mf
from tests.fixtures import document, page

STAMP = OperatorStamp("test", "2026-07-30T00:00:00Z", "test-host")
OPT = ex.ExtractOptions()


def _cells(table: TableRecord) -> dict[str, str]:
    return {table.address(c): c.value for c in table.cells}


def _xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Cost Report"
    # Deliberately NOT starting at A1, with a blank row inside: openpyxl's
    # read-only default would start at the first used cell, and the TXT skips
    # blank rows, so neither line nor list position is the Excel address.
    ws["C3"] = "Item"
    ws["D3"] = "Amount"
    ws["C5"] = "Structural steel"
    ws["D5"] = 1250.5
    ws["AB9"] = "far right"
    wb.create_sheet("Blank")
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# --- the contract -------------------------------------------------------------

def test_contract_version_moved_for_a32():
    assert tuple(map(int, CONTRACT_VERSION.split("."))) >= (2, 4, 0)


@pytest.mark.parametrize("col,letters", [(1, "A"), (26, "Z"), (27, "AA"), (28, "AB"),
                                         (702, "ZZ"), (703, "AAA"), (16384, "XFD")])
def test_column_letters_match_excel(col, letters):
    assert column_letters(col) == letters


def test_a_header_line_that_does_not_hold_the_header_is_refused():
    t = TableRecord(1, "table", "", 0, (TableCell(1, 1, "x"),))
    with pytest.raises(ContractViolation, match="header_line"):
        page(1, "intro\n[table 1]\nx", kind=PageKind.SYNTHETIC, tables=(t,)).validate()
    page(1, "[table 1]\nx", kind=PageKind.SYNTHETIC, tables=(t,)).validate()


@pytest.mark.parametrize("bad,match", [
    (TableRecord(0, "table", "", 0), "1-based"),
    (TableRecord(1, "chart", "", 0), "kind"),
    (TableRecord(1, "table", "named", 0), "only a worksheet"),
    (TableRecord(1, "table", "", 0, (TableCell(1, 1, ""),)), "empty cell"),
    (TableRecord(1, "table", "", 0, (TableCell(1, 1, "a"), TableCell(1, 1, "b"))), "two values"),
    (TableRecord(1, "table", "", 0, (TableCell(0, 1, "a"),)), "1-based"),
])
def test_malformed_tables_are_refused(bad, match):
    with pytest.raises(ContractViolation, match=match):
        bad.validate()


def test_a_table_number_used_twice_in_a_document_is_refused():
    t = TableRecord(1, "table", "", 0, (TableCell(1, 1, "x"),))
    p1 = page(1, "[table 1]\nx", kind=PageKind.SYNTHETIC, tables=(t,))
    p2 = page(2, "[table 1]\nx", kind=PageKind.SYNTHETIC, tables=(t,))
    with pytest.raises(ContractViolation, match="used twice"):
        document("a.docx", (p1, p2), doc_id="LI-1").validate()


# --- each extractor, against a real file ------------------------------------

def test_xlsx_cells_carry_the_real_excel_address():
    pages, _ = ex._extract_xlsx(_xlsx_bytes(), OPT)
    sheet = pages[0].tables[0]
    assert (sheet.kind, sheet.name, sheet.number, sheet.header_line) == ("sheet", "Cost Report", 1, 0)
    assert _cells(sheet) == {"C3": "Item", "D3": "Amount", "C5": "Structural steel",
                             "D5": "1250.5", "AB9": "far right"}
    # Every recorded value is on the page as the TXT shows it (S-23 exact match).
    for c in sheet.cells:
        assert c.value in pages[0].text
    # The empty sheet keeps its page and header, and records no table.
    assert pages[1].text == "[sheet: Blank]" and pages[1].tables == ()


def test_xls_rows_are_converted_from_xlrds_zero_based_index(monkeypatch):
    class Sheet:
        name = "Legacy"
        _rows = [["", ""], ["Qty", 7.0], ["", ""], ["", "end"]]
        nrows = len(_rows)

        def row_values(self, r):
            return self._rows[r]

    fake = types.SimpleNamespace(open_workbook=lambda file_contents: types.SimpleNamespace(
        sheets=lambda: [Sheet()]))
    monkeypatch.setitem(sys.modules, "xlrd", fake)
    pages, _ = ex._extract_xls(b"ignored", OPT)
    assert _cells(pages[0].tables[0]) == {"A2": "Qty", "B2": "7.0", "B4": "end"}


def test_docx_tables_are_headed_and_cells_numbered_within_the_table():
    d = docx.Document()
    d.add_paragraph("Contract summary")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Change order", "Value"
    t.cell(1, 0).text = "CO-12"
    t2 = d.add_table(rows=1, cols=2)
    t2.cell(0, 0).merge(t2.cell(0, 1)).text = "merged heading"
    buf = io.BytesIO()
    d.save(buf)
    (pg,), _ = ex._extract_docx(buf.getvalue(), OPT)
    lines = pg.text.split("\n")
    one, two = pg.tables
    assert lines[one.header_line] == "[table 1]" and lines[two.header_line] == "[table 2]"
    assert _cells(one) == {"R1C1": "Change order", "R1C2": "Value", "R2C1": "CO-12"}
    # python-docx reports a merged cell in each grid cell it spans; so does the TXT row.
    assert _cells(two) == {"R1C1": "merged heading", "R1C2": "merged heading"}
    assert "merged heading\tmerged heading" in pg.text


def test_csv_rows_count_records_including_skipped_blank_rows():
    (pg,), _ = ex._extract_csv(b"Name,Qty\nBolt,4\n\nNut,9\n", OPT)
    t, = pg.tables
    assert pg.text.split("\n")[0] == "[table 1]"
    assert _cells(t) == {"R1C1": "Name", "R1C2": "Qty", "R2C1": "Bolt", "R2C2": "4",
                         "R4C1": "Nut", "R4C2": "9"}


def test_pptx_tables_are_numbered_through_the_deck():
    prs = Presentation()
    for label in ("first", "second"):
        s = prs.slides.add_slide(prs.slide_layouts[5])
        s.shapes.title.text = f"Slide {label}"
        tb = s.shapes.add_table(2, 2, Inches(1), Inches(2), Inches(4), Inches(1)).table
        tb.cell(0, 0).text = label
        tb.cell(1, 1).text = "x"
    buf = io.BytesIO()
    prs.save(buf)
    pages, _ = ex._extract_pptx(buf.getvalue(), OPT)
    assert [t.number for p in pages for t in p.tables] == [1, 2]
    assert _cells(pages[1].tables[0]) == {"R1C1": "second", "R2C2": "x"}
    assert pages[1].text.split("\n")[pages[1].tables[0].header_line] == "[table 2]"


# --- the clean text and the CSV ---------------------------------------------

def _doc_with_table(disposition=Disposition.KEEP):
    t = TableRecord(1, "table", "", 1, (TableCell(1, 1, "Bolt"), TableCell(1, 2, "4")))
    kw = {}
    if disposition is Disposition.DROP:
        kw = dict(drop_rule="r", section="Appendix", section_tier=RecognitionTier.OUTLINE)
    p1 = page(1, "intro\n[table 1]\nBolt\t4", kind=PageKind.SYNTHETIC, tables=(t,),
              disposition=disposition, **kw)
    return document("parts.csv", (p1,), doc_id="LI-00007")


def test_clean_text_points_from_the_header_and_changes_no_other_line():
    doc = _doc_with_table()
    body = cleantext.render_document(doc, "tables/LI-00007.csv").rstrip("\n")
    assert body.split("\n")[1:] == ["intro", "[table 1] [cells: tables/LI-00007.csv]", "Bolt\t4"]
    # Without a CSV path the page renders exactly as before A-32.
    assert cleantext.render_document(doc).rstrip("\n").split("\n")[1:] == ["intro", "[table 1]", "Bolt\t4"]


def test_csv_and_map_are_written_and_reproducible(tmp_path):
    lay = OutputLayout.at(tmp_path / "a").ensure()
    res = write_tables([_doc_with_table()], lay)
    assert (res.tables, res.cells) == (1, 2)
    rows = list(csv.reader((lay.root / "tables/LI-00007.csv").read_text(encoding="utf-8")
                           .splitlines()))
    assert rows[0] == list(COLUMNS)
    assert rows[1:] == [["LI-00007", "1", "1", "table", "", "1", "1", "R1C1", "Bolt"],
                        ["LI-00007", "1", "1", "table", "", "1", "2", "R1C2", "4"]]
    assert json.loads((lay.root / TABLES_JSON_NAME).read_text(encoding="utf-8")) == {
        "LI-00007": "tables/LI-00007.csv"}
    lay2 = OutputLayout.at(tmp_path / "b").ensure()
    write_tables([_doc_with_table()], lay2)
    for name in ("tables/LI-00007.csv", TABLES_JSON_NAME):
        assert (lay.root / name).read_bytes() == (lay2.root / name).read_bytes()
    assert b"\r\n" not in (lay.root / "tables/LI-00007.csv").read_bytes()


def test_a_dropped_page_writes_no_table_and_no_pointer(tmp_path):
    lay = OutputLayout.at(tmp_path).ensure()
    res = write_tables([_doc_with_table(Disposition.DROP)], lay)
    assert res.tables == 0 and not (lay.root / "tables/LI-00007.csv").exists()
    assert json.loads((lay.root / TABLES_JSON_NAME).read_text(encoding="utf-8")) == {}


def test_tables_survive_the_resume_journal():
    doc = _doc_with_table()
    back = walker._doc_from_jsonable(json.loads(json.dumps(to_jsonable(doc))))
    assert back == doc and back.pages[0].tables == doc.pages[0].tables


# --- through the pipeline -----------------------------------------------------

def test_pipeline_writes_tables_inside_the_claim(tmp_path):
    src = tmp_path / "matter"
    src.mkdir()
    (src / "register.xlsx").write_bytes(_xlsx_bytes())
    cfg = RunConfig(source_root=str(src), output_root=str(tmp_path / "out"),
                    ocr_engine_version=ex.ocr_engine_version())
    got = pipeline.run(cfg, pipeline.PipelineOptions(
        walk=walker.WalkOptions(ocr_enabled=False, resume=False), matter_name="m",
        stamp=STAMP, write_workbook=False, write_summary_pdf=False, write_package=False))
    root = got.layout.root
    mapping = json.loads((root / TABLES_JSON_NAME).read_text(encoding="utf-8"))
    (doc_id, rel), = mapping.items()
    rows = list(csv.DictReader((root / rel).read_text(encoding="utf-8").splitlines()))
    assert {r["Cell"]: r["Value"] for r in rows}["D5"] == "1250.5"
    text = (root / json.loads((root / "sources.json").read_text(encoding="utf-8"))[doc_id]
            ).read_text(encoding="utf-8")
    assert f"[sheet: Cost Report] [cells: {rel}]" in text
    # sources.json still maps every Doc ID to clean text only (D-91).
    assert all(v.startswith("clean_text/") for v in
               json.loads((root / "sources.json").read_text(encoding="utf-8")).values())
    man = json.loads((root / mf.MANIFEST_NAME).read_text(encoding="utf-8"))
    claimed = json.dumps(man["deterministic"])
    assert rel in claimed and TABLES_JSON_NAME in claimed
