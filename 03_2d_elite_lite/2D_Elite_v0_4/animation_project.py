"""Animation project models and export helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re

from PIL import Image


def infer_animation_name(filename: str) -> str:
    base = Path(filename).stem.lower()
    base = re.sub(r'[_\-\s]*\d+$', '', base)
    base = re.sub(r'[_\-\s]+frame$', '', base)
    return base or "animation"


@dataclass
class FrameItem:
    image: Image.Image
    source_name: str = "frame"

    def copy(self) -> "FrameItem":
        return FrameItem(self.image.copy(), self.source_name)


@dataclass
class AnimationClip:
    name: str
    fps: int = 8
    loop: bool = True
    expected_frames: int = 0
    frame_width: int = 256
    frame_height: int = 256
    frames: list[FrameItem] = field(default_factory=list)

    def add_frame(self, image: Image.Image, source_name: str = "frame") -> None:
        self.frames.append(FrameItem(image.copy().convert("RGBA"), source_name))

    def remove_frame(self, index: int) -> None:
        del self.frames[index]

    def move_up(self, index: int) -> int:
        if index <= 0 or index >= len(self.frames):
            return index
        self.frames[index - 1], self.frames[index] = self.frames[index], self.frames[index - 1]
        return index - 1

    def move_down(self, index: int) -> int:
        if index < 0 or index >= len(self.frames) - 1:
            return index
        self.frames[index + 1], self.frames[index] = self.frames[index], self.frames[index + 1]
        return index + 1

    @property
    def frame_count(self) -> int:
        return len(self.frames)


class AnimationProject:
    def __init__(self) -> None:
        self.clips: list[AnimationClip] = []

    def add_clip(self, clip: AnimationClip) -> None:
        self.clips.append(clip)

    def get_clip(self, name: str) -> AnimationClip | None:
        for clip in self.clips:
            if clip.name == name:
                return clip
        return None

    def get_or_create_clip(
        self,
        name: str,
        *,
        frame_width: int = 256,
        frame_height: int = 256,
        fps: int = 8,
        loop: bool = True,
    ) -> AnimationClip:
        clip = self.get_clip(name)
        if clip is not None:
            return clip
        clip = AnimationClip(
            name=name,
            fps=fps,
            loop=loop,
            frame_width=frame_width,
            frame_height=frame_height,
        )
        self.add_clip(clip)
        return clip

    def remove_clip(self, index: int) -> None:
        del self.clips[index]


def compose_horizontal_sheet(clip: AnimationClip) -> Image.Image:
    if not clip.frames:
        raise ValueError("The selected animation has no frames to export.")

    canvas = Image.new(
        "RGBA",
        (clip.frame_width * len(clip.frames), clip.frame_height),
        (0, 0, 0, 0),
    )
    for index, frame in enumerate(clip.frames):
        prepared = frame.image.convert("RGBA")
        if prepared.size != (clip.frame_width, clip.frame_height):
            prepared = prepared.resize(
                (clip.frame_width, clip.frame_height),
                Image.Resampling.NEAREST,
            )
        canvas.alpha_composite(prepared, (index * clip.frame_width, 0))
    return canvas


def export_clip_png(clip: AnimationClip, output_path: str | Path) -> Path:
    path = Path(output_path)
    if path.suffix.lower() != ".png":
        path = path.with_suffix(".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    compose_horizontal_sheet(clip).save(path, "PNG")
    return path


def export_clip_json(clip: AnimationClip, png_path: str | Path) -> Path:
    png_path = Path(png_path)
    json_path = png_path.with_suffix(".json")
    payload = {
        "tool": "2D Elite",
        "version": "0.4.0",
        "animation_name": clip.name,
        "sprite_sheet": png_path.name,
        "frame_width": clip.frame_width,
        "frame_height": clip.frame_height,
        "rows": 1,
        "columns": clip.frame_count,
        "frame_count": clip.frame_count,
        "expected_frame_count": clip.expected_frames,
        "fps": clip.fps,
        "loop": clip.loop,
        "frames": [
            {
                "index": index,
                "source_name": frame.source_name,
                "duration_ms": round(1000 / max(1, clip.fps)),
            }
            for index, frame in enumerate(clip.frames)
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return json_path


def export_project_pack(
    project: AnimationProject,
    output_dir: str | Path,
    *,
    create_manifest: bool = True,
) -> list[Path]:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)

    created: list[Path] = []
    manifest_entries = []

    for clip in project.clips:
        clip_dir = root / clip.name
        clip_dir.mkdir(parents=True, exist_ok=True)
        png_path = export_clip_png(clip, clip_dir / f"{clip.name}.png")
        json_path = export_clip_json(clip, png_path)
        created.extend([png_path, json_path])

        manifest_entries.append(
            {
                "name": clip.name,
                "fps": clip.fps,
                "loop": clip.loop,
                "frame_count": clip.frame_count,
                "expected_frame_count": clip.expected_frames,
                "png": str(png_path.relative_to(root)),
                "json": str(json_path.relative_to(root)),
            }
        )

    if create_manifest:
        manifest_path = root / "animation_pack_manifest.json"
        manifest_path.write_text(
            json.dumps({"animations": manifest_entries}, indent=2),
            encoding="utf-8",
        )
        created.append(manifest_path)

    return created
