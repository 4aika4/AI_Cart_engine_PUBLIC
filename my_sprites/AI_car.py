from __future__ import annotations

import math
import numpy as np
import pygame
from constants import SPEED, MAX_SPEED, TILESIZE, TURN_SPEED, BREAK_SPEED, FRICTION_SPEED, RAYCAST_ANGLES
from core.protocols import AgentProtocol
from core.TextureAtlas import TextureAtlas


def driving_commands(decision) -> tuple[float, ...]:
    """Stejná kontrola v úvodní zkoušce i při každém dalším kroku tréninku."""
    try:
        values = [decision[i] for i in range(4)]
        if any(not np.isrealobj(v) or not math.isfinite(v) for v in values):
            raise ValueError
        return tuple(float(v) for v in values)
    except (TypeError, IndexError, KeyError, ValueError, OverflowError) as exc:
        raise ValueError("decide musí vrátit alespoň 4 konečné číselné hodnoty.") from exc


class AI_car(pygame.sprite.Sprite):
    atlas: TextureAtlas | None = None

    @classmethod
    def set_atlas(cls, atlas: TextureAtlas) -> None:
        cls.atlas = atlas

    def __init__(self, x: float, y: float, width: int, height: int, brain: AgentProtocol, angle: float = 180.0):
        super().__init__()

        if AI_car.atlas is None:
            raise RuntimeError("car.atlas není nastaven, zavolej car.set_atlas(...)")

        # pozice jako vektor (float), pracujeme s centrem auta
        self.pos = pygame.math.Vector2(x, y)

        # fyzika auta
        self.speed = 0.0
        self.angle = angle          # 0 = doprava
        self.max_speed = MAX_SPEED

        # parametry řízení
        self.acceleration = SPEED
        self.brake = BREAK_SPEED
        self.friction = FRICTION_SPEED
        self.turn_speed = TURN_SPEED

        base = AI_car.atlas.get("car_black_1.png")
        self.original_image = self._base_image(base, (width, height))
        self.image = pygame.transform.rotate(self.original_image, self.angle - 90)
        self.rect = self.image.get_rect(center=self.pos)

        # raycasting – relativní úhly vůči směru auta
        self.ray_angles = RAYCAST_ANGLES
        self.ray_distances: list[float] = [0.0 for _ in self.ray_angles]

        self.brain = brain

        # logs pro brain pak:
        self.logs_distance = 0
        self.logs_dt = 0
        self.no = 100_000

        # zda závodí ( tedy nenarazilo do zdi)
        self.running = True

    def _base_image(self, base: pygame.Surface, size: tuple[int, int]) -> pygame.Surface:
        return pygame.transform.smoothscale(base, size) if size != base.get_size() else base

    def _update_sprite(self) -> None:
        self.image = pygame.transform.rotate(self.original_image, self.angle - 90)
        self.rect = self.image.get_rect(center=self.pos)

    def get_rel_pos(self) -> tuple[float, float]:
        return (
            self.pos.x / (TILESIZE * 10),
            self.pos.y / (TILESIZE * 10)
        )

    def update(self, dt: float, keys, blocks) -> None:
        if not self.running:
            return None

        self.logs_dt += dt
        prev_pos = self.pos.copy()

        # řízení rychlosti
        self.brain.passcardata(self.pos[0], self.pos[1], self.speed)
        decision = driving_commands(self.brain.decide(self.ray_distances))

        if decision[0]>0.5:# up
            self.speed += self.acceleration * dt

        if decision[1]>0.5:# down
            self.speed -= self.brake * dt

        if self.speed < 0:
            self.speed = 0

        if not decision[0]>0.5 and not decision[1]>0.5:
            if self.speed > 0:
                self.speed -= self.friction * dt
                if self.speed < 0:
                    self.speed = 0

        if self.speed > self.max_speed:
            self.speed = self.max_speed

        if self.speed > 0:
            if decision[2]>0.5:#left
                self.angle += self.turn_speed * dt
            if decision[3]>0.5:#right
                self.angle -= self.turn_speed * dt

        # pohyb
        direction = pygame.math.Vector2(1, 0).rotate(-self.angle)
        self.pos += direction * self.speed * dt

        # obrázek
        self._update_sprite()

        # raycasting
        self.update_rays(blocks)

        # vyhodntím uejtou vzdálenost:
        frame_dist_px = self.pos.distance_to(prev_pos)  # v pixelech
        frame_dist_tiles = frame_dist_px / TILESIZE  # v dlaždicích
        self.logs_distance += frame_dist_tiles # kvuli porovnatelnosti.

        # dočasně: vytisknout vzdálenosti v dlaždicích
        # (bacha, bude to spamovat konzoli, ale na test je to dobré)
        # print([round(d, 2) for d in self.ray_distances])
        self.brain.calculate_score(self.logs_distance, self.logs_dt, self.no)


    def update_rays(self, blocks) -> None:
        """Spočítá vzdálenost k nejbližšímu bloku pro každou ray_angle."""
        if blocks.mask is None:
            return

        get_at = blocks.mask.get_at
        w, h = map(float, blocks.image.get_size())
        diagonal = math.hypot(w, h)
        steps = range(1, math.ceil(diagonal) + 1)
        origin_x, origin_y = self.pos
        forward = pygame.math.Vector2(1, 0)
        results = []

        for rel_angle in self.ray_angles:
            dx, dy = forward.rotate(-(self.angle + rel_angle))
            x, y = origin_x, origin_y

            # Stále po 1 px kvůli tenkým stěnám. Vnitřní smyčka nevytváří
            # nové vektory a souřadnice sčítá ve stejném pořadí jako pohyb.
            for distance in steps:
                x += dx
                y += dy
                if not (0.0 <= x < w and 0.0 <= y < h) or get_at((int(x), int(y))):
                    break
            else:
                distance = diagonal
            results.append(distance / TILESIZE)

        self.ray_distances = results
