from __future__ import annotations

import pygame

from constants import BLACK, FPS, WHITE
from core.tracks import Track
from my_sprites.car import car


class PlayGame:
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.font = pygame.font.SysFont(None, 32)
        self.hint_font = pygame.font.SysFont(None, 24)
        self.active = True
        car.set_atlas(self.scene_manager.vehicles_atlas)
        self.cars = pygame.sprite.Group()
        self.stop_reason = ""
        self.track: Track

    def set_track(self, track: Track) -> None:
        self.track = track
        self.map_name = track.name
        self.Blocks = track.blocks

    def restart(self) -> None:
        self.stop_reason = ""
        self.cars = pygame.sprite.Group()
        self.cars.add(car(*self.track.start_pos, 10, 20))

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(BLACK)

        self.track.tmap.draw(screen)

        self.cars.draw(screen)
        self.Blocks.draw(screen)

        # Jméno mapy a pokyny patří vedle trati, aby nezakrývaly vozovku.
        x = self.Blocks.image.get_width() + 16
        title = self.map_name
        if self.font.size(title)[0] > screen.get_width() - x - 12:
            while title and self.font.size(title + "...")[0] > screen.get_width() - x - 12:
                title = title[:-1]
            title += "..."
        screen.blit(self.font.render(title, True, WHITE), (x, 24))
        for i, hint in enumerate(("Nahoru  ·  plyn", "Dolů  ·  brzda", "Vlevo, vpravo  ·  řízení",
                                  "R  ·  zpět na start", "Esc  ·  menu")):
            screen.blit(self.hint_font.render(hint, True, (180, 203, 222)), (x, 80 + i * 30))
        if self.stop_reason:
            screen.blit(self.font.render(self.stop_reason, True, (255, 180, 138)), (x, 264))
            screen.blit(self.hint_font.render("Stiskněte R.", True, WHITE), (x, 300))

    def update(self, dt: float, keys) -> None:
        # Krátké kroky zachytí i tenkou stěnu při pomalém snímkování.
        while dt > 0 and not self.stop_reason:
            step = min(dt, 1 / FPS)
            dt -= step
            self.cars.update(step, keys, self.Blocks)
            for vehicle in self.cars:
                x, y = vehicle.pos
                width, height = self.Blocks.image.get_size()
                if not (0 <= x < width and 0 <= y < height):
                    self.stop_reason = "Mimo mapu."
                elif pygame.sprite.spritecollideany(vehicle, self.Blocks.sprites):
                    self.stop_reason = "Náraz."
                if self.stop_reason:
                    vehicle.speed = 0.0
                    return

    def event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                self.restart()
            elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                for car in self.cars:
                    car.kill()
                self.scene_manager.set_menu()

    def is_active(self) -> bool:
        return self.active

    def reset(self) -> None:
        pass
