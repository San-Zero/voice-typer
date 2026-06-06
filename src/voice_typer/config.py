"""Application configuration — loads TOML settings with sensible defaults."""

import logging
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "voice-typer"
_DEFAULT_CONFIG_PATH = _DEFAULT_CONFIG_DIR / "config.toml"

_DEFAULT_CONFIG_CONTENT = """\
# ============================================================
# Voice Typer 設定檔
# ============================================================

[hotkey]
# 全域快捷鍵組合（按住錄音，放開後辨識並貼上）
# 可用修飾鍵: ctrl, alt, shift, win
# 可用一般鍵: a-z, 0-9, space
# 範例:
#   "ctrl+win+v"      （預設）
#   "ctrl+alt+space"
#   "ctrl+shift+r"
combination = "ctrl+win+v"

[transcription]
# Whisper 模型大小 — 越大越準確，但越慢、佔越多記憶體
# 可選值: "tiny", "base", "small", "medium", "large-v3"
# 速度參考 (CPU, 10 秒音檔):
#   tiny    ≈ 0.5s  (~75 MB RAM)
#   base    ≈ 1.0s  (~140 MB RAM)  ← 預設
#   small   ≈ 3.0s  (~460 MB RAM)
#   medium  ≈ 8.0s  (~1.5 GB RAM)
#   large-v3 ≈ 20s  (~3 GB RAM)
model = "base"

# 辨識語言 — 鎖定語言可加快速度，設為 "auto" 則自動偵測（較慢）
# 常用值: "zh"（中文）, "en"（英文）, "ja"（日文）, "auto"（自動偵測）
# 完整語言列表: https://github.com/openai/whisper#available-models-and-languages
language = "zh"

# 運算裝置
# 可選值: "auto"（自動偵測 GPU，無則用 CPU）, "cpu", "cuda"
device = "auto"

[audio]
# 錄音取樣率（Hz）— Whisper 模型預期 16000 Hz，通常不需修改
# 可選值: 16000（推薦）, 8000, 44100, 48000
sample_rate = 16000

[output]
# 辨識結果輸出方式
# 可選值:
#   "paste"     — 複製到剪貼簿並自動模擬 Ctrl+V 貼上（預設）
#   "clipboard" — 僅複製到剪貼簿，不模擬按鍵
mode = "paste"
"""


@dataclass(frozen=True)
class HotkeyConfig:
    combination: str = "ctrl+win+v"


@dataclass(frozen=True)
class TranscriptionConfig:
    model: str = "base"
    language: str = "zh"
    device: str = "auto"


@dataclass(frozen=True)
class AudioConfig:
    sample_rate: int = 16000


_VALID_OUTPUT_MODES = frozenset({"paste", "clipboard"})


@dataclass(frozen=True)
class OutputConfig:
    mode: str = "paste"

    def __post_init__(self) -> None:
        if self.mode not in _VALID_OUTPUT_MODES:
            raise ValueError(
                f"Invalid output mode {self.mode!r}, "
                f"expected one of {sorted(_VALID_OUTPUT_MODES)}"
            )


@dataclass(frozen=True)
class AppConfig:
    hotkey: HotkeyConfig = field(default_factory=HotkeyConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    output: OutputConfig = field(default_factory=OutputConfig)


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load configuration from TOML file, creating defaults if absent."""
    path = config_path or _DEFAULT_CONFIG_PATH

    if not path.exists():
        _create_default_config(path)
        return AppConfig()

    return _read_config(path)


def _create_default_config(path: Path) -> None:
    """Write the default config template to disk.

    Silently falls back to in-memory defaults if the file cannot be
    written (e.g. antivirus blocking a newly extracted .exe).
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_DEFAULT_CONFIG_CONTENT, encoding="utf-8")
        logger.info("Created default config at %s", path)
    except OSError:
        logger.warning(
            "Cannot write default config to %s — using built-in defaults",
            path,
            exc_info=True,
        )


def _read_config(path: Path) -> AppConfig:
    """Read and parse an existing TOML config file."""
    with open(path, "rb") as fh:
        raw = tomllib.load(fh)

    logger.info("Loaded config from %s", path)
    return _parse_raw(raw)


def _parse_raw(raw: dict) -> AppConfig:
    """Convert a raw TOML dict into a typed AppConfig."""
    hotkey_raw = raw.get("hotkey", {})
    transcription_raw = raw.get("transcription", {})
    audio_raw = raw.get("audio", {})
    output_raw = raw.get("output", {})

    return AppConfig(
        hotkey=HotkeyConfig(
            combination=hotkey_raw.get("combination", "ctrl+win+v"),
        ),
        transcription=TranscriptionConfig(
            model=transcription_raw.get("model", "base"),
            language=transcription_raw.get("language", "zh"),
            device=transcription_raw.get("device", "auto"),
        ),
        audio=AudioConfig(
            sample_rate=audio_raw.get("sample_rate", 16000),
        ),
        output=OutputConfig(
            mode=output_raw.get("mode", "paste"),
        ),
    )
