"""Typography presets and fonts shared by preview and export."""

from functools import lru_cache
from dataclasses import dataclass

from PIL import ImageFont

from .paths import HOME

SANS = "DMSans_700Bold"
SERIF = "PlayfairDisplay_700Bold_Italic"
CONDENSED = "BarlowCondensed_700Bold"
HAND = "Caveat_700Bold"


@dataclass(frozen=True)
class Preset:
    before: tuple[str, float]
    emphasis: tuple[str, float]
    after: tuple[str, float]
    uppercase: bool = False

    def transform(self, text):
        return text.upper() if self.uppercase else text


PRESETS = {
    "Editorial": Preset((SANS, 0.064), (SERIF, 0.166), (SANS, 0.064)),
    "Poster": Preset((SANS, 0.058), (CONDENSED, 0.226), (CONDENSED, 0.095), uppercase=True),
    "Ink": Preset((SANS, 0.067), (HAND, 0.225), (SANS, 0.067)),
    "Modern": Preset((SANS, 0.070), (SANS, 0.146), (SERIF, 0.083)),
}


@lru_cache(150)
def font(name, size):
    return ImageFont.truetype(str(HOME / "fonts" / (name + ".ttf")), size)
