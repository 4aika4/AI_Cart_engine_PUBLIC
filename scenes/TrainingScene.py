"""Formulář studentského tréninku a průběžné výsledky."""
from __future__ import annotations

import math
import time
from functools import partial
from typing import Callable

import pygame

from constants import FPS, BLACK, WHITE, WIDTH, HEIGHT, MAP_MENUSIZE
from core.car_manager import Car_manager, model_path, working_name
from core.tracks import Track
from core.training_clock import TrainingClock
from core.training_lap import GATE_X, GATE_TOP, GATE_BOTTOM, STANDING_SECONDS
from my_sprites.AI_car import AI_car
from my_sprites.block import Blocks
from UI.Button import Button
from UI.TextInput import TextInput


DEFAULTS = dict(pocet_aut=10, pocet_generaci=3, cars_to_next=3, max_time=5.0,
                save_as="", load_from="")
LIGHT = (180, 203, 222)
ACCENT = (126, 213, 255)
WARNING = (255, 180, 138)
MONITOR_BOTTOM = 707
WAITING_LABEL = f"Stojí alespoň {STANDING_SECONDS:g} s"
CAR_COLORS = {
    "Jízda": (79, 235, 128),
    WAITING_LABEL: (255, 167, 63),
    "Nárazy": (255, 79, 79),
    "Protisměr / mimo": (146, 153, 164),
}


class _Action:
    def __init__(self, callback: Callable[[], object]):
        self.callback = callback

    def action(self) -> None:
        self.callback()


