"""
Weber color contrast.

https://en.wikipedia.org/wiki/Contrast_(vision)#Weber_contrast.
"""
from __future__ import annotations
from coloraide.contrast import ColorContrast
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from coloraide import Color

# Lowest luminance to divide by, or contrast goes towards infinity as colors approach black.
# This is just below the darkest 8 bit sRGB color that isn't black: `#000001`.
MIN = 2e-5


class ContrastWeber(ColorContrast):
    """Weber contrast."""

    NAME = "weber"

    @classmethod
    def contrast(cls, color1: Color, color2: Color, **kwargs: Any) -> float:
        """Contrast."""

        lum1 = max(color1.luminance(), 0.0)
        lum2 = max(color2.luminance(), 0.0)

        if lum1 > lum2:
            lum2, lum1 = lum1, lum2

        return (lum2 - lum1) / max(lum1, MIN)
