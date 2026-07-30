"""Tkinter interface for 2D Elite v0.4."""

from __future__ import annotations

from dataclasses import replace
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageTk

from animation_project import (
    AnimationClip,
    AnimationProject,
    export_clip_json,
    export_clip_png,
    export_project_pack,
    infer_animation_name,
)
from image_processor import SpriteProcessor, SpriteSettings
from settings import (
    APP_NAME,
    APP_VERSION,
    DEFAULT_ANIMATION_LIBRARY,
    DEFAULT_BG_TOLERANCE,
    DEFAULT_CELL_HEIGHT,
    DEFAULT_CELL_WIDTH,
    DEFAULT_MARGIN,
    DEFAULT_OUTLINE_WIDTH,
    DEFAULT_PALETTE_COLORS,
    DEFAULT_PIXEL_SIZE,
    FRAME_PRESETS,
    PRESETS,
    SIZE_PACKS,
    SUPPORTED_INPUT_TYPES,
)
from settings_store import load_settings, save_settings
from spritesheet_slicer import SlicerSettings, export_slices, slice_sheet


class ScrollablePanelMixin:
    def _build_scrollable_container(self, parent: ttk.Frame, content_builder):
        canvas = tk.Canvas(parent, highlightthickness=0, borderwidth=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        container = ttk.Frame(canvas)

        window_id = canvas.create_window((0, 0), window=container, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        container.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(window_id, width=event.width),
        )

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        content_builder(container)
        return canvas, container


class ConverterTab(ttk.Frame, ScrollablePanelMixin):
    def __init__(self, master: ttk.Notebook, on_sprite_ready) -> None:
        super().__init__(master)
        self.on_sprite_ready = on_sprite_ready

        self.processor = SpriteProcessor()
        self.source_image: Image.Image | None = None
        self.result_image: Image.Image | None = None
        self.source_path: Path | None = None
        self.last_export_path: Path | None = None
        self.source_photo: ImageTk.PhotoImage | None = None
        self.result_photo: ImageTk.PhotoImage | None = None
        self._process_job: str | None = None

        self._create_variables()
        self._restore_variables()
        self._build_ui()
        self._apply_preset(process=False)

    def _create_variables(self) -> None:
        self.preset_var = tk.StringVar(value="Fighting Game")
        self.frame_preset_var = tk.StringVar(value="256 × 256")
        self.bg_mode_var = tk.StringVar(value="Corner Color")
        self.tolerance_var = tk.IntVar(value=DEFAULT_BG_TOLERANCE)

        self.alpha_threshold_var = tk.IntVar(value=8)
        self.edge_cut_var = tk.IntVar(value=0)
        self.edge_feather_var = tk.DoubleVar(value=0.0)

        self.cell_width_var = tk.IntVar(value=DEFAULT_CELL_WIDTH)
        self.cell_height_var = tk.IntVar(value=DEFAULT_CELL_HEIGHT)
        self.margin_var = tk.IntVar(value=DEFAULT_MARGIN)

        self.pixel_size_var = tk.IntVar(value=DEFAULT_PIXEL_SIZE)
        self.palette_var = tk.IntVar(value=DEFAULT_PALETTE_COLORS)
        self.outline_var = tk.IntVar(value=DEFAULT_OUTLINE_WIDTH)
        self.scale_var = tk.IntVar(value=100)
        self.offset_x_var = tk.IntVar(value=0)
        self.offset_y_var = tk.IntVar(value=0)

        self.fit_mode_var = tk.StringVar(value="Grounded")
        self.flip_var = tk.BooleanVar(value=False)
        self.show_guides_var = tk.BooleanVar(value=True)
        self.export_json_var = tk.BooleanVar(value=True)
        self.size_pack_var = tk.StringVar(value="Pygame Standard")
        self.status_var = tk.StringVar(value="Load an image to begin.")

    def _restore_variables(self) -> None:
        data = load_settings()
        mapping = {
            "preset": self.preset_var,
            "frame_preset": self.frame_preset_var,
            "background_mode": self.bg_mode_var,
            "tolerance": self.tolerance_var,
            "alpha_threshold": self.alpha_threshold_var,
            "edge_cut": self.edge_cut_var,
            "edge_feather": self.edge_feather_var,
            "cell_width": self.cell_width_var,
            "cell_height": self.cell_height_var,
            "margin": self.margin_var,
            "pixel_size": self.pixel_size_var,
            "palette": self.palette_var,
            "outline": self.outline_var,
            "scale": self.scale_var,
            "offset_x": self.offset_x_var,
            "offset_y": self.offset_y_var,
            "fit_mode": self.fit_mode_var,
            "flip": self.flip_var,
            "show_guides": self.show_guides_var,
            "export_json": self.export_json_var,
            "size_pack": self.size_pack_var,
        }
        for key, variable in mapping.items():
            if key in data:
                variable.set(data[key])

    def saved_variable_data(self) -> dict[str, object]:
        return {
            "preset": self.preset_var.get(),
            "frame_preset": self.frame_preset_var.get(),
            "background_mode": self.bg_mode_var.get(),
            "tolerance": self.tolerance_var.get(),
            "alpha_threshold": self.alpha_threshold_var.get(),
            "edge_cut": self.edge_cut_var.get(),
            "edge_feather": self.edge_feather_var.get(),
            "cell_width": self.cell_width_var.get(),
            "cell_height": self.cell_height_var.get(),
            "margin": self.margin_var.get(),
            "pixel_size": self.pixel_size_var.get(),
            "palette": self.palette_var.get(),
            "outline": self.outline_var.get(),
            "scale": self.scale_var.get(),
            "offset_x": self.offset_x_var.get(),
            "offset_y": self.offset_y_var.get(),
            "fit_mode": self.fit_mode_var.get(),
            "flip": self.flip_var.get(),
            "show_guides": self.show_guides_var.get(),
            "export_json": self.export_json_var.get(),
            "size_pack": self.size_pack_var.get(),
        }

    def _build_ui(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        controls_holder = ttk.Frame(self, width=360)
        controls_holder.grid(row=0, column=0, sticky="nsw", padx=(12, 8), pady=12)
        controls_holder.grid_propagate(False)

        preview_holder = ttk.Frame(self)
        preview_holder.grid(row=0, column=1, sticky="nsew", padx=(8, 12), pady=12)
        preview_holder.rowconfigure(1, weight=1)
        preview_holder.columnconfigure(0, weight=1)

        self._build_scrollable_container(controls_holder, self._build_controls)
        self._build_preview_area(preview_holder)

        ttk.Label(
            self,
            textvariable=self.status_var,
            relief="sunken",
            anchor="w",
            padding=6,
        ).grid(row=1, column=0, columnspan=2, sticky="ew")

    def _build_controls(self, parent: ttk.Frame) -> None:
        ttk.Button(parent, text="1. Load Image", command=self._load_image).pack(fill="x", pady=(0, 10))
        self._section(parent, "Style")
        self._combo(parent, self.preset_var, list(PRESETS), self._preset_changed)
        self._slider(parent, "Pixel Size", self.pixel_size_var, 1, 10)
        self._slider(parent, "Palette Colors", self.palette_var, 8, 256)
        self._slider(parent, "Outline Width", self.outline_var, 0, 4)

        self._section(parent, "Background Removal")
        self._combo(parent, self.bg_mode_var,
                    ["Keep Background", "Corner Color", "White", "Black", "AI (rembg)"],
                    self._schedule_process)
        self._slider(parent, "Tolerance", self.tolerance_var, 0, 100)

        self._section(parent, "Edge Refinement")
        self._slider(parent, "Alpha Threshold", self.alpha_threshold_var, 0, 80)
        self._slider(parent, "Halo Cut", self.edge_cut_var, 0, 4)
        self._slider(parent, "Edge Feather", self.edge_feather_var, 0, 5, resolution=0.5)

        self._section(parent, "Pygame Frame")
        self._combo(parent, self.frame_preset_var, list(FRAME_PRESETS), self._frame_preset_changed)

        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(5, 4))
        self._entry_group(row, "Width", self.cell_width_var)
        self._entry_group(row, "Height", self.cell_height_var)
        self._entry_group(row, "Margin", self.margin_var)

        self._combo(parent, self.fit_mode_var, ["Grounded", "Centered"], self._schedule_process)
        self._slider(parent, "Sprite Scale %", self.scale_var, 50, 150)

        row2 = ttk.Frame(parent)
        row2.pack(fill="x", pady=(3, 7))
        self._entry_group(row2, "Offset X", self.offset_x_var)
        self._entry_group(row2, "Offset Y", self.offset_y_var)

        ttk.Checkbutton(parent, text="Face left", variable=self.flip_var, command=self._schedule_process).pack(anchor="w", pady=2)
        ttk.Checkbutton(parent, text="Show preview guides", variable=self.show_guides_var, command=self._render_result).pack(anchor="w", pady=2)
        ttk.Checkbutton(parent, text="Export metadata JSON", variable=self.export_json_var).pack(anchor="w", pady=(2, 8))

        ttk.Button(parent, text="2. Reprocess", command=self._process_image).pack(fill="x", pady=(3, 6))
        ttk.Button(parent, text="3. Export Current Sprite", command=self._export_current).pack(fill="x", pady=(0, 10))

        self._section(parent, "Production Tools")
        self._combo(parent, self.size_pack_var, list(SIZE_PACKS), lambda: None)
        ttk.Button(parent, text="Export Multi-Size Pack", command=self._export_size_pack).pack(fill="x", pady=(4, 6))
        ttk.Button(parent, text="Send Current Sprite To Builder", command=self._send_to_builder).pack(fill="x", pady=(0, 6))
        ttk.Button(parent, text="Test Current Sprite in Pygame", command=self._test_in_pygame).pack(fill="x", pady=(0, 6))
        ttk.Button(parent, text="Open Last Export Folder", command=self._open_export_folder).pack(fill="x", pady=(0, 12))

    def _build_preview_area(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        backend_ready = (
            importlib.util.find_spec("rembg") is not None
            and importlib.util.find_spec("onnxruntime") is not None
        )
        ttk.Label(header, text="CONVERTER", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="AI BACKEND READY" if backend_ready else "AI BACKEND NOT INSTALLED",
            foreground="#19743c" if backend_ready else "#a02a2a",
        ).grid(row=0, column=1, sticky="e")

        paned = ttk.Panedwindow(parent, orient="horizontal")
        paned.grid(row=1, column=0, sticky="nsew")

        source_frame = ttk.Frame(paned)
        result_frame = ttk.Frame(paned)
        paned.add(source_frame, weight=1)
        paned.add(result_frame, weight=1)

        ttk.Label(source_frame, text="SOURCE IMAGE", font=("Arial", 11, "bold")).pack(anchor="w", pady=(0, 5))
        self.source_canvas = tk.Canvas(source_frame, background="#202229", highlightthickness=0)
        self.source_canvas.pack(fill="both", expand=True, padx=(0, 5))

        top = ttk.Frame(result_frame)
        top.pack(fill="x", pady=(0, 5))
        ttk.Label(top, text="PYGAME SPRITE", font=("Arial", 11, "bold")).pack(side="left")
        self.file_label = ttk.Label(top, text="No image loaded")
        self.file_label.pack(side="right")

        self.result_canvas = tk.Canvas(result_frame, background="#202229", highlightthickness=0)
        self.result_canvas.pack(fill="both", expand=True, padx=(5, 0))

        self.source_canvas.bind("<Configure>", lambda _event: self._render_source())
        self.result_canvas.bind("<Configure>", lambda _event: self._render_result())

        ttk.Label(
            parent,
            text="Use Halo Cut to remove bright edge contamination. Keep Edge Feather low for sharper pixel-art output.",
            wraplength=900,
        ).grid(row=2, column=0, sticky="ew", pady=(8, 0))

    @staticmethod
    def _section(parent: ttk.Frame, text: str) -> None:
        ttk.Separator(parent).pack(fill="x", pady=(8, 7))
        ttk.Label(parent, text=text, font=("Arial", 11, "bold")).pack(anchor="w")

    def _combo(self, parent: ttk.Frame, variable: tk.Variable, values: list[str], callback) -> None:
        widget = ttk.Combobox(parent, textvariable=variable, values=values, state="readonly")
        widget.pack(fill="x", pady=(4, 5))
        widget.bind("<<ComboboxSelected>>", lambda _event: callback())

    def _slider(self, parent: ttk.Frame, label: str, variable: tk.Variable, minimum: float, maximum: float, *, resolution: float = 1) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=16).pack(side="left")
        ttk.Label(row, textvariable=variable, width=5, anchor="e").pack(side="right")
        scale = ttk.Scale(row, from_=minimum, to=maximum, orient="horizontal",
                          command=lambda value: self._slider_changed(variable, value, resolution))
        scale.set(float(variable.get()))
        scale.pack(side="left", fill="x", expand=True)

    def _slider_changed(self, variable: tk.Variable, value: str, resolution: float) -> None:
        number = round(float(value) / resolution) * resolution
        if resolution >= 1:
            number = int(number)
        variable.set(number)
        self._schedule_process()

    def _entry_group(self, parent: ttk.Frame, label: str, variable: tk.Variable) -> None:
        group = ttk.Frame(parent)
        group.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ttk.Label(group, text=label).pack(anchor="w")
        entry = ttk.Entry(group, textvariable=variable, width=7)
        entry.pack(fill="x")
        entry.bind("<Return>", lambda _event: self._process_image())
        entry.bind("<FocusOut>", lambda _event: self._schedule_process())

    def _preset_changed(self) -> None:
        self._apply_preset(process=True)

    def _apply_preset(self, *, process: bool) -> None:
        preset_name = self.preset_var.get()
        if preset_name not in PRESETS:
            self.preset_var.set("Fighting Game")
            preset_name = "Fighting Game"
        preset = PRESETS[preset_name]
        self.pixel_size_var.set(int(preset["pixel_size"]))
        self.palette_var.set(int(preset["palette_colors"]))
        self.outline_var.set(int(preset["outline_width"]))
        if process:
            self._schedule_process()

    def _frame_preset_changed(self) -> None:
        selected = FRAME_PRESETS.get(self.frame_preset_var.get())
        if selected is not None:
            self.cell_width_var.set(selected[0])
            self.cell_height_var.set(selected[1])
        self._schedule_process()

    def _load_image(self) -> None:
        selected = filedialog.askopenfilename(title="Choose source image", filetypes=SUPPORTED_INPUT_TYPES)
        if not selected:
            return
        try:
            image = Image.open(selected)
            image.load()
            self.source_image = image.convert("RGBA")
            self.source_path = Path(selected)
            self.file_label.config(text=self.source_path.name)
            self.status_var.set(f"Loaded {self.source_path.name}")
            self._render_source()
            self._process_image()
        except Exception as exc:
            messagebox.showerror("Could not load image", str(exc))

    def _settings(self) -> SpriteSettings:
        preset = PRESETS[self.preset_var.get()]
        return SpriteSettings(
            cell_width=int(self.cell_width_var.get()),
            cell_height=int(self.cell_height_var.get()),
            margin=int(self.margin_var.get()),
            background_mode=self.bg_mode_var.get(),  # type: ignore[arg-type]
            background_tolerance=int(self.tolerance_var.get()),
            alpha_threshold=int(self.alpha_threshold_var.get()),
            edge_cut=int(self.edge_cut_var.get()),
            edge_feather=float(self.edge_feather_var.get()),
            pixel_size=int(self.pixel_size_var.get()),
            palette_colors=int(self.palette_var.get()),
            contrast=float(preset["contrast"]),
            saturation=float(preset["saturation"]),
            sharpness=float(preset["sharpness"]),
            outline_width=int(self.outline_var.get()),
            flip_horizontal=bool(self.flip_var.get()),
            scale_percent=int(self.scale_var.get()),
            offset_x=int(self.offset_x_var.get()),
            offset_y=int(self.offset_y_var.get()),
            fit_mode=self.fit_mode_var.get(),  # type: ignore[arg-type]
        )

    def _schedule_process(self) -> None:
        if self.source_image is None:
            return
        if self._process_job is not None:
            self.after_cancel(self._process_job)
        self._process_job = self.after(150, self._process_image)

    def _process_image(self) -> None:
        self._process_job = None
        if self.source_image is None:
            return
        self.status_var.set("Processing sprite...")
        self.update_idletasks()
        try:
            self.result_image = self.processor.process(self.source_image, self._settings())
            self.status_var.set(f"Ready — {self.result_image.width}×{self.result_image.height} transparent sprite")
            self._render_result()
        except Exception as exc:
            self.result_image = None
            self._draw_empty(self.result_canvas, "SPRITE PREVIEW")
            self.status_var.set(f"Processing error: {exc}")
            messagebox.showerror("Processing error", str(exc))

    def _render_source(self) -> None:
        if self.source_image is None:
            self._draw_empty(self.source_canvas, "LOAD SOURCE IMAGE")
            return
        preview = self._fit_preview(self.source_image, self.source_canvas)
        self.source_photo = ImageTk.PhotoImage(preview)
        self._place_canvas_image(self.source_canvas, self.source_photo, preview.size)

    def _render_result(self) -> None:
        if self.result_image is None:
            self._draw_empty(self.result_canvas, "SPRITE PREVIEW")
            return
        composite = self._checkerboard(self.result_image.size)
        composite.alpha_composite(self.result_image)

        if self.show_guides_var.get():
            draw = ImageDraw.Draw(composite)
            width, height = composite.size
            baseline = height - int(self.margin_var.get())
            draw.rectangle((0, 0, width - 1, height - 1), outline=(45, 150, 230, 255), width=max(1, width // 256))
            if self.fit_mode_var.get() == "Grounded":
                draw.line((0, baseline, width, baseline), fill=(235, 75, 75, 255), width=max(1, width // 256))

        preview = self._fit_preview(composite, self.result_canvas)
        self.result_photo = ImageTk.PhotoImage(preview)
        self._place_canvas_image(self.result_canvas, self.result_photo, preview.size)

    def _fit_preview(self, image: Image.Image, canvas: tk.Canvas) -> Image.Image:
        canvas_width = max(220, canvas.winfo_width())
        canvas_height = max(220, canvas.winfo_height())
        max_width = max(100, canvas_width - 45)
        max_height = max(100, canvas_height - 45)
        ratio = min(max_width / image.width, max_height / image.height)
        size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
        return image.resize(size, Image.Resampling.NEAREST)

    @staticmethod
    def _place_canvas_image(canvas: tk.Canvas, photo: ImageTk.PhotoImage, size: tuple[int, int]) -> None:
        width = max(220, canvas.winfo_width())
        height = max(220, canvas.winfo_height())
        canvas.delete("all")
        canvas.create_image(width // 2, height // 2, image=photo, anchor="center")
        canvas.create_rectangle((width - size[0]) // 2, (height - size[1]) // 2, (width + size[0]) // 2, (height + size[1]) // 2, outline="#969aa6")

    @staticmethod
    def _draw_empty(canvas: tk.Canvas, text: str) -> None:
        width = max(220, canvas.winfo_width())
        height = max(220, canvas.winfo_height())
        canvas.delete("all")
        canvas.create_text(width // 2, height // 2, text=text, fill="#d9dbe2", font=("Arial", 19, "bold"))

    @staticmethod
    def _checkerboard(size: tuple[int, int], block: int = 16) -> Image.Image:
        image = Image.new("RGBA", size, (225, 225, 225, 255))
        draw = ImageDraw.Draw(image)
        for y in range(0, size[1], block):
            for x in range(0, size[0], block):
                if (x // block + y // block) % 2:
                    draw.rectangle((x, y, x + block - 1, y + block - 1), fill=(190, 190, 190, 255))
        return image

    def _export_current(self) -> None:
        if self.result_image is None or self.source_path is None:
            messagebox.showinfo("Nothing to export", "Load and process an image first.")
            return
        selected = filedialog.asksaveasfilename(
            title="Export Pygame sprite",
            defaultextension=".png",
            initialfile=f"{self.source_path.stem}_sprite.png",
            filetypes=[("PNG", "*.png")],
        )
        if not selected:
            return
        try:
            path = Path(selected)
            if path.suffix.lower() != ".png":
                path = path.with_suffix(".png")
            self.result_image.save(path, "PNG")
            if self.export_json_var.get():
                json_path = path.with_suffix(".json")
                json_path.write_text(
                    f'{{\n  "frame_width": {self.result_image.width},\n  "frame_height": {self.result_image.height},\n  "transparent": true\n}}\n',
                    encoding="utf-8",
                )
            self.last_export_path = path
            self.status_var.set(f"Exported {path.name}")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    def _export_size_pack(self) -> None:
        if self.source_image is None or self.source_path is None:
            messagebox.showinfo("Nothing to export", "Load and process an image first.")
            return
        destination = filedialog.askdirectory(title="Choose size-pack export folder")
        if not destination:
            return
        sizes = SIZE_PACKS[self.size_pack_var.get()]
        base = self._settings()
        created = []
        try:
            for size in sizes:
                margin = max(2, round(size * base.margin / max(1, base.cell_height)))
                sized = replace(base, cell_width=size, cell_height=size, margin=min(margin, size // 3))
                image = self.processor.process(self.source_image, sized)
                png_path = Path(destination) / f"{self.source_path.stem}_sprite_{size}.png"
                image.save(png_path, "PNG")
                created.append(png_path)
            self.last_export_path = created[-1]
            self.status_var.set(f"Exported {len(created)} production sprite sizes")
            messagebox.showinfo("Size pack complete", "\n".join(path.name for path in created))
        except Exception as exc:
            messagebox.showerror("Size-pack export failed", str(exc))

    def _send_to_builder(self) -> None:
        if self.result_image is None or self.source_path is None:
            messagebox.showinfo("Nothing to send", "Load and process an image first.")
            return
        self.on_sprite_ready(self.result_image.copy(), self.source_path.name)
        self.status_var.set("Sent current sprite to Animation Builder")

    def _test_in_pygame(self) -> None:
        if self.result_image is None:
            messagebox.showinfo("Nothing to test", "Load and process an image first.")
            return
        try:
            preview_path = Path(tempfile.gettempdir()) / "2d_elite_current_sprite.png"
            self.result_image.save(preview_path, "PNG")
            tester = Path(__file__).with_name("test_player.py")
            subprocess.Popen([sys.executable, str(tester), str(preview_path)], cwd=str(tester.parent))
            self.status_var.set("Opened current sprite in Pygame test room")
        except Exception as exc:
            messagebox.showerror("Pygame test failed", str(exc))

    def _open_export_folder(self) -> None:
        if self.last_export_path is None:
            messagebox.showinfo("No export yet", "Export a sprite or size pack first.")
            return
        folder = self.last_export_path.parent
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            elif sys.platform.startswith("win"):
                subprocess.Popen(["explorer", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as exc:
            messagebox.showerror("Could not open folder", str(exc))


class BuilderTab(ttk.Frame, ScrollablePanelMixin):
    def __init__(self, master: ttk.Notebook) -> None:
        super().__init__(master)
        self.project = AnimationProject()
        self.preview_photo: ImageTk.PhotoImage | None = None
        self.preview_job: str | None = None
        self.preview_index = 0

        self.animation_name_var = tk.StringVar(value="")
        self.fps_var = tk.IntVar(value=8)
        self.loop_var = tk.BooleanVar(value=True)
        self.expected_frames_var = tk.IntVar(value=0)
        self.frame_preset_var = tk.StringVar(value="256 × 256")
        self.frame_width_var = tk.IntVar(value=256)
        self.frame_height_var = tk.IntVar(value=256)
        self.playback_scale_var = tk.IntVar(value=2)
        self.status_var = tk.StringVar(value="Create or import an animation to begin.")
        self.project_name_var = tk.StringVar(value="character")

        self._build_ui()
        self._build_default_library(initial=True)

    def _build_ui(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left_holder = ttk.Frame(self, width=400)
        left_holder.grid(row=0, column=0, sticky="nsew", padx=(12, 8), pady=12)
        left_holder.grid_propagate(False)

        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 12), pady=12)
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        self._build_scrollable_container(left_holder, self._build_left)
        self._build_right(right)

        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=6).grid(row=1, column=0, columnspan=2, sticky="ew")

    def _build_left(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="ANIMATION PACK BUILDER", font=("Arial", 12, "bold")).pack(anchor="w")
        ttk.Label(parent, text="Use imported frames, sliced sheets, or converted sprites to build FoxForge-ready packs.").pack(anchor="w", pady=(0, 8))

        top = ttk.Frame(parent)
        top.pack(fill="x")
        ttk.Label(top, text="Project Name").pack(anchor="w")
        ttk.Entry(top, textvariable=self.project_name_var).pack(fill="x", pady=(2, 8))

        clip_buttons = ttk.Frame(parent)
        clip_buttons.pack(fill="x", pady=(0, 8))
        ttk.Button(clip_buttons, text="Add Animation", command=self._add_animation).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(clip_buttons, text="Delete", command=self._delete_animation).pack(side="left", fill="x", expand=True)

        ttk.Label(parent, text="Animations").pack(anchor="w")
        self.animation_list = tk.Listbox(parent, exportselection=False, height=8)
        self.animation_list.pack(fill="x", pady=(2, 8))
        self.animation_list.bind("<<ListboxSelect>>", lambda _e: self._on_select_animation())

        ttk.Button(parent, text="Build Standard Animation Library", command=self._build_default_library).pack(fill="x", pady=(0, 8))
        ttk.Button(parent, text="Auto Import Frames By Prefix", command=self._auto_import_by_prefix).pack(fill="x", pady=(0, 8))

        form = ttk.Frame(parent)
        form.pack(fill="x")
        ttk.Label(form, text="Animation Name").grid(row=0, column=0, sticky="w")
        name_entry = ttk.Entry(form, textvariable=self.animation_name_var)
        name_entry.grid(row=1, column=0, sticky="ew", pady=(2, 6))
        name_entry.bind("<KeyRelease>", lambda _e: self._update_current_animation())
        ttk.Label(form, text="FPS").grid(row=2, column=0, sticky="w")
        ttk.Spinbox(form, from_=1, to=60, textvariable=self.fps_var, command=self._update_current_animation).grid(row=3, column=0, sticky="ew", pady=(2, 6))
        ttk.Checkbutton(form, text="Loop", variable=self.loop_var, command=self._update_current_animation).grid(row=4, column=0, sticky="w")
        ttk.Label(form, text="Expected Frame Count").grid(row=5, column=0, sticky="w")
        ttk.Spinbox(form, from_=0, to=60, textvariable=self.expected_frames_var, command=self._update_current_animation).grid(row=6, column=0, sticky="ew", pady=(2, 6))
        ttk.Label(form, text="Frame Preset").grid(row=7, column=0, sticky="w")
        preset_box = ttk.Combobox(form, textvariable=self.frame_preset_var, values=list(FRAME_PRESETS), state="readonly")
        preset_box.grid(row=8, column=0, sticky="ew", pady=(2, 6))
        preset_box.bind("<<ComboboxSelected>>", lambda _e: self._apply_frame_preset())
        form.columnconfigure(0, weight=1)

        size_row = ttk.Frame(parent)
        size_row.pack(fill="x", pady=(0, 6))
        ttk.Label(size_row, text="W").pack(side="left")
        w_entry = ttk.Entry(size_row, textvariable=self.frame_width_var, width=6)
        w_entry.pack(side="left", padx=(4, 10))
        ttk.Label(size_row, text="H").pack(side="left")
        h_entry = ttk.Entry(size_row, textvariable=self.frame_height_var, width=6)
        h_entry.pack(side="left", padx=(4, 0))
        for entry in (w_entry, h_entry):
            entry.bind("<Return>", lambda _e: self._update_current_animation())

        ttk.Separator(parent).pack(fill="x", pady=8)
        ttk.Label(parent, text="Frames", font=("Arial", 11, "bold")).pack(anchor="w")
        frame_buttons_top = ttk.Frame(parent)
        frame_buttons_top.pack(fill="x", pady=(4, 4))
        ttk.Button(frame_buttons_top, text="Import Frames", command=self._import_frames).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(frame_buttons_top, text="Import Folder", command=self._import_folder).pack(side="left", fill="x", expand=True)

        frame_buttons_mid = ttk.Frame(parent)
        frame_buttons_mid.pack(fill="x", pady=(0, 4))
        ttk.Button(frame_buttons_mid, text="Add Converted Sprite", command=self._use_current_converted_sprite).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(frame_buttons_mid, text="Remove Frame", command=self._remove_frame).pack(side="left", fill="x", expand=True)

        frame_buttons_bottom = ttk.Frame(parent)
        frame_buttons_bottom.pack(fill="x", pady=(0, 8))
        ttk.Button(frame_buttons_bottom, text="Move Up", command=self._move_frame_up).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(frame_buttons_bottom, text="Move Down", command=self._move_frame_down).pack(side="left", fill="x", expand=True)

        self.frame_list = tk.Listbox(parent, exportselection=False, height=8)
        self.frame_list.pack(fill="x")
        self.frame_list.bind("<<ListboxSelect>>", lambda _e: self._render_preview())

        ttk.Separator(parent).pack(fill="x", pady=8)
        ttk.Button(parent, text="Export Current Animation", command=self._export_current_animation).pack(fill="x", pady=(0, 6))
        ttk.Button(parent, text="Export Project Pack", command=self._export_project_pack).pack(fill="x")

    def _build_right(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        ttk.Label(top, text="LIVE PREVIEW", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")

        scale_row = ttk.Frame(top)
        scale_row.grid(row=0, column=1, sticky="e")
        ttk.Label(scale_row, text="Preview Scale").pack(side="left")
        scale = ttk.Scale(scale_row, from_=1, to=6, orient="horizontal",
                          command=lambda value: self._set_playback_scale(value))
        scale.set(self.playback_scale_var.get())
        scale.pack(side="left", padx=(8, 0))

        self.preview_canvas = tk.Canvas(parent, background="#202229", highlightthickness=0)
        self.preview_canvas.grid(row=1, column=0, sticky="nsew", pady=(6, 8))
        self.preview_canvas.bind("<Configure>", lambda _e: self._render_preview())

        bottom = ttk.Frame(parent)
        bottom.grid(row=2, column=0, sticky="ew")
        ttk.Button(bottom, text="Play / Restart", command=self._restart_preview).pack(side="left")
        ttk.Button(bottom, text="Stop", command=self._stop_preview).pack(side="left", padx=(8, 0))
        ttk.Button(bottom, text="Export Current Animation", command=self._export_current_animation).pack(side="right")

    def _build_default_library(self, initial: bool = False) -> None:
        if self.project.clips and not initial:
            answer = messagebox.askyesno(
                "Add missing defaults?",
                "Build the standard animation library? Existing animations stay in place and missing defaults are added."
            )
            if not answer:
                return
        existing = {clip.name for clip in self.project.clips}
        for name, meta in DEFAULT_ANIMATION_LIBRARY.items():
            if name not in existing:
                self.project.add_clip(
                    AnimationClip(
                        name=name,
                        fps=meta["fps"],
                        loop=meta["loop"],
                        expected_frames=meta["frame_count"],
                        frame_width=256,
                        frame_height=256,
                    )
                )
        self._refresh_animation_list()
        if self.animation_list.size() and not self.animation_list.curselection():
            self.animation_list.selection_set(0)
            self._on_select_animation()
        self.status_var.set("Standard animation library is ready.")

    def current_clip(self) -> AnimationClip | None:
        selection = self.animation_list.curselection()
        if not selection:
            return None
        return self.project.clips[selection[0]]

    def _refresh_animation_list(self) -> None:
        selected_name = self.current_clip().name if self.current_clip() else None
        self.animation_list.delete(0, tk.END)
        selected_index = None
        for i, clip in enumerate(self.project.clips):
            suffix = f" ({clip.frame_count}/{clip.expected_frames})" if clip.expected_frames else f" ({clip.frame_count})"
            self.animation_list.insert(tk.END, clip.name + suffix)
            if clip.name == selected_name:
                selected_index = i
        if selected_index is not None:
            self.animation_list.selection_set(selected_index)

    def _refresh_frame_list(self) -> None:
        self.frame_list.delete(0, tk.END)
        clip = self.current_clip()
        if not clip:
            return
        for index, frame in enumerate(clip.frames):
            self.frame_list.insert(tk.END, f"{index + 1:02d}. {frame.source_name}")

    def _on_select_animation(self) -> None:
        clip = self.current_clip()
        if not clip:
            return
        self.animation_name_var.set(clip.name)
        self.fps_var.set(clip.fps)
        self.loop_var.set(clip.loop)
        self.expected_frames_var.set(clip.expected_frames)
        self.frame_width_var.set(clip.frame_width)
        self.frame_height_var.set(clip.frame_height)
        self.frame_preset_var.set(self._preset_name_for_size(clip.frame_width, clip.frame_height))
        self._refresh_frame_list()
        self._restart_preview()

    def _preset_name_for_size(self, width: int, height: int) -> str:
        for name, size in FRAME_PRESETS.items():
            if size == (width, height):
                return name
        return "Custom"

    def _update_current_animation(self) -> None:
        clip = self.current_clip()
        if not clip:
            return
        old_name = clip.name
        new_name = self.animation_name_var.get().strip() or clip.name
        if new_name != old_name and self.project.get_clip(new_name) is not None:
            new_name = old_name
            self.animation_name_var.set(old_name)
        clip.name = new_name
        clip.fps = max(1, int(self.fps_var.get()))
        clip.loop = bool(self.loop_var.get())
        clip.expected_frames = max(0, int(self.expected_frames_var.get()))
        clip.frame_width = max(16, int(self.frame_width_var.get()))
        clip.frame_height = max(16, int(self.frame_height_var.get()))
        self._refresh_animation_list()
        index = self.project.clips.index(clip)
        self.animation_list.selection_clear(0, tk.END)
        self.animation_list.selection_set(index)
        self.status_var.set(f"Updated animation: {clip.name}")
        self._render_preview()

    def _apply_frame_preset(self) -> None:
        selected = FRAME_PRESETS.get(self.frame_preset_var.get())
        if selected is not None:
            self.frame_width_var.set(selected[0])
            self.frame_height_var.set(selected[1])
        self._update_current_animation()

    def _add_animation(self) -> None:
        name = simpledialog.askstring("Add animation", "Animation name:", parent=self)
        if not name:
            return
        name = name.strip()
        if not name:
            return
        if self.project.get_clip(name) is not None:
            messagebox.showinfo("Already exists", f"The animation '{name}' already exists.")
            return
        clip = AnimationClip(name=name, fps=8, loop=True, expected_frames=0, frame_width=256, frame_height=256)
        self.project.add_clip(clip)
        self._refresh_animation_list()
        index = len(self.project.clips) - 1
        self.animation_list.selection_clear(0, tk.END)
        self.animation_list.selection_set(index)
        self._on_select_animation()
        self.status_var.set(f"Created animation: {name}")

    def _delete_animation(self) -> None:
        selection = self.animation_list.curselection()
        if not selection:
            return
        clip = self.project.clips[selection[0]]
        if not messagebox.askyesno("Delete animation", f"Delete animation '{clip.name}'?"):
            return
        self.project.remove_clip(selection[0])
        self._refresh_animation_list()
        self.frame_list.delete(0, tk.END)
        self._render_preview()
        self.status_var.set(f"Deleted animation: {clip.name}")

    def receive_converted_sprite(self, image: Image.Image, source_name: str) -> None:
        clip = self.current_clip()
        if clip is None:
            clip = self.project.get_or_create_clip("idle", frame_width=image.width, frame_height=image.height)
            self._refresh_animation_list()
            idx = self.project.clips.index(clip)
            self.animation_list.selection_clear(0, tk.END)
            self.animation_list.selection_set(idx)
        clip.frame_width = image.width
        clip.frame_height = image.height
        clip.add_frame(image, source_name)
        self._refresh_animation_list()
        self._refresh_frame_list()
        self.frame_list.selection_clear(0, tk.END)
        self.frame_list.selection_set(tk.END)
        self.status_var.set(f"Added converted sprite to animation: {clip.name}")
        self._restart_preview()

    def receive_sliced_frames(
        self,
        frames: list[Image.Image],
        *,
        animation_name: str,
        source_stem: str,
        fps: int = 8,
        loop: bool = True,
    ) -> None:
        if not frames:
            return
        first = frames[0]
        clip = self.project.get_or_create_clip(
            animation_name,
            frame_width=first.width,
            frame_height=first.height,
            fps=fps,
            loop=loop,
        )
        clip.frame_width = max(clip.frame_width, first.width)
        clip.frame_height = max(clip.frame_height, first.height)
        for index, frame in enumerate(frames, start=1):
            clip.add_frame(frame, f"{source_stem}_{index:02d}.png")
        self._refresh_animation_list()
        idx = self.project.clips.index(clip)
        self.animation_list.selection_clear(0, tk.END)
        self.animation_list.selection_set(idx)
        self._on_select_animation()
        self.status_var.set(f"Added {len(frames)} sliced frames to animation: {clip.name}")

    def _use_current_converted_sprite(self) -> None:
        self.event_generate("<<RequestConvertedSprite>>")

    def _import_frames(self) -> None:
        clip = self.current_clip()
        if clip is None:
            messagebox.showinfo("Select animation", "Select or create an animation first.")
            return
        paths = filedialog.askopenfilenames(title="Import frame images", filetypes=SUPPORTED_INPUT_TYPES)
        if not paths:
            return
        added = 0
        for path_str in paths:
            path = Path(path_str)
            try:
                image = Image.open(path).convert("RGBA")
            except Exception:
                continue
            clip.add_frame(image, path.name)
            added += 1
        clip.frame_width = max(16, int(self.frame_width_var.get()))
        clip.frame_height = max(16, int(self.frame_height_var.get()))
        self._refresh_animation_list()
        self._refresh_frame_list()
        self.status_var.set(f"Imported {added} frames into {clip.name}")
        self._restart_preview()

    def _import_folder(self) -> None:
        clip = self.current_clip()
        if clip is None:
            messagebox.showinfo("Select animation", "Select or create an animation first.")
            return
        folder = filedialog.askdirectory(title="Choose folder of frames")
        if not folder:
            return
        paths = sorted(Path(folder).glob("*"))
        added = 0
        for path in paths:
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
                continue
            try:
                image = Image.open(path).convert("RGBA")
            except Exception:
                continue
            clip.add_frame(image, path.name)
            added += 1
        self._refresh_animation_list()
        self._refresh_frame_list()
        self.status_var.set(f"Imported {added} frames from folder into {clip.name}")
        self._restart_preview()

    def _auto_import_by_prefix(self) -> None:
        paths = filedialog.askopenfilenames(title="Choose frames to auto-group", filetypes=SUPPORTED_INPUT_TYPES)
        if not paths:
            return
        grouped: dict[str, list[Path]] = {}
        for item in paths:
            path = Path(item)
            name = infer_animation_name(path.name)
            grouped.setdefault(name, []).append(path)

        added_animations = 0
        added_frames = 0
        for name, path_list in grouped.items():
            path_list = sorted(path_list)
            first_image = Image.open(path_list[0]).convert("RGBA")
            clip = self.project.get_or_create_clip(
                name,
                frame_width=first_image.width,
                frame_height=first_image.height,
            )
            if clip.frame_count == 0:
                added_animations += 1
            for path in path_list:
                try:
                    image = Image.open(path).convert("RGBA")
                except Exception:
                    continue
                clip.add_frame(image, path.name)
                added_frames += 1
        self._refresh_animation_list()
        if self.project.clips:
            self.animation_list.selection_clear(0, tk.END)
            self.animation_list.selection_set(0)
            self._on_select_animation()
        self.status_var.set(f"Auto-organized {added_frames} frames across {len(grouped)} animation groups.")

    def _remove_frame(self) -> None:
        clip = self.current_clip()
        selection = self.frame_list.curselection()
        if clip is None or not selection:
            return
        clip.remove_frame(selection[0])
        self._refresh_animation_list()
        self._refresh_frame_list()
        self.status_var.set(f"Removed frame from {clip.name}")
        self._restart_preview()

    def _move_frame_up(self) -> None:
        clip = self.current_clip()
        selection = self.frame_list.curselection()
        if clip is None or not selection:
            return
        new_index = clip.move_up(selection[0])
        self._refresh_frame_list()
        self.frame_list.selection_set(new_index)
        self.status_var.set(f"Reordered frames in {clip.name}")
        self._restart_preview()

    def _move_frame_down(self) -> None:
        clip = self.current_clip()
        selection = self.frame_list.curselection()
        if clip is None or not selection:
            return
        new_index = clip.move_down(selection[0])
        self._refresh_frame_list()
        self.frame_list.selection_set(new_index)
        self.status_var.set(f"Reordered frames in {clip.name}")
        self._restart_preview()

    def _set_playback_scale(self, value: str) -> None:
        self.playback_scale_var.set(max(1, round(float(value))))
        self._render_preview()

    def _restart_preview(self) -> None:
        self.preview_index = 0
        self._schedule_preview()

    def _schedule_preview(self) -> None:
        self._stop_preview()
        clip = self.current_clip()
        if clip is None or not clip.frames:
            self._render_preview()
            return
        self._render_preview()
        delay = round(1000 / max(1, clip.fps))
        self.preview_job = self.after(delay, self._advance_preview)

    def _advance_preview(self) -> None:
        clip = self.current_clip()
        if clip is None or not clip.frames:
            return
        self.preview_index += 1
        if self.preview_index >= len(clip.frames):
            if clip.loop:
                self.preview_index = 0
            else:
                self.preview_index = len(clip.frames) - 1
                self._render_preview()
                self.preview_job = None
                return
        self._schedule_preview()

    def _stop_preview(self) -> None:
        if self.preview_job is not None:
            self.after_cancel(self.preview_job)
            self.preview_job = None

    def _render_preview(self) -> None:
        clip = self.current_clip()
        width = max(320, self.preview_canvas.winfo_width())
        height = max(320, self.preview_canvas.winfo_height())
        self.preview_canvas.delete("all")

        if clip is None or not clip.frames:
            self.preview_canvas.create_text(width // 2, height // 2, text="NO FRAMES", fill="#d9dbe2", font=("Arial", 20, "bold"))
            return

        current_index = 0
        if self.frame_list.curselection():
            current_index = self.frame_list.curselection()[0]
        if self.preview_job is not None:
            current_index = min(self.preview_index, len(clip.frames) - 1)

        frame = clip.frames[current_index].image.convert("RGBA")
        if frame.size != (clip.frame_width, clip.frame_height):
            frame = frame.resize((clip.frame_width, clip.frame_height), Image.Resampling.NEAREST)

        composite = self._checkerboard(frame.size)
        composite.alpha_composite(frame)

        draw = ImageDraw.Draw(composite)
        draw.rectangle((0, 0, composite.width - 1, composite.height - 1), outline=(45, 150, 230, 255), width=max(1, composite.width // 256))

        scaled = composite.resize(
            (max(1, composite.width * self.playback_scale_var.get()), max(1, composite.height * self.playback_scale_var.get())),
            Image.Resampling.NEAREST,
        )

        self.preview_photo = ImageTk.PhotoImage(scaled)
        self.preview_canvas.create_image(width // 2, height // 2, image=self.preview_photo, anchor="center")

        info = f"{clip.name}   frame {current_index + 1}/{len(clip.frames)}   {clip.fps} FPS   {'loop' if clip.loop else 'no loop'}"
        self.preview_canvas.create_text(14, 14, text=info, fill="#f0f2f7", anchor="nw", font=("Arial", 12, "bold"))

    @staticmethod
    def _checkerboard(size: tuple[int, int], block: int = 16) -> Image.Image:
        image = Image.new("RGBA", size, (225, 225, 225, 255))
        draw = ImageDraw.Draw(image)
        for y in range(0, size[1], block):
            for x in range(0, size[0], block):
                if (x // block + y // block) % 2:
                    draw.rectangle((x, y, x + block - 1, y + block - 1), fill=(190, 190, 190, 255))
        return image

    def _export_current_animation(self) -> None:
        clip = self.current_clip()
        if clip is None:
            messagebox.showinfo("No animation selected", "Select an animation first.")
            return
        if not clip.frames:
            messagebox.showinfo("No frames", "Import or add frames before exporting.")
            return
        self._update_current_animation()
        initial_name = f"{self.project_name_var.get().strip() or 'character'}_{clip.name}.png"
        selected = filedialog.asksaveasfilename(title="Export current animation", defaultextension=".png",
                                                initialfile=initial_name, filetypes=[("PNG", "*.png")])
        if not selected:
            return
        try:
            png_path = export_clip_png(clip, selected)
            export_clip_json(clip, png_path)
            self.status_var.set(f"Exported animation sheet: {png_path.name}")
            messagebox.showinfo("Export complete", f"Created:\n{png_path}\n{png_path.with_suffix('.json')}")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    def _export_project_pack(self) -> None:
        if not self.project.clips:
            messagebox.showinfo("No project data", "Create at least one animation first.")
            return
        destination = filedialog.askdirectory(title="Choose animation pack folder")
        if not destination:
            return
        self._update_current_animation()
        root = Path(destination) / f"{self.project_name_var.get().strip() or 'character'}_animation_pack"
        try:
            created = export_project_pack(self.project, root)
            self.status_var.set(f"Exported project pack with {len(self.project.clips)} animations")
            messagebox.showinfo("Animation pack complete", f"Created {len(created)} files in:\n{root}")
        except Exception as exc:
            messagebox.showerror("Project-pack export failed", str(exc))


class SlicerTab(ttk.Frame, ScrollablePanelMixin):
    def __init__(self, master: ttk.Notebook, send_to_builder) -> None:
        super().__init__(master)
        self.send_to_builder = send_to_builder

        self.sheet_image: Image.Image | None = None
        self.sheet_path: Path | None = None
        self.sheet_photo: ImageTk.PhotoImage | None = None
        self.frame_photo: ImageTk.PhotoImage | None = None
        self.frames: list[Image.Image] = []

        self.mode_var = tk.StringVar(value="Auto Horizontal Strip")
        self.frame_width_var = tk.IntVar(value=256)
        self.frame_height_var = tk.IntVar(value=256)
        self.columns_var = tk.IntVar(value=1)
        self.rows_var = tk.IntVar(value=1)
        self.start_x_var = tk.IntVar(value=0)
        self.start_y_var = tk.IntVar(value=0)
        self.gutter_x_var = tk.IntVar(value=0)
        self.gutter_y_var = tk.IntVar(value=0)
        self.tolerance_var = tk.IntVar(value=0)
        self.animation_name_var = tk.StringVar(value="idle")
        self.status_var = tk.StringVar(value="Load a sprite sheet to begin.")

        self._build_ui()

    def _build_ui(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        left_holder = ttk.Frame(self, width=370)
        left_holder.grid(row=0, column=0, sticky="nsew", padx=(12, 8), pady=12)
        left_holder.grid_propagate(False)

        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 12), pady=12)
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self._build_scrollable_container(left_holder, self._build_left)
        self._build_right(right)

        ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=6).grid(row=1, column=0, columnspan=2, sticky="ew")

    def _build_left(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="SPRITE-SHEET SLICER", font=("Arial", 12, "bold")).pack(anchor="w")
        ttk.Label(parent, text="Slice a sheet automatically or by fixed grid, then send the extracted frames into the builder.").pack(anchor="w", pady=(0, 8))

        ttk.Button(parent, text="1. Load Sprite Sheet", command=self._load_sheet).pack(fill="x", pady=(0, 10))

        ttk.Separator(parent).pack(fill="x", pady=(4, 8))
        ttk.Label(parent, text="Slicing Mode", font=("Arial", 11, "bold")).pack(anchor="w")
        mode_box = ttk.Combobox(
            parent,
            textvariable=self.mode_var,
            values=["Fixed Grid", "Auto Horizontal Strip", "Auto Transparent Grid"],
            state="readonly",
        )
        mode_box.pack(fill="x", pady=(4, 6))

        ttk.Label(parent, text="Animation Name").pack(anchor="w")
        ttk.Entry(parent, textvariable=self.animation_name_var).pack(fill="x", pady=(2, 8))

        self._spin_row(parent, "Frame Width", self.frame_width_var)
        self._spin_row(parent, "Frame Height", self.frame_height_var)
        self._spin_row(parent, "Columns", self.columns_var)
        self._spin_row(parent, "Rows", self.rows_var)
        self._spin_row(parent, "Start X", self.start_x_var)
        self._spin_row(parent, "Start Y", self.start_y_var)
        self._spin_row(parent, "Gutter X", self.gutter_x_var)
        self._spin_row(parent, "Gutter Y", self.gutter_y_var)
        self._spin_row(parent, "Tolerance", self.tolerance_var)

        ttk.Button(parent, text="2. Slice Sheet", command=self._slice_sheet).pack(fill="x", pady=(8, 4))
        ttk.Button(parent, text="3. Export Sliced Frames", command=self._export_slices).pack(fill="x", pady=(0, 8))

        ttk.Separator(parent).pack(fill="x", pady=8)
        ttk.Label(parent, text="Extracted Frames", font=("Arial", 11, "bold")).pack(anchor="w")
        self.frame_list = tk.Listbox(parent, exportselection=False, height=10)
        self.frame_list.pack(fill="x", pady=(4, 8))
        self.frame_list.bind("<<ListboxSelect>>", lambda _e: self._render_frame_preview())

        ttk.Button(parent, text="Send Selected Frame To Builder", command=self._send_selected).pack(fill="x", pady=(0, 4))
        ttk.Button(parent, text="Send All Frames To Builder", command=self._send_all).pack(fill="x", pady=(0, 4))
        ttk.Button(parent, text="Create Animation From Slices", command=self._create_animation_from_slices).pack(fill="x")

    def _build_right(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="SHEET PREVIEW", font=("Arial", 12, "bold")).grid(row=0, column=0, sticky="w")

        pane = ttk.Panedwindow(parent, orient="horizontal")
        pane.grid(row=1, column=0, sticky="nsew")

        left = ttk.Frame(pane)
        right = ttk.Frame(pane)
        pane.add(left, weight=2)
        pane.add(right, weight=1)

        self.sheet_canvas = tk.Canvas(left, background="#202229", highlightthickness=0)
        self.sheet_canvas.pack(fill="both", expand=True, padx=(0, 5))
        self.sheet_canvas.bind("<Configure>", lambda _e: self._render_sheet_preview())

        self.frame_canvas = tk.Canvas(right, background="#202229", highlightthickness=0)
        self.frame_canvas.pack(fill="both", expand=True, padx=(5, 0))
        self.frame_canvas.bind("<Configure>", lambda _e: self._render_frame_preview())

    def _spin_row(self, parent: ttk.Frame, label: str, variable: tk.Variable) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text=label, width=14).pack(side="left")
        ttk.Spinbox(row, from_=0, to=9999, textvariable=variable).pack(side="left", fill="x", expand=True)

    def _load_sheet(self) -> None:
        selected = filedialog.askopenfilename(title="Choose sprite sheet", filetypes=SUPPORTED_INPUT_TYPES)
        if not selected:
            return
        try:
            image = Image.open(selected).convert("RGBA")
            self.sheet_image = image
            self.sheet_path = Path(selected)
            self.status_var.set(f"Loaded sprite sheet: {self.sheet_path.name}")
            self._render_sheet_preview()
            self.frames = []
            self.frame_list.delete(0, tk.END)
            self._render_frame_preview()
        except Exception as exc:
            messagebox.showerror("Could not load sprite sheet", str(exc))

    def _settings(self) -> SlicerSettings:
        return SlicerSettings(
            mode=self.mode_var.get(),
            frame_width=max(1, int(self.frame_width_var.get())),
            frame_height=max(1, int(self.frame_height_var.get())),
            columns=max(1, int(self.columns_var.get())),
            rows=max(1, int(self.rows_var.get())),
            start_x=max(0, int(self.start_x_var.get())),
            start_y=max(0, int(self.start_y_var.get())),
            gutter_x=max(0, int(self.gutter_x_var.get())),
            gutter_y=max(0, int(self.gutter_y_var.get())),
            tolerance=max(0, int(self.tolerance_var.get())),
        )

    def _slice_sheet(self) -> None:
        if self.sheet_image is None:
            messagebox.showinfo("No sheet loaded", "Load a sprite sheet first.")
            return
        try:
            self.frames = slice_sheet(self.sheet_image, self._settings())
            self.frame_list.delete(0, tk.END)
            for index, frame in enumerate(self.frames, start=1):
                self.frame_list.insert(tk.END, f"{index:02d}. {frame.width}×{frame.height}")
            if self.frames:
                self.frame_list.selection_set(0)
            self._render_frame_preview()
            self.status_var.set(f"Sliced {len(self.frames)} frame(s).")
        except Exception as exc:
            messagebox.showerror("Slicing failed", str(exc))

    def _render_sheet_preview(self) -> None:
        canvas = self.sheet_canvas
        width = max(240, canvas.winfo_width())
        height = max(240, canvas.winfo_height())
        canvas.delete("all")
        if self.sheet_image is None:
            canvas.create_text(width // 2, height // 2, text="LOAD SPRITE SHEET", fill="#d9dbe2", font=("Arial", 18, "bold"))
            return

        preview = self._fit_preview(self.sheet_image, width, height)
        self.sheet_photo = ImageTk.PhotoImage(preview)
        canvas.create_image(width // 2, height // 2, image=self.sheet_photo, anchor="center")

    def _render_frame_preview(self) -> None:
        canvas = self.frame_canvas
        width = max(240, canvas.winfo_width())
        height = max(240, canvas.winfo_height())
        canvas.delete("all")

        if not self.frames:
            canvas.create_text(width // 2, height // 2, text="NO SLICES", fill="#d9dbe2", font=("Arial", 18, "bold"))
            return

        selection = self.frame_list.curselection()
        index = selection[0] if selection else 0
        frame = self.frames[index].convert("RGBA")
        composite = self._checkerboard(frame.size)
        composite.alpha_composite(frame)
        preview = self._fit_preview(composite, width, height)
        self.frame_photo = ImageTk.PhotoImage(preview)
        canvas.create_image(width // 2, height // 2, image=self.frame_photo, anchor="center")

    @staticmethod
    def _fit_preview(image: Image.Image, width: int, height: int) -> Image.Image:
        max_width = max(120, width - 30)
        max_height = max(120, height - 30)
        ratio = min(max_width / image.width, max_height / image.height)
        size = (max(1, round(image.width * ratio)), max(1, round(image.height * ratio)))
        return image.resize(size, Image.Resampling.NEAREST)

    @staticmethod
    def _checkerboard(size: tuple[int, int], block: int = 16) -> Image.Image:
        image = Image.new("RGBA", size, (225, 225, 225, 255))
        draw = ImageDraw.Draw(image)
        for y in range(0, size[1], block):
            for x in range(0, size[0], block):
                if (x // block + y // block) % 2:
                    draw.rectangle((x, y, x + block - 1, y + block - 1), fill=(190, 190, 190, 255))
        return image

    def _send_selected(self) -> None:
        if not self.frames:
            return
        selection = self.frame_list.curselection()
        index = selection[0] if selection else 0
        frame = self.frames[index]
        name = self.animation_name_var.get().strip() or "idle"
        stem = self.sheet_path.stem if self.sheet_path else "slice"
        self.send_to_builder([frame], animation_name=name, source_stem=stem)
        self.status_var.set(f"Sent 1 sliced frame to builder animation: {name}")

    def _send_all(self) -> None:
        if not self.frames:
            return
        name = self.animation_name_var.get().strip() or "idle"
        stem = self.sheet_path.stem if self.sheet_path else "slice"
        self.send_to_builder(self.frames, animation_name=name, source_stem=stem)
        self.status_var.set(f"Sent {len(self.frames)} sliced frames to builder animation: {name}")

    def _create_animation_from_slices(self) -> None:
        if not self.frames:
            return
        name = self.animation_name_var.get().strip() or "idle"
        stem = self.sheet_path.stem if self.sheet_path else "slice"
        self.send_to_builder(self.frames, animation_name=name, source_stem=stem)
        self.status_var.set(f"Created/updated builder animation '{name}' from {len(self.frames)} slices.")

    def _export_slices(self) -> None:
        if not self.frames or self.sheet_path is None:
            messagebox.showinfo("Nothing to export", "Load and slice a sheet first.")
            return
        destination = filedialog.askdirectory(title="Choose export folder for sliced frames")
        if not destination:
            return
        stem = self.animation_name_var.get().strip() or self.sheet_path.stem
        created = export_slices(self.frames, destination, stem)
        self.status_var.set(f"Exported {len(created)} sliced frames.")
        messagebox.showinfo("Slice export complete", f"Exported {len(created)} PNG files.")


class TwoDEliteApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("1500x930")
        self.minsize(1200, 780)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.builder_tab = BuilderTab(self.notebook)
        self.converter_tab = ConverterTab(self.notebook, self._send_single_sprite_to_builder)
        self.slicer_tab = SlicerTab(self.notebook, self._send_slices_to_builder)

        self.notebook.add(self.converter_tab, text="Sprite Converter")
        self.notebook.add(self.builder_tab, text="Animation Pack Builder")
        self.notebook.add(self.slicer_tab, text="Sprite-Sheet Slicer")

        self.bind("<<RequestConvertedSprite>>", lambda _e: self._push_from_converter())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _push_from_converter(self) -> None:
        if self.converter_tab.result_image is None or self.converter_tab.source_path is None:
            return
        self._send_single_sprite_to_builder(self.converter_tab.result_image.copy(), self.converter_tab.source_path.name)

    def _send_single_sprite_to_builder(self, image: Image.Image, source_name: str) -> None:
        self.builder_tab.receive_converted_sprite(image, source_name)
        self.notebook.select(self.builder_tab)

    def _send_slices_to_builder(
        self,
        frames: list[Image.Image],
        *,
        animation_name: str,
        source_stem: str,
    ) -> None:
        self.builder_tab.receive_sliced_frames(
            frames,
            animation_name=animation_name,
            source_stem=source_stem,
        )
        self.notebook.select(self.builder_tab)

    def _on_close(self) -> None:
        try:
            save_settings(self.converter_tab.saved_variable_data())
        finally:
            self.destroy()
