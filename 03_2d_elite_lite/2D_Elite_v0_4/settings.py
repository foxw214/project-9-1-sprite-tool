"""Shared settings and presets for 2D Elite."""

APP_NAME = "2D Elite"
APP_VERSION = "0.4.0"

DEFAULT_CELL_WIDTH = 256
DEFAULT_CELL_HEIGHT = 256
DEFAULT_MARGIN = 18
DEFAULT_BG_TOLERANCE = 28
DEFAULT_PIXEL_SIZE = 3
DEFAULT_PALETTE_COLORS = 64
DEFAULT_OUTLINE_WIDTH = 2

FRAME_PRESETS = {
    "64 × 64": (64, 64),
    "96 × 96": (96, 96),
    "128 × 128": (128, 128),
    "256 × 256": (256, 256),
    "512 × 512": (512, 512),
    "Custom": None,
}

SIZE_PACKS = {
    "Pygame Standard": (64, 96, 128, 256),
    "High Resolution": (128, 256, 512),
}

SUPPORTED_INPUT_TYPES = [
    ("Image files", "*.png *.jpg *.jpeg *.webp *.bmp"),
    ("PNG", "*.png"),
    ("JPEG", "*.jpg *.jpeg"),
    ("WebP", "*.webp"),
    ("Bitmap", "*.bmp"),
]

PRESETS = {
    "Clean Sprite": {
        "pixel_size": 1,
        "palette_colors": 128,
        "contrast": 1.05,
        "saturation": 1.05,
        "sharpness": 1.15,
        "outline_width": 1,
    },
    "Pixel Art": {
        "pixel_size": 4,
        "palette_colors": 32,
        "contrast": 1.12,
        "saturation": 1.10,
        "sharpness": 1.35,
        "outline_width": 1,
    },
    "Fighting Game": {
        "pixel_size": 3,
        "palette_colors": 64,
        "contrast": 1.10,
        "saturation": 1.08,
        "sharpness": 1.25,
        "outline_width": 2,
    },
    "High Detail": {
        "pixel_size": 2,
        "palette_colors": 128,
        "contrast": 1.08,
        "saturation": 1.06,
        "sharpness": 1.30,
        "outline_width": 1,
    },
}

DEFAULT_ANIMATION_LIBRARY = {
    "idle": {"fps": 8, "loop": True, "frame_count": 6},
    "ready": {"fps": 8, "loop": True, "frame_count": 4},
    "walk": {"fps": 10, "loop": True, "frame_count": 8},
    "run": {"fps": 12, "loop": True, "frame_count": 8},
    "crouch": {"fps": 8, "loop": True, "frame_count": 4},
    "jump": {"fps": 10, "loop": False, "frame_count": 6},
    "attack": {"fps": 12, "loop": False, "frame_count": 6},
    "hurt": {"fps": 10, "loop": False, "frame_count": 4},
    "death": {"fps": 8, "loop": False, "frame_count": 6},
}
