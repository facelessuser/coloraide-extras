"""Test contrast."""
import unittest
from coloraide_extras.everything import ColorAll as Color
from . import util


class TestContrastWeber(util.ColorAsserts, unittest.TestCase):
    """Test Weber contrast ratio specifics."""

    def test_contrast_same(self):
        """Test contrast of to same colors."""

        self.assertEqual(Color('blue').contrast('blue', method='weber'), 0)

    def test_contrast_zero_luminance(self):
        """Test contrast of two blacks (divide by zero)."""

        self.assertEqual(Color('black').contrast('black', method='weber'), 0)

    def test_contrast_black(self):
        """Test that contrast with black depends on the other color."""

        self.assertCompare(Color('white').contrast('black', method='weber'), 50000, 2)
        self.assertCompare(Color('#3b6fd4').contrast('black', method='weber'), 8525.66, 2)

    def test_contrast_near_black(self):
        """Test that nothing has more contrast than black, and that contrast never drops towards it."""

        values = [
            Color('white').contrast(Color('oklch', [i / 1000, 0, 0]), method='weber') for i in range(50, -1, -1)
        ]
        self.assertEqual(values, sorted(values))
        self.assertEqual(values[-1], Color('white').contrast('black', method='weber'))

    def test_contrast_darkest(self):
        """Test that the darkest 8 bit sRGB color that isn't black is not limited."""

        c1, c2 = Color('white'), Color('#000001')
        y1, y2 = c1.luminance(), c2.luminance()
        self.assertCompare(c1.contrast(c2, method='weber'), (y1 - y2) / y2)

    def test_contrast_bigger(self):
        """Test greater contrast."""

        self.assertCompare(Color('white').contrast('blue', method='weber'), 12.85189)

    def test_symmetry(self):
        """Test symmetry."""

        self.assertEqual(
            Color('white').contrast('blue', method='weber'),
            Color('blue').contrast('white', method='weber')
        )


class TestContrastMichelson(util.ColorAsserts, unittest.TestCase):
    """Test Michelson contrast ratio specifics."""

    def test_contrast_same(self):
        """Test contrast of two same colors."""

        self.assertEqual(Color('blue').contrast('blue', method='michelson'), 0)

    def test_contrast_zero(self):
        """Test contrast of two black colors (divide by zero)."""

        self.assertEqual(Color('black').contrast('black', method='michelson'), 0)

    def test_contrast_bigger(self):
        """Test greater contrast."""

        self.assertCompare(Color('white').contrast('blue', method='michelson'), 0.86534)

    def test_symmetry(self):
        """Test symmetry."""

        self.assertEqual(
            Color('white').contrast('blue', method='michelson'),
            Color('blue').contrast('white', method='michelson')
        )
