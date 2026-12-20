"""D-88 in the GUI: with no GPU, the operator is asked before hours of CPU time.

Mirrors the Bates confirmation tests (A-14): the pipeline asks on the worker
thread, the screen appears on the GUI thread, the answer travels back, and a
stop is an abort, never a recorded "skip".
"""

from __future__ import annotations

import inspect
import os
import threading
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from dociq.gui.pipeline import RunRequest  # noqa: E402


@pytest.fixture(scope="session")
def app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _pump(app, predicate, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if predicate():
            return True
        time.sleep(0.005)
    return False


class _AsksAboutPictures:
    """A stand-in whose run blocks in ``confirm_image_cpu`` on the worker thread."""

    def __init__(self, remaining=1200, seconds=79.5 * 1200):
        self.args = (remaining, seconds)
        self.answer: bool | None = None
        self.raised: BaseException | None = None
        self.done = threading.Event()

    def profiles(self):
        return ()

    def preview_folder(self, path):
        from dociq.gui.pipeline import FolderPreview

        return FolderPreview(0, 0)

    def disclosure(self):
        return ""

    def run(self, request, on_progress, should_cancel, confirm_bates=None,
            confirm_image_cpu=None):
        from dociq.contracts import RunConfig, RunResult
        from dociq.gui.pipeline import RunOutcome, TokenEstimate

        try:
            self.answer = confirm_image_cpu(*self.args)
        except BaseException as exc:  # noqa: BLE001 — recorded, then re-raised
            self.raised = exc
            self.done.set()
            raise
        self.done.set()
        result = RunResult(config=RunConfig(source_root=request.source_root,
                                            output_root=request.output_root),
                           documents=(), unsupported=(), warnings=())
        return RunOutcome(result=result, tokens_before=TokenEstimate(0, 2.0, 3.0),
                          tokens_after=TokenEstimate(0, 2.0, 3.0),
                          output_root=request.output_root)


def _start(window, tmp_path):
    window.start_run(RunRequest(str(tmp_path), str(tmp_path / "out"), master_index_path=None))


@pytest.mark.parametrize("answer", [True, False])
def test_the_picture_question_crosses_the_thread_boundary(app, answer, tmp_path):
    from dociq.gui.main_window import PICTURES, MainWindow

    pipe = _AsksAboutPictures()
    window = MainWindow(pipeline=pipe)
    try:
        _start(window, tmp_path)
        assert _pump(app, lambda: window.stack.currentIndex() == PICTURES), \
            "the picture screen never appeared"
        assert window.pictures.shown() == ("1,200", "about 26 h")
        (window.pictures.confirmed if answer else window.pictures.declined).emit()
        assert _pump(app, pipe.done.is_set), "the answer never came back"
        assert pipe.answer is answer
        assert _pump(app, lambda: window.stack.currentIndex() != PICTURES)
    finally:
        window.close()
        _pump(app, lambda: not window.thread_running(), timeout=5.0)


@pytest.mark.parametrize("how", ["close", "stop"])
def test_stopping_with_the_picture_question_open_aborts_rather_than_skipping(app, how, tmp_path):
    from dociq.gui.main_window import PICTURES, MainWindow
    from dociq.runstate import RunAborted

    pipe = _AsksAboutPictures()
    window = MainWindow(pipeline=pipe)
    try:
        _start(window, tmp_path)
        assert _pump(app, lambda: window.stack.currentIndex() == PICTURES)
        window.close() if how == "close" else window.pictures.stop_requested.emit()
        assert _pump(app, pipe.done.is_set), "the worker never unblocked"
        assert isinstance(pipe.raised, RunAborted), pipe.raised
        assert pipe.answer is None, "a stop was recorded as an answer"
    finally:
        window.close()
        _pump(app, lambda: not window.thread_running(), timeout=5.0)


def test_the_estimate_is_shown_in_whole_units():
    from dociq.gui.screens import estimate_text

    assert estimate_text(30) == "about 1 min"
    assert estimate_text(40 * 60) == "about 40 min"
    assert estimate_text(3 * 3600) == "about 3.0 h"
    assert estimate_text(22 * 3600) == "about 22 h"


def test_every_pipeline_implementation_forwards_the_picture_question():
    from dociq.adapter import RealPipeline
    from dociq.gui.mock_pipeline import MockPipeline
    from dociq.gui.pipeline import PipelineAPI

    for cls in (RealPipeline, MockPipeline, PipelineAPI):
        params = inspect.signature(cls.run).parameters
        assert "confirm_image_cpu" in params, f"{cls.__name__}.run drops it"
        assert params["confirm_image_cpu"].default is None, cls.__name__


def test_an_operator_run_describes_pictures_and_carries_the_question(monkeypatch, tmp_path):
    """The adapter is where an operator run's options are built. It must turn
    descriptions ON (D-84) and pass the question through (D-88)."""
    from dociq import adapter

    seen = {}

    class Stop(Exception):
        pass

    def fake_run(config, options):
        seen["options"] = options
        raise Stop

    monkeypatch.setattr(adapter.core, "run", fake_run)
    monkeypatch.setattr(adapter, "DESCRIBE_IMAGES", True)  # conftest turns it off
    ask = lambda remaining, seconds: False  # noqa: E731
    pipe = adapter.RealPipeline()
    with pytest.raises(Stop):
        pipe.run(RunRequest(str(tmp_path), str(tmp_path / "out"), master_index_path=None),
                 lambda *_: None, lambda: False, confirm_image_cpu=ask)
    assert seen["options"].describe_images is True
    assert seen["options"].confirm_image_cpu is ask


def test_the_shipped_default_describes_pictures():
    """conftest switches DESCRIBE_IMAGES off for the suite, so the shipped value
    is read from the source itself: an edit to False must fail here."""
    import ast
    from pathlib import Path

    from dociq import adapter

    tree = ast.parse(Path(adapter.__file__).read_text(encoding="utf-8"))
    values = [n.value.value for n in tree.body
              if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "DESCRIBE_IMAGES"
                                                   for t in n.targets)]
    assert values == [True]
