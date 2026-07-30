"""Sprite-sheet slicing utilities for 2D Elite."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from PIL import Image


@dataclass(slots=True)
class SlicerSettings:
    mode: str = "Fixed Grid"
    frame_width: int = 256
    frame_height: int = 256
    columns: int = 1
    rows: int = 1
    start_x: int = 0
    start_y: int = 0
    gutter_x: int = 0
    gutter_y: int = 0
    tolerance: int = 0
    transparent_is_background: bool = True


def _background_color(image: Image.Image) -> tuple[int, int, int]:
    width, height = image.size
    samples = [
        image.getpixel((0, 0))[:3],
        image.getpixel((max(0, width - 1), 0))[:3],
        image.getpixel((0, max(0, height - 1)))[:3],
        image.getpixel((max(0, width - 1), max(0, height - 1)))[:3],
    ]
    return tuple(round(sum(sample[i] for sample in samples) / len(samples)) for i in range(3))


def _pixel_is_background(pixel: tuple[int, int, int, int], background: tuple[int, int, int], tolerance: int) -> bool:
    r, g, b, a = pixel
    if a == 0:
        return True
    return max(abs(r - background[0]), abs(g - background[1]), abs(b - background[2])) <= tolerance


def _content_mask(image: Image.Image, tolerance: int) -> tuple[list[bool], list[bool]]:
    rgba = image.convert("RGBA")
    background = _background_color(rgba)
    width, height = rgba.size

    content_columns = [False] * width
    content_rows = [False] * height

    for y in range(height):
        row_has = False
        for x in range(width):
            if not _pixel_is_background(rgba.getpixel((x, y)), background, tolerance):
                content_columns[x] = True
                row_has = True
        content_rows[y] = row_has
    return content_columns, content_rows


def _find_bands(flags: list[bool]) -> list[tuple[int, int]]:
    bands: list[tuple[int, int]] = []
    start: int | None = None
    for i, value in enumerate(flags):
        if value and start is None:
            start = i
        elif not value and start is not None:
            bands.append((start, i - 1))
            start = None
    if start is not None:
        bands.append((start, len(flags) - 1))
    return bands


def slice_fixed_grid(image: Image.Image, settings: SlicerSettings) -> list[Image.Image]:
    frames: list[Image.Image] = []
    rgba = image.convert("RGBA")
    for row in range(max(1, settings.rows)):
        for col in range(max(1, settings.columns)):
            x = settings.start_x + col * (settings.frame_width + settings.gutter_x)
            y = settings.start_y + row * (settings.frame_height + settings.gutter_y)
            if x >= rgba.width or y >= rgba.height:
                continue
            frame = rgba.crop((x, y, min(x + settings.frame_width, rgba.width), min(y + settings.frame_height, rgba.height)))
            canvas = Image.new("RGBA", (settings.frame_width, settings.frame_height), (0, 0, 0, 0))
            canvas.alpha_composite(frame, (0, 0))
            frames.append(canvas)
    return frames


def slice_auto_horizontal_strip(image: Image.Image, settings: SlicerSettings) -> list[Image.Image]:
    rgba = image.convert("RGBA")
    content_columns, content_rows = _content_mask(rgba, settings.tolerance)
    x_bands = _find_bands(content_columns)
    y_bands = _find_bands(content_rows)
    if not x_bands or not y_bands:
        return []
    y0 = y_bands[0][0]
    y1 = y_bands[-1][1] + 1

    frames: list[Image.Image] = []
    for index, (x0, x1) in enumerate(x_bands):
        frame = rgba.crop((x0, y0, x1 + 1, y1))
        frames.append(frame)
    return frames


def slice_auto_grid(image: Image.Image, settings: SlicerSettings) -> list[Image.Image]:
    rgba = image.convert("RGBA")
    content_columns, content_rows = _content_mask(rgba, settings.tolerance)
    x_bands = _find_bands(content_columns)
    y_bands = _find_bands(content_rows)
    frames: list[Image.Image] = []

    for row_index, (y0, y1) in enumerate(y_bands):
        for col_index, (x0, x1) in enumerate(x_bands):
            frame = rgba.crop((x0, y0, x1 + 1, y1 + 1))
            frames.append(frame)
    return frames


def slice_sheet(image: Image.Image, settings: SlicerSettings) -> list[Image.Image]:
    mode = settings.mode
    if mode == "Fixed Grid":
        return slice_fixed_grid(image, settings)
    if mode == "Auto Horizontal Strip":
        return slice_auto_horizontal_strip(image, settings)
    if mode == "Auto Transparent Grid":
        return slice_auto_grid(image, settings)
    raise ValueError(f"Unknown slicing mode: {mode}")


def export_slices(frames: list[Image.Image], output_dir: str | Path, stem: str) -> list[Path]:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for index, frame in enumerate(frames, start=1):
        path = root / f"{stem}_{index:02d}.png"
        frame.save(path, "PNG")
        created.append(path)
    return created
