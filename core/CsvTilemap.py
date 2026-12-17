from __future__ import annotations

import csv
import hashlib
import io
import os
from tempfile import NamedTemporaryFile
from pathlib import Path
from typing import List, Optional
import pygame
from constants import EMPTY_TILE, tilesides
from core.TextureAtlas import TextureAtlas
from core.protocols import TileGrid

GRID_SIZE = 10
START_CELL = (8, 4)
START_TILE = "road_dirt42"


def validate_grid(grid: TileGrid) -> None:
    """Čísla řádků a sloupců v hláškách odpovídají editoru CSV (od jedné)."""
    if len(grid) != GRID_SIZE:
        raise ValueError(f"Mapa má {len(grid)} řádků, musí jich mít {GRID_SIZE}.")
    starts = []
    for r, row in enumerate(grid):
        if len(row) != GRID_SIZE:
            raise ValueError(f"Řádek {r + 1} má {len(row)} sloupců, musí jich mít {GRID_SIZE}.")
        for c, name in enumerate(row):
            if name not in tilesides:
                raise ValueError(f"Řádek {r + 1}, sloupec {c + 1} – neznámá dlaždice {name[:32]!r}.")
            if name == START_TILE:
                starts.append((r, c))
    if starts != [START_CELL]:
        r, c = START_CELL
        raise ValueError(f"Mapa musí mít jediný start {START_TILE} na řádku {r + 1} ve sloupci {c + 1}.")


