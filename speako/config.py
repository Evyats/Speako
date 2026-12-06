from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


LUNA = "gpt-6-luna"
TERRA = "gpt-6.1-terra"
SOL = "gpt-6.2-sol"
TRANSCRIBE = "gpt-transcribe"
OLD_TEXT_MODELS = {"gpt-5.6-luna": LUNA, "gpt-5.6-terra": TERRA, "gpt-5.6-sol": SOL}
PROMPT_NODE_NAME = "Shape as an agent prompt"


@dataclass
class PipelineNode:
    name: str
    prompt: str
    enabled: bool = True
    model: str = LUNA
    reasoning_effort: str = "none"


def agent_nodes() -> list[PipelineNode]:
    return [
        PipelineNode(
            name="Translate to English",
            prompt=(
                "Translate the input to natural English if it contains Hebrew or another "
                "language. If it is already English, preserve it. Keep every meaningful "
                "requirement and technical term."
            ),
        ),
        PipelineNode(
            name=PROMPT_NODE_NAME,
            reasoning_effort="low",
            prompt=(
                "Rewrite the input as a concise, professional prompt for an AI agent. "
                "Remove filler, repetition, false starts, and irrelevant muttering. Replace "
                "improvised wording with likely professional terminology, but never invent "
                "requirements. Organize the request clearly and preserve all constraints."
            ),
        ),
    ]


@dataclass
class Preset:
    name: str
    nodes: list[PipelineNode] = field(default_factory=list)
    uses_microphone: bool = True
    visible_in_chooser: bool = True


def default_presets() -> list[Preset]:
    return [
        Preset("Agent prompt", agent_nodes()),
        Preset(
            "Clean English",
            [
                PipelineNode(
                    "Translate and polish",
                    "Translate the input to natural English when needed. Remove filler, false starts, and repetition while preserving all meaning and technical terms.",
                )
            ],
        ),
        Preset("Raw transcript", []),
    ]


@dataclass
class Settings:
    hotkey: str = "Ctrl+Alt+Space"
    input_device: int | None = None
    transcription_model: str = TRANSCRIBE
    transcription_language: str = "auto"
    auto_paste: bool = True
    theme: str = "light"
    presets: list[Preset] = field(default_factory=default_presets)


def config_path() -> Path:
    root = Path(os.getenv("APPDATA", Path.home())) / "Speako"
    root.mkdir(parents=True, exist_ok=True)
    return root / "settings.json"


def _load_nodes(raw: object) -> list[PipelineNode]:
    if not isinstance(raw, list):
        raise ValueError("Expected a list of pipeline nodes")
    # Files predating per-node model selection used Luna implicitly.
    nodes = [PipelineNode(**{"model": "gpt-5.6-luna", **item}) for item in raw]
    for node in nodes:
        fields = (node.name, node.prompt, node.model, node.reasoning_effort)
        if not all(isinstance(value, str) and value.strip() for value in fields):
            raise ValueError("Invalid pipeline node text")
        if not isinstance(node.enabled, bool):
            raise ValueError("Invalid node enabled flag")
        if node.model in OLD_TEXT_MODELS:
            node.model = OLD_TEXT_MODELS[node.model]
            if node.name == PROMPT_NODE_NAME and node.reasoning_effort == "none":
                node.reasoning_effort = "low"
        if node.model == SOL and node.reasoning_effort == "none":
            node.reasoning_effort = "low"
    return nodes


def _load_preset(raw: object) -> Preset:
    if not isinstance(raw, dict):
        raise ValueError("Expected a preset object")
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Preset name is required")
    microphone = raw.get("uses_microphone", True)
    visible = raw.get("visible_in_chooser", True)
    if not isinstance(microphone, bool) or not isinstance(visible, bool):
        raise ValueError("Invalid preset flags")
    return Preset(name, _load_nodes(raw.get("nodes", [])), microphone, visible)


def load_settings() -> Settings:
    path = config_path()
    if not path.exists():
        return Settings()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("Expected a settings object")
        # Migrate the original single-pipeline settings without losing user edits.
        legacy_nodes = raw.pop("nodes", None)
        if "presets" in raw:
            if not isinstance(raw["presets"], list) or not raw["presets"]:
                raise ValueError("At least one preset is required")
            raw["presets"] = [_load_preset(item) for item in raw["presets"]]
        elif legacy_nodes is not None:
            presets = default_presets()
            presets[0].nodes = _load_nodes(legacy_nodes)
            raw["presets"] = presets
        if raw.get("transcription_model") in ("gpt-4o-mini-transcribe", "gpt-4o-transcribe"):
            raw["transcription_model"] = TRANSCRIBE
        return Settings(**raw)
    except (OSError, ValueError, TypeError):
        # Don't silently discard a settings file we failed to parse — preserve
        # it alongside the fresh defaults so it can be recovered by hand.
        try:
            path.replace(path.with_suffix(".json.bak"))
        except OSError:
            pass
        return Settings()


def save_settings(settings: Settings) -> None:
    config_path().write_text(
        json.dumps(asdict(settings), ensure_ascii=False, indent=2), encoding="utf-8"
    )
