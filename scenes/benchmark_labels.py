"""Startovní čísla v závodě. Měníme pouze umístění štítků na obrazovce."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame


@lru_cache(maxsize=32)
def _offsets(width: int, height: int) -> list[tuple[int, int]]:
    """Nejprve místa těsně u auta, pak širší okolí pro společný start."""
    def distance(i, size):
        if not i:
            return 0
        d = 14 + size // 2 + (abs(i) - 1) * (size + 2)
        return d if i > 0 else -d

    offsets = [(distance(i, width), distance(j, height))
               for j in range(-10, 11) for i in range(-10, 11) if i or j]
    return sorted(offsets, key=lambda p: p[0]**2 + p[1]**2)


class RaceNumbers:
    def __init__(self, bounds: pygame.Rect, font: pygame.font.Font, ink, background):
        self.bounds = bounds.inflate(-4, -4)
        self.font = font
        self.ink = ink
        self.background = background
        self.badges: dict[int, pygame.Surface] = {}
        self._positions = []
        self._layout = ([], {})
        self.offsets: dict[tuple[int, ...], tuple[int, int]] = {}

    def reset(self):
        self.badges.clear()
        self.offsets.clear()
        self._positions = []
        self._layout = ([], {})

    def _badge(self, number: int) -> pygame.Surface:
        if number not in self.badges:
            text = self.font.render(str(number), True, self.ink)
            badge = pygame.Surface((max(20, text.get_width() + 8), text.get_height() + 5), pygame.SRCALPHA)
            pygame.draw.rect(badge, self.background, badge.get_rect(), border_radius=5)
            badge.blit(text, text.get_rect(center=badge.get_rect().center))
            self.badges[number] = badge
        return self.badges[number]

    def _place(self, point, size, occupied, previous):
        x, y = point
        rect = pygame.Rect((0, 0), size)
        # Zachovat stranu popisku při jízdě. Po rozjezdu skupiny se mohou
        # vzdálenější čísla vrátit blíž ke svému autu.
        if previous is not None:
            dx, dy = previous
            # Když hrozí překrytí, obvykle stačí posun o pár pixelů.
            # Pokud by štítek auto opouštěl, vybereme znovu nejbližší místo.
            near = 14 + rect.w // 2, 14 + rect.h // 2
            if abs(dx) > near[0] or abs(dy) > near[1]:
                rect.center = x + dx - max(-2, min(2, dx)), y + dy - max(-2, min(2, dy))
                if rect.collidelist(occupied) == -1 and self.bounds.contains(rect):
                    return rect
            for ax, ay in ((0, 0), (0, -4), (0, 4), (-4, 0), (4, 0)):
                if (ax or ay) and (abs(dx + ax) > near[0] + 45 or abs(dy + ay) > near[1] + 45):
                    continue
                rect.center = x + dx + ax, y + dy + ay
                rect.clamp_ip(self.bounds)
                if rect.collidelist(occupied) == -1:
                    return rect
        for dx, dy in _offsets(*size):
            rect.center = x + dx, y + dy
            rect.clamp_ip(self.bounds)
            if rect.collidelist(occupied) == -1:
                return rect

        # I při velkém shluku u okraje hledáme volné místo na herní ploše.
        for top in range(self.bounds.top, self.bounds.bottom - rect.h + 1, rect.h + 2):
            for left in range(self.bounds.left, self.bounds.right - rect.w + 1, rect.w + 2):
                rect.topleft = left, top
                if rect.collidelist(occupied) == -1:
                    return rect
        rect.center = point
        return rect.clamp(self.bounds)

    def layout(self, cars):
        positions = [(c.benchmark_order, tuple(c.pos), tuple(c.rect)) for c in cars]
        if positions == self._positions:
            return self._layout
        self._positions = positions
        groups = {}
        occupied = []
        for number, position, rect in positions:
            groups.setdefault(position, []).append(number)
            occupied.append(pygame.Rect(rect).inflate(4, 4))
        # Při hromadném startu tvoří auta na obrazovce jediný shluk.
        # Rozdíly menší než polovina šířky auta ještě nerozdělí startovní listinu.
        if len(groups) > 1:
            xs, ys = zip(*groups)
            if max(xs) - min(xs) < 5 and max(ys) - min(ys) < 5:
                middle = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
                groups = {middle: [n for n, _, _ in positions]}
        labels, lines, offsets = {}, [], {}
        # Auta na stejné pozici mají společnou spojnici a samostatná čísla.
        # Největší skupiny potřebují souvislé místo, umístíme je první.
        for position, numbers in sorted(groups.items(), key=lambda item: -len(item[1])):
            point = (round(position[0]), round(position[1]))
            key = tuple(numbers)
            images = [self._badge(n) for n in numbers]
            w = max(im.get_width() for im in images) + 2
            h = images[0].get_height() + 2
            cols = len(key) if len(key) <= 3 else math.ceil(math.sqrt(len(key)))
            rows = math.ceil(len(key) / cols)
            box = self._place(point, (cols*w - 2, rows*h - 2), occupied, self.offsets.get(key))
            occupied.append(box.inflate(4, 4))
            offsets[key] = box.centerx - point[0], box.centery - point[1]
            lines.append((point, box, len(key)))
            for i, (n, image) in enumerate(zip(numbers, images)):
                y, x = divmod(i, cols)
                center = box.x + x*w + (w-2)//2, box.y + y*h + (h-2)//2
                labels[n] = image.get_rect(center=center)
        self.offsets = offsets
        self._layout = lines, labels
        return self._layout

    def draw(self, screen, cars, car_sprites):
        lines, labels = self.layout(cars)
        # Čáry zůstanou pod auty i pod čísly ostatních týmů.
        for anchor, box, _ in lines:
            pygame.draw.line(screen, self.background, anchor, box.center, 3)
            pygame.draw.line(screen, self.ink, anchor, box.center)
        car_sprites.draw(screen)
        for _, box, count in lines:
            if count > 1:
                pygame.draw.rect(screen, self.background, box.inflate(4, 4), border_radius=6)
        screen.blits([(self.badges[n], rect) for n, rect in labels.items()], False)
