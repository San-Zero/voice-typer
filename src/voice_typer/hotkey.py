"""Global hotkey listener using pynput."""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pynput.keyboard import Key, KeyCode, Listener

logger = logging.getLogger(__name__)


@dataclass
class ComboHandler:
    """Tracks press/release state for one key combination."""

    target_keys: set[Key | KeyCode]
    on_activate: Callable[[], Any]
    on_deactivate: Callable[[], Any]
    pressed: set[Key | KeyCode] = field(default_factory=set)
    is_active: bool = False


# Maps human-readable modifier names to pynput Key objects.
_MODIFIER_MAP: dict[str, Key] = {
    "ctrl": Key.ctrl_l,
    "ctrl_l": Key.ctrl_l,
    "ctrl_r": Key.ctrl_r,
    "alt": Key.alt_l,
    "alt_l": Key.alt_l,
    "alt_r": Key.alt_r,
    "shift": Key.shift_l,
    "shift_l": Key.shift_l,
    "shift_r": Key.shift_r,
    "win": Key.cmd,
    "cmd": Key.cmd,
    "space": Key.space,
}

# Right-side modifiers normalised to their left-side equivalents so
# that pressing either side counts toward the combo.
_NORMALISE_MAP: dict[Key, Key] = {
    Key.ctrl_r: Key.ctrl_l,
    Key.alt_r: Key.alt_l,
    Key.shift_r: Key.shift_l,
    Key.cmd_r: Key.cmd,
}


def parse_combination(combo_string: str) -> set[Key | KeyCode]:
    """Parse 'ctrl+alt+space' into a set of pynput key constants."""
    keys: set[Key | KeyCode] = set()
    for token in combo_string.lower().split("+"):
        token = token.strip()
        if token in _MODIFIER_MAP:
            keys.add(_MODIFIER_MAP[token])
        elif len(token) == 1:
            # Use VK code so matching works even when modifiers alter the char.
            # ord('V') == 0x56 == Windows VK_V, works for a-z and 0-9.
            keys.add(KeyCode.from_vk(ord(token.upper())))
        else:
            raise ValueError(f"Unknown key in combination: {token!r}")
    return keys


def _normalise_key(key: Key | KeyCode) -> Key | KeyCode:
    """Normalise right-side modifiers to left-side equivalents."""
    if isinstance(key, Key):
        return _NORMALISE_MAP.get(key, key)
    # For KeyCode, normalise to VK so Ctrl-modified chars still match.
    if isinstance(key, KeyCode) and key.vk is not None:
        return KeyCode.from_vk(key.vk)
    return key


class HotkeyListener:
    """Fires *on_activate* when the combo is fully pressed and
    *on_deactivate* when any part is released (push-to-talk)."""

    def __init__(
        self,
        combination: str,
        on_activate: Callable[[], Any],
        on_deactivate: Callable[[], Any],
    ) -> None:
        self._target_keys = parse_combination(combination)
        self._on_activate = on_activate
        self._on_deactivate = on_deactivate
        self._pressed: set[Key | KeyCode] = set()
        self._is_active = False
        self._suppressed = False
        self._listener: Listener | None = None

    def start(self) -> None:
        """Begin listening in a daemon thread."""
        self._listener = Listener(
            on_press=self._handle_press,
            on_release=self._handle_release,
            daemon=True,
        )
        self._listener.start()
        logger.info("Hotkey listener started — waiting for %s", self._target_keys)

    def stop(self) -> None:
        """Stop the listener thread."""
        if self._listener:
            self._listener.stop()
            self._listener = None
        logger.info("Hotkey listener stopped")

    @property
    def suppressed(self) -> bool:
        return self._suppressed

    @suppressed.setter
    def suppressed(self, value: bool) -> None:
        """While True, all key events are ignored (e.g. during paste)."""
        self._suppressed = value

    # -- internal event handlers --

    def _handle_press(self, key: Key | KeyCode | None) -> None:
        if self._suppressed:
            return

        if key is None:
            return

        normalised = _normalise_key(key)
        self._pressed.add(normalised)
        logger.debug("KEY DOWN: raw=%s  norm=%s  pressed=%s", key, normalised, self._pressed)

        if self._is_active:
            return

        if self._target_keys.issubset(self._pressed):
            self._is_active = True
            logger.info("Hotkey activated")
            self._safe_call(self._on_activate)

    def _handle_release(self, key: Key | KeyCode | None) -> None:
        if self._suppressed:
            return

        if key is None:
            return
        normalised = _normalise_key(key)
        self._pressed.discard(normalised)
        logger.debug("KEY UP:   raw=%s  norm=%s  pressed=%s", key, normalised, self._pressed)

        if not self._is_active:
            return

        if not self._target_keys.issubset(self._pressed):
            self._is_active = False
            logger.info("Hotkey deactivated")
            self._safe_call(self._on_deactivate)

    @staticmethod
    def _safe_call(callback: Callable[[], Any]) -> None:
        try:
            callback()
        except Exception:
            logger.exception("Error in hotkey callback")