class CsvTileMap:
    def __init__(
        self,
        atlas: TextureAtlas,
        csv_path: str | Path,
        *,
        tile_w: Optional[int] = None,
        tile_h: Optional[int] = None,
        base_tile: Optional[str] = EMPTY_TILE,       # Jméno dlaždice pro „výplň“
        empty_symbol: str = ".",               #  Jak značíme „prázdno“ v CSV
        scale_mode: str = "smooth",
    ):
        self.atlas = atlas
        self.csv_path = Path(csv_path)
        self.source_sha256 = ""
        self.grid: List[List[str]] = []
        self.tile_w = tile_w
        self.tile_h = tile_h
        self.surface: Optional[pygame.Surface] = None
        self.width_px = 0
        self.height_px = 0
        self.scale_mode = scale_mode

        self.base_tile = base_tile
        self.empty_symbol = empty_symbol
        self._base_tile_cached: Optional[pygame.Surface] = None

    def load_csv(self) -> None:
        # Otisk a mřížka vždy pocházejí ze stejných dat, i kdyby se soubor změnil.
        raw = self.csv_path.read_bytes()
        try:
            source = io.StringIO(raw.decode("utf-8-sig"), newline="")
        except UnicodeDecodeError as exc:
            raise ValueError("CSV musí být v kódování UTF-8.") from exc
        reader = csv.reader(source, strict=True)
        grid = []
        try:
            for row in reader:
                names = (cell.strip() for cell in row)
                grid.append([EMPTY_TILE if name in ("", ".", self.empty_symbol) else name for name in names])
        except csv.Error as exc:
            raise ValueError(f"Chybný zápis CSV u řádku {reader.line_num}.") from exc
        validate_grid(grid)
        self.grid = grid
        self.surface = None
        self.source_sha256 = hashlib.sha256(raw).hexdigest()

    def _ensure_tile_size(self) -> None:
        if self.tile_w is None or self.tile_h is None:
            # vezmeme první nenulový název v mřížce
            first_name = None
            for row in self.grid:
                for name in row:
                    if name and name != self.empty_symbol:
                        first_name = name
                        break
                if first_name:
                    break
            if first_name is None:
                raise ValueError("Nelze odvodit tile size – mřížka má jen prázdné položky.")
            s0 = self.atlas.get(first_name)
            self.tile_w, self.tile_h = s0.get_width(), s0.get_height()

    def _cache_base_tile(self) -> None:
        if self.base_tile:
            t = self.atlas.get(self.base_tile)
            # (většinou už jsou všechny dlaždice škálované v atlasu)
            if self.tile_w is not None and self.tile_h is not None:
                if (t.get_width(), t.get_height()) != (self.tile_w, self.tile_h):
                    t = pygame.transform.smoothscale(t, (self.tile_w, self.tile_h))
            self._base_tile_cached = t
        else:
            self._base_tile_cached = None

    def prerender(self, *, fill_color: tuple[int, int, int, int] = (0, 0, 0, 0)) -> None:
        if not self.grid:
            self.load_csv()

        self._ensure_tile_size()
        rows = len(self.grid)
        cols = len(self.grid[0])
        self.width_px = cols * self.tile_w
        self.height_px = rows * self.tile_h

        bg = pygame.Surface((self.width_px, self.height_px), flags=pygame.SRCALPHA)
        bg.fill(fill_color)

        # vyplň základní dlaždicí (base) – celý rastr
        self._cache_base_tile()
        if self._base_tile_cached is not None:
            base = self._base_tile_cached
            for r in range(rows):
                py = r * self.tile_h
                for c in range(cols):
                    px = c * self.tile_w
                    bg.blit(base, (px, py))

        # overlay z CSV (přeskoč prázdné symboly)
        for r, row in enumerate(self.grid):
            py = r * self.tile_h
            for c, name in enumerate(row):
                if name == self.base_tile:
                    continue
                px = c * self.tile_w
                tile = self.atlas.get(name)
                bg.blit(tile, (px, py))

        try:
            bg = bg.convert_alpha()
        except pygame.error:
            bg = bg.convert()
        self.surface = bg

    def draw(self, screen: pygame.Surface, dest: tuple[int, int] = (0, 0)) -> None:
        if self.surface is None:
            self.prerender()
        screen.blit(self.surface, dest)

    def set_tile(self, row: int, col: int, name: str, update_surface: bool = True) -> None:
        """Změní jednu buňku (overlay). Nejdřív vrátí base do buňky, pak položí novou dlaždici."""
        assert 0 <= row < len(self.grid) and 0 <= col < len(self.grid[0])
        self.grid[row][col] = name

        if update_surface and self.surface is not None:
            if self.tile_w is None or self.tile_h is None:
                return
            px = col * self.tile_w
            py = row * self.tile_h
            rect = pygame.Rect(px, py, self.tile_w, self.tile_h)

            # Stejná skladba jako při načtení CSV. Zmenšené textury mohou mít
            # i na pohled neprůhledné pixely s alfa < 255, proto začneme prázdnou buňkou.
            self.surface.fill((0, 0, 0, 0), rect)
            if self._base_tile_cached is not None:
                self.surface.blit(self._base_tile_cached, (px, py))

            if name and name != self.empty_symbol and name != self.base_tile:
                tile = self.atlas.get(name)
                if (tile.get_width(), tile.get_height()) != (self.tile_w, self.tile_h):
                    tile = pygame.transform.smoothscale(tile, (self.tile_w, self.tile_h))
                self.surface.blit(tile, (px, py))

    def save_csv(self, path: str | Path, *, overwrite: bool = False) -> None:
        """Přepis potvrzený v editoru proběhne až po dokončení celého zápisu."""
        validate_grid(self.grid)
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = NamedTemporaryFile(mode="w", dir=out.parent, newline="", encoding="utf-8", delete=False)
        stage = Path(tmp.name)
        try:
            with tmp:
                csv.writer(tmp).writerows(self.grid)
            if overwrite:
                stage.replace(out)
            else:
                # Existující soubor nepřepíšeme ani při souběhu dvou editorů.
                os.link(stage, out)
        finally:
            stage.unlink(missing_ok=True)

    # Změna base dlaždice za běhu
    def set_base_tile(self, name: Optional[str], rebuild: bool = True) -> None:
        self.base_tile = name
        self._cache_base_tile()
        if rebuild:
            self.prerender()
