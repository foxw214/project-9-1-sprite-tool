"""Image-processing engine for 2D Elite."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps


BackgroundMode = Literal[
    "Keep Background",
    "Corner Color",
    "White",
    "Black",
    "AI (rembg)",
]

FitMode = Literal["Grounded", "Centered"]


@dataclass(slots=True)
class SpriteSettings:
    cell_width: int = 256
    cell_height: int = 256
    margin: int = 18
    background_mode: BackgroundMode = "Corner Color"
    background_tolerance: int = 28

    alpha_threshold: int = 8
    edge_cut: int = 0
    edge_feather: float = 0.0

    pixel_size: int = 3
    palette_colors: int = 64
    contrast: float = 1.10
    saturation: float = 1.08
    sharpness: float = 1.25
    outline_width: int = 2

    flip_horizontal: bool = False
    scale_percent: int = 100
    offset_x: int = 0
    offset_y: int = 0
    fit_mode: FitMode = "Grounded"


class SpriteProcessor:
    """Pure Pillow conversion pipeline with optional rembg support."""

    def process(self, source: Image.Image, settings: SpriteSettings) -> Image.Image:
        self._validate(settings)

        image = source.convert("RGBA")
        image = self._remove_background(
            image,
            settings.background_mode,
            settings.background_tolerance,
        )
        image = self._clean_alpha(
            image,
            threshold=settings.alpha_threshold,
            edge_cut=settings.edge_cut,
            feather=settings.edge_feather,
        )
        image = self._crop_alpha(image)

        if settings.flip_horizontal:
            image = ImageOps.mirror(image)

        image = self._apply_style(
            image,
            pixel_size=settings.pixel_size,
            palette_colors=settings.palette_colors,
            contrast=settings.contrast,
            saturation=settings.saturation,
            sharpness=settings.sharpness,
        )

        if settings.outline_width > 0:
            image = self._add_outline(image, settings.outline_width)

        return self._fit_to_cell(
            image,
            cell_width=settings.cell_width,
            cell_height=settings.cell_height,
            margin=settings.margin,
            scale_percent=settings.scale_percent,
            offset_x=settings.offset_x,
            offset_y=settings.offset_y,
            fit_mode=settings.fit_mode,
        )

    @staticmethod
    def _validate(settings: SpriteSettings) -> None:
        if settings.cell_width < 16 or settings.cell_height < 16:
            raise ValueError("Cell size must be at least 16×16.")
        if settings.margin < 0:
            raise ValueError("Margin cannot be negative.")
        if settings.margin * 2 >= min(settings.cell_width, settings.cell_height):
            raise ValueError("Margin is too large for the selected cell size.")
        if not 0 <= settings.background_tolerance <= 255:
            raise ValueError("Background tolerance must be between 0 and 255.")
        if not 0 <= settings.alpha_threshold <= 254:
            raise ValueError("Alpha threshold must be between 0 and 254.")
        if not 0 <= settings.edge_cut <= 4:
            raise ValueError("Edge cut must be between 0 and 4.")
        if not 0.0 <= settings.edge_feather <= 5.0:
            raise ValueError("Edge feather must be between 0 and 5.")
        if settings.pixel_size < 1:
            raise ValueError("Pixel size must be at least 1.")
        if not 2 <= settings.palette_colors <= 256:
            raise ValueError("Palette colors must be between 2 and 256.")
        if not 10 <= settings.scale_percent <= 300:
            raise ValueError("Scale must be between 10% and 300.")

    def _remove_background(
        self,
        image: Image.Image,
        mode: BackgroundMode,
        tolerance: int,
    ) -> Image.Image:
        if mode == "Keep Background":
            return image

        if mode == "AI (rembg)":
            try:
                from rembg import remove  # type: ignore
            except ImportError as exc:
                raise RuntimeError(
                    'AI background removal is unavailable. Install it with: '
                    'python3 -m pip install "rembg[cpu]"'
                ) from exc

            try:
                result = remove(image)
            except Exception as exc:
                raise RuntimeError(
                    "The AI background-removal backend could not start. "
                    'Confirm rembg and onnxruntime are installed.'
                ) from exc
            return result.convert("RGBA")

        if mode == "White":
            target = (255, 255, 255)
        elif mode == "Black":
            target = (0, 0, 0)
        else:
            target = self._corner_background_color(image)

        return self._make_color_transparent(image, target, tolerance)

    @staticmethod
    def _corner_background_color(image: Image.Image) -> tuple[int, int, int]:
        width, height = image.size
        samples = [
            image.getpixel((0, 0))[:3],
            image.getpixel((max(0, width - 1), 0))[:3],
            image.getpixel((0, max(0, height - 1)))[:3],
            image.getpixel((max(0, width - 1), max(0, height - 1)))[:3],
        ]
        return tuple(
            round(sum(sample[channel] for sample in samples) / len(samples))
            for channel in range(3)
        )

    @staticmethod
    def _make_color_transparent(
        image: Image.Image,
        target: tuple[int, int, int],
        tolerance: int,
    ) -> Image.Image:
        rgba = image.convert("RGBA")
        tr, tg, tb = target
        cleaned = []

        for r, g, b, a in rgba.getdata():
            distance = max(abs(r - tr), abs(g - tg), abs(b - tb))
            if distance <= tolerance:
                cleaned.append((r, g, b, 0))
            elif tolerance > 0 and distance <= tolerance * 2:
                fade = int(255 * (distance - tolerance) / max(1, tolerance))
                cleaned.append((r, g, b, min(a, fade)))
            else:
                cleaned.append((r, g, b, a))

        rgba.putdata(cleaned)
        return rgba

    @staticmethod
    def _clean_alpha(
        image: Image.Image,
        *,
        threshold: int,
        edge_cut: int,
        feather: float,
    ) -> Image.Image:
        rgba = image.convert("RGBA")
        alpha = rgba.getchannel("A")

        if threshold > 0:
            alpha = alpha.point(
                lambda value: 0
                if value <= threshold
                else round((value - threshold) * 255 / (255 - threshold))
            )

        if edge_cut > 0:
            filter_size = edge_cut * 2 + 1
            alpha = alpha.filter(ImageFilter.MinFilter(filter_size))

        if feather > 0:
            alpha = alpha.filter(ImageFilter.GaussianBlur(feather))

        rgba.putalpha(alpha)
        return rgba

    @staticmethod
    def _crop_alpha(image: Image.Image) -> Image.Image:
        bbox = image.getchannel("A").getbbox()
        if bbox is None:
            raise ValueError(
                "The selected background settings removed the entire image. "
                "Lower the tolerance, threshold, or edge cut."
            )
        return image.crop(bbox)

    @staticmethod
    def _apply_style(
        image: Image.Image,
        *,
        pixel_size: int,
        palette_colors: int,
        contrast: float,
        saturation: float,
        sharpness: float,
    ) -> Image.Image:
        alpha = image.getchannel("A")
        rgb = image.convert("RGB")

        rgb = ImageEnhance.Contrast(rgb).enhance(contrast)
        rgb = ImageEnhance.Color(rgb).enhance(saturation)
        rgb = ImageEnhance.Sharpness(rgb).enhance(sharpness)

        if pixel_size > 1:
            small_size = (
                max(1, round(rgb.width / pixel_size)),
                max(1, round(rgb.height / pixel_size)),
            )
            rgb = rgb.resize(small_size, Image.Resampling.BILINEAR)
            rgb = rgb.quantize(
                colors=palette_colors,
                method=Image.Quantize.MEDIANCUT,
            ).convert("RGB")
            rgb = rgb.resize(image.size, Image.Resampling.NEAREST)

            alpha = alpha.resize(small_size, Image.Resampling.BILINEAR)
            alpha = alpha.resize(image.size, Image.Resampling.NEAREST)
        else:
            rgb = rgb.quantize(
                colors=palette_colors,
                method=Image.Quantize.MEDIANCUT,
            ).convert("RGB")

        rgb.putalpha(alpha)
        return rgb

    @staticmethod
    def _add_outline(image: Image.Image, width: int) -> Image.Image:
        alpha = image.getchannel("A")
        filter_size = max(3, width * 2 + 1)
        expanded = alpha.filter(ImageFilter.MaxFilter(filter_size))
        outline_alpha = ImageChops.subtract(expanded, alpha)

        result = Image.new("RGBA", image.size, (0, 0, 0, 0))
        dark = Image.new("RGBA", image.size, (18, 18, 22, 255))
        result.paste(dark, (0, 0), outline_alpha)
        result.alpha_composite(image)
        return result

    @staticmethod
    def _fit_to_cell(
        image: Image.Image,
        *,
        cell_width: int,
        cell_height: int,
        margin: int,
        scale_percent: int,
        offset_x: int,
        offset_y: int,
        fit_mode: FitMode,
    ) -> Image.Image:
        available_width = cell_width - margin * 2
        available_height = cell_height - margin * 2
        fit_ratio = min(
            available_width / max(1, image.width),
            available_height / max(1, image.height),
        )
        ratio = fit_ratio * (scale_percent / 100.0)

        resized = image.resize(
            (
                max(1, round(image.width * ratio)),
                max(1, round(image.height * ratio)),
            ),
            Image.Resampling.NEAREST,
        )

        canvas = Image.new("RGBA", (cell_width, cell_height), (0, 0, 0, 0))
        x = (cell_width - resized.width) // 2 + offset_x

        if fit_mode == "Centered":
            y = (cell_height - resized.height) // 2 + offset_y
        else:
            y = cell_height - margin - resized.height + offset_y

        canvas.alpha_composite(resized, (x, y))
        return canvas