class MultiHotkeyListener:
    """Manages multiple key combinations through a single pynput Listener.

    Prefer this over running two separate HotkeyListeners, which can
    conflict at the OS level on Windows.
    """

    def __init__(self) -> None:
        self._handlers: list[ComboHandler] = []
        self._suppressed = False
        self._listener: Listener | None = None

    def register(
        self,
        combination: str,
        on_activate: Callable[[], Any],
        on_deactivate: Callable[[], Any],
    ) -> None:
        """Register a new key combination before calling start()."""
        handler = ComboHandler(
            target_keys=parse_combination(combination),
            on_activate=on_activate,
            on_deactivate=on_deactivate,
        )
        self._handlers.append(handler)

    def start(self) -> None:
        """Start listening in a daemon thread."""
        self._listener = Listener(
            on_press=self._handle_press,
            on_release=self._handle_release,
            daemon=True,
        )
        self._listener.start()
        combos = [str(h.target_keys) for h in self._handlers]
        logger.info("MultiHotkeyListener started — watching %s", combos)

    def stop(self) -> None:
        """Stop the listener thread."""
        if self._listener:
            self._listener.stop()
            self._listener = None
        logger.info("MultiHotkeyListener stopped")

    @property
    def suppressed(self) -> bool:
        return self._suppressed

    @suppressed.setter
    def suppressed(self, value: bool) -> None:
        self._suppressed = value

    # -- internal --

    def _handle_press(self, key: Key | KeyCode | None) -> None:
        if self._suppressed or key is None:
            return
        normalised = _normalise_key(key)
        for handler in self._handlers:
            self._update_on_press(handler, normalised)

    def _handle_release(self, key: Key | KeyCode | None) -> None:
        if self._suppressed or key is None:
            return
        normalised = _normalise_key(key)
        for handler in self._handlers:
            self._update_on_release(handler, normalised)

    @staticmethod
    def _update_on_press(handler: ComboHandler, key: Key | KeyCode) -> None:
        handler.pressed.add(key)
        if handler.is_active:
            return
        if handler.target_keys.issubset(handler.pressed):
            handler.is_active = True
            logger.info("Combo activated: %s", handler.target_keys)
            _safe_call(handler.on_activate)

    @staticmethod
    def _update_on_release(handler: ComboHandler, key: Key | KeyCode) -> None:
        handler.pressed.discard(key)
        if not handler.is_active:
            return
        if not handler.target_keys.issubset(handler.pressed):
            handler.is_active = False
            logger.info("Combo deactivated: %s", handler.target_keys)
            _safe_call(handler.on_deactivate)


def _safe_call(callback: Callable[[], Any]) -> None:
    try:
        callback()
    except Exception:
        logger.exception("Error in hotkey callback")
