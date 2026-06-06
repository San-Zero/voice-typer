"""System tray icon via pystray + Pillow."""

import logging
from collections.abc import Callable

from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem

logger = logging.getLogger(__name__)

_ICON_SIZE = 64
_COLOR_READY = "#4CAF50"
_COLOR_BACKGROUND = "#263238"


def create_tray(on_quit: Callable[[], None]) -> Icon:
    """Build the system-tray icon with a simple Ready / Quit menu."""

    def handle_quit(icon: Icon, _item: MenuItem) -> None:
        logger.info("Quit requested from tray")
        icon.stop()
        on_quit()

    menu = Menu(
        MenuItem("Voice Typer — Ready", lambda _i, _it: None, enabled=False),
        Menu.SEPARATOR,
        MenuItem("Quit", handle_quit),
    )

    return Icon(
        name="voice-typer",
        icon=_generate_icon_image(),
        title="Voice Typer",
        menu=menu,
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
