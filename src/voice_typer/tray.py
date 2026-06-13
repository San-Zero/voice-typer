"""System tray icon via pystray + Pillow."""

import logging
from collections.abc import Callable

from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem

logger = logging.getLogger(__name__)

_ICON_SIZE = 64
_COLOR_READY = "#4CAF50"
_COLOR_BACKGROUND = "#263238"


def create_tray(
    on_quit: Callable[[], None],
    on_polish_toggle: Callable[[bool], None] | None = None,
    polish_enabled: bool = False,
) -> Icon:
    """Build the system-tray icon.

    Args:
        on_quit: Called when the user selects Quit.
        on_polish_toggle: If provided, an "AI Polish" toggle is added to the
            menu. Called with the *new* enabled state on each click.
        polish_enabled: Initial state of the AI Polish toggle.
    """

    def handle_quit(icon: Icon, _item: MenuItem) -> None:
        logger.info("Quit requested from tray")
        icon.stop()
        on_quit()

    items: list[MenuItem] = [
        MenuItem("Voice Typer — Ready", lambda _i, _it: None, enabled=False),
        Menu.SEPARATOR,
    ]

    if on_polish_toggle is not None:
        state = [polish_enabled]  # mutable cell

        def handle_toggle(icon: Icon, _item: MenuItem) -> None:
            state[0] = not state[0]
            logger.info("AI Polish toggled: %s", state[0])
            on_polish_toggle(state[0])
            icon.update_menu()

        items.append(
            MenuItem(
                "✨ AI Polish",
                handle_toggle,
                checked=lambda _item: state[0],
            )
        )
        items.append(Menu.SEPARATOR)

    items.append(MenuItem("Quit", handle_quit))

    return Icon(
        name="voice-typer",
        icon=_generate_icon_image(),
        title="Voice Typer",
        menu=Menu(*items),
    )


def _generate_icon_image() -> Image.Image:
    """Programmatically draw a green circle on a dark background."""
    image = Image.new("RGBA", (_ICON_SIZE, _ICON_SIZE), _COLOR_BACKGROUND)
    draw = ImageDraw.Draw(image)
    margin = _ICON_SIZE // 6
    draw.ellipse(
        [margin, margin, _ICON_SIZE - margin, _ICON_SIZE - margin],
        fill=_COLOR_READY,
    )
    return image
