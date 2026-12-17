from __future__ import annotations

import pygame
from constants import EMPTY_TILE, WHITE, TILESIZE
from core.protocols import TileGrid
from core.training_sensors import TrainingSensors

EXIT_COLOR = (255, 177, 24)
DEAD_END_COLOR = (255, 80, 90)
Edge = tuple[bool, int, int]  # vodorovná, x, y


class BlockV(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, width: int = 2, height: int = TILESIZE, alpha: int = 51):
        super().__init__()
        self.image = pygame.Surface((width, height), pygame.SRCALPHA)
        r, g, b = WHITE
        self.image.fill((r, g, b, alpha))
        self.rect = self.image.get_rect(topleft=(x, y))


class BlockH(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, width: int = TILESIZE, height: int = 2, alpha: int = 51):
        super().__init__()
        self.image = pygame.Surface((width, height), pygame.SRCALPHA)
        r, g, b = WHITE
        self.image.fill((r, g, b, alpha))
        self.rect = self.image.get_rect(topleft=(x, y))


class Blocks(pygame.sprite.Sprite):
    def __init__(self, tile_size: int, alpha: int, tilegrid: TileGrid, tilesides: dict[str, list[str]]):
        super().__init__()
        self.tile_size = tile_size
        self.alpha = alpha
        self.tilesides = tilesides
        self.tilegrid = tilegrid
        self.sprites = pygame.sprite.Group()

        self.image = pygame.Surface(
            (len(tilegrid[0]) * tile_size, len(tilegrid) * tile_size),
            pygame.SRCALPHA
        )
        self.rect = self.image.get_rect(topleft=(0, 0))

        self.mask = pygame.mask.Mask(self.image.get_size())
        self.revision = 0
        self._sensors: TrainingSensors | None = None
        self.dead_ends: list[pygame.Rect] = []
        self.exits: list[pygame.Rect] = []

    def _walls(self) -> tuple[dict[Edge, pygame.Rect], set[Edge]]:
        """Jedna hrana pro sousedy. Slepý konec má zeď jen na jedné straně spoje."""
        size = self.tile_size
        walls: dict[Edge, pygame.Rect] = {}
        unpaired: set[Edge] = set()
        for i, row in enumerate(self.tilegrid):
            for j, tile in enumerate(row):
                name = tile.strip()
                sides = self.tilesides.get(EMPTY_TILE if name in ("", ".") else name)
                if sides is None:
                    raise ValueError(f"Řádek {i+1}, sloupec {j+1} – neznámá dlaždice {name!r}.")

                for side in sides:
                    x = (j + int(side == "R")) * size
                    y = (i + int(side == "B")) * size
                    horizontal = side in ("T", "B")
                    key = horizontal, x, y
                    # Zachovat přesně pixely, na kterých se učily starší modely.
                    # Dvě 2px hrany sousedů se překrývaly o pixel, celkem tedy 3 px.
                    if horizontal:
                        rect = pygame.Rect(x, y - int(side == "B"), size, 2)
                    else:
                        rect = pygame.Rect(x - int(side == "R"), y, 2, size)
                    if key in walls:
                        walls[key].union_ip(rect)
                        unpaired.discard(key)
                    else:
                        walls[key] = rect.clip(self.rect)
                        interior = 0 < y < self.rect.height if horizontal else 0 < x < self.rect.width
                        if interior:
                            unpaired.add(key)
        return walls, unpaired

    def training_sensors(self) -> TrainingSensors:
        if self._sensors is None or self._sensors.mask is not self.mask:
            self._sensors = TrainingSensors(self.mask)
        return self._sensors

    def constructBG(self) -> None:
        # Editor může přestavět stejný objekt masky, proto nestačí jeho identita.
        self.revision += 1
        self._sensors = None
        walls, unpaired = self._walls()
        self.dead_ends = [walls[key] for key in unpaired]
        self.exits.clear()
        self.image.fill((0, 0, 0, 0))
        self.sprites.empty()
        self.mask.clear()
        for (horizontal, _, _), rect in walls.items():
            sprite = BlockH if horizontal else BlockV
            self.sprites.add(sprite(rect.x, rect.y, rect.width, rect.height, alpha=self.alpha))
            self.image.fill((*WHITE, self.alpha), rect)
            self.mask.draw(pygame.mask.Mask(rect.size, fill=True), rect.topleft)

        # Otevřený konec silnice na obvodu je vidět a senzory změří jeho
        # vzdálenost. Bez kolizního objektu lze dojet až za hranici mapy.
        width, height = self.image.get_size()
        size = self.tile_size
        for x in range(0, width, size):
            for y in (0, height):
                if (True, x, y) not in walls:
                    self._mark_exit(pygame.Rect(x, min(y, height - 1), size, 1))
        for y in range(0, height, size):
            for x in (0, width):
                if (False, x, y) not in walls:
                    self._mark_exit(pygame.Rect(min(x, width - 1), y, 1, size))

    def _mark_exit(self, rect: pygame.Rect) -> None:
        self.exits.append(rect)
        self.image.fill(EXIT_COLOR, rect)
        self.mask.draw(pygame.mask.Mask(rect.size, fill=True), rect.topleft)

    def _highlight(self, screen: pygame.Surface, edge: pygame.Rect, color: tuple[int, int, int]) -> None:
        # Kontrastní značka je jen pro hráče. Fyzika a paprsky používají
        # původní úzkou hranu, nikoli celý zvýrazněný pruh.
        length = max(1, self.tile_size * 4 // 5)
        bar = pygame.Rect(0, 0, length, 5) if edge.w > edge.h else pygame.Rect(0, 0, 5, length)
        bar.center = edge.center
        bar.clamp_ip(self.rect)
        pygame.draw.rect(screen, (24, 31, 39), bar.inflate(2, 2).clip(self.rect))
        pygame.draw.rect(screen, color, bar)

    def draw(self, screen: pygame.Surface) -> None:
        screen.blit(self.image, self.rect)
        for edge in self.dead_ends:
            self._highlight(screen, edge, DEAD_END_COLOR)
        for edge in self.exits:
            self._highlight(screen, edge, EXIT_COLOR)
