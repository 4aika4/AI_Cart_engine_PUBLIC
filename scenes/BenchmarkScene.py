"""Společný závod. Odevzdané mozky rozhodují o řízení, hru a výsledek řídí tato scéna."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime
import math
from pathlib import Path
import textwrap

import pygame

from constants import EMPTY_TILE, TILESIZE, WIDTH, HEIGHT, MAP_MENUSIZE
from core.course import cell, lap_route
from core.race import AgentError, check_brain, start_brain
from core.results import clean_text, csv_stem, finish_time_format, ranked, save_csv
from core.roster import Entry, examples_available, parse_manual, read_roster
from my_sprites.AI_car import AI_car
from scenes.benchmark_labels import RaceNumbers
from UI.TextInput import TextInput

HZ = 45
LEFT = WIDTH - MAP_MENUSIZE
DARK, PANEL, WHITE = (14, 31, 41), (27, 51, 65), (242, 248, 249)
MINT, GOLD, RED = (109, 234, 194), (255, 215, 104), (255, 160, 137)
GRAY = (181, 202, 212)
STATUS = {"FINISHED": "Cíl", "TIMEOUT": "Limit", "CRASH": "Havárie", "OUT": "Mimo mapu",
          "DNS": "Nestartoval", "ERROR": "Chyba agenta", "RUNNING": "Jede", "STOP": "Přerušeno"}


class BenchmarkScene:
    def __init__(self, scene_manager):
        self.scene_manager = scene_manager
        self.active = True
        self.font = pygame.font.SysFont(None, 32, bold=True)
        self.body = pygame.font.SysFont(None, 23)
        self.small = pygame.font.SysFont(None, 19)
        self.bold = pygame.font.SysFont(None, 21, bold=True)
        self.numbers = RaceNumbers(pygame.Rect(0, 0, LEFT, HEIGHT), pygame.font.SysFont(None, 22, bold=True), GOLD, DARK)
        self.fields = []

        def field(y, label, value="", x=14, width=212, hint=""):
            inp = TextInput(pygame.Rect(LEFT + x, y, width, 29), self.body, hint)
            inp.set_default(value)
            self.fields.append((label, inp))
            return inp

        self.input_map = field(53, "Trať", "DefaultRace")
        self.input_finish_row = field(106, "Cíl · řádek", "8", width=100)
        self.input_finish_col = field(106, "Sloupec", "5", x=126, width=100)
        self.input_time_limit = field(159, "Limit (s)", "50", width=100)
        self.input_seed = field(159, "Seed", "42", x=126, width=100)
        self.input_agents_file = field(307, "Soupiska", "trida")
        self.input_engines = field(359, "Ručně · prázdná soupiska", hint="Třída:soubor.npz")
        self.input_output = field(411, "Výsledky CSV", hint="automatický název")
        self.lap = True
        self.track = self.Blocks = self.start_pos = self.finish_rect = None
        self.finish_row, self.finish_col = 8, 5
        self.time_limit_s = 50.0
        self.seed = 42
        self.route = []
        self.cars_group = pygame.sprite.Group()
        self.cars: list[AI_car] = []
        self.entries: list[Entry] = []
        self.benchmark_active = False
        self.benchmark_time = 0.0
        self.page = 0
        self.message = ""
        self.results = []
        self.results_lines = []
        self.last_saved_path: Path | None = None
        self.review = None
        self.review_identity = []
        self.detail = ""
        self.output = ""
        self.busy = False
        self.load_map()

    def is_active(self):
        return self.active

    def close(self):
        self.benchmark_active = False
        for car in self.cars:
            if car.running:
                car.running = False
                car.brain.close()

    def _clear(self):
        self.close()
        self.cars_group.empty()
        self.numbers.reset()
        self.cars.clear()
        self.entries.clear()
        self.results.clear()
        self.results_lines.clear()
        self.last_saved_path = self.review = None
        self.review_identity = []
        self.detail = ""
        self.page = 0
        self.benchmark_time = 0.0
        self.message = ""

    @property
    def unsaved(self):
        return bool(self.results and self.last_saved_path is None)

    def retry_save(self):
        if self.unsaved:
            self.output = self.input_output.text.strip()
            self._save_results()

    def restart(self):
        self.active = True
        self.load_map()

    def roster(self) -> list[Entry]:
        source = self.input_agents_file.text.strip()
        if source:
            return read_roster(source)
        if not self.input_engines.text.strip():
            raise ValueError("Vyberte soupisku nebo vyplňte dvojice ručně.")
        return parse_manual(self.input_engines.text)

    def _form(self):
        return self.lap, tuple(inp.text for _, inp in self.fields)

    def _options(self):
        try:
            limit = float((self.input_time_limit.text.strip() or "50").replace(",", "."))
            seed = int(self.input_seed.text.strip() or "42")
        except ValueError as exc:
            raise ValueError("Zkontrolujte číselný limit a celé číslo seed.") from exc
        if not math.isfinite(limit) or limit <= 0 or not 0 <= seed < 2**32:
            raise ValueError("Limit musí být kladný a konečný. Seed je 0 až 4294967295.")
        csv_stem(self.input_output.text)
        self.output = self.input_output.text.strip()
        self.time_limit_s, self.seed = limit, seed

    def _track(self):
        track = self.scene_manager.prepare_track(self.input_map.text.strip() or "DefaultRace")
        grid = track.tmap.grid
        try:
            row = int(self.input_finish_row.text.strip() or "8")
            col = int(self.input_finish_col.text.strip() or "5")
        except ValueError as exc:
            raise ValueError("Souřadnice cíle musí být celá čísla.") from exc
        if not (0 <= row < len(grid) and 0 <= col < len(grid[row])):
            raise ValueError(f"Cíl je mimo mapu. Řádek 0–{len(grid)-1}, sloupec 0–{len(grid[0])-1}.")
        if grid[row][col] in (EMPTY_TILE, "road_dirt42"):
            raise ValueError("Cíl musí být na silnici mimo start.")
        route = lap_route(grid, (row, col)) if self.lap else [(row, col)]
        return track, row, col, route

    def load_map(self):
        if self.benchmark_active or self.unsaved:
            return False
        self._clear()
        self.has_examples = examples_available()
        try:
            track, row, col, route = self._track()
        except ValueError as exc:
            self.track = self.Blocks = self.start_pos = self.finish_rect = None
            self.route = []
            self.message = str(exc)
            return False
        self.scene_manager.use_track(track)
        AI_car.set_atlas(self.scene_manager.vehicles_atlas)
        self.track, self.Blocks, self.start_pos = track, track.blocks, track.start_pos
        self.finish_row, self.finish_col = row, col
        self.route = route
        self.finish_rect = pygame.Rect(col*TILESIZE, row*TILESIZE, TILESIZE, TILESIZE)
        return True

    def _prepare(self, *, testing):
        """Omezená souběžnost zrychlí start třídy, okno během kontroly dál překresluje."""
        ready = {}
        self.busy = True
        with ThreadPoolExecutor(max_workers=5) as pool:
            jobs = {}
            for n, entry in enumerate(self.entries, 1):
                if not entry.error:
                    job = (pool.submit(check_brain, entry, self.seed) if testing else
                           pool.submit(start_brain, entry, self.seed, checked=True))
                    jobs[job] = n
            pending = set(jobs)
            while pending:
                done, pending = wait(pending, timeout=0.1)
                for job in done:
                    n = jobs[job]
                    try:
                        ready[n] = job.result()
                    except AgentError as exc:
                        self.entries[n-1].reject(clean_text(str(exc)))
                if getattr(self.scene_manager, "cur_scene", None) is self and pygame.display.get_surface() is not None:
                    self.message = f"{'Kontroluji' if testing else 'Připravuji start'}  {len(jobs)-len(pending)} / {len(jobs)}"
                    pygame.event.pump()
                    self.draw(self.scene_manager.screen)
                    pygame.display.flip()
        self.busy = False
        self.message = ""
        return ready

    def check_roster(self):
        if self.benchmark_active or not self.load_map():
            return False
        try:
            self._options()
            self.entries = self.roster()
        except ValueError as exc:
            self.message = str(exc)
            return False
        self.review_identity = self._identity(self.entries)
        self._prepare(testing=True)
        self.review = self._form()
        bad = sum(bool(e.error) for e in self.entries)
        self.message = (f"Chyby u {bad} z {len(self.entries)} týmů. Opravte je a zopakujte kontrolu."
                        if bad else f"Ověřeno {len(self.entries)} týmů. Po kontrole seznamu zvolte START.")
        for e in self.entries:
            if e.error:
                print(f"{e.line} · {e.team} · {e.error}")
        return bad == 0

    @staticmethod
    def _identity(entries):
        return [(e.line, e.team, e.agent, e.save, e.folder, e.source, e.error) for e in entries]

    def start_benchmark(self, *, skip_invalid=False):
        if self.benchmark_active:
            return False
        if self.review != self._form():
            self.check_roster()
            return False  # První stisk pouze ukáže, co bude ve skutečnosti závodit.
        if any(e.error for e in self.entries) and not skip_invalid:
            self.message = "Opravte dvojice nebo potvrďte vynechání označených týmů."
            return False
        try:
            if (self._track()[0].sha256 != self.track.sha256 or
                    self._identity(self.roster()) != self.review_identity):
                raise ValueError("Mapa nebo soupiska se změnila. Opakujte kontrolu.")
        except ValueError as exc:
            self.review = None
            self.message = str(exc)
            return False
        expected = sum(not e.error for e in self.entries)
        brains = self._prepare(testing=False)
        if len(brains) != expected or not brains:
            for brain in brains.values():
                brain.close()
            self.message = "Start zastaven. Zkontrolujte chyby a opakujte kontrolu."
            self.review = None
            return False
        self.page = self.tick = 0
        self.accumulated = 0.0
        self.review = None
        for number, brain in sorted(brains.items()):
            car = AI_car(*self.start_pos, 10, 20, brain)
            car.benchmark_order = number
            car.entry = self.entries[number - 1]
            car.finish_time, car.has_finished = None, False
            car.status, car.error = "RUNNING", ""
            car.progress = 0
            car.previous = cell(car.pos)
            self.cars.append(car)
            self.cars_group.add(car)
        self.run = dict(run_id=datetime.now().strftime("%Y%m%d_%H%M%S_%f"),
                        seed=self.seed, step_hz=HZ, map_name=self.track.name,
                        map_sha256=self.track.sha256, mode="lap" if self.lap else "tile",
                        finish_row=self.finish_row, finish_col=self.finish_col,
                        time_limit_s=self.time_limit_s, checkpoints_required=len(self.route))
        self.benchmark_active = True
        return True

    def _check_finish(self, car):
        here = cell(car.pos)
        if here == car.previous:
            return False
        if not self.lap:
            car.progress = int(here == self.route[0])
        else:
            required_from = self.route[car.progress-1] if car.progress else cell(self.start_pos)
            if here == self.route[car.progress] and car.previous == required_from:
                car.progress += 1
        car.previous = here
        return car.progress == len(self.route)

    def _stop(self, car, status):
        car.status = status
        car.has_finished = True
        car.running = False
        if status == "FINISHED":
            car.finish_time = self.benchmark_time
        car.brain.close()

    def _step(self, keys):
        self.tick += 1
        now = min(self.time_limit_s, self.tick / HZ)
        dt = now - self.benchmark_time
        self.benchmark_time = now
        for car in self.cars:
            if not car.running:
                continue
            try:
                car.update(dt, keys, self.Blocks)
            except AgentError as exc:
                car.error = clean_text(str(exc))
                self._stop(car, "ERROR")
                continue
            if pygame.sprite.spritecollideany(car, self.Blocks.sprites):
                self._stop(car, "CRASH")
            elif not (0 <= car.pos.x < self.Blocks.image.get_width() and 0 <= car.pos.y < self.Blocks.image.get_height()):
                self._stop(car, "OUT")
            elif self._check_finish(car):
                self._stop(car, "FINISHED")
            elif now >= self.time_limit_s:
                self._stop(car, "TIMEOUT")
        if not any(car.running for car in self.cars):
            self.finish_run()

    def update(self, dt, keys):
        for _, inp in self.fields:
            inp.update(dt)
        if self.benchmark_active:
            self.accumulated += min(0.2, dt)
            while self.benchmark_active:
                step = min(1/HZ, self.time_limit_s - self.benchmark_time)
                if self.accumulated + 1e-12 < step:
                    break
                self.accumulated -= step
                self._step(keys)

    def finish_run(self):
        if not self.benchmark_active:
            return
        for car in self.cars:
            if car.running:
                self._stop(car, "STOP")
        self.benchmark_active = False
        self.page = 0
        self.results = ranked(self.entries, self.cars, self.run)
        time_format = finish_time_format(row["finish_time_s"] for row in self.results)
        self.results_lines = [self._line(row, time_format) for row in self.results]
        self._save_results()

    @staticmethod
    def _line(row, time_format):
        t = row["finish_time_s"]
        time = f"  {t:{time_format}} s" if t is not None else ""
        return f"{row['rank'] or '–'}   #{row['benchmark_order']}  {row['team']}   ·   {STATUS[row['status']]}{time}"

    def _save_results(self):
        try:
            self.last_saved_path = save_csv(self.results, self.output)
            self.message = "Uloženo do " + self.last_saved_path.as_posix()
            print(self.message)
        except (OSError, ValueError) as exc:
            self.message = f"CSV nelze uložit. {exc} Opravte název či oprávnění a zvolte ULOŽIT ZNOVU."


    # Uživatelské rozhraní
    def _buttons(self):
        def choose(source):
            self._clear()
            self.input_agents_file.set_default(source)
            self.input_engines.set_default("")

        def mode():
            self.lap = not self.lap
            self.load_map()

        def button(y, label, action, x=14, width=212, color=PANEL):
            return pygame.Rect(LEFT + x, y, width, 34), label, action, color
        if self.unsaved:
            return [button(452, "ULOŽIT ZNOVU", self.retry_save, color=(135, 64, 34))]
        if self.benchmark_active:
            return [button(452, "UKONČIT JÍZDU", self.finish_run)]
        buttons = [
            button(198, "OKRUH" if self.lap else "POLÍČKO", mode, width=100),
            button(198, "NAČÍST", self.load_map, x=126, width=100),
            button(246, "TŘÍDA", lambda: choose("trida"), width=100 if self.has_examples else 212),
            button(452, "KONTROLA", self.check_roster, color=(36, 101, 111)),
        ]
        if self.has_examples:
            buttons.insert(3, button(246, "UKÁZKY", lambda: choose("ukazky"), x=126, width=100))
        if self.review == self._form():
            if any(item.error for item in self.entries):
                if any(not item.error for item in self.entries):
                    buttons.append(button(495, "VYNECHAT + START", lambda: self.start_benchmark(skip_invalid=True),
                                          color=(135, 64, 34)))
            else:
                buttons.append(button(495, "START", self.start_benchmark, color=(19, 122, 91)))
        return buttons

    @staticmethod
    def _fit(font, value, width):
        value = clean_text(" ".join(str(value).split())[:500])
        if font.size(value)[0] <= width:
            return value
        while value and font.size(value + "…")[0] > width:
            value = value[:-1]
        return value + "…"

    def _label(self, screen, font, value, x, y, color=WHITE, width=710):
        screen.blit(font.render(self._fit(font, value, width), True, color), (x, y))

    def _pages(self):
        count = len(self.cars) if self.benchmark_active else len(self.entries)
        return max(1, math.ceil(count / (5 if self.benchmark_active else 10)))

    def _draw_sidebar(self, screen):
        pygame.draw.rect(screen, DARK, (LEFT, 0, MAP_MENUSIZE, HEIGHT))
        self._label(screen, self.font, "Benchmark", LEFT+14, 6)
        if self.benchmark_active:
            self._label(screen, self.bold, "Číslo a tým  ·  průjezd", LEFT+14, 53, MINT)
            start = self.page*5
            for i, car in enumerate(self.cars[start:start+5]):
                y = 81 + i*68
                pygame.draw.rect(screen, PANEL, (LEFT+10, y, 220, 61), border_radius=5)
                self._label(screen, self.bold, f"#{car.benchmark_order}  {car.entry.team}", LEFT+18, y+9, WHITE, 205)
                self._label(screen, self.small, f"{STATUS[car.status]}   ·   {car.progress}/{len(self.route)}",
                            LEFT+18, y+34, GOLD if car.running else GRAY, 205)
        for label, field in self.fields if not self.benchmark_active else []:
            self._label(screen, self.small, label, field.rect.x, field.rect.y-16, GRAY)
            screen.set_clip(field.rect)
            field.draw(screen)
            screen.set_clip(None)
        for rect, label, _, color in self._buttons():
            pygame.draw.rect(screen, color, rect, border_radius=6)
            pygame.draw.rect(screen, MINT if rect.collidepoint(pygame.mouse.get_pos()) else (66, 104, 119),
                             rect, width=1, border_radius=6)
            txt = self.bold.render(label, True, WHITE)
            screen.blit(txt, txt.get_rect(center=rect.center))
        if self.track:
            self._label(screen, self.bold, self.track.name, LEFT+14, 550, MINT, 210)
            mode = "Okruh" if self.lap else "Políčko"
            self._label(screen, self.body, f"{mode}  ·  cíl ({self.finish_row}, {self.finish_col})", LEFT+14, 574)
        if self.benchmark_active:
            self._label(screen, self.font, f"{self.benchmark_time:.1f} / {self.time_limit_s:g} s", LEFT+14, 603, GOLD, 212)
            self._label(screen, self.body, f"Jedou {sum(c.running for c in self.cars)} z {len(self.cars)} aut", LEFT+14, 636)
        else:
            if self.has_examples:
                hint = "TŘÍDA načte odevzdané týmy. UKÁZKY spustíte i bez odevzdání. Zvolte KONTROLA."
            else:
                hint = ("TŘÍDA načte odevzdané týmy. Pro vlastní jízdu vymažte obsah pole Soupiska "
                        "a do pole Ručně zadejte Třída:soubor.npz.")
            for n, line in enumerate(textwrap.wrap(self.message or hint, 26)[:6]):
                self._label(screen, self.small, line, LEFT+14, 604+17*n, GOLD, 212)
        count = len(self.cars) if self.benchmark_active else len(self.entries)
        per_page = 5 if self.benchmark_active else 10
        start = self.page*per_page
        caption = f"{start+1}–{min(start+per_page, count)} z {count}   ·   {self.page+1}/{self._pages()}" if count else "Výběr týmů"
        self._label(screen, self.body, caption, LEFT+14, 716)
        self._label(screen, self.small, "PgUp / PgDn nebo kolečko", LEFT+14, 743, GRAY)
        self._label(screen, self.small, "Esc   ·   Zpět do menu", LEFT+14, 768, GRAY)

    def _draw_table(self, screen):
        pygame.draw.rect(screen, DARK, (18, 19, LEFT-36, 760), border_radius=10)
        title = "Výsledky" if self.results else "Kontrola soupisky"
        self._label(screen, self.font, f"{title}   ·   {len(self.entries)} týmů", 39, 38)
        self._label(screen, self.body, self.message, 39, 74, GOLD)
        self._label(screen, self.small, "Kliknutím otevřete detail", 591, 43, GRAY)
        start = self.page*10
        for offset, entry in enumerate(self.entries[start:start+10]):
            idx = offset + start
            y = 110 + offset*65
            pygame.draw.rect(screen, PANEL, (33, y, LEFT-66, 61), border_radius=5)
            if self.results:
                row = self.results[idx]
                error = row["error"]
                label = self.results_lines[idx]
                detail = (f'{row["engine_class"]}.py   /   {row["save_file"]}    ·    '
                          f'body {row["checkpoints"]}/{len(self.route)}')
                color = RED if error else MINT if row["rank"] else WHITE
            else:
                error = entry.error
                label = f"#{idx+1}   {entry.team}   ·   {entry.agent}.py   /   {entry.save}"
                detail = f"Řádek {entry.line}   ·   " + ("V pořádku" if not self.busy else "Příprava")
                color = RED if error else MINT
            self._label(screen, self.body, label, 47, y+7, color)
            self._label(screen, self.small, (f"Řádek {entry.line}   ·   {error}" if error and not self.results else error or detail),
                        47, y+34, RED if error else GRAY)

    def _draw_race(self, screen):
        self.numbers.draw(screen, self.cars, self.cars_group)

    def draw(self, screen):
        screen.fill(DARK)
        if self.track:
            self.track.tmap.draw(screen)
            self.Blocks.draw(screen)
            pygame.draw.rect(screen, (25, 235, 143), self.finish_rect, 3)
        if self.benchmark_active:
            self._draw_race(screen)
        elif self.entries:
            self._draw_table(screen)
        elif self.message:
            pygame.draw.rect(screen, DARK, (24, 24, 752, 115), border_radius=8)
            for i, line in enumerate(textwrap.wrap(self.message, 74)[:4]):
                self._label(screen, self.body, line, 40, 37+24*i, GOLD)
        self._draw_sidebar(screen)
        if self.detail:
            pygame.draw.rect(screen, DARK, (24, 55, LEFT-48, 690), border_radius=8)
            pygame.draw.rect(screen, MINT, (24, 55, LEFT-48, 690), 2, border_radius=8)
            lines = [line for part in self.detail.splitlines() for line in textwrap.wrap(part, 61)]
            for i, line in enumerate(lines[:24]):
                self._label(screen, self.body, line, 44, 80+25*i)
            self._label(screen, self.body, "Esc   ·   Zpět na seznam", 44, 703, MINT)

    def event(self, event):
        if self.detail:
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONUP):
                self.detail = ""
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.benchmark_active:
                    self.finish_run()
                self.scene_manager.set_menu()
                return
            if event.key in (pygame.K_PAGEDOWN, pygame.K_PAGEUP):
                self.page = (self.page + (1 if event.key == pygame.K_PAGEDOWN else -1)) % self._pages()
            if (event.key == pygame.K_s and self.results and not self.last_saved_path
                    and not any(i.focused for _, i in self.fields)):
                self.retry_save()
        if event.type == pygame.MOUSEWHEEL:
            self.page = (self.page-event.y) % self._pages()
        if not self.benchmark_active:
            before = self._form()
            for _, inp in self.fields:
                inp.handle_event(event)
            if self.review and before != self._form():
                self.review = None
                self.message = "Nastavení se změnilo. Zopakujte kontrolu."
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            x, y = event.pos
            if self.entries and not self.benchmark_active and 33 <= x < LEFT-33 and 110 <= y < 760:
                idx = self.page*10 + (y-110)//65
                if idx < len(self.entries):
                    if self.results:
                        row = self.results[idx]
                        self.detail = (f"{self.results_lines[idx]}\n{row['engine_class']}.py / {row['save_file']}"
                                       f"\n{row['error']}")
                    else:
                        e = self.entries[idx]
                        self.detail = f"#{idx+1} {e.team} · řádek {e.line}\n{e.agent}.py / {e.save}\n{e.error}"
            for rect, _, action, _ in self._buttons():
                if rect.collidepoint(event.pos):
                    action()
                    return

