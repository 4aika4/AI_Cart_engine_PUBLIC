from __future__ import annotations

from numpy import random as np_random
import random
import numpy as np
import copy
import string
from typing import Any, Sequence

# V kopii ve students/agents/ pojmenujte třídu stejně jako soubor bez .py.
# Například v MujMozek.py bude class MujMozek. Předpona AIbrain_ je volitelná.
class AIbrain_TeamName:
    def __init__(self) -> None:
        super().__init__()
        self.score = 0

        self.chars = string.ascii_letters + string.digits  # a-z, A-Z, 0-9
        self.decider = 0

        self.init_param()

    def init_param(self) -> None:
        self.w1 = np_random.rand(4)
        self.w2 = np_random.rand(4)
        self.NAME = "Safr_" + ''.join(random.choices(self.chars, k=5))

        # Připravíme parametry pro dědění a uložení do NPZ.
        self.store()

    def store(self) -> None:
        self.parameters = copy.deepcopy({
            'w1': self.w1,
            'w2': self.w2,
            "NAME": self.NAME,
        })

    def decide(self, data: Sequence[float]) -> np.ndarray:
        # Šablona zatím ignoruje devět senzorů a střídá dvě sady povelů.
        # Nahraďte ji vlastním řízením. Pořadí je plyn, brzda, vlevo, vpravo.
        self.decider += 1
        if self.decider % 2 == 1:
            return np.round(self.w1)
        return np.round(self.w2)

    def mutate(self) -> None:
        # Příklad mutace. V jedné sadě změníme každý povel o +0,125 nebo −0,125.
        first = np_random.rand() < 0.5
        change = (np.round(np_random.rand(4)) - 0.5) / 4
        if first:
            self.w1 = self.w1 + change
            self.NAME += "_MUT_W1_" + ''.join(random.choices(self.chars, k=3))
        else:
            self.w2 = self.w2 + change
            self.NAME += "_MUT_W2_" + ''.join(random.choices(self.chars, k=3))

        self.store()


    def calculate_score(self, distance: float, time: float, no: int) -> None:
        # Pro výběr rodičů si můžete navrhnout vlastní hodnocení.
        self.score = distance / time + no if time > 0 else no

    def passcardata(self, x: float, y: float, speed: float) -> None:
        self.x = x
        self.y = y
        self.speed = speed

    def getscore(self) -> float:
        return self.score

    def get_parameters(self) -> dict[str, Any]:
        """Vraťte samostatnou kopii všech dědičných parametrů."""
        self.store()
        return copy.deepcopy(self.parameters)

    def set_parameters(self, parameters: Any) -> None:
        """Načtěte hodnoty dříve, než hra zavře archiv NPZ."""
        # Tato kontrola platí jen pro zdejší dvě sady čtyř povelů.
        w1 = np.array(parameters["w1"], dtype=float, copy=True)
        w2 = np.array(parameters["w2"], dtype=float, copy=True)
        for w in (w1, w2):
            if w.shape != (4,) or not np.isfinite(w).all():
                raise ValueError("Šablona očekává čtyři konečná čísla v každé sadě w1 a w2.")
        self.NAME = str(parameters.get("NAME", self.NAME))
        self.w1, self.w2 = w1, w2
        self.store()


if __name__ == "__main__":
    aibrain = AIbrain_TeamName()
    print(aibrain.decide(np.ones(9)))
