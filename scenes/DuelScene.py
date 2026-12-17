"""Souboj dvou ověřených odevzdání na jednom úplném okruhu."""
from __future__ import annotations

import math
import textwrap
from typing import Callable

import pygame

from constants import BLACK, WHITE, WIDTH, HEIGHT, TILESIZE, MAP_MENUSIZE
from core.course import cell, lap_route
from core.race import AgentError, start_brain
from core.results import clean_text, finish_time_format
from core.roster import Entry, examples_available
from my_sprites.AI_car import AI_car
from UI.TextInput import TextInput
from UI.Button import Button


STEPS_PER_SECOND = 45
DEFAULT_LIMIT = 50
FINISH_TILE = (8, 5)
COLORS = ((126, 213, 255), (255, 213, 89))
STATUS = {
    "FINISHED": "V cíli", "CRASH": "Havárie", "WRONG_WAY": "Opačný směr",
    "OUT": "Mimo mapu", "TIMEOUT": "Časový limit", "ERROR": "Chyba agenta",
    "RUNNING": "Na trati", "STOP": "Přerušeno",
}


class _Action:
    def __init__(self, callback: Callable[[], object]):
        self.callback = callback

    def action(self) -> None:
        self.callback()


class DuelCar(AI_car):
    def __init__(self, start_pos, brain, number: int, entry: Entry):
        super().__init__(*start_pos, 10, 20, brain)
        self.number = number
        self.entry = entry
        self.visited = 0
        self.previous = cell(start_pos)
        self.status = "RUNNING"
        self.has_finished = False
        self.finish_time: float | None = None
        self.order: int | None = None
        self.error = ""


