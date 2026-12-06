import threading
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from PySide6.QtCore import QEventLoop, QObject, QTimer
from PySide6.QtWidgets import QApplication

from speako.app import SpeakoController
from speako.config import Preset, Settings
from speako.history import load_recent_recordings
from speako.pipeline import process_audio


@pytest.fixture
def controller():
    qt = QApplication.instance() or QApplication([])
    ctrl = SpeakoController.__new__(SpeakoController)
    QObject.__init__(ctrl)
    ctrl.app = MagicMock()
    ctrl.popup = MagicMock()
    ctrl.chooser = MagicMock()
    ctrl.tray = MagicMock()
    ctrl.hotkey = MagicMock()
    ctrl.settings = Settings()
    ctrl.quitting = ctrl.recording = False
    ctrl.recording_started_at = None
    yield ctrl
    qt.processEvents()


@pytest.mark.parametrize("foreground", [None, 22, 11])
def test_delayed_paste_uses_original_foreground_window(controller, monkeypatch, foreground):
    clipboard = controller.app.clipboard()
    clipboard.setText.side_effect = lambda text: setattr(clipboard.text, "return_value", text)
    keys = MagicMock()
    monkeypatch.setattr("speako.app.keyboard.Controller", lambda: keys)
    monkeypatch.setattr("speako.app.foreground_window", lambda: foreground)
    callbacks = []
    monkeypatch.setattr(QTimer, "singleShot", lambda delay, context, callback: callbacks.append(callback))
    controller.target_window = 11
    controller._complete({"final_output": "transcript"})
    controller.target_window = 22
    callbacks.pop()()
    assert clipboard.text() == "transcript"
    if foreground == 11:
        keys.press.assert_called_once_with("v")
        keys.release.assert_called_once_with("v")
    else:
        assert not keys.mock_calls


def test_history_write_failure_still_delivers_output(controller, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("speako.pipeline.OpenAI", MagicMock())
    save = MagicMock(side_effect=PermissionError("Access denied"))
    monkeypatch.setattr("speako.pipeline.save_recording", save)
    controller.settings.auto_paste = False
    result = process_audio(None, controller.settings, Preset("Copy", uses_microphone=False),
                           lambda _: None, clipboard_text="finished text")
    controller._complete(result)
    save.assert_called_once()
    assert result["status"] == "completed"
    controller.app.clipboard().setText.assert_called_once_with("finished text")
    assert "history save failed: Access denied" in controller.popup.show_status.call_args.args[0]


def test_quit_during_request_waits_for_thread_and_history(controller, monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    entered, closed = threading.Event(), threading.Event()

    def transcribe(**kwargs):
        entered.set()
        assert closed.wait(5)
        raise RuntimeError("request closed")

    client = SimpleNamespace(
        audio=SimpleNamespace(transcriptions=SimpleNamespace(create=transcribe)),
        close=closed.set,
    )
    monkeypatch.setattr("speako.pipeline.OpenAI", lambda **kwargs: client)
    loop = QEventLoop()
    controller.app.quit.side_effect = loop.quit
    controller.processing = True
    controller._process(None, Preset("Raw"))
    assert entered.wait(5)
    controller.quit()
    controller.quit()
    assert closed.is_set()
    controller.app.quit.assert_not_called()
    QTimer.singleShot(5000, loop, loop.quit)
    loop.exec()
    controller.app.quit.assert_called_once()
    assert controller.thread is None
    assert load_recent_recordings()[0]["status"] == "cancelled"


@pytest.mark.parametrize("use_clipboard", [True, False])
def test_choose_preset_after_microphone_denied(controller, monkeypatch, tmp_path, use_clipboard):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr("speako.pipeline.OpenAI", MagicMock())
    monkeypatch.setattr("speako.app.foreground_window", lambda: 11)
    controller.recorder = MagicMock()
    controller.recorder.start.side_effect = PermissionError("Microphone access denied")
    controller.settings.presets = [Preset("Voice"), Preset("Clipboard", uses_microphone=False)]
    controller.settings.auto_paste = controller.processing = False
    controller.app.clipboard().text.return_value = "clipboard input"
    controller._hotkey_pressed()
    controller.chooser.show_presets.assert_called_once()
    if use_clipboard:
        controller._select_preset(1)
    controller._hotkey_released()
    controller.recorder.stop.assert_not_called()
    assert not controller.recording
    if use_clipboard:
        loop = QEventLoop()
        controller.thread.finished.connect(loop.quit)
        QTimer.singleShot(5000, loop, loop.quit)
        loop.exec()
        controller.app.clipboard().setText.assert_called_once_with("clipboard input")
        assert load_recent_recordings()[0]["status"] == "completed"
    else:
        controller.popup.show_error.assert_called_once_with("Microphone access denied", auto_hide_ms=6000)
        assert not controller.processing
