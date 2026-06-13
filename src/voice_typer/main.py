"""Entry point — wires all components and launches the application."""

import logging
import logging.handlers
import sys
import time
from pathlib import Path

from voice_typer.audio import AudioDeviceError, AudioRecorder
from voice_typer.config import AppConfig, load_config
from voice_typer.hotkey import MultiHotkeyListener
from voice_typer.output import deliver_text
from voice_typer.polisher import TextPolisher
from voice_typer.transcriber import Transcriber
from voice_typer.tray import create_tray

logger = logging.getLogger(__name__)

_KEY_RELEASE_GRACE_SECONDS = 0.15


class VoiceTyperApp:
    """Orchestrates recorder → transcriber → (optional polish) → paste."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._output_mode = config.output.mode
        self._recorder = AudioRecorder(sample_rate=config.audio.sample_rate)
        self._transcriber = Transcriber(
            model_size=config.transcription.model,
            language=config.transcription.language,
            device=config.transcription.device,
        )
        self._polisher = self._build_polisher(config)
        self._polish_enabled = config.ai_polish.enabled
        self._listener: MultiHotkeyListener

    def run(self) -> None:
        """Start the hotkey listener and tray icon (blocks on main thread)."""
        self._listener = MultiHotkeyListener()
        self._listener.register(
            combination=self._config.hotkey.combination,
            on_activate=self._start_recording,
            on_deactivate=self._stop_and_transcribe,
        )

        ai_cfg = self._config.ai_polish
        if self._polisher and ai_cfg.hotkey:
            self._listener.register(
                combination=ai_cfg.hotkey,
                on_activate=self._start_recording,
                on_deactivate=self._stop_transcribe_and_polish,
            )

        self._listener.start()

        tray = create_tray(
            on_quit=self._shutdown,
            on_polish_toggle=self._on_polish_toggle if self._polisher else None,
            polish_enabled=self._polish_enabled,
        )
        logger.info(
            "Voice Typer running — hold [%s] to record, [%s] for AI polish",
            self._config.hotkey.combination,
            ai_cfg.hotkey if self._polisher else "—",
        )
        tray.run()  # blocks until tray.stop()

    # -- hotkey callbacks --

    def _start_recording(self) -> None:
        try:
            self._recorder.start()
        except AudioDeviceError:
            logger.exception("Microphone unavailable")

    def _stop_and_transcribe(self) -> None:
        text = self._capture_text()
        if not text:
            return
        if self._polish_enabled and self._polisher:
            text = self._polisher.polish(text)
        self._deliver(text)

    def _stop_transcribe_and_polish(self) -> None:
        """Always polish — ignores the tray toggle state."""
        text = self._capture_text()
        if not text:
            return
        if self._polisher:
            text = self._polisher.polish(text)
        self._deliver(text)

    # -- tray callback --

    def _on_polish_toggle(self, enabled: bool) -> None:
        self._polish_enabled = enabled
        logger.info("AI Polish %s", "enabled" if enabled else "disabled")

    # -- helpers --

    def _capture_text(self) -> str:
        audio = self._recorder.stop()
        if audio.size == 0:
            logger.warning("No audio captured")
            return ""
        return self._transcriber.transcribe(audio)

    def _deliver(self, text: str) -> None:
        if self._output_mode == "clipboard":
            deliver_text(text, mode="clipboard")
            return

        # "paste" mode: pause for modifier key release, then suppress
        # hotkey detection while we simulate Ctrl+V.
        time.sleep(_KEY_RELEASE_GRACE_SECONDS)
        self._listener.suppressed = True
        try:
            deliver_text(text, mode="paste")
            time.sleep(_KEY_RELEASE_GRACE_SECONDS)
        finally:
            self._listener.suppressed = False

    # -- lifecycle --

    def _shutdown(self) -> None:
        logger.info("Shutting down Voice Typer")
        if self._listener:
            self._listener.stop()
        self._recorder.close()
        self._transcriber.close()
        if self._polisher:
            self._polisher.close()
        logger.info("All resources released")

    @staticmethod
    def _build_polisher(config: AppConfig) -> TextPolisher | None:
        """Return a TextPolisher only when AI polish is configured."""
        ai_cfg = config.ai_polish
        if not ai_cfg.provider:
            return None
        try:
            return TextPolisher(ai_cfg)
        except RuntimeError:
            logger.warning(
                "AI polish SDK not available — feature disabled. "
                "Install with: uv pip install -e '.[ai]'"
            )
            return None


def _configure_logging() -> None:
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    date_format = "%H:%M:%S"

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(console_handler)

    log_path = _resolve_log_path()
    file_handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=2 * 1024 * 1024,
        backupCount=1,
        encoding="utf-8",
    )
    file_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root_logger.addHandler(file_handler)

    # Uncomment to see every key press/release for debugging:
    # logging.getLogger("voice_typer.hotkey").setLevel(logging.DEBUG)


def _resolve_log_path() -> Path:
    """Return the path to the rotating log file under APPDATA."""
    import os

    log_dir = Path(os.environ.get("APPDATA", Path.home())) / "voice-typer"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "voice-typer.log"


def main() -> None:
    """CLI entry point registered in pyproject.toml."""
    _configure_logging()

    config = load_config()
    logger.info(
        "Config: hotkey=%s  model=%s  lang=%s  output=%s  ai_polish=%s",
        config.hotkey.combination,
        config.transcription.model,
        config.transcription.language,
        config.output.mode,
        config.ai_polish.provider if config.ai_polish.provider else "disabled",
    )

    app = VoiceTyperApp(config)
    try:
        app.run()
    except KeyboardInterrupt:
        logger.info("Interrupted")
        app._shutdown()
    except Exception:
        logger.exception("Fatal error")
        sys.exit(1)


if __name__ == "__main__":
    main()
