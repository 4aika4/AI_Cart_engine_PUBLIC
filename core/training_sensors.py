"""Měření nad konkrétní maskou trati. Žádné informace o mozku ani vahách."""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pygame

from constants import TILESIZE


class TrainingSensors:
    def __init__(self, mask: pygame.mask.Mask) -> None:
        self.mask = mask
        self.width, self.height = map(float, mask.get_size())
        self.diagonal = math.hypot(self.width, self.height)

        # Použijeme skutečnou masku včetně výjezdů. Barevné značky a brána
        # na obrazovce nemají na měření vliv. Pygame má osy v pořadí x, y.
        surface = mask.to_surface(setcolor=(255, 255, 255), unsetcolor=(0, 0, 0))
        wall = pygame.surfarray.array_red(surface).T != 0
        near = wall.copy()
        near[[0, -1], :] = True
        near[:, [0, -1]] = True
        # Rozšíření o 9 px v obou osách zajistí bezpečnou rezervu i pro
        # zlomkové souřadnice. První a poslední řada i sloupec se chrání také.
        for axis in (near, near.T):
            for _ in range(9):
                old = axis.copy()
                axis[1:] |= old[:-1]
                axis[:-1] |= old[1:]
        # 0 = zásah, 1 = měřit po pixelu, 8 = celé okolí je volné.
        steps = np.where(near, np.uint8(1), np.uint8(8))
        steps[wall] = 0
        self.rows = tuple(row.tobytes() for row in steps)

    def measure(self, pos: pygame.Vector2, angle: float, angles: Sequence[float]) -> list[float]:
        w, h, limit, rows = self.width, self.height, self.diagonal, self.rows
        x0, y0 = pos
        forward = pygame.Vector2(1, 0)
        result = []
        for relative in angles:
            dx, dy = forward.rotate(-(angle + relative))
            x, y = x0 + dx, y0 + dy
            distance: float = 1
            while 0.0 <= x < w and 0.0 <= y < h:
                step = rows[int(y)][int(x)]
                if step == 0:
                    break
                if step == 8 and distance + 8 <= limit:
                    # Stejné pořadí sčítání jako u osmi jednotlivých kroků.
                    # Násobení 8 * dx by u hran pixelů mohlo změnit zásah.
                    x = x + dx + dx + dx + dx + dx + dx + dx + dx
                    y = y + dy + dy + dy + dy + dy + dy + dy + dy
                    distance += 8
                elif distance < limit:
                    x += dx
                    y += dy
                    distance += 1
                else:
                    distance = limit
                    break
            result.append(distance / TILESIZE)
        return result
