"""Soukromý proces jednoho auta. Odpovědi směrem do hry používají jen JSON."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import random
import sys
import types
import unicodedata

import numpy as np


def restrict():
    """Omezit neúmyslné zásahy do souborů z Pythonu. Nenahrazuje izolaci operačním systémem."""
    allowed = [Path.cwd(), *(Path(p).resolve() for p in sys.path if p)]
    mutating = ("os.remove", "os.rename", "os.truncate", "os.rmdir", "os.mkdir", "os.link",
                "os.symlink", "os.chmod", "os.chown", "os.utime", "os.kill", "os.killpg",
                "os.fork", "os.system", "os.exec", "os.posix_spawn", "subprocess.Popen",
                "socket.connect", "socket.bind", "socket.sendto", "socket.getaddrinfo")
    def check(event, args):
        if event in mutating:
            raise PermissionError(f"V závodě není povoleno {event}.")
        if event == "open":
            filename, mode, flags = args
            if isinstance(filename, int):
                return
            p = Path(os.fsdecode(filename)).resolve()
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_TRUNC | os.O_CREAT | os.O_APPEND):
                raise PermissionError("Během závodu nelze zapisovat soubory.")
            if not any(p.is_relative_to(base) for base in allowed):
                raise PermissionError("Soubor mimo prostředí auta.")
    sys.addaudithook(check)


def decision(brain, position, rays):
    try:
        brain.passcardata(*position)
    except BaseException as exc:
        raise ValueError(f"passcardata: {exc}") from exc
    result = brain.decide(rays)
    try:
        values = [result[i] for i in range(4)]
        if any(isinstance(v, (str, bytes, complex)) or not np.isrealobj(v) or not math.isfinite(v) for v in values):
            raise ValueError
        return [float(v) for v in values]
    except (TypeError, IndexError, KeyError, ValueError, OverflowError) as exc:
        raise ValueError("decide musí vrátit alespoň 4 konečné číselné hodnoty.") from exc


def check_score(brain):
    # Ověřujeme pouze platnost. Pořadí v cíli určuje hra nezávisle na skóre.
    try:
        score = brain.score
        if not np.isrealobj(score) or not math.isfinite(score):
            raise ValueError
    except (AttributeError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError("score musí být konečné reálné číslo.") from exc


def run():
    # Oddělený kanál pro odpovědi. Ani print() v modulu nezmění výsledek měření.
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    def send(data):
        out.write(json.dumps(data, allow_nan=False, ensure_ascii=True) + "\n")
        out.flush()

    phase = "import"
    try:
        sys.path.insert(0, str(Path.cwd()))
        from core.parameters import load_parameters
        from constants import RAYCAST_ANGLES, TILESIZE

        info = json.loads(sys.stdin.buffer.readline())
        random.seed(info["seed"])
        np.random.seed(info["seed"])
        restrict()
        name = info["agent"]
        path = Path("inputs", name + ".py")
        module = types.ModuleType("student_submission")
        module.__file__ = str(path)
        sys.modules[module.__name__] = module
        exec(compile(path.read_bytes(), str(path), "exec", dont_inherit=True), module.__dict__)
        phase = "konstruktor"
        brain = getattr(module, unicodedata.normalize("NFKC", name))()
        missing = [key for key in info["methods"] if not callable(getattr(brain, key, None))]
        if missing:
            raise ValueError("Chybí metody " + ", ".join(missing))
        phase = "set_parameters"
        load_parameters(brain, Path("inputs", info["save"]))
        phase = "NAME / score"
        title = str(brain.NAME).replace("\0", "")[:120]
        check_score(brain)
        if info["test"]:
            for i in range(3):
                phase = "decide"
                decision(brain, [4.5*TILESIZE - i, 8.5*TILESIZE, float(i)],
                         [float(i)] * len(RAYCAST_ANGLES))
                phase = "calculate_score"
                brain.calculate_score(i / TILESIZE, (i + 1) / 45, 100000)
                check_score(brain)
        send({"result": title})
        if info["test"]:
            return

        for raw in sys.stdin.buffer:
            phase, args = json.loads(raw)
            if phase == "decide":
                result = decision(brain, *args)
            elif phase == "calculate_score":
                brain.calculate_score(*args)
                check_score(brain)
                result = None
            else:
                raise ValueError("Neznámý příkaz.")
            send({"result": result})
    except BaseException as exc:
        send({"error": f"{phase} · {type(exc).__name__}: {exc}"[:600]})


if __name__ == "__main__":
    run()