class Training:
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.active = True
        AI_car.set_atlas(scene_manager.vehicles_atlas)
        self.track: Track
        self.map_name = ""
        self.input_data = DEFAULTS.copy()
        self.cars_manager = Car_manager(**self.input_data)
        self.clock = TrainingClock()
        self.last_saved: dict[str, str] = {}
        self.confirm: tuple[str, bool, float] | None = None
        self.message = ""
        self.error = False
        self.x = WIDTH - MAP_MENUSIZE + 12
        self.width = MAP_MENUSIZE - 24
        half = (self.width - 8) // 2

        self.title = pygame.font.SysFont(None, 27)
        self.font = pygame.font.SysFont(None, 21)
        self.small = pygame.font.SysFont(None, 19)
        self.compact = pygame.font.SysFont(None, 16)
        self._message_lines: list[tuple[pygame.Surface, tuple[int, int]]] = []
        self._stat_labels: dict[str, pygame.Surface] = {}
        self.fields: dict[str, TextInput] = {}
        self.labels = {
            "pocet_aut": "Počet aut", "pocet_generaci": "Generace",
            "cars_to_next": "Postupuje", "save_as": "Uložit jako  ·  save_as",
            "max_time": "Čas v s", "load_from": "Načíst z  ·  load_from",
        }
        placeholders = {"save_as": "Automatický název", "load_from": "Jméno modelu"}
        for key, col, y in (("pocet_aut", 0, 82), ("pocet_generaci", 1, 82),
                            ("cars_to_next", 0, 135), ("save_as", 0, 188),
                            ("max_time", 1, 135), ("load_from", 0, 241)):
            size = self.width if key in placeholders else half
            rect = pygame.Rect(self.x + col * (half + 8), y, size, 31)
            field = TextInput(rect, self.font, placeholders.get(key, ""))
            if key not in placeholders:
                field.hint = f"{DEFAULTS[key]:g}"
            self.fields[key] = field
        self.text_inputs = list(self.fields.values())

        self.buttons = []
        actions = [
            ("START", self.start), ("PAUSE", self.pause_resume),
            ("NEXT GEN", self.next_generation), ("RESET", self.reset_run),
            ("SAVE", self.save), ("LOAD", self.load),
            ("SAVE BEST", lambda: self.save(record=True)), ("RELOAD SET", self.reload_settings),
        ]
        for i, (caption, callback) in enumerate(actions):
            pos = self.x + i % 2 * (half + 8), 283 + (i // 2) * 37
            self.buttons.append(Button(pos, (half, 32), caption, self.font,
                                       _Action(callback), caption))

        self.speed_buttons: dict[Button, float | None] = {}
        x = self.x
        for caption, speed, width in (("0,5×", 0.5, 46), ("1×", 1, 36), ("2×", 2, 36),
                                      ("4×", 4, 36), ("MAX", None, 46)):
            button = Button((x, 440), (width, 30), caption, self.small,
                            _Action(partial(self.clock.select, speed)), caption)
            self.buttons.append(button)
            self.speed_buttons[button] = speed
            x += width + 4

    @property
    def driving(self) -> bool:
        return self.cars_manager.running and not self.cars_manager.paused

    def set_track(self, track: Track) -> None:
        self.track = track
        self.map_name = track.name
        self.Blocks = track.blocks
        self._background: pygame.Surface | None = None
        self._background_key: tuple[int, bool] | None = None
        if isinstance(self.Blocks, Blocks):
            # Přípravu tabulky nezapočítáme do prvního kroku jízdy.
            self.Blocks.training_sensors()

    def restart(self) -> None:
        self.clock.select(1.0)
        self.input_data = DEFAULTS.copy()
        self.cars_manager = Car_manager(**self.input_data)
        self.cars_manager.set_track(self.track)
        for field in self.text_inputs:
            field.set_default("")
            field.focused = False
        self.fields["save_as"].hint = ""
        self._reflect_adjustments()
        self._refresh_load_hint()
        if self.cars_manager.route:
            self._message("Bránu u startu projeďte zprava doleva. Po celém kole auto pokračuje. "
                          "Pro další kola prodlužte čas generace.")
        else:
            self._message("Trať netvoří uzavřený okruh. Trénink poběží bez brány a počítání kol.")

    def _message(self, message: str, error: bool = False) -> None:
        self.clock.request_draw()
        self.message = " ".join(message.replace("\x00", " ").split()).encode("utf-8", "replace").decode()
        self.error = error
        # Legenda zabírá část panelu. Delší hlášky zachovají až sedm řádků.
        # Zalamování i vykreslení do paměti proběhne jen při změně zprávy.
        for font, step in ((self.small, 17), (self.compact, 12)):
            self._message_lines.clear()
            remaining = self.message
            for y in range(MONITOR_BOTTOM + 6, HEIGHT - step + 1, step):
                if not remaining:
                    break
                n = min(len(remaining), 80)
                while n > 1 and font.size(remaining[:n])[0] > self.width:
                    n -= 1
                if n < len(remaining):
                    space = remaining.rfind(" ", 0, n)
                    if space > 0:
                        n = space
                line = font.render(remaining[:n], True, WARNING if error else LIGHT)
                self._message_lines.append((line, (self.x, y)))
                remaining = remaining[n:].lstrip()
            if not remaining:
                break
        self.confirm = None

    def _refresh_load_hint(self) -> None:
        agent = self.scene_manager.get_brain_name()
        self.fields["load_from"].hint = self.last_saved.get(agent, "")

    def _sync(self, *, changed_settings: bool = False) -> None:
        m = self.cars_manager
        self._message(m.message, m.failed)
        if m.last_saved:
            self.last_saved[m.run_agent_name] = m.last_saved
            self._refresh_load_hint()
        old_target = self.input_data["save_as"]
        self.input_data = {key: getattr(m, key) for key in DEFAULTS}
        self.fields["save_as"].hint = m.save_as or ""
        field = self.fields["save_as"]
        if m.save_as and (changed_settings or (old_target != m.save_as and field.text == old_target)):
            field.set_default(m.save_as)

    def _read_settings(self, *, reload: bool = False) -> dict:
        base = self.input_data if reload else DEFAULTS
        settings = base.copy()
        for key, field in self.fields.items():
            value = field.text.strip()
            if key == "pocet_generaci" and reload:
                continue
            if not value:
                continue
            if key in ("save_as", "load_from"):
                settings[key] = model_path(value, for_load=key == "load_from").name
            elif key == "max_time":
                seconds = field.get_float()
                if seconds is None or not math.isfinite(seconds) or seconds <= 0:
                    raise ValueError("Čas musí být konečné kladné číslo, například 2,5.")
                settings[key] = seconds
            else:
                number = field.get_int()
                if number is None:
                    raise ValueError(f"{self.labels[key]} – zadejte celé číslo.")
                settings[key] = max(1, number)

        count = settings["pocet_aut"]
        # Bez explicitního požadavku ponecháme místo pro alespoň jednoho potomka.
        explicit = self.fields["cars_to_next"].text.strip()
        keep_all = reload and base["cars_to_next"] == base["pocet_aut"]
        ceiling = count if explicit or keep_all else max(1, count - 1)
        settings["cars_to_next"] = min(ceiling, settings["cars_to_next"])
        return settings

    def _reflect_adjustments(self) -> None:
        for key in ("pocet_aut", "pocet_generaci", "cars_to_next"):
            field = self.fields[key]
            if field.text.strip():
                field.set_default(str(self.input_data[key]))
            else:
                field.hint = str(self.input_data[key])

    def _begin(self, *, loading: bool) -> bool:
        try:
            values = self._read_settings()
            agent = self.scene_manager.get_brain_name()
            if loading and not values["load_from"]:
                values["load_from"] = self.last_saved.get(agent, "")
                if not values["load_from"]:
                    raise ValueError("Vyplňte jméno modelu v poli load_from.")
            candidate = Car_manager(**values)
            candidate.set_track(self.track)
            candidate.add_defaultbrain(self.scene_manager.get_brain())
            candidate.set_run_metadata(agent, self.map_name)
            ok = candidate.load(values["load_from"]) if loading else candidate.start()
            if not ok:
                self._message(candidate.message, True)
                return False
        except (ValueError, OSError) as exc:
            self._message(str(exc), True)
            return False

        self.cars_manager = candidate
        self.clock.reset()
        self._sync(changed_settings=True)
        self._reflect_adjustments()
        return True

    def start(self) -> bool:
        return self._begin(loading=False)

    def load(self) -> bool:
        return self._begin(loading=True)

    def pause_resume(self) -> None:
        if self.cars_manager.toggle_pause():
            self.clock.reset()
            self._message("Pozastaveno." if self.cars_manager.paused else "Trénink pokračuje.")
        else:
            self._message(self.cars_manager.message, True)

    def next_generation(self) -> None:
        self.cars_manager.next_generation()
        self.clock.reset()
        self._sync()

    def reset_run(self) -> None:
        self.cars_manager.reset_run()
        self.clock.reset()
        self._message("Běh i rekord vymazány. Uložené soubory zůstaly zachovány.")

    def stop(self) -> None:
        self.cars_manager.stop()

    def reload_settings(self) -> None:
        try:
            settings = self._read_settings(reload=True)
            del settings["pocet_generaci"]
            ok = self.cars_manager.reload_settings_and_next_generation(**settings)
        except (ValueError, OSError) as exc:
            self._message(str(exc), True)
            return
        self._sync(changed_settings=ok)
        if ok:
            self.clock.reset()
            self._reflect_adjustments()

    def save(self, *, record: bool = False) -> bool:
        m = self.cars_manager
        if not m.sprite_list or (record and m.best_parameters is None):
            self._message("Zatím není co uložit.", True)
            return False
        try:
            name = self.fields["save_as"].text.strip()
            path = model_path(name or working_name(m.run_agent_name))
            self.fields["save_as"].set_default(path.name)
            now = time.monotonic()
            replace = path.exists()
            if replace and not (self.confirm and self.confirm[:2] == (path.name, record)
                                and self.confirm[2] >= now):
                label = "SAVE BEST" if record else "SAVE"
                self._message(f"Přepsat {path.name}? Potvrďte opětovným stiskem {label} do 5 s.", True)
                self.confirm = (path.name, record, now + 5.0)
                return False
            ok = m.save(path.name, record=record, overwrite=replace)
        except (ValueError, OSError) as exc:
            self._message(str(exc), True)
            return False

        if ok:
            self.last_saved[m.run_agent_name] = path.name
            self._refresh_load_hint()
        self._message(m.message, m.failed)
        return ok

    def update(self, dt: float, keys) -> None:
        for field in self.text_inputs:
            field.update(dt)
        m = self.cars_manager
        previous = m.pustene, m.paused, m.cur_epoch
        # Mění se počet kroků mezi snímky, nikdy délka kroku uvnitř fyziky.
        if self.driving:
            start = m.total_time
            m.update(self.clock.steps / FPS, keys, self.Blocks, frame_budget=self.clock.budget)
            end = m.max_time if m.cur_epoch != previous[2] else m.total_time
            self.clock.record(end - start)
        if previous != (m.pustene, m.paused, m.cur_epoch):
            self._sync()
        if self.confirm and time.monotonic() > self.confirm[2]:
            self._message("Přepis zrušen. Původní soubor zůstal zachován.")

    def should_draw(self) -> bool:
        return not self.driving or self.clock.should_draw()

    def event(self, event: pygame.event.Event) -> None:
        if event.type in (pygame.KEYDOWN, pygame.TEXTINPUT, pygame.MOUSEBUTTONDOWN,
                          pygame.MOUSEBUTTONUP, pygame.WINDOWEXPOSED):
            self.clock.request_draw()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.scene_manager.set_menu()
                return
            self.confirm = None
        for button in self.buttons:
            button.handle_event(event)
        for field in self.text_inputs:
            field.handle_event(event)

    def _label(self, screen, text, y, color=WHITE, font=None, *, right=False, limit=None):
        font = font or self.font
        width = self.width if limit is None else limit
        text = str(text).replace("\x00", " ")[:160]
        if font.size(text)[0] > width:
            while text and font.size(text + "…")[0] > width:
                text = text[:-1]
            text += "…"
        label = font.render(text, True, color)
        x = self.x + self.width - label.get_width() if right else self.x
        screen.blit(label, (x, y))

    def _draw_track(self, screen: pygame.Surface) -> None:
        # Mapa i průhledné zábrany se skládají jen při změně trati.
        key = self.Blocks.revision, bool(self.cars_manager.route)
        if self._background is None or self._background_key != key:
            background = pygame.Surface((WIDTH - MAP_MENUSIZE, HEIGHT)).convert()
            background.fill(BLACK)
            self.track.tmap.draw(background)
            self.Blocks.draw(background)
            if self.cars_manager.route:
                self._draw_gate(background)
            self._background = background
            self._background_key = key
        screen.blit(self._background, (0, 0))

    def draw(self, screen: pygame.Surface) -> None:
        self._draw_track(screen)
        waiting = self.cars_manager.draw(screen)

        side = WIDTH - MAP_MENUSIZE
        pygame.draw.rect(screen, (19, 28, 40), (side, 0, MAP_MENUSIZE, HEIGHT))
        self._label(screen, "Trénink", 14, ACCENT, self.title)
        self._label(screen, self.scene_manager.get_brain_name() or "", 40)
        for key, field in self.fields.items():
            screen.blit(self.small.render(self.labels[key], True, LIGHT), (field.rect.x, field.rect.y - 17))
            field.draw(screen)
        for button in self.buttons:
            if button.ButtonID == "PAUSE":
                button.set_text("RESUME" if self.cars_manager.paused else "PAUSE")
            selected = button in self.speed_buttons and self.speed_buttons[button] == self.clock.speed
            button.draw(screen, selected=selected)
        self._label(screen, "Skutečné tempo", 476, LIGHT, self.small)
        rate = self.clock.rate if self.driving else None
        value = "–" if rate is None else f"{rate:.2f}×".replace(".", ",")
        self._label(screen, value, 476, ACCENT, self.small, right=True)
        self.draw_training_monitor(screen, waiting)
        for y in (432, 497, MONITOR_BOTTOM):
            pygame.draw.line(screen, (66, 86, 108), (self.x, y), (self.x + self.width, y))
        screen.blits(self._message_lines, False)

    @staticmethod
    def _draw_gate(screen: pygame.Surface) -> None:
        # Značka má jen informační funkci. Paprsky dál měří skutečné stěny.
        for y in range(GATE_TOP + 10, GATE_BOTTOM - 6, 15):
            points = [(GATE_X + 5, y - 5), (GATE_X - 3, y), (GATE_X + 5, y + 5)]
            pygame.draw.lines(screen, (17, 61, 57), False, points, 6)
            pygame.draw.lines(screen, (127, 255, 190), False, points, 3)

    def draw_training_monitor(self, screen: pygame.Surface, waiting: int) -> None:
        s = self.cars_manager.get_training_stats()
        current = s["generation"] + 1 if s["training_active"] else s["completed_generations"]
        state = "Pauza" if s["paused"] else "Běží" if s["running"] else "Stojí"
        self._label(screen, state, 18, LIGHT, right=True)
        self._label(screen, self.map_name, 505, ACCENT)
        def score_pair(first: float, second: float) -> str:
            precise = f"{first:.2f} / {second:.2f}"
            if self.small.size(precise)[0] <= self.width - 106:
                return precise
            return f"{first:.6g} / {second:.6g}"

        rows = [
            ("Generace", f"{current}/{s['generations_total']}"),
            ("Čas", f"{s['time']:.2f} / {s['max_time']:g} s"),
            ("Aktivní celkem", str(s["cars_active"])),
            ("Jízda", str(s["cars_active"] - waiting)),
            (WAITING_LABEL, str(waiting)),
            ("Nárazy", str(s["cars_crashed"])),
            ("Protisměr / mimo", f"{s['wrong_way_count']} / {s['out_count']}"),
            ("Nejvíc celých kol", "–" if s["max_laps"] is None else str(s["max_laps"])),
            ("Nejlepší / rekord", score_pair(s["best_score"], s["best_score_all"])
             if s["best_generation"] else f"{s['best_score']:.6g} / –"),
            ("Průměr / medián", score_pair(s["avg_score"], s["median_score"])),
            ("Bez zlepšení", str(s["stagnation_epochs"])),
        ]
        for i, (label, value) in enumerate(rows):
            y = 526 + 16 * i
            # Popisky včetně barevné legendy stačí vytvořit jednou za scénu.
            if label not in self._stat_labels:
                text = self.small.render(label, True, LIGHT)
                if label in CAR_COLORS:
                    item = pygame.Surface((text.get_width() + 16, 16), pygame.SRCALPHA)
                    pygame.draw.circle(item, CAR_COLORS[label], (5, 7), 5)
                    item.blit(text, (16, 0))
                    text = item
                self._stat_labels[label] = text
            caption = self._stat_labels[label]
            screen.blit(caption, (self.x, y))
            room = self.width - caption.get_width() - 6
            self._label(screen, value, y, WHITE, self.small, right=True, limit=room)

    def is_active(self) -> bool:
        return self.active

    def reset(self) -> None:
        self.reset_run()
