"""Deliver transcribed text — either auto-paste or clipboard-only."""

import logging
import time

import pyperclip
from pynput.keyboard import Controller, Key

logger = logging.getLogger(__name__)

_keyboard = Controller()
_PASTE_DELAY_SECONDS = 0.05


def deliver_text(text: str, mode: str) -> None:
    """Send *text* to the user via the chosen output *mode*.

    Modes:
        "paste"     — copy to clipboard then simulate Ctrl+V
        "clipboard" — copy to clipboard only
    """
    if not text or not text.strip():
        logger.debug("Empty text — skipping output")
        return

    if mode == "clipboard":
        _copy_to_clipboard(text)
    else:
        _paste_via_keyboard(text)


def _copy_to_clipboard(text: str) -> None:
    pyperclip.copy(text)
    logger.info("Copied %d characters to clipboard", len(text))


def _paste_via_keyboard(text: str) -> None:
    pyperclip.copy(text)
    time.sleep(_PASTE_DELAY_SECONDS)

    _keyboard.press(Key.ctrl)
    _keyboard.press("v")
    _keyboard.release("v")
    _keyboard.release(Key.ctrl)

    logger.info("Pasted %d characters", len(text))
