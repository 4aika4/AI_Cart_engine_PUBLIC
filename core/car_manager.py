"""Evoluční trénink. Dědí se jen údaje, které agent předává v get_parameters()."""
from __future__ import annotations

from datetime import datetime
import math
import os
from pathlib import Path
import tempfile
from time import perf_counter
from typing import Any, Callable

import numpy as np
import pygame

from constants import (
    PATH_SAVES, PATH_TRAINING_LOGS, PATH_TRAINING_PLOTS, TRAINING_PLOT_EVERY,
    FPS, TILESIZE, RAYCAST_ANGLES,
)
from core.CsvTilemap import GRID_SIZE, START_CELL
from core.course import Cell, lap_route
from core.TrainingLogger import TrainingLogger
from core.parameters import restore_snapshot, snapshot
from core.protocols import AgentProtocol
from core.training_lap import START_X, START_Y, StepReadings, TrainingCar
from my_sprites.AI_car import driving_commands

SPAWN_Y_JITTER_PX = 12


def model_path(name: str, *, for_load: bool = False) -> Path:
    """V tréninku jsou pole jmény souborů ve students/saves, bez cesty."""
    stem = name.strip()
    suffix = stem[-4:] if stem.lower().endswith(".npz") else ".npz"
    while stem.lower().endswith(".npz"):
        stem = stem[:-4].rstrip()
    if (not stem or stem.startswith(".") or stem.endswith(".") or not name.strip().isprintable()
            or any(c in stem for c in '/\\:*?"<>|')):
        raise ValueError("Zadejte jméno modelu bez cesty a zvláštních znaků.")
    # Při LOAD dodržet celý zadaný název. Např. v.npz a v.npz.npz
    # mohou být dva různé soubory. Příponu pouze doplníme, pokud chybí.
    filename = name.strip() if for_load and name.strip().lower().endswith(".npz") else stem + suffix
    path = Path(PATH_SAVES) / filename
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Model musí být běžný soubor ve students/saves.")
    return path


def working_name(agent: str, requested: str = "") -> str:
    """Pro nový pokus ani pro autosave nikdy nepřevzít existující soubor."""
    if requested.strip():
        target = model_path(requested)
        if not target.exists():
            return target.name
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    stem = f"{agent[:44] or 'agent'}_{stamp}"
    candidate = model_path(stem)
    n = 1
    while candidate.exists():
        candidate = model_path(f"{stem}_{n}")
        n += 1
    return candidate.name


