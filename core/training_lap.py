"""Tréninkové auto, jeho zobrazení a jednosměrná brána."""
from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

import pygame

from constants import TILESIZE
from core.course import Cell, cell
from core.CsvTilemap import START_CELL
from core.training_sensors import TrainingSensors
from my_sprites.AI_car import AI_car
from my_sprites.block import Blocks


START_X = START_CELL[1] * TILESIZE + TILESIZE // 2
START_Y = START_CELL[0] * TILESIZE + TILESIZE // 2
GATE_X = START_X + int(TILESIZE * 0.3)
GATE_TOP = START_CELL[0] * TILESIZE
GATE_BOTTOM = GATE_TOP + TILESIZE
STANDING_SECONDS = 1.0

RayKey = tuple[TrainingSensors, float, float, float, tuple[float, ...]]
StepReadings = dict[RayKey, tuple[float, ...]]


class _CarImages(NamedTuple):
    driving: pygame.Surface
    waiting: pygame.Surface
    crashed: pygame.Surface
    excluded: pygame.Surface


@lru_cache(maxsize=8)
def _car_images(source: pygame.Surface, size: tuple[int, int]) -> _CarImages:
    """Čtyři kopie pro celou populaci. Původní obrázek a průhlednost zůstanou stejné."""
    base = pygame.transform.smoothscale(source, size) if size != source.get_size() else source

    def tint(color: tuple[int, int, int]) -> pygame.Surface:
        image = base.copy()
        image.fill(color, special_flags=pygame.BLEND_RGB_ADD)
        return image

    return _CarImages(tint((0, 162, 46)), tint((180, 90, 0)),
                      tint((180, 0, 0)), tint((54, 60, 68)))


@lru_cache(maxsize=512)
def _rotated(image: pygame.Surface, angle: float) -> pygame.Surface:
    # Úhel nezaokrouhlujeme. Rozměry otočeného obrázku určují kolizní obdélník.
    return pygame.transform.rotate(image, angle - 90)


class TrainingCar(AI_car):
    """Průjezdy sleduje hra, mozek nemusí znát trať ani mít další atributy."""

    def __init__(self, *args):
        super().__init__(*args)
        self.previous = START_CELL
        self.visited = 0
        self.laps = 0
        self.stop_reason = ""
        self.waiting = False
        self._last_motion = 0.0
        self._image_angle = self.angle
        self._last_key: RayKey | None = None
        self._last_reading: tuple[float, ...] = ()
        self.step_readings: StepReadings | None = None

    def _base_image(self, base: pygame.Surface, size: tuple[int, int]) -> pygame.Surface:
        self._images = _car_images(base, size)
        return self._images.driving

    def _update_sprite(self) -> None:
        # Měříme čas simulace i u kroků, které se v režimu MAX nevykreslí.
        if self.speed > 0:
            self._last_motion = self.logs_dt
        waiting = self.logs_dt - self._last_motion >= STANDING_SECONDS - 1e-12
        if self._image_angle != self.angle or self.waiting != waiting:
            self.waiting = waiting
            self._image_angle = self.angle
            self.image = _rotated(self._images.waiting if waiting else self._images.driving, self.angle)
            self.rect = self.image.get_rect(center=self.pos)
        else:
            self.rect.center = self.pos

    def retire(self) -> None:
        self.running = False
        self.waiting = False
        base = self._images.crashed if self.stop_reason == "CRASH" else self._images.excluded
        self.image = _rotated(base, self.angle)

    def update_rays(self, blocks) -> None:
        if not isinstance(blocks, Blocks) or blocks.mask is None or not blocks.revision:
            self._last_key = None
            super().update_rays(blocks)
            return
        sensors = blocks.training_sensors()
        # Identita tabulky odlišuje i dvě přestavby téže masky.
        # Souřadnice nesmí zaokrouhlit ani porovnávat s tolerancí Vector2.
        key = (sensors, self.pos.x, self.pos.y, self.angle, tuple(self.ray_angles))
        shared = self.step_readings
        if self._last_key != key:
            reading = shared.get(key) if shared is not None else None
            if reading is None:
                reading = tuple(sensors.measure(self.pos, self.angle, self.ray_angles))
            self._last_key, self._last_reading = key, reading
        if shared is not None:
            shared[key] = self._last_reading
        # Mozek smí svůj seznam přepsat i uchovat po libovolný počet kroků.
        self.ray_distances = list(self._last_reading)

    def check_gate(self, previous_x: float, route: list[Cell]) -> None:
        if not route:
            return
        tile = cell(self.pos)
        if tile != self.previous:
            expected_from = route[self.visited - 1] if self.visited else START_CELL
            if (self.visited < len(route) and self.previous == expected_from
                    and tile == route[self.visited]):
                self.visited += 1
            self.previous = tile

        if not GATE_TOP <= self.pos.y < GATE_BOTTOM:
            return
        if previous_x < GATE_X <= self.pos.x:
            self.stop_reason = "WRONG_WAY"
        elif previous_x >= GATE_X > self.pos.x and self.visited == len(route):
            # Zprava doleva se jede dál. Nové kolo nemaže čas, rychlost ani paměť.
            self.laps += 1
            self.visited = 0
