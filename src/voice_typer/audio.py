"""Microphone audio capture via sounddevice."""

import logging
import queue

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)


class AudioDeviceError(Exception):
    """Raised when no suitable audio input device is available."""


class AudioRecorder:
    """Push-to-talk microphone recorder.

    The stream is opened once at construction and kept in a paused state.
    ``start()`` / ``stop()`` simply resume/pause it, so they return
    almost instantly — critical for responsive hotkey handling.
    """

    def __init__(self, sample_rate: int = 16000) -> None:
        self._sample_rate = sample_rate
        self._buffer: queue.Queue[np.ndarray] = queue.Queue()
        self._is_recording = False
        self._stream = self._create_stream()

    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    @property
    def is_recording(self) -> bool:
        return self._is_recording

    def start(self) -> None:
        """Resume the mic stream and begin buffering audio chunks."""
        if self._is_recording:
            return

        self._drain_buffer()
        try:
            self._stream.start()
        except sd.PortAudioError as exc:
            raise AudioDeviceError(f"Cannot start audio stream: {exc}") from exc

        self._is_recording = True
        logger.info("Recording started")

    def stop(self) -> np.ndarray:
        """Pause the stream and return captured audio as a flat float32 array."""
        if not self._is_recording:
            return np.array([], dtype=np.float32)

        self._stream.stop()
        self._is_recording = False

        audio = self._collect_chunks()
        logger.info(
            "Recording stopped — %.2f s captured", len(audio) / self._sample_rate
        )
        return audio

    def close(self) -> None:
        """Close the audio stream and release hardware resources."""
        if self._is_recording:
            self.stop()
        self._stream.close()
        logger.info("Audio stream closed")

    # -- private helpers --

    def _create_stream(self) -> sd.InputStream:
        """Open a paused InputStream ready for instant start()."""
        try:
            return sd.InputStream(
                samplerate=self._sample_rate,
                channels=1,
                dtype="float32",
                callback=self._on_audio_chunk,
            )
        except sd.PortAudioError as exc:
            raise AudioDeviceError(f"Cannot open audio device: {exc}") from exc

    def _on_audio_chunk(self, indata, frames, time_info, status) -> None:
        """Sounddevice callback — keep minimal to avoid audio dropout."""
        if status:
            logger.warning("Audio status: %s", status)
        self._buffer.put(indata.copy())

    def _collect_chunks(self) -> np.ndarray:
        chunks: list[np.ndarray] = []
        while not self._buffer.empty():
            chunks.append(self._buffer.get_nowait())

        if not chunks:
            return np.array([], dtype=np.float32)

        return np.concatenate(chunks, axis=0).flatten()

    def _drain_buffer(self) -> None:
        while not self._buffer.empty():
            self._buffer.get_nowait()