class DuelScene:
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.active = True
        self.font = pygame.font.SysFont(None, 28)
        self.font_small = pygame.font.SysFont(None, 21)
        self.side = WIDTH - MAP_MENUSIZE
        self.x = self.side + 12
        self.width = MAP_MENUSIZE - 24

        def field(y, name, default=""):
            inp = TextInput(pygame.Rect(self.x, y, self.width, 30), self.font_small, name)
            inp.set_default(default)
            return inp

        self.input_map = field(67, "map_name", "DefaultRace")
        self.input_time_limit = field(128, "time_limit_s", str(DEFAULT_LIMIT))
        self.input_engine1 = field(218, "Třída agenta")
        self.input_engine1_save = field(256, "Soubor .npz")
        self.input_engine2 = field(348, "Třída agenta")
        self.input_engine2_save = field(386, "Soubor .npz")
        self.pairs = [(self.input_engine1, self.input_engine1_save),
                      (self.input_engine2, self.input_engine2_save)]
        self.inputs = [self.input_map, self.input_time_limit, *self.pairs[0], *self.pairs[1]]
        self.buttons = [
            Button((self.x, 439), (self.width, 40), "LOAD MAP", self.font, _Action(self.load_map)),
            Button((self.x, 491), (self.width, 44), "START DUEL", self.font, _Action(self.start_race)),
        ]
        for i, y in enumerate((180, 310)):
            for step, dx, arrow in ((-1, 0, "<"), (1, self.width - 30, ">")):
                choose = _Action(lambda i=i, step=step: self._choose(i, step))
                self.buttons.append(Button((self.x + dx, y), (30, 30), arrow, self.font, choose))

        self.roster: list[Entry] = []
        self.selected: list[Entry | None] = [None, None]
        self.track = None
        self.Blocks = None
        self.start_pos = None
        self.route: list[tuple[int, int]] = []
        self.cars_group = pygame.sprite.Group()
        self.cars: list[DuelCar] = []
        self.results_lines: list[str] = []
        self.error = ""
        self.race_active = False
        self.time_limit_s = float(DEFAULT_LIMIT)
        self.restart()

    def close(self) -> None:
        """Ukončí procesy při návratu do menu, restartu i zavření okna."""
        self.race_active = False
        for car in self.cars:
            if car.running:
                self._register_finish(car, "STOP")

    def _reset_run(self) -> None:
        self.close()
        self.cars_group.empty()
        self.cars.clear()
        self.results_lines.clear()
        self.race_time = 0.0
        self.accumulated = 0.0
        self.tick = self.ended_count = self.finished_count = 0
        self.error = ""

    def restart(self) -> None:
        self.close()
        self.load_map()
        try:
            benchmark = getattr(self.scene_manager, "benchmark_scene", None)
            entries = benchmark.roster() if benchmark else []
            self.roster = [entry for entry in entries if not entry.error]
        except ValueError as exc:
            self.roster = []
            if self.track is not None:
                hint = ("Dvojice zadejte ručně nebo v Benchmarku vyberte UKÁZKY."
                        if examples_available() else "Dvojice zadejte ručně nebo vyberte soupisku v Benchmarku.")
                self._report(f"{exc} {hint}")
        for i in range(2):
            self._select(i, self.roster[i] if i < len(self.roster) else None)

    def _report(self, message: str) -> None:
        self.error = clean_text(message)
        print(f"Souboj – {self.error}")

    def _select(self, i: int, entry: Entry | None) -> None:
        self.selected[i] = entry
        agent, save = self.pairs[i]
        agent.set_default(entry.agent if entry else "")
        save.set_default(entry.save if entry else "")

    def _choose(self, i: int, step: int) -> None:
        if not self.roster:
            self._report("Prázdná soupiska. Vyplňte jméno agenta a soubor .npz ručně.")
            return
        selected = self.selected[i]
        index = self.roster.index(selected) if selected else -1
        self._select(i, self.roster[(index + step) % len(self.roster)])
        self.error = ""

    def _entry(self, i: int) -> Entry:
        agent, save = (field.text.strip() for field in self.pairs[i])
        if not agent or not save:
            raise ValueError(f"Auto {i+1} potřebuje jméno agenta i soubor .npz.")
        # Dva týmy mohou mít ve vlastních složkách stejně pojmenované soubory.
        chosen = self.selected[i]
        if chosen and (agent, save) == (chosen.agent, chosen.save):
            return chosen
        matches = [e for e in self.roster if (e.agent, e.save) == (agent, save)]
        if len(matches) > 1:
            raise ValueError(f"Auto {i+1} má více shod. Vyberte tým šipkami.")
        return matches[0] if matches else Entry(agent=agent, save=save)

    def load_map(self) -> bool:
        if self.race_active:
            return False
        self._reset_run()
        try:
            track = self.scene_manager.prepare_track(self.input_map.get_text("DefaultRace"))
            route = lap_route(track.tmap.grid, FINISH_TILE)
        except ValueError as exc:
            self.track = self.Blocks = self.start_pos = None
            self.route = []
            self._report(str(exc))
            return False
        self.scene_manager.use_track(track)
        self.track, self.Blocks, self.start_pos = track, track.blocks, track.start_pos
        self.route = route
        AI_car.set_atlas(self.scene_manager.vehicles_atlas)
        x, y = self.start_pos
        self.gate_y_top = y - TILESIZE // 2
        self.gate_y_bottom = self.gate_y_top + TILESIZE
        # Auta jedou doleva. Po objetí okruhu přijíždějí zprava k zelené bráně.
        self.kill_x = x + int(TILESIZE * 0.3)
        self.finish_x = self.kill_x + 30
        return True

    def start_race(self) -> bool:
        if self.race_active or not self.load_map():
            return False
        limit = self.input_time_limit.get_float() if self.input_time_limit.text.strip() else DEFAULT_LIMIT
        if limit is None or not math.isfinite(limit) or limit <= 0:
            self._report("Časový limit musí být kladné konečné číslo v sekundách.")
            return False

        pending = []
        errors = []
        for i in range(2):
            try:
                entry = self._entry(i)
                brain = start_brain(entry, seed=42)
                pending.append((entry, brain))
            except (AgentError, ValueError) as exc:
                agent, save = self.pairs[i]
                errors.append(f"#{i+1} {agent.text} / {save.text} – {exc}")
        if errors:
            for _, brain in pending:
                brain.close()
            self._report("\n".join(errors))
            return False

        # Shodná fyzická poloha a úhel, rozestup mají jen popisky.
        try:
            self.cars = [DuelCar(self.start_pos, brain, i, entry)
                         for i, (entry, brain) in enumerate(pending, 1)]
        except (pygame.error, KeyError, RuntimeError) as exc:
            for _, brain in pending:
                brain.close()
            self._report(f"Auta se nepodařilo připravit. {exc}")
            return False
        self.cars_group.add(*self.cars)
        self.time_limit_s = float(limit)
        self.race_active = True
        return True

    def _register_finish(self, car: DuelCar, status: str) -> None:
        """Příchod do cíle a ukončení jízdy mají dvě samostatná počítadla."""
        if car.has_finished:
            return
        car.running = False
        car.has_finished = True
        car.status = status
        car.brain.close()
        self.ended_count += 1
        if status == "FINISHED":
            car.finish_time = self.race_time
            self.finished_count += 1
        else:
            car.no = 0
        if self.ended_count == len(self.cars):
            self.race_active = False
            self._build_results()

    def _build_results(self) -> None:
        # Při dojezdu ve stejném kroku sdílejí oba závodníci první místo.
        ordered = sorted(self.cars, key=lambda car: car.finish_time if car.finish_time is not None else math.inf)
        time_format = finish_time_format(car.finish_time for car in ordered)
        self.results_lines.clear()
        for car in ordered:
            if car.finish_time is not None:
                car.order = 1 + sum(c.finish_time is not None and c.finish_time < car.finish_time for c in ordered)
                car.no = 3 - car.order
            self.results_lines.append(self._car_label(car, time_format))
        print("Výsledky duelu", *self.results_lines, sep="\n")

    @staticmethod
    def _car_label(car: DuelCar, time_format: str) -> str:
        time = f"  {car.finish_time:{time_format}} s" if car.finish_time is not None else ""
        place = f"{car.order}." if car.order else "–"
        return clean_text(f"{place}  #{car.number}  {car.entry.team}  ·  {STATUS[car.status]}{time}  ·  {car.entry.save}")

    def _advance(self, car: DuelCar, step: float, keys) -> None:
        prev_x = car.pos.x
        try:
            car.update(step, keys, self.Blocks)
        except AgentError as exc:
            car.error = clean_text(str(exc))
            self._report("\n".join(f"#{c.number} {c.entry.team} – {c.error}" for c in self.cars if c.error))
            self._register_finish(car, "ERROR")
            return

        x, y = car.pos
        width, height = self.Blocks.image.get_size()
        if not (0 <= x < width and 0 <= y < height):
            self._register_finish(car, "OUT")
        elif pygame.sprite.spritecollideany(car, self.Blocks.sprites) is not None:
            self._register_finish(car, "CRASH")
        else:
            tile = cell(car.pos)
            if tile != car.previous:
                previous = self.route[car.visited-1] if car.visited else cell(self.start_pos)
                if (car.visited < len(self.route) and tile == self.route[car.visited]
                        and previous == car.previous):
                    car.visited += 1
                car.previous = tile
            if self.gate_y_top <= y < self.gate_y_bottom:
                if prev_x < self.kill_x <= x:
                    self._register_finish(car, "WRONG_WAY")
                elif prev_x > self.finish_x >= x and car.visited == len(self.route):
                    self._register_finish(car, "FINISHED")

    def update(self, dt: float, keys) -> None:
        for field in self.inputs:
            field.update(dt)
        if not self.race_active:
            return
        # Stejný pevný krok jako při závodě celé třídy. Rychlost vykreslování
        # určuje pouze počet přepočtů v jednom snímku.
        self.accumulated += min(0.2, dt)
        while self.race_active:
            step = min(1 / STEPS_PER_SECOND, self.time_limit_s - self.race_time)
            if self.accumulated + 1e-12 < step:
                break
            self.accumulated -= step
            self._step(keys)

    def _step(self, keys) -> None:
        self.tick += 1
        next_time = min(self.tick / STEPS_PER_SECOND, self.time_limit_s)
        step = next_time - self.race_time
        self.race_time = next_time
        for car in self.cars:
            if car.running:
                self._advance(car, step, keys)
        # Započteme i dojezd v posledním, případně zkráceném, kroku.
        if self.race_time >= self.time_limit_s:
            for car in self.cars:
                if car.running:
                    self._register_finish(car, "TIMEOUT")

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(BLACK)
        if self.track is not None:
            self.track.tmap.draw(screen)
            self.Blocks.draw(screen)
            for x, color in ((self.kill_x, (255, 62, 62)), (self.finish_x, (16, 255, 105))):
                pygame.draw.line(screen, color, (x, self.gate_y_top), (x, self.gate_y_bottom), 3)
        self.cars_group.draw(screen)
        for car in self.cars:
            x, y = car.rect.center
            badge = self.font_small.render(str(car.number), True, BLACK)
            center = (x, y + (-17 if car.number == 1 else 17))
            pygame.draw.circle(screen, COLORS[car.number - 1], center, 10)
            screen.blit(badge, badge.get_rect(center=center))

        pygame.draw.rect(screen, (19, 26, 39), (self.side, 0, MAP_MENUSIZE, HEIGHT))

        def label(text, x, y, color=WHITE, font=None):
            screen.blit((font or self.font_small).render(text, True, color), (x, y))

        label("Souboj", self.x, 13, font=self.font)
        label("Trať", self.x, 45)
        label("Limit v sekundách", self.x, 106)
        for i, y in enumerate((180, 310)):
            try:
                team = self._entry(i).team
            except ValueError:
                team = "Vyberte tým"
            title = clean_text(f"#{i+1}  {team[:80]}")
            while title and self.font_small.size(title)[0] > self.width - 70:
                title = title[:-1]
            label(title, self.x+36, y+8, COLORS[i])
        for field in self.inputs:
            field.draw(screen)
        for button in self.buttons:
            button.draw(screen)

        if self.race_active:
            label(f"{self.race_time:.2f} / {self.time_limit_s:g} s", self.x, 561, font=self.font)
            for i, car in enumerate(self.cars):
                label(f"#{car.number}  {STATUS[car.status]}", self.x, 596 + 26*i, COLORS[i])
        elif self.results_lines:
            if not self.finished_count:
                title = "Bez vítěze"
            elif all(car.order == 1 for car in self.cars):
                title = "Remíza"
            else:
                winner = next(c for c in self.cars if c.order == 1)
                title = f"Vítěz je #{winner.number}"
            label(title, self.x, 561, font=self.font)
        else:
            label("Šipkami vyberte tým", self.x, 559)
            label("nebo zadejte třídu a .npz.", self.x, 582)
        label("Esc   Zpět do menu", self.x, HEIGHT - 36, (175, 193, 214))

        lines = [part for line in self.results_lines for part in textwrap.wrap(line, width=70)]
        result_count = len(lines)
        for message in self.error.splitlines():
            lines.extend(textwrap.wrap(message, width=70))
        if lines:
            pygame.draw.rect(screen, (19, 26, 39), (10, 10, self.side-20, 14+24*len(lines)), border_radius=5)
            for i, text in enumerate(lines):
                label(text, 20, 17+24*i, WHITE if i < result_count else (255, 168, 130))

    def event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
            self.scene_manager.set_menu()
            return
        if self.race_active:
            return
        for field in self.inputs:
            field.handle_event(event)
        for button in self.buttons:
            button.handle_event(event)

    def is_active(self) -> bool:
        return self.active

    def reset(self) -> None:
        self._reset_run()
