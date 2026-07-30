from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from spritesheet_slicer import (
    SlicerSettings,
    export_slices,
    slice_auto_grid,
    slice_auto_horizontal_strip,
    slice_fixed_grid,
)


class SlicerTests(unittest.TestCase):
    def test_slice_fixed_grid(self) -> None:
        image = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 31, 31), fill=(255, 0, 0, 255))
        draw.rectangle((32, 0, 63, 31), fill=(0, 255, 0, 255))

        frames = slice_fixed_grid(
            image,
            SlicerSettings(mode="Fixed Grid", frame_width=32, frame_height=32, columns=2, rows=1),
        )
        self.assertEqual(len(frames), 2)
        self.assertEqual(frames[0].size, (32, 32))
        self.assertEqual(frames[1].size, (32, 32))

    def test_slice_auto_horizontal_strip(self) -> None:
        image = Image.new("RGBA", (80, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 19, 31), fill=(255, 0, 0, 255))
        draw.rectangle((30, 0, 49, 31), fill=(0, 255, 0, 255))
        draw.rectangle((60, 0, 79, 31), fill=(0, 0, 255, 255))

        frames = slice_auto_horizontal_strip(
            image,
            SlicerSettings(mode="Auto Horizontal Strip", tolerance=0),
        )
        self.assertEqual(len(frames), 3)

    def test_slice_auto_grid(self) -> None:
        image = Image.new("RGBA", (70, 70), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 19, 19), fill=(255, 0, 0, 255))
        draw.rectangle((40, 0, 59, 19), fill=(0, 255, 0, 255))
        draw.rectangle((0, 40, 19, 59), fill=(0, 0, 255, 255))
        draw.rectangle((40, 40, 59, 59), fill=(255, 255, 0, 255))

        frames = slice_auto_grid(
            image,
            SlicerSettings(mode="Auto Transparent Grid", tolerance=0),
        )
        self.assertEqual(len(frames), 4)

    def test_export_slices(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            frames = [Image.new("RGBA", (16, 16), (255, 0, 0, 255))]
            created = export_slices(frames, temp, "idle")
            self.assertTrue(created)
            self.assertTrue(Path(created[0]).exists())


if __name__ == "__main__":
    unittest.main()
