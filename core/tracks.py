"""Společné načtení jména, grafiky a překážek jedné trati."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pygame

from constants import PATH_DEFAULT_SETTINGS, PATH_STUDENT_MAPS, tilesides
from core.CsvTilemap import CsvTileMap, START_CELL
from core.TextureAtlas import TextureAtlas
from my_sprites.block import Blocks


@dataclass(frozen=True)
class Track:
    name: str
    path: Path
    tmap: CsvTileMap
    blocks: Blocks
    start_pos: tuple[int, int]
    sha256: str


def map_path(name: str | Path, *, for_save: bool = False) -> Path:
    """Názvy z formuláře jsou jména map, nikoli libovolné cesty na disku."""
    stem = str(name).strip()
    while stem.lower().endswith(".csv"):
        stem = stem[:-4].rstrip()
    if not stem:
        raise ValueError("Zadejte název mapy.")
    if (stem.startswith(".") or stem.endswith(".") or not stem.isprintable()
            or any(ch in stem for ch in '/\\:*?"<>|')):
        raise ValueError("Zadejte jméno mapy bez cesty a zvláštních znaků.")
    for built_in in ("DefaultRace", "DefaultReset"):
        if stem.casefold() == built_in.casefold():
            if for_save:
                raise ValueError("Zvolte jiné jméno. Výchozí mapy nelze přepsat.")
            return Path(PATH_DEFAULT_SETTINGS) / f"{built_in}.csv"
    path = Path(PATH_STUDENT_MAPS) / f"{stem}.csv"
    try:
        if (path.is_symlink() or any(parent.is_symlink() for parent in path.parents)
                or (path.exists() and not path.is_file())):
            raise ValueError("Mapa musí být běžný soubor studentské složky.")
    except OSError as exc:
        raise ValueError(f"Název mapy nelze použít. {exc.strerror}") from exc
    return path


def build_blocks(tmap: CsvTileMap, tile_size: int) -> Blocks:
    """Stejné překážky a senzorová maska pro editor i všechny jízdní scény."""
    blocks = Blocks(tile_size, 50, tmap.grid, tilesides)
    blocks.constructBG()
    return blocks


def load_track(path: Path, atlas: TextureAtlas, tile_size: int) -> Track:
    """Načte vše lokálně. Do aktivní scény se při chybě nic nepropíše."""
    try:
        tmap = CsvTileMap(atlas, path, tile_w=tile_size, tile_h=tile_size)
        tmap.prerender()
        blocks = build_blocks(tmap, tile_size)
    except FileNotFoundError as exc:
        raise ValueError(f"Mapa {path.name} nebyla nalezena.") from exc
    except (OSError, pygame.error, KeyError) as exc:
        raise ValueError(f"Mapu {path.name} nelze načíst. {exc}") from exc
    row, col = START_CELL
    start_pos = (col * tile_size + tile_size // 2, row * tile_size + tile_size // 2)
    return Track(path.stem, path, tmap, blocks, start_pos, tmap.source_sha256)
