"""Speech-to-text engine using faster-whisper."""

import logging

import numpy as np
from faster_whisper import WhisperModel

logger = logging.getLogger(__name__)


class Transcriber:
    """Local speech-to-text via faster-whisper.

    Loads the model once at construction and reuses it for all
    subsequent transcribe() calls.
    """

    def __init__(
        self,
        model_size: str = "base",
        language: str = "zh",
        device: str = "auto",
    ) -> None:
        self._language = language
        resolved_device = self._resolve_device(device)
        compute_type = "float16" if resolved_device == "cuda" else "int8"

        logger.info(
            "Loading Whisper model (size=%s, device=%s, compute=%s) …",
            model_size,
            resolved_device,
            compute_type,
        )
        self._model = WhisperModel(
            model_size,
            device=resolved_device,
            compute_type=compute_type,
        )
        logger.info("Whisper model ready")

    def transcribe(self, audio: np.ndarray) -> str:
        """Transcribe a float32 audio array and return the joined text."""
        if audio.size == 0:
            return ""

        segments, info = self._model.transcribe(
            audio,
            language=self._language,
            beam_size=5,
            vad_filter=True,
        )

        text = "".join(segment.text for segment in segments).strip()
        logger.info(
            "Transcribed [%s, %.0f%% confidence]: %s",
            info.language,
            info.language_probability * 100,
            text,
        )
        return text

    def close(self) -> None:
        """Release the Whisper model and free memory."""
        del self._model
        logger.info("Whisper model released")

    @staticmethod
    def _resolve_device(device: str) -> str:
        """Return 'cuda' if available, otherwise 'cpu'."""
        if device != "auto":
            return device
        try:
            # pyrefly: ignore [missing-import]
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"