def _write_model(path: Path, data: bytes, overwrite: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_bytes(data)
        if overwrite:
            os.replace(temp_path, path)
        else:
            # Atomické vytvoření selže i při kolizi vzniklé až během zápisu.
            os.link(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def _check_driving(brain: AgentProtocol) -> None:
    """Kontrolní agent stráví tři kroky mimo skutečnou populaci."""
    if not hasattr(brain, "NAME"):
        raise ValueError("Agent nemá atribut NAME.")
    if not np.isrealobj(brain.score) or not math.isfinite(brain.score):
        raise ValueError("Počáteční score musí být konečné číslo.")
    for step in range(3):
        brain.passcardata(START_X - step, START_Y, float(step))
        driving_commands(brain.decide([float(step)] * len(RAYCAST_ANGLES)))
        brain.calculate_score(step / TILESIZE, (step + 1) / FPS, 100_000)
        if not np.isrealobj(brain.score) or not math.isfinite(brain.score):
            raise ValueError("calculate_score nenastavil konečné score.")


class Car_manager:
    def __init__(self, pocet_aut: int, pocet_generaci: int, max_time: float,
                 cars_to_next: int, save_as: str, load_from: str):
        self.setup(pocet_aut, pocet_generaci, max_time, cars_to_next, save_as, load_from)
        self.defaultbrain: Callable[[], AgentProtocol]
        self.run_agent_name = ""
        self.run_map_name = ""
        self.sprite_list: list[TrainingCar] = []
        self.sprite_running = pygame.sprite.Group()
        self.best_cars_list: list[TrainingCar] = []
        self.route: list[Cell] = []
        self.training_logger: TrainingLogger | None = None
        self.last_saved = ""
        self.message = ""
        self.failed = False
        self.reset_run()

    def setup(self, pocet_aut: int, pocet_generaci: int, max_time: float,
              cars_to_next: int, save_as: str, load_from: str) -> None:
        if not math.isfinite(max_time) or max_time <= 0:
            raise ValueError("max_time musí být kladné konečné číslo.")
        self.pocet_aut = max(1, int(pocet_aut))
        self.pocet_generaci = max(1, int(pocet_generaci))
        self.max_time = float(max_time)
        self.cars_to_next = max(1, min(int(cars_to_next), self.pocet_aut))
        self.save_as = save_as
        self.load_from = load_from

    def set_run_metadata(self, agent_name: str = "", map_name: str = "") -> None:
        self.run_agent_name = str(agent_name or "").strip()
        self.run_map_name = str(map_name or "").strip()

    def add_defaultbrain(self, brain: Callable[[], AgentProtocol]) -> None:
        self.defaultbrain = brain
        self.run_agent_name = getattr(brain, "__name__", "agent")

    def set_track(self, track) -> None:
        try:
            self.route = lap_route(track.tmap.grid, (START_CELL[0], START_CELL[1] + 1))
        except ValueError:
            # V editoru lze připravit i otevřenou zkušební trať.
            self.route = []

    def _notify(self, message: str, *, error: bool = False) -> bool:
        self.message = message
        self.failed = error
        print(message)
        return not error

    def _start_training_logger(self, mode: str) -> None:
        self.training_logger = TrainingLogger(
            PATH_TRAINING_LOGS, PATH_TRAINING_PLOTS, plot_every=TRAINING_PLOT_EVERY,
            agent_name=self.run_agent_name, map_name=self.run_map_name,
            save_as=self.save_as, load_from=self.load_from, mode=mode,
        )

    @staticmethod
    def _car(brain: AgentProtocol, jitter: bool = True) -> TrainingCar:
        y = START_Y
        angle = 180
        if jitter:
            y += int(np.random.randint(-SPAWN_Y_JITTER_PX, SPAWN_Y_JITTER_PX + 1))
            angle += int(np.random.randint(-45, 45))
        return TrainingCar(START_X, y, 10, 20, brain, angle)

    def start(self) -> bool:
        return self._begin(None)

    def load(self, file: str = "") -> bool:
        if not file.strip():
            return self._notify("Vyplňte load_from.", error=True)
        return self._begin(file)

    def _begin(self, file: str | None) -> bool:
        # Ani neúspěšný přímý LOAD nesmí zrušit existující trénink.
        try:
            path = model_path(file, for_load=True) if file else None
            if path is not None and not path.is_file():
                raise ValueError(f"Model {path.name} nebyl nalezen.")
            # Kontrolní vůz a celá populace musí dostat tutéž verzi souboru.
            weights = path.read_bytes() if path is not None else None
            probe = self.defaultbrain()
            if weights is not None:
                restore_snapshot(probe, weights)
            _check_driving(probe)

            cars = []
            for i in range(self.pocet_aut):
                brain = self.defaultbrain()
                if weights is not None:
                    restore_snapshot(brain, weights)
                    if i:
                        brain.mutate()
                # První vůz při LOAD porovnáváme s totožným startem v závodě.
                cars.append(self._car(brain, jitter=weights is None or i > 0))
            target = working_name(self.run_agent_name, self.save_as)
        except Exception as exc:
            source = f" · {file}" if file else ""
            return self._notify(f"{self.run_agent_name}{source} · {exc}", error=True)

        self.reset_run()
        self.save_as = target
        self.load_from = path.name if path is not None else ""
        self.sprite_list = cars
        self.sprite_running.add(*cars)
        self._start_training_logger("load" if path else "start")
        self.running = self.pustene = True
        return self._announce_population()

    def _announce_population(self) -> bool:
        text = f"Automaticky uložíme vítěze poslední generace do {self.save_as}"
        if self.cur_epoch + 1 < self.pocet_generaci and self.cars_to_next == self.pocet_aut:
            text = "Všechna auta postupují. Při stejném počtu aut další generace nemutuje. " + text
        return self._notify(text)

    def score_cars(self) -> None:
        self.best_cars_list = sorted(self.sprite_list, key=lambda car: car.brain.score, reverse=True)

    def get_sprite_group(self) -> pygame.sprite.Group:
        return self.sprite_running

    def draw(self, screen: pygame.Surface) -> int:
        """Při překrytí je jedoucí auto nahoře. Pořadí populace se nemění."""
        retired, waiting, driving = [], [], []
        for car in self.sprite_list:
            layer = retired if not car.running else waiting if car.waiting else driving
            layer.append((car.image, car.rect))
        screen.blits(retired, False)
        screen.blits(waiting, False)
        screen.blits(driving, False)
        return len(waiting)

    def stop(self) -> None:
        self.running = self.pustene = self.paused = False

    def toggle_pause(self) -> bool:
        if not self.pustene:
            return self._notify("Nejdřív spusťte trénink.", error=True)
        self.paused = not self.paused
        return True

    def reset_run(self) -> bool:
        self.stop()
        self.cur_epoch = 0
        self.total_time = 0.0
        self._tick = 0
        self._accumulated = 0.0
        self.sprite_running.empty()
        self.sprite_list = []
        self.best_cars_list = []
        self.training_logger = None
        self.failed = False
        self.message = ""
        self.reset_monitoring()
        return True

    def next_generation(self) -> bool:
        return self._finish_current_epoch()

    def reload_settings_and_next_generation(self, *, pocet_aut: int, max_time: float,
                                            cars_to_next: int, save_as: str, load_from: str) -> bool:
        return self._finish_current_epoch(dict(
            pocet_aut=pocet_aut, max_time=max_time, pocet_generaci=self.pocet_generaci,
            cars_to_next=cars_to_next, save_as=save_as, load_from=load_from,
        ))

    def autosave(self) -> bool:
        try:
            self.save_as = working_name(self.run_agent_name, self.save_as)
        except (OSError, ValueError) as exc:
            return self._notify(f"Uložení selhalo. {exc}", error=True)
        return self.save(self.save_as)

    def save(self, file: str, *, record: bool = False, overwrite: bool = False) -> bool:
        if not self.sprite_list:
            return self._notify("Není co uložit. Spusťte nebo načtěte trénink.", error=True)
        try:
            path = model_path(file)
            if record:
                if self.best_parameters is None:
                    return self._notify("Zatím není dokončena žádná generace.", error=True)
                data = self.best_parameters
                label = f"Rekord z generace {self.best_generation}"
            elif self.final_parameters is not None:
                data = self.final_parameters
                label = f"Vítěz generace {self.cur_epoch + 1}"
            else:
                self.score_cars()
                data = snapshot(self.best_cars_list[0].brain)
                label = f"Vítěz generace {self.cur_epoch + 1}"
            _write_model(path, data, overwrite)
        except FileExistsError:
            return self._notify(f"Soubor {file} už existuje. Zvolte jiné jméno.", error=True)
        except Exception as exc:
            return self._notify(f"Uložení selhalo. {exc}", error=True)

        self.last_saved = path.name
        return self._notify(f"{label} uložen do {path.name}")

    def update(self, dt: float, keys, blocks, *, frame_budget: float | None = None) -> None:
        if not self.running or self.paused or not math.isfinite(dt) or dt <= 0:
            return
        # Každé rozhodnutí i kontrola stěn má stejný krok jako v benchmarku.
        # Čas kreslení nebo zápisu grafu nesmí posunout auto přes celou zeď.
        self._accumulated += dt
        deadline = None
        if frame_budget is not None:
            # V okně se počítá krátká dávka úplných kroků.
            self._accumulated = min(self._accumulated, 0.2)
            deadline = perf_counter() + frame_budget
        while self.running and not self.paused:
            now = min((self._tick + 1) / FPS, self.max_time)
            step = now - self.total_time
            if self._accumulated + 1e-12 < step:
                break
            self._accumulated -= step
            if step > 0:
                self._drive(step, keys, blocks)
                if not self.running:
                    return
                self.total_time = now
                self._tick += 1
            if self.total_time >= self.max_time:
                self._finish_current_epoch()
                break
            if deadline is not None and perf_counter() >= deadline:
                # Zbytek dávky nesmí po haváriích zrychlit následující snímek.
                # Simulační čas se posunul jen o skutečně provedené kroky.
                self._accumulated = 0.0
                break

    def _drive(self, dt: float, keys, blocks) -> None:
        if not self.sprite_running:
            return
        # Stejné obdélníky jako u spritecollideany. Po dobu jednoho kroku
        # zůstávají zdi stejné pro celou populaci, i na vlastní mapě.
        walls = [wall.rect for wall in blocks.sprites]
        # Tabulka patří jedinému kroku jedné populace. Každý mozek přesto
        # provede všechny své metody, i když se poloha auta vůbec nezměnila.
        readings: StepReadings = {}
        for car in list(self.sprite_running):
            previous_x = car.pos.x
            car.step_readings = readings
            try:
                car.update(dt, keys, blocks)
                if not np.isrealobj(car.brain.score) or not math.isfinite(car.brain.score):
                    raise ValueError("score musí být konečné číslo.")
            except Exception as exc:
                self.stop()
                self._notify(f"{self.run_agent_name} · jízda přerušena · {exc}", error=True)
                return
            finally:
                car.step_readings = None
            if car.rect.collidelist(walls) != -1:
                car.stop_reason = "CRASH"
            elif not (0 <= car.pos.x < GRID_SIZE * TILESIZE and 0 <= car.pos.y < GRID_SIZE * TILESIZE):
                car.stop_reason = "OUT"
            else:
                car.check_gate(previous_x, self.route)
            if not car.running or car.stop_reason:
                car.retire()
                self.sprite_running.remove(car)

    def _offspring(self, count: int, parents: int, winner: bytes) -> list[TrainingCar]:
        keep = min(parents, len(self.best_cars_list), count)
        inherited = [winner] + [snapshot(c.brain) for c in self.best_cars_list[1:keep]]
        cars = []
        for i in range(count):
            brain = self.defaultbrain()
            restore_snapshot(brain, inherited[i % keep])
            if i >= keep:
                brain.mutate()
            cars.append(self._car(brain, jitter=0 < i < keep))
        return cars

    def _finish_current_epoch(self, changes: dict[str, Any] | None = None) -> bool:
        if not self.pustene or not self.sprite_list:
            return self._notify("Nejdřív spusťte trénink.", error=True)
        more = self.cur_epoch + 1 < self.pocet_generaci
        # Připravit potomky odděleně. Starý běh, parametry i CSV se zatím nemění.
        try:
            self.score_cars()
            winner = snapshot(self.best_cars_list[0].brain)
            if more:
                count, parents = self.pocet_aut, self.cars_to_next
                if changes:
                    count = max(1, int(changes["pocet_aut"]))
                    parents = max(1, min(count, int(changes["cars_to_next"])))
                    if not math.isfinite(changes["max_time"]) or changes["max_time"] <= 0:
                        raise ValueError("Neplatný čas.")
                    changes["save_as"] = working_name(self.run_agent_name, changes["save_as"])
                next_cars = self._offspring(count, parents, winner)
            else:
                self.save_as = working_name(self.run_agent_name, self.save_as)
                if self.training_logger:
                    self.training_logger.save_as = self.save_as
        except Exception as exc:
            self.paused = True
            return self._notify(f"Generaci se nepodařilo dokončit. {exc}", error=True)

        self.record_generation_stats(winner)
        if not more:
            self.final_parameters = winner
            self.stop()
            logger = self.training_logger
            if logger and logger.plot_every and len(logger.rows) % logger.plot_every:
                logger.save_plot()
            return self.autosave()

        if changes:
            self.setup(**changes)
            if self.training_logger:
                self.training_logger.save_as = self.save_as
        self.sprite_running.empty()
        self.sprite_list = next_cars
        self.sprite_running.add(*next_cars)
        self.total_time = 0.0
        self._tick = 0
        self._accumulated = 0.0
        self.cur_epoch += 1
        self.paused = False
        return self._announce_population()

    def reset_monitoring(self) -> None:
        self.best_parameters: bytes | None = None
        self.final_parameters: bytes | None = None
        self.best_generation = 0
        self.best_score_all = float("-inf")
        self.stagnation_epochs = 0
        self.completed_generations = 0
        self.last_generation_best_score = 0.0
        self.last_generation_avg_score = 0.0
        self.last_generation_median_score = 0.0
        self.last_generation_crashed_count = 0

    def _score_values(self) -> list[float]:
        # Monitor se vykresluje i po přerušení jízdy kvůli chybě v calculate_score.
        scores = []
        for car in self.sprite_list:
            try:
                score = float(car.brain.score)
            except (TypeError, ValueError, OverflowError, AttributeError):
                continue
            if math.isfinite(score):
                scores.append(score)
        return scores

    def _score_summary(self) -> tuple[float, float, float]:
        scores = self._score_values()
        if not scores:
            return 0.0, 0.0, 0.0
        # I dvě konečná skóre mohou při součtu před dělením přetéct.
        scores.sort()
        n = len(scores)
        try:
            mean = math.fsum(scores) / n
        except OverflowError:
            scale = max(abs(scores[0]), abs(scores[-1]))
            mean = (math.fsum(v / scale for v in scores) / n) * scale
        lo, hi = scores[(n - 1) // 2], scores[n // 2]
        median = (lo + hi) / 2 if math.isfinite(lo + hi) else lo / 2 + hi / 2
        return scores[-1], mean, median

    def record_generation_stats(self, winner: bytes) -> None:
        best, avg, median = self._score_summary()
        self.last_generation_best_score = best
        self.last_generation_avg_score = avg
        self.last_generation_median_score = median
        self.last_generation_crashed_count = sum(c.stop_reason == "CRASH" for c in self.sprite_list)
        self.completed_generations += 1

        if best > self.best_score_all:
            self.best_score_all = best
            self.best_generation = self.cur_epoch + 1
            self.best_parameters = winner
            self.stagnation_epochs = 0
        else:
            self.stagnation_epochs += 1

        if self.training_logger is not None:
            self.training_logger.log_generation(self.get_training_stats())

    def get_training_stats(self) -> dict[str, Any]:
        best, avg, median = self._score_summary()
        best_all = best if self.best_parameters is None else self.best_score_all
        total = len(self.sprite_list)
        active = len(self.sprite_running)
        crashed = sum(c.stop_reason == "CRASH" for c in self.sprite_list)

        return {
            "running": self.running,
            "training_active": self.pustene,
            "paused": self.paused,
            "generation": self.cur_epoch,
            "generations_total": self.pocet_generaci,
            "completed_generations": self.completed_generations,
            "time": self.total_time,
            "max_time": self.max_time,
            "cars_total": total,
            "cars_active": active,
            "cars_crashed": crashed,
            "wrong_way_count": sum(c.stop_reason == "WRONG_WAY" for c in self.sprite_list),
            "out_count": sum(c.stop_reason == "OUT" for c in self.sprite_list),
            "max_laps": max((c.laps for c in self.sprite_list), default=0) if self.route else None,
            "best_score": best,
            "best_score_all": best_all,
            "best_generation": self.best_generation,
            "avg_score": avg,
            "median_score": median,
            "last_generation_best_score": self.last_generation_best_score,
            "last_generation_avg_score": self.last_generation_avg_score,
            "last_generation_median_score": self.last_generation_median_score,
            "last_generation_crashed_count": self.last_generation_crashed_count,
            "stagnation_epochs": self.stagnation_epochs,
            "save_as": self.save_as,
        }
