from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pygame

from constants import (
    GREY, WIDTH, HEIGHT, TILESIZE, MAP_MENUSIZE, MAP_BUTTON_IDENT,
    MAP_BUTTON_HEIGHT, MAP_BUTTON_WIDTH, MAP_BUTTON_FONTSIZE,
)
from core.CsvTilemap import GRID_SIZE, START_CELL, validate_grid
from core.tracks import build_blocks, map_path
from core.VectorIterator import VectorIterator
from my_sprites.block import DEAD_END_COLOR, EXIT_COLOR
from UI.MakeGrid import MakeGrid
from UI.Button import Button
from UI.TextInput import TextInput


@dataclass
class _Action:
    action: Callable[[], None]


class MapEditor:
    def __init__(self, scene_manager, tilecicle: list[str]):
        self.scene_manager = scene_manager
        # Rozpracovanou mapu nahradí jen úspěšný Load nebo RESET v editoru.
        self.tmap = scene_manager.cur_tmap
        self.blocks = build_blocks(self.tmap, TILESIZE)
        self.grid = pygame.Surface(self.blocks.image.get_size(), pygame.SRCALPHA)
        MakeGrid(self.grid, TILESIZE, TILESIZE, GRID_SIZE, GRID_SIZE, GREY,
                 self.grid.get_height(), self.grid.get_width())
        self.grid.set_alpha(85)
        self.active = True
        self.iter_tiles = VectorIterator(tilecicle)
        self.last_cell: tuple[int, int] | None = None
        self.pending_save: tuple[Path, int, int] | None = None
        self.message = ""
        self.error = False
        self.font = pygame.font.SysFont(None, MAP_BUTTON_FONTSIZE)
        self.font_map_name = pygame.font.SysFont(None, int(MAP_BUTTON_FONTSIZE * 0.75))
        self.font_status = pygame.font.SysFont(None, 25)

        x = WIDTH - MAP_MENUSIZE + MAP_BUTTON_IDENT
        self.map_name = TextInput(
            pygame.Rect(x, 5, MAP_BUTTON_WIDTH, int(MAP_BUTTON_HEIGHT * 0.7)),
            self.font_map_name, "Název mapy"
        )
        self.buttons = [
            Button((x, TILESIZE * i), (MAP_BUTTON_WIDTH, MAP_BUTTON_HEIGHT),
                   label, self.font, _Action(action))
            for i, (label, action) in enumerate((
                ("Save map", self.save_map), ("Load", self.load_map), ("RESET", self.reset)
            ), 1)
        ]

    def _status(self, message: str = "", *, error: bool = False) -> None:
        self.message = message
        self.error = error
        self.pending_save = None
        self.buttons[0].set_text("Save map")

    def restart(self) -> None:
        self.scene_manager.set_cur_tmap(self.tmap)
        self._status()

    def save_map(self) -> None:
        try:
            path = map_path(self.map_name.text, for_save=True)
            validate_grid(self.tmap.grid)
            overwrite = path.exists()
            if overwrite:
                stat = path.stat()
                target = (path, stat.st_mtime_ns, stat.st_size)
                if self.pending_save != target:
                    self._status(f"Mapa {path.name} už existuje. Přepsání potvrďte druhým kliknutím.")
                    self.pending_save = target
                    self.buttons[0].set_text("Přepsat?")
                    return
            self.tmap.save_csv(path, overwrite=overwrite)
        except (ValueError, OSError) as exc:
            self._status(f"Neuloženo. {exc}", error=True)
            return
        self.map_name.set_default(path.stem)
        self._status(f"Uloženo do students/maps/{path.name}.")

    def load_map(self) -> None:
        self._open(self.map_name.text)

    def reset(self) -> None:
        self._open("DefaultReset", clear_name=True)

    def _open(self, name: str, *, clear_name: bool = False) -> None:
        try:
            path = map_path(name)
            track = self.scene_manager.prepare_track(path)
        except ValueError as exc:
            self._status(f"Nenačteno. {exc}", error=True)
            return
        self.scene_manager.use_track(track)
        self.tmap = track.tmap
        self.blocks = track.blocks
        self.last_cell = None
        self.map_name.set_default("" if clear_name else track.name)
        self._status(f"Načtena mapa {path.name}.")

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill((14, 31, 41))
        self.tmap.draw(screen)
        screen.blit(self.grid, (0, 0))
        self.blocks.draw(screen)
        for button in self.buttons:
            button.draw(screen)
        self.map_name.draw(screen)

        color = (255, 170, 140) if self.error else (215, 232, 247)
        x, y = self.map_name.rect.x, TILESIZE * 4
        text = self.message or "Dlaždici přepnete kliknutím. Start je pevný."
        while text and y < HEIGHT - 72 - self.font_status.get_linesize():
            n = min(len(text), 40)
            while n > 1 and self.font_status.size(text[:n])[0] > MAP_BUTTON_WIDTH:
                n -= 1
            if n < len(text):
                n = max(0, text.rfind(" ", 0, n + 1)) or n
            screen.blit(self.font_status.render(text[:n], True, color), (x, y))
            text = text[n:].lstrip()
            y += self.font_status.get_linesize()
        for y, line, caption in ((HEIGHT - 70, DEAD_END_COLOR, "Slepý konec"),
                                  (HEIGHT - 40, EXIT_COLOR, "Výjezd z mapy")):
            pygame.draw.rect(screen, line, (x, y + 5, 20, 7))
            screen.blit(self.font_status.render(caption, True, (215, 232, 247)), (x + 28, y))

    def update(self, dt: float, keys) -> None:
        self.map_name.update(dt)

    def event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._status()
            self.scene_manager.set_menu()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.check_mouse_click(*event.pos)
        before = self.map_name.text
        self.map_name.handle_event(event)
        if self.map_name.text != before:
            self._status()
        for button in self.buttons:
            button.handle_event(event)

    def change_tile(self, row: int, col: int) -> None:
        if (row, col) == START_CELL:
            self._status("Start je pevný. Zvolte jinou dlaždici.")
            return
        if self.last_cell != (row, col):
            self.iter_tiles.reset()
        self.tmap.set_tile(row, col, next(self.iter_tiles))
        self.blocks.constructBG()
        self.last_cell = (row, col)
        self._status()

    def check_mouse_click(self, x: int, y: int) -> None:
        if 0 <= x < self.tmap.width_px and 0 <= y < self.tmap.height_px:
            self.change_tile(y // TILESIZE, x // TILESIZE)

    def is_active(self) -> bool:
        return self.active
