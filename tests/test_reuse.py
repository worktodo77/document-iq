"""D-78, D-93, A-34: an unchanged file's text is used again on the next run.

The costly error is using text that a fresh reading would not produce, so most
of these tests are about when saved text must NOT be used.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import sys
from pathlib import Path

import pytest

import dociq
from dociq import pipeline
from dociq.contracts import EffectiveLimits, MasterIndexSnapshot, RunConfig
from dociq.ingest import extract as ex
from dociq.ingest import reading, reuse, walker
from dociq.operator import OperatorStamp
from dociq.verify import manifest as mf

from .conftest import FIXTURES

SRC = Path(dociq.__file__).parent.parent


@pytest.fixture
def matter(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "a.txt").write_text("alpha 2021-03-04", encoding="utf-8")
    (src / "b.csv").write_text("Name,Qty\nBolt,4\n", encoding="utf-8")
    return src


def _cfg(src, out, **kw):
    return RunConfig(source_root=str(src), output_root=str(out),
                     limits=walker.effective_limits(walker.WalkOptions(ocr_enabled=False)), **kw)


def _walk(src, out, monkeypatch, *, read=None, **cfg):
    """``(result, files actually read, notes)``."""
    seen: list[str] = []
    real = walker._extract_one

    def spy(entry, config, opt):
        seen.append(entry.rel_path)
        return (read or real)(entry, config, opt)

    notes = walker.RunNotes()
    with monkeypatch.context() as m:
        m.setattr(walker, "_extract_one", spy)
        got = walker.run(_cfg(src, out, **cfg), walker.WalkOptions(ocr_enabled=False), notes)
    return got, sorted(set(seen)), notes


def _store(out) -> Path:
    return out / walker.STATE_DIR / reuse.STORE_NAME


# --- when it is used ----------------------------------------------------------

def test_a_second_run_reads_nothing_and_returns_the_same_records(matter, tmp_path, monkeypatch):
    first, read1, _ = _walk(matter, tmp_path / "out", monkeypatch)
    second, read2, notes = _walk(matter, tmp_path / "out", monkeypatch)
    assert read1 == ["a.txt", "b.csv"] and read2 == []
    assert second.documents == first.documents and second.warnings == first.warnings
    assert any("REUSED TEXT: 2 of 2" in n for n in notes.invocation)


def test_only_the_changed_and_new_files_are_read(matter, tmp_path, monkeypatch):
    _walk(matter, tmp_path / "out", monkeypatch)
    (matter / "a.txt").write_text("alpha, revised", encoding="utf-8")
    (matter / "c.txt").write_text("new", encoding="utf-8")
    got, read, notes = _walk(matter, tmp_path / "out", monkeypatch)
    assert read == ["a.txt", "c.txt"]
    assert got.documents[0].pages[0].text == "alpha, revised"
    assert any("1 of 3" in n and "1 file(s) had changed" in n for n in notes.invocation)
    # And reuse chains: the third run reads nothing.
    assert _walk(matter, tmp_path / "out", monkeypatch)[1] == []


def test_inputs_applied_after_reading_do_not_stop_reuse(matter, tmp_path, monkeypatch):
    out = tmp_path / "out"
    _walk(matter, out, monkeypatch)
    index = MasterIndexSnapshot("i.xlsx", "0" * 64, 1)
    assert _walk(matter, out, monkeypatch, bates_pattern="X", master_index=index)[1] == []
    moved = tmp_path / "moved"
    matter.rename(moved)
    assert _walk(moved, out, monkeypatch)[1] == []


def test_the_deliverables_are_byte_identical_with_and_without_reuse(tmp_path):
    def run(out, resume):
        cfg = RunConfig(source_root=str(FIXTURES), output_root=str(tmp_path / out),
                        ocr_engine_version=ex.ocr_engine_version())
        got = pipeline.run(cfg, pipeline.PipelineOptions(
            walk=walker.WalkOptions(ocr_enabled=False, resume=resume), matter_name="m",
            stamp=OperatorStamp("t", "2026-07-30T00:00:00Z", "h"), write_workbook=False,
            write_summary_pdf=False, write_package=False))
        man = json.loads((got.layout.root / mf.MANIFEST_NAME).read_text(encoding="utf-8"))
        return got, man

    _, fresh = run("fresh", False)
    run("again", True)
    got, reused = run("again", True)
    assert any("REUSED TEXT" in n for n in got.log.run["invocation_notes"])
    assert reused["deterministic"] == fresh["deterministic"]
    assert reused["corpus_sha256"] == fresh["corpus_sha256"]


# --- when it must not be ------------------------------------------------------

@pytest.mark.parametrize("change", ["code", "library", "unknown"])
def test_a_change_to_the_reading_code_or_a_library_rereads_everything(
        matter, tmp_path, monkeypatch, change):
    _walk(matter, tmp_path / "out", monkeypatch)
    reading.reading_fingerprint.cache_clear()
    if change == "code":
        real = reading._module_digest
        monkeypatch.setattr(reading, "_module_digest", lambda n: (
            "0" * 64 if n == "dociq.ingest.extract" else real(n)))
    else:
        real_v = reading._library_version
        new = "99.0" if change == "library" else None
        monkeypatch.setattr(reading, "_library_version", lambda m, d: (
            new if d == "pymupdf" else real_v(m, d)))
    try:
        assert _walk(matter, tmp_path / "out", monkeypatch)[1] == ["a.txt", "b.csv"]
    finally:
        reading.reading_fingerprint.cache_clear()


def test_every_setting_not_excused_by_name_stops_reuse():
    limits = walker.effective_limits(walker.WalkOptions(ocr_enabled=False))
    base = RunConfig(source_root="s", output_root="o", limits=limits)
    key = reuse.reading_key(base)
    from dociq.contracts import _IDENTITY_EXCLUDED

    for f in dataclasses.fields(RunConfig):
        value = getattr(base, f.name)
        other = (value + 1 if isinstance(value, int) else value + "-x"
                 if isinstance(value, str) else "x" if value is None else None)
        if other is None:
            continue
        moved = reuse.reading_key(dataclasses.replace(base, **{f.name: other}))
        excused = f.name in reuse.NOT_READING or f.name in _IDENTITY_EXCLUDED
        assert (moved == key) is excused, f.name
    assert reuse.reading_key(dataclasses.replace(base, project_tokens=("MV32",))) != key
    for f in dataclasses.fields(EffectiveLimits):
        if f.name == "workers":
            continue
        value = getattr(limits, f.name)
        other = value + "-x" if isinstance(value, str) else (
            not value if isinstance(value, bool) else value + 1)
        assert reuse.reading_key(dataclasses.replace(
            base, limits=dataclasses.replace(limits, **{f.name: other}))) != key, f.name
    assert set(reuse.NOT_READING) <= {f.name for f in dataclasses.fields(RunConfig)}


def test_a_damaged_line_costs_one_file_not_the_run(matter, tmp_path, monkeypatch):
    out = tmp_path / "out"
    first = _walk(matter, out, monkeypatch)[0]
    text = _store(out).read_text(encoding="utf-8")
    assert text.count("alpha 2021") == 1
    _store(out).write_text(text.replace("alpha 2021", "omega 2021"), encoding="utf-8", newline="\n")
    got, read, _ = _walk(matter, out, monkeypatch)
    assert read == ["a.txt"] and got.documents == first.documents
    _store(out).write_bytes(b"\xff\x00 not a store")
    assert _walk(matter, out, monkeypatch)[1] == ["a.txt", "b.csv"]


def test_a_file_that_read_badly_is_not_saved(matter, tmp_path, monkeypatch):
    real = walker._extract_one

    def failing(entry, config, opt):
        if entry.rel_path == "a.txt":
            return [
                walker._record(entry, "a.txt", ".txt", entry.size_bytes, entry.sha256,
                               ex.ExtractedDoc(status=walker.ProcessingStatus.FAILED,
                                               error="under load"))]
        return real(entry, config, opt)

    _walk(matter, tmp_path / "out", monkeypatch, read=failing)
    assert _walk(matter, tmp_path / "out", monkeypatch)[1] == ["a.txt"]


def test_text_of_a_file_that_left_the_matter_does_not_stay_saved(matter, tmp_path, monkeypatch):
    out = tmp_path / "out"
    _walk(matter, out, monkeypatch)
    (matter / "a.txt").unlink()
    _walk(matter, out, monkeypatch)
    assert "alpha" not in _store(out).read_text(encoding="utf-8")


def test_a_store_that_cannot_be_written_does_not_fail_the_run(matter, tmp_path, monkeypatch):
    def refuse(*a):
        raise PermissionError("in use")

    monkeypatch.setattr(reuse.os, "replace", refuse)
    got, _, notes = _walk(matter, tmp_path / "out", monkeypatch)
    assert len(got.documents) == 2
    assert any("was not saved for the next one" in n for n in notes.invocation)
    assert not list((tmp_path / "out" / walker.STATE_DIR).glob("*.tmp"))


def test_a_run_asked_to_read_afresh_neither_uses_nor_saves(matter, tmp_path):
    walker.run(_cfg(matter, tmp_path / "out"),
               walker.WalkOptions(ocr_enabled=False, resume=False))
    assert not _store(tmp_path / "out").exists()


# --- the fingerprint covers what it says --------------------------------------

def _source(module: str) -> Path | None:
    base = SRC.joinpath(*module.split("."))
    for p in (base / "__init__.py", base.with_suffix(".py")):
        if p.is_file():
            return p
    return None


def _imports(module: str):
    path = _source(module)
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                up = package.split(".")
                up = up[:len(up) - node.level + 1]
                base = ".".join(up + ([node.module] if node.module else []))
            yield base
            yield from (f"{base}.{a.name}" for a in node.names)


def test_every_module_and_library_the_reading_code_imports_is_fingerprinted():
    seen: set[str] = set()
    libraries: set[str] = set()
    todo = ["dociq.ingest.walker"]
    while todo:
        module = todo.pop()
        if module in seen or _source(module) is None:
            continue
        seen.add(module)
        todo.append(module.rpartition(".")[0] or "dociq")
        for name in _imports(module):
            if name.split(".")[0] == "dociq":
                todo.append(name)
            elif name.split(".")[0] not in sys.stdlib_module_names:
                libraries.add(name.split(".")[0])
    assert seen == set(reading.READING_MODULES)
    assert libraries <= {m for m, _ in reading.READING_LIBRARIES}


def test_every_environment_setting_in_the_reading_code_is_accounted_for():
    import re

    accounted = {
        # In EffectiveLimits, which is in the settings half of the key.
        "DOCIQ_XLSX_MAX_ROWS", "DOCIQ_CSV_MAX_ROWS", "DOCIQ_ZIP_MAX_MB",
        "DOCIQ_ZIP_MAX_MEMBERS", "DOCIQ_ZIP_MAX_DEPTH", "DOCIQ_FILE_TIMEOUT",
        "DOCIQ_RETRY_MAX", "DOCIQ_RETRY_BUDGET_S",
        "DOCIQ_OCR_MODEL_DIR",       # as ocr_model_id, a hash of the model's files
        "DOCIQ_MIXED_MAX_REGIONS",   # in the fingerprint
        # Speed and disk only.
        "DOCIQ_WORKERS", "DOCIQ_OCR_WORKERS", "DOCIQ_DISK_HEADROOM",
    }
    found = {name for m in reading.READING_MODULES
             for name in re.findall(r"""environ[^"']*["'](DOCIQ_\w+)["']""",
                                    _source(m).read_text(encoding="utf-8"))}
    assert found and found <= accounted, found - accounted


def test_the_code_digest_follows_behaviour_and_ignores_comments_and_location():
    def digest(text, name="a.py"):
        return reading.code_digest(compile(text, name, "exec"))

    base = digest("def f(x):\n    return x in {1, 'a'}\n")
    assert base == digest("# note\n\ndef f(x):\n    return x in {1, 'a'}\n", "b.py")
    assert base != digest("def f(x):\n    return x in {2, 'a'}\n")
    assert base != digest("def f(x):\n    return x not in {1, 'a'}\n")


def test_the_fingerprint_is_the_same_in_another_process():
    import os
    import subprocess

    code = "from dociq.ingest.reading import reading_fingerprint as f; print(f())"
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    got = {subprocess.run([sys.executable, "-c", code], env={**env, "PYTHONHASHSEED": seed},
                          capture_output=True, text=True, timeout=120, check=True).stdout.strip()
           for seed in ("1", "2")}
    assert got == {reading.reading_fingerprint()} and len(next(iter(got))) == 64
