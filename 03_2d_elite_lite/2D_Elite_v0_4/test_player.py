"""Pygame room for validating a converted sprite."""

from __future__ import annotations

import sys
from pathlib import Path

import pygame


WINDOW_SIZE = (960, 540)
BACKGROUND = (28, 31, 38)
FLOOR = (70, 75, 84)
GRID = (49, 53, 62)


def load_sprite(path: Path) -> pygame.Surface:
    try:
        return pygame.image.load(path).convert_alpha()
    except pygame.error as exc:
        raise SystemExit(f"Could not load sprite: {exc}") from exc


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python3 test_player.py path/to/sprite.png")

    sprite_path = Path(sys.argv[1]).expanduser()
    if not sprite_path.exists():
        raise SystemExit(f"File not found: {sprite_path}")

    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("2D Elite — Pygame Test Room")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 26)

    sprite = load_sprite(sprite_path)
    position = pygame.Vector2(WINDOW_SIZE[0] / 2 - sprite.get_width() / 2, 410 - sprite.get_height())
    facing_left = False
    show_box = True

    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_b:
                    show_box = not show_box

        keys = pygame.key.get_pressed()
        direction = pygame.Vector2(
            float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT]),
            float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP]),
        )

        if direction.length_squared() > 0:
            direction = direction.normalize()
            position += direction * 240 * dt
            if direction.x:
                facing_left = direction.x < 0

        position.x = max(0, min(WINDOW_SIZE[0] - sprite.get_width(), position.x))
        position.y = max(0, min(WINDOW_SIZE[1] - sprite.get_height(), position.y))

        screen.fill(BACKGROUND)
        for x in range(0, WINDOW_SIZE[0], 48):
            pygame.draw.line(screen, GRID, (x, 0), (x, WINDOW_SIZE[1]))
        for y in range(0, WINDOW_SIZE[1], 48):
            pygame.draw.line(screen, GRID, (0, y), (WINDOW_SIZE[0], y))
        pygame.draw.rect(screen, FLOOR, (0, 410, WINDOW_SIZE[0], 130))

        rendered = pygame.transform.flip(sprite, True, False) if facing_left else sprite
        screen.blit(rendered, position)

        if show_box:
            pygame.draw.rect(screen, (70, 180, 240), pygame.Rect(round(position.x), round(position.y), sprite.get_width(), sprite.get_height()), 1)

        instructions = font.render("Move: WASD / Arrows    B: Frame Box    Esc: Exit", True, (235, 235, 240))
        screen.blit(instructions, (18, 18))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
