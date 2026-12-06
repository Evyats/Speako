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
    assert settings.transcription_model == "gpt-transcribe"
    assert settings.transcription_language == "auto"
    assert settings.auto_paste is True
    assert [node.name for node in settings.presets[0].nodes] == [
        "Translate to English",
        "Shape as an agent prompt",
    ]
    assert [node.reasoning_effort for node in settings.presets[0].nodes] == ["none", "low"]
    assert settings.presets[1].nodes[0].reasoning_effort == "none"
    assert settings.presets[0].uses_microphone
    assert len(settings.presets) == 3


def test_default_nodes_are_not_shared():
    first = agent_nodes()
    second = agent_nodes()
    first[0].name = "Changed"
    assert second[0].name == "Translate to English"


@pytest.mark.parametrize("old_model", ["gpt-4o-mini-transcribe", "gpt-4o-transcribe"])
def test_saved_models_migrate_with_reasoning(monkeypatch, tmp_path, old_model):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    nodes = [
        {"name": "Shape as an agent prompt", "model": "gpt-5.6-luna"},
        {"name": "Custom", "model": "gpt-5.6-terra", "reasoning_effort": "high"},
        {"name": "Custom", "model": "gpt-5.6-sol", "reasoning_effort": "none"},
    ]
    config_path().write_text(json.dumps({
        "transcription_model": old_model,
        "presets": [{"name": "My workflow", "nodes": [dict(n, prompt="Custom prompt") for n in nodes]}],
    }))
    settings = load_settings()
    assert settings.transcription_model == "gpt-transcribe"
    assert [(n.model, n.reasoning_effort) for n in settings.presets[0].nodes] == [
        ("gpt-6-luna", "low"), ("gpt-6.1-terra", "high"), ("gpt-6.2-sol", "low"),
    ]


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
