from __future__ import annotations

import unittest

from PIL import Image, ImageDraw

from image_processor import SpriteProcessor, SpriteSettings


class SpriteProcessorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.processor = SpriteProcessor()
        image = Image.new("RGBA", (160, 220), (255, 255, 255, 255))
        draw = ImageDraw.Draw(image)
        draw.rectangle((48, 30, 112, 205), fill=(35, 75, 180, 255))
        self.source = image

    def test_output_cell_size(self) -> None:
        result = self.processor.process(
            self.source,
            SpriteSettings(
                background_mode="White",
                background_tolerance=10,
                cell_width=256,
                cell_height=256,
            ),
        )
        self.assertEqual(result.size, (256, 256))

    def test_background_becomes_transparent(self) -> None:
        result = self.processor.process(
            self.source,
            SpriteSettings(background_mode="White", background_tolerance=10),
        )
        self.assertEqual(result.getpixel((0, 0))[3], 0)
        self.assertIsNotNone(result.getchannel("A").getbbox())


    def test_edge_feather_accepts_five(self) -> None:
        result = self.processor.process(
            self.source,
            SpriteSettings(
                background_mode="White",
                background_tolerance=10,
                edge_feather=5.0,
                cell_width=256,
                cell_height=256,
            ),
        )
        self.assertEqual(result.size, (256, 256))



if __name__ == "__main__":
    unittest.main()
