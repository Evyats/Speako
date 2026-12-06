import json

import pytest

from speako.config import Settings, agent_nodes, config_path, load_settings
from pynput import keyboard

from speako.hotkey import GlobalHotkey, to_pynput


@pytest.mark.parametrize("raw", [
    {"presets": [{}]},
    {"presets": []},
    {"presets": [{"name": "  "}]},
    {"presets": [{"name": "Voice", "nodes": [{"name": "Clean", "prompt": None}]}]},
    {"presets": [{"name": "Voice", "uses_microphone": "false"}]},
    None,
])
def test_malformed_presets_are_backed_up_and_replaced_by_defaults(monkeypatch, tmp_path, raw):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    path = config_path()
    original = json.dumps(raw).encode()
    path.write_bytes(original)
    assert load_settings() == Settings()
    assert path.with_suffix(".json.bak").read_bytes() == original
    assert load_settings().presets[0].nodes == agent_nodes()


def test_legacy_nodes_are_preserved(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    config_path().write_text(json.dumps({"nodes": [{"name": "Custom", "prompt": "Keep this."}]}))
    settings = load_settings()
    assert settings.presets[0].nodes[0].prompt == "Keep this."
    assert config_path().exists()


def test_defaults_are_the_single_editable_pipeline():
    settings = Settings()
    assert settings.transcription_model == "gpt-4o-mini-transcribe"
    assert settings.transcription_language == "auto"
    assert settings.auto_paste is True
    assert [node.name for node in settings.presets[0].nodes] == [
        "Translate to English",
        "Shape as an agent prompt",
    ]
    assert all(node.reasoning_effort == "none" for node in settings.presets[0].nodes)
    assert settings.presets[0].uses_microphone
    assert len(settings.presets) == 3


def test_default_nodes_are_not_shared():
    first = agent_nodes()
    second = agent_nodes()
    first[0].name = "Changed"
    assert second[0].name == "Translate to English"


def test_qt_hotkey_is_converted_for_pynput():
    assert to_pynput("Ctrl+Alt+Space") == "<ctrl>+<alt>+<space>"


def test_hotkey_has_distinct_press_and_release_events():
    events = []
    hotkey = GlobalHotkey("Ctrl+Alt+Space", lambda: events.append("press"), lambda: events.append("release"))
    hotkey._press(keyboard.Key.ctrl_l)
    hotkey._press(keyboard.Key.alt_l)
    hotkey._press(keyboard.Key.space)
    hotkey._release(keyboard.Key.space)
    assert events == ["press", "release"]
