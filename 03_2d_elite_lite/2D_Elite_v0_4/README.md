# 2D Elite Converter Lite

2D Elite Converter Lite is a Python desktop tool for preparing 2D sprite assets for indie game development.

It helps turn raw character images, messy sprite files, and early animation assets into cleaner, transparent, game-ready files for Pygame, Godot, Unity, and custom 2D engines.

## What It Does

2D Elite Converter Lite gives indie developers a faster workflow for preparing sprite assets.

Common problems it helps with:

- Background cleanup
- Transparent PNG export
- Uneven sprite framing
- Sprite previewing
- 256x256 Pygame-ready frame setup
- Baseline guide checking
- Metadata JSON export
- Quick Pygame test preview
- Early animation pack preparation
- Sprite-sheet slicing support

## Features

- Load a source sprite or character image
- Clean backgrounds using configurable options
- Adjust tolerance, alpha threshold, halo cut, and edge feather
- Configure Pygame frame size, margin, scale, and offset
- Preview cleaned sprite output
- Export transparent PNG sprites
- Export metadata JSON
- Send current sprite to animation builder
- Export multi-size packs
- Test current sprite in a Pygame preview window
- Use sprite-sheet slicing tools for animation workflows

## Screenshots

### App Home

![App Home](screenshots/01_app_home.png)

### Import and Processing Controls

![Import Screen](screenshots/02_import_screen.png)

### Export Screen

![Export Screen](screenshots/04_export_screen.png)

### Before Cleanup

![Before Sprite](screenshots/05_before_sprite.png)

### After Cleanup

![After Sprite](screenshots/06_after_sprite.png)

### Pygame Preview

![Pygame Preview](screenshots/07_pygame_preview.png)

## Built With

- Python
- Pygame
- Pillow
- Tkinter
- Custom sprite cleanup/export logic

## How To Run

Install dependencies:

```bash
pip3 install -r requirements.txt