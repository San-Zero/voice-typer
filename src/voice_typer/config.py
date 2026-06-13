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

[ai_polish]
# AI 文字整理功能
# enabled = true 時，原本的 hotkey 也會自動走 AI 整理流程
enabled = false

# 專用 AI 整理 hotkey（不受 enabled 影響，按下永遠走 AI 整理）
hotkey = "ctrl+win+b"

# LLM Provider："gemini" 或 "openai"
provider = "gemini"

# API Key（留空則讀環境變數 GEMINI_API_KEY / OPENAI_API_KEY）
api_key = ""

# 模型名稱
# Gemini 範例: "gemini-2.0-flash", "gemini-2.5-pro"
# OpenAI  範例: "gpt-4o-mini", "gpt-4o"
model = "gemini-2.0-flash"

# OpenAI compatible endpoint（留空則使用 OpenAI 官方 API）
base_url = ""

# AI 整理的 System Prompt（可自訂）
system_prompt = '''
你是文字整理助理。
將以下語音辨識結果整理成乾淨的書面文字：
加上正確標點符號、去除語助詞（那個、就是說、嗯）、修正明顯錯別字。
只輸出整理後的文字，不加任何說明。
'''
"""


@dataclass(frozen=True)
class AiPolishConfig:
    enabled: bool = False
    hotkey: str = "ctrl+win+b"
    provider: str = "gemini"
    api_key: str = ""
    model: str = "gemini-2.0-flash"
    base_url: str = ""
    system_prompt: str = (
        "你是文字整理助理。\n"
        "將以下語音辨識結果整理成乾淨的書面文字：\n"
        "加上正確標點符號、去除語助詞（那個、就是說、嗯）、修正明顯錯別字。\n"
        "只輸出整理後的文字，不加任何說明。"
    )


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
                f"Invalid output mode {self.mode!r}, expected one of {sorted(_VALID_OUTPUT_MODES)}"
            )


@dataclass(frozen=True)
class AppConfig:
    hotkey: HotkeyConfig = field(default_factory=HotkeyConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    ai_polish: AiPolishConfig = field(default_factory=AiPolishConfig)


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
    ai_polish_raw = raw.get("ai_polish", {})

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
        ai_polish=AiPolishConfig(
            enabled=ai_polish_raw.get("enabled", False),
            hotkey=ai_polish_raw.get("hotkey", "ctrl+win+b"),
            provider=ai_polish_raw.get("provider", "gemini"),
            api_key=ai_polish_raw.get("api_key", ""),
            model=ai_polish_raw.get("model", "gemini-2.0-flash"),
            base_url=ai_polish_raw.get("base_url", ""),
            system_prompt=ai_polish_raw.get(
                "system_prompt",
                AiPolishConfig.system_prompt,
            ),
        ),
    )
