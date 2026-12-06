from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication
from pynput import keyboard

from speako.config import PipelineNode, Settings
from speako.hotkey import GlobalHotkey
from speako.ui.node_editor import NodeEditor
from speako.ui.settings_dialog import SettingsDialog


def test_save_preserves_literal_instructions():
    app = QApplication.instance() or QApplication([])
    prompt = "  Return <b>literal</b> tags.\n"
    editor = NodeEditor(PipelineNode("Test", prompt))
    assert not editor.prompt.acceptRichText()
    editor._save()
    assert editor.result() == editor.DialogCode.Accepted
    assert editor.value().prompt == prompt


def test_sol_reasoning_starts_at_low():
    app = QApplication.instance() or QApplication([])
    editor = NodeEditor()
    editor.model.setCurrentIndex(editor.model.findData("gpt-6.2-sol"))
    assert editor.reasoning.findData("none") == -1
    assert editor.value().reasoning_effort == "low"
    editor.model.setCurrentIndex(editor.model.findData("gpt-6-luna"))
    assert editor.reasoning.findData("none") >= 0


def test_shortcut_validation_before_save(monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr("speako.ui.settings_dialog.input_devices", lambda: [])
    dialog = SettingsDialog(Settings())
    saved = []
    dialog.settings_saved.connect(saved.append)
    dialog.hotkey.setKeySequence(QKeySequence("Ctrl+K, Ctrl+C"))
    dialog._save()
    assert not saved
    assert dialog.settings.hotkey == "Ctrl+Alt+Space"
    assert "one key combination" in dialog.notice.text()
    dialog.hotkey.setKeySequence(QKeySequence("F8"))
    dialog._save()
    events = []
    hotkey = GlobalHotkey(saved[0].hotkey, lambda: events.append("press"), lambda: events.append("release"))
    hotkey._press(keyboard.Key.f8)
    hotkey._release(keyboard.Key.f8)
    assert events == ["press", "release"]
