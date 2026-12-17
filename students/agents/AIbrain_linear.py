from __future__ import annotations

from numpy import random as np_random
import random
import numpy as np
import copy
import string
from typing import Any, Sequence

# počet vstupů – ideálně = len(RAYCAST_ANGLES)
N_INPUTS = 9
N_ACTIONS = 4  # [up, down, left, right]

# Třída má stejné jméno jako soubor bez .py. Předpona AIbrain_ je volitelná.
class AIbrain_linear:
    def __init__(self) -> None:
        super().__init__()
        self.score = 0
        self.chars = string.ascii_letters + string.digits
        self.decider = 0
        # Polohu a rychlost doplní hra přes passcardata.
        self.x = 0
        self.y = 0
        self.speed = 0

        self.init_param()

    def init_param(self) -> None:
        # Každá akce má devět vah a jeden posun.
        self.W = (np_random.rand(N_ACTIONS, N_INPUTS) - 0.5) / N_INPUTS
        self.b = (np_random.rand(N_ACTIONS) - 0.5)

        self.NAME = "SAFR_linear"

        # Připravíme první sadu parametrů.
        self.store()

    def decide(self, data: Sequence[float]) -> np.ndarray:
        self.decider += 1

        x = np.asarray(data, dtype=float).ravel()

        n_w = self.W.shape[1]
        if x.size < n_w:
            x = np.concatenate([x, np.zeros(n_w - x.size)])
        elif x.size > n_w:
            x = x[:n_w]

        # lineární kombinace pro každou akci: W @ x + b
        z = self.W.dot(x) + self.b

        # Hra aktivuje každý povel s hodnotou vyšší než 0,5.
        return z

    def mutate(self) -> None:
        """
        Každou váhu a posun změníme o náhodné číslo od −0,05 do 0,05.
        """
        delta_W = (np_random.rand(*self.W.shape) - 0.5) * 0.1
        delta_b = (np_random.rand(*self.b.shape) - 0.5) * 0.1

        self.W = self.W + delta_W
        self.b = self.b + delta_b

        self.NAME += "_MUT_" + ''.join(random.choices(self.chars, k=3))

        self.store()

    def store(self) -> None:
        # vše, co se má ukládat do .npz
        self.parameters = copy.deepcopy({
            "W": self.W,
            "b": self.b,
            "NAME": self.NAME,
        })

    def set_parameters(self, parameters: Any) -> None:
        # Rozměry kontroluje tento konkrétní mozek. Počet vstupů může být různý.
        W = np.array(parameters["W"], dtype=float, copy=True)
        b = np.array(parameters["b"], dtype=float, copy=True)
        if W.ndim != 2 or W.shape[0] != N_ACTIONS or W.shape[1] == 0:
            raise ValueError(f"W musí mít {N_ACTIONS} řádky a alespoň jeden sloupec.")
        if b.shape != (N_ACTIONS,):
            raise ValueError(f"b musí obsahovat {N_ACTIONS} posuny.")
        if not np.isfinite(W).all() or not np.isfinite(b).all():
            raise ValueError("Váhy a posuny musí být konečná čísla.")
        self.NAME = str(parameters["NAME"])
        self.W, self.b = W, b
        self.store()

    def calculate_score(self, distance: float, time: float, no: int) -> None:
        self.score = distance

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x = x
        self.y = y
        self.speed = speed

    def getscore(self) -> float:
        return self.score

    def get_parameters(self) -> dict[str, Any]:
        self.store()
        return copy.deepcopy(self.parameters)
