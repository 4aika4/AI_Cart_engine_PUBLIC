from __future__ import annotations

import pygame
from constants import WHITE, WIDTH, MENU_SCENE_START_Y_POS, MENU_FONT_SIZE, MENU_MENU_IDENT, HEIGHT
from UI.TextInput import TextInput


class MenuScene:
    def __init__(self, sceene_manager):
        self.name = "MENU"
        self.sceene_manager = sceene_manager
        self.font = pygame.font.SysFont(None, MENU_FONT_SIZE)
        self.font_input = pygame.font.SysFont(None, int(MENU_FONT_SIZE*0.5))
        self.font_status = pygame.font.SysFont(None, 25)
        self.error = ""

        # položky menu
        self.items = ["Hraj", "Mapa", "Trénuj", "Souboj", "Benchmark", "Konec"]
        self.selected = 0   # vybrana polozka

        self.active = True

        self.textinput = TextInput(pygame.Rect(int(WIDTH/2)-MENU_MENU_IDENT*2, HEIGHT-MENU_MENU_IDENT, MENU_MENU_IDENT*4, int(MENU_FONT_SIZE*0.7)),
                                   self.font_input, "DefaultRace")
        self.textinput.set_default("DefaultRace")

        default_agent = self.sceene_manager.get_brain_name() or "AIbrain_linear"
        self.agent_input = TextInput(
            pygame.Rect(
                int(WIDTH / 2) - MENU_MENU_IDENT * 2,
                int(HEIGHT - MENU_MENU_IDENT * 1.75),
                MENU_MENU_IDENT * 4,
                int(MENU_FONT_SIZE * 0.7)
            ),
            self.font_input,
            "agent_name"
        )
        self.agent_input.set_default(default_agent)

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill((14, 31, 41))

        y = MENU_SCENE_START_Y_POS
        for i, text in enumerate(self.items):
            color = (109, 234, 194) if i == self.selected else WHITE
            surf = self.font.render(text, True, color)
            rect = surf.get_rect(center=(screen.get_width()//2, y))
            screen.blit(surf, rect)
            y += MENU_MENU_IDENT

        for label, field in (("Agent", self.agent_input), ("Mapa", self.textinput)):
            caption = self.font_input.render(label, True, WHITE)
            screen.blit(caption, caption.get_rect(midright=(field.rect.left - 14, field.rect.centery)))
            field.draw(screen)

        # Chybu ponecháme přímo u polí. Dlouhé detaily importu jsou též v konzoli.
        message = " ".join(self.error.split())
        for i in range(2):
            if not message:
                break
            n = min(len(message), 140)
            while n > 1 and self.font_status.size(message[:n] + "…")[0] > screen.get_width() - 24:
                n -= 1
            if n < len(message):
                n = max(message.rfind(" ", 0, n), 0) or n
            line = message[:n] + ("…" if i == 1 and n < len(message) else "")
            message = message[n:].lstrip()
            surf = self.font_status.render(line, True, (255, 170, 140))
            y = self.agent_input.rect.top - (2 - i) * self.font_status.get_linesize() - 5
            screen.blit(surf, surf.get_rect(midtop=(screen.get_width() // 2, y)))

    def update(self, dt: float, keys) -> None:
        self.agent_input.update(dt)
        self.textinput.update(dt)

    def event(self, event: pygame.event.Event) -> None:
        # myš
        if event.type == pygame.MOUSEBUTTONDOWN:
            x, y = event.pos
            self.check_mouse_click(x, y)

        # klávesy
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN,):
                self.selected = (self.selected + 1) % len(self.items)
            elif event.key in (pygame.K_UP,):
                self.selected = (self.selected - 1) % len(self.items)
            elif event.key in (pygame.K_RETURN,):
                self.activate(self.selected)
            elif event.key in (pygame.K_ESCAPE,):
                self.active = False

        for field in (self.agent_input, self.textinput):
            before = field.text
            field.handle_event(event)
            if field.text != before:
                self.error = ""

    def check_mouse_click(self, x: int, y: int) -> None:
        y_pos = MENU_SCENE_START_Y_POS
        for i, text in enumerate(self.items):
            surf = self.font.render(text, True, WHITE)
            rect = surf.get_rect(center=(WIDTH/2, y_pos))  # 400 = polovina WIDTH (800)
            if rect.collidepoint(x, y):
                self.activate(i)
            y_pos += MENU_MENU_IDENT

    def activate(self, index: int) -> None:
        self.error = ""
        self.selected = index
        chosen = self.items[index]
        if chosen == "Konec":
            self.active = False

        if chosen == "Mapa":
            self.sceene_manager.set_mapa()

        if chosen == "Hraj":
            if not self.sceene_manager.set_playgame(self.textinput.text):
                self.error = self.sceene_manager.last_error

        if chosen == "Trénuj":
            if not self.sceene_manager.set_training(self.textinput.text, self.agent_input.text):
                self.error = self.sceene_manager.last_error

        if chosen == "Souboj":
            # zde nic nepotřebuješ předávat, mapa se řeší v DuelScene přes vlastní TextInput
            self.sceene_manager.set_duel()

        if chosen == "Benchmark":
            self.sceene_manager.set_benchmark()

    def is_active(self) -> bool:
        return self.active

    def reset(self) -> None:
        pass
