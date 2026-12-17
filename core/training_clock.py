"""Časování interaktivního tréninku nezávislé na hodinách simulace."""
from __future__ import annotations

from collections import deque
import time

from constants import FPS


class TrainingClock:
    def __init__(self) -> None:
        self.speed: float | None = 1.0  # None = MAX
        self._samples: deque[tuple[float, float]] = deque()
        self.reset()

    def select(self, speed: float | None) -> None:
        if speed not in (0.5, 1, 2, 4, None):
            raise ValueError("Neznámé tempo tréninku.")
        self.speed = speed
        self.reset()

    @property
    def period(self) -> float:
        return (2 if self.speed == 0.5 else 1) / FPS

    @property
    def steps(self) -> int:
        # MAX také vrací řízení hlavní smyčce mezi krátkými dávkami.
        return 9 if self.speed is None else max(1, int(self.speed))

    @property
    def budget(self) -> float:
        return 0.013 if self.speed is None else 1 / FPS

    def reset(self) -> None:
        self._next_frame = time.perf_counter() + self.period
        self._simulated = 0.0
        self._samples.clear()
        self.rate: float | None = None
        self.request_draw()

    def wait_for_frame(self) -> None:
        """Při přetížení posuň termín. Po odlehčení se zpoždění nedohání."""
        if self.speed is None:
            return
        now = time.perf_counter()
        if now < self._next_frame:
            time.sleep(self._next_frame - now)
        self._next_frame = max(now, self._next_frame) + self.period

    def record(self, simulated_seconds: float) -> None:
        """Skutečně dokončená část jízdy za přibližně poslední sekundu."""
        self._simulated += simulated_seconds
        now = time.perf_counter()
        samples = self._samples
        if samples and now - samples[-1][0] < 0.05:
            return
        samples.append((now, self._simulated))
        while len(samples) > 1 and now - samples[1][0] >= 1:
            samples.popleft()
        start, at_start = samples[0]
        if now - start >= 0.2:
            self.rate = (self._simulated - at_start) / (now - start)

    def request_draw(self) -> None:
        self._next_draw = 0.0

    def should_draw(self) -> bool:
        if self.speed is not None:
            return True
        now = time.perf_counter()
        if now < self._next_draw:
            return False
        self._next_draw = now + 1 / 15
        return True
