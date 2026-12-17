from __future__ import annotations

import sys

import pygame


_TEXT_MIME = "text/plain;charset=utf-8"


def write_clipboard_text(text: str) -> None:
    """Zkopíruje výběr. Při nedostupné schránce zůstane označený."""
    if not text:
        return
    try:
        scrap = pygame.scrap
        put_text = getattr(scrap, "put_text", None)
        if put_text is not None:  # pygame-ce
            put_text(text)
            return
        if not scrap.get_init():
            scrap.init()
        # Klasické Pygame ve Windows mapuje tento typ na CF_UNICODETEXT.
        data = (text + "\0").encode("utf-16-le") if sys.platform == "win32" else text.encode("utf-8")
        scrap.put(_TEXT_MIME, data)
    except (pygame.error, OSError, UnicodeError, NotImplementedError):
        return


def read_clipboard_text() -> str:
    """Čte schránku až při vložení. Při chybě zůstane obsah pole zachován."""
    try:
        scrap = pygame.scrap
        get_text = getattr(scrap, "get_text", None)
        if get_text is not None:  # pygame-ce
            return get_text() or ""
        if not scrap.get_init():
            scrap.init()
        # SDL na macOS, X11 a nativní text systému Windows.
        for mime in (_TEXT_MIME, "UTF8_STRING", pygame.SCRAP_TEXT):
            try:
                data = scrap.get(mime)
            except pygame.error:
                continue
            if not data:
                continue
            if sys.platform == "win32" and data.endswith(b"\0\0"):
                # Windows může za ukončovací znak přidat ještě jeden nulový bajt.
                return data[:len(data) // 2 * 2].decode("utf-16-le").rstrip("\0")
            return data.rstrip(b"\0").decode("utf-8")
    except (pygame.error, OSError, UnicodeError, NotImplementedError):
        return ""
    return ""


class TextInput:
    def __init__(self, rect: pygame.Rect, font: pygame.font.Font, placeholder: str = ""):
        self.rect = pygame.Rect(rect)
        self.font = font
        self.text = ""
        self.placeholder = placeholder
        # Na rozdíl od popisku je šedá výchozí hodnota použitelná i ke kopírování.
        self.hint = ""
        self._hint_selected = False
        self.focused = False
        self.caret_pos = 0  # index v textu
        self._anchor: int | None = None
        self._shortcut_key: int | None = None
        self.caret_visible = True
        self.caret_timer = 0.0

    def _selection(self) -> tuple[int, int]:
        if self._anchor is None:
            return self.caret_pos, self.caret_pos
        return min(self._anchor, self.caret_pos), max(self._anchor, self.caret_pos)

    def _move(self, pos: int, extend: bool = False) -> None:
        self._hint_selected = False
        if not extend:
            self._anchor = None
        elif self._anchor is None:
            self._anchor = self.caret_pos
        self.caret_pos = max(0, min(pos, len(self.text)))
        self.caret_timer = 0.0
        self.caret_visible = True

    def _replace(self, value: str) -> None:
        start, end = self._selection()
        self.text = self.text[:start] + value + self.text[end:]
        self._move(start + len(value))

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.focused = self.rect.collidepoint(event.pos)
            self._shortcut_key = None
            self._move(len(self.text))

        if not self.focused:
            return

        if event.type == pygame.KEYUP and event.key == self._shortcut_key:
            self._shortcut_key = None
        if event.type == pygame.TEXTINPUT:
            # Některé klávesnice posílají po zkratce navíc i její písmeno.
            if self._shortcut_key and event.text.lower() == chr(self._shortcut_key):
                return
            if event.text and event.text.isprintable():
                self._replace(event.text)
        if event.type != pygame.KEYDOWN:
            return

        key = event.key
        mod = getattr(event, "mod", 0)
        shift = bool(mod & pygame.KMOD_SHIFT)
        # AltGr může na české klávesnici současně nastavovat Ctrl i Alt.
        shortcut = (mod & (pygame.KMOD_CTRL | pygame.KMOD_GUI)
                    and not mod & (pygame.KMOD_ALT | pygame.KMOD_MODE))
        self._shortcut_key = None
        if shortcut and key == pygame.K_a:
            self._shortcut_key = key
            self._anchor = 0
            self._move(len(self.text), extend=True)
            # Výběrem nesmíme ze zobrazené hodnoty udělat ruční nastavení.
            self._hint_selected = bool(not self.text and self.hint)
        elif shortcut and key == pygame.K_c:
            self._shortcut_key = key
            start, end = self._selection()
            selected = self.hint if self._hint_selected else self.text[start:end]
            if selected:
                write_clipboard_text(selected)
        elif (shortcut and key == pygame.K_v) or (shift and key == pygame.K_INSERT):
            if key == pygame.K_v:
                self._shortcut_key = key
            # Pole jsou jednořádková. Kopírování z terminálu může přidat konec řádku.
            lines = read_clipboard_text().replace("\0", "").strip().splitlines()
            if lines and lines[0].isprintable():
                self._replace(lines[0])
        elif key in (pygame.K_BACKSPACE, pygame.K_DELETE):
            if self._anchor in (None, self.caret_pos):
                self._move(self.caret_pos + (-1 if key == pygame.K_BACKSPACE else 1), extend=True)
            self._replace("")
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            start, end = self._selection()
            if not shift and start != end:
                self._move(start if key == pygame.K_LEFT else end)
            else:
                self._move(self.caret_pos + (-1 if key == pygame.K_LEFT else 1), shift)
        elif key in (pygame.K_HOME, pygame.K_END):
            self._move(0 if key == pygame.K_HOME else len(self.text), shift)

    def update(self, dt: float) -> None:
        self.caret_timer += dt
        if self.caret_timer >= 0.5:
            self.caret_timer = 0.0
            self.caret_visible = not self.caret_visible

    def set_default(self, text: str) -> None:
        self.text = text
        self._shortcut_key = None
        self._move(len(self.text))

    def draw(self, surf: pygame.Surface) -> None:
        # rámeček
        pygame.draw.rect(surf, (245,245,245), self.rect, border_radius=6)
        edge = (65, 160, 220) if self.focused else (80, 80, 80)
        pygame.draw.rect(surf, edge, self.rect, 2, border_radius=6)

        # I po vložení velmi dlouhého textu vykreslujeme jen okolí kurzoru.
        value = self.text or self.hint
        caret = len(value) if self._hint_selected else self.caret_pos
        first = max(0, caret - self.rect.width) if self.focused else 0
        visible = value[first:first + self.rect.width * 2]
        shown = visible or self.placeholder
        color = (20,20,20) if self.text else (103,103,103)
        txt_surf = self.font.render(shown, True, color)
        # Dlouhé názvy souborů nesmějí překrývat sousední pole.
        original_clip = surf.get_clip()
        inner = self.rect.inflate(-14, -4)
        surf.set_clip(inner.clip(original_clip))
        cursor = self.font.size(visible[:caret - first])[0]
        offset = max(0, cursor - inner.width + 2) if self.focused else 0
        start, end = (0, len(value)) if self._hint_selected else self._selection()
        if self.focused and start != end:
            left = self.font.size(visible[:max(0, start - first)])[0]
            right = self.font.size(visible[:end - first])[0]
            pygame.draw.rect(surf, (151, 211, 250),
                             (inner.x - offset + left, inner.y, right - left, inner.height))
        surf.blit(txt_surf, (inner.x - offset, inner.centery - txt_surf.get_height() // 2))

        # caret - jen když focused a máme text surface
        if self.focused and self.caret_visible:
            caret_x = inner.x + cursor - offset
            pygame.draw.line(surf, (30,30,30), (caret_x, self.rect.y+6), (caret_x, self.rect.y+self.rect.height-6), 1)
        surf.set_clip(original_clip)

    def get_int(self, default=None) -> int | None:
        s = self.text.strip()
        if not s:
            return default
        try:
            return int(s)
        except ValueError:
            return default

    def get_float(self, default=None) -> float | None:
        s = self.text.strip()
        if not s:
            return default

        s = s.replace(",", ".")

        try:
            return float(s)
        except ValueError:
            return default

    def get_text(self, default="") -> str | None:
        if self.text == "" or self.text is None:
            return default
        return self.text
