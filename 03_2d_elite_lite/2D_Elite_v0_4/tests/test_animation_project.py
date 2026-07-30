from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from animation_project import (
    AnimationClip,
    AnimationProject,
    compose_horizontal_sheet,
    export_clip_json,
    export_project_pack,
    infer_animation_name,
)


class AnimationProjectTests(unittest.TestCase):
    def setUp(self) -> None:
        self.clip = AnimationClip(
            name="idle",
            fps=8,
            loop=True,
            expected_frames=2,
            frame_width=32,
            frame_height=32,
        )
        self.clip.add_frame(Image.new("RGBA", (32, 32), (255, 0, 0, 255)), "idle_01.png")
        self.clip.add_frame(Image.new("RGBA", (32, 32), (0, 255, 0, 255)), "idle_02.png")

    def test_compose_sheet_size(self) -> None:
        image = compose_horizontal_sheet(self.clip)
        self.assertEqual(image.size, (64, 32))

    def test_move_methods(self) -> None:
        index = self.clip.move_down(0)
        self.assertEqual(index, 1)
        self.assertEqual(self.clip.frames[0].source_name, "idle_02.png")
        index = self.clip.move_up(1)
        self.assertEqual(index, 0)
        self.assertEqual(self.clip.frames[0].source_name, "idle_01.png")

    def test_export_json(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            png_path = Path(temp) / "idle.png"
            compose_horizontal_sheet(self.clip).save(png_path)
            json_path = export_clip_json(self.clip, png_path)
            self.assertTrue(json_path.exists())
            self.assertIn('"frame_count": 2', json_path.read_text(encoding="utf-8"))

    def test_export_project_pack(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            project = AnimationProject()
            project.add_clip(self.clip)
            created = export_project_pack(project, temp)
            self.assertTrue(created)
            self.assertTrue((Path(temp) / "animation_pack_manifest.json").exists())

    def test_infer_animation_name(self) -> None:
        self.assertEqual(infer_animation_name("walk_01.png"), "walk")
        self.assertEqual(infer_animation_name("attack-12.png"), "attack")


if __name__ == "__main__":
    unittest.main()
