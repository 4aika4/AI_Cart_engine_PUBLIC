"""Samostatný proces pro každého účastníka duelu i společného závodu."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from queue import Queue, Empty
import select
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from core.AgentRegistry import REQUIRED_AGENT_METHODS
from core.roster import Entry, read_roster

ROOT = Path(__file__).resolve().parents[1]
START_TIMEOUT = 15.0
STEP_TIMEOUT = 1.0


class AgentError(Exception):
    """Problém konkrétní dvojice. Hra může pokračovat se zbývajícími auty."""


class RaceBrain:
    """Pouze herní část rozhraní. Vlastní instance studenta se do hry nepřenáší."""
    def __init__(self, entry: Entry, seed: int, *, test: bool):
        self._tmp = tempfile.TemporaryDirectory(prefix="ai-cart-")
        self._process = None
        self._inbox: Queue | None = None
        self._position = (0.0, 0.0, 0.0)
        try:
            if entry.error:
                raise ValueError(entry.error)
            src, weights = entry.snapshot()
            folder = Path(self._tmp.name)
            (folder / "core").mkdir()
            (folder / "core/__init__.py").touch()
            for filename in ("core/parameters.py", "constants.py"):
                shutil.copyfile(ROOT / filename, folder / filename)
            # Vstupy mimo knihovny, aby ani jména jako constants.py nestínila importy.
            inputs = folder / "inputs"
            inputs.mkdir()
            for name, data in ((entry.agent + ".py", src), (entry.save, weights)):
                file = inputs / name
                file.write_bytes(data)
                if os.name == "posix":
                    file.chmod(0o400)

            env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "LANG") if k in os.environ}
            env.update(HOME=str(folder), USERPROFILE=str(folder), TMPDIR=str(folder),
                       TEMP=str(folder), TMP=str(folder), OPENBLAS_NUM_THREADS="1",
                       OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", PYGAME_HIDE_SUPPORT_PROMPT="1")
            self._process = subprocess.Popen(
                [sys.executable, "-I", "-B", "-u", str(ROOT / "core/race_worker.py")],
                cwd=folder, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            if os.name == "nt":
                # select() ve Windows neobsluhuje obyčejné roury.
                self._inbox = Queue()
                threading.Thread(target=self._read_windows, daemon=True).start()
            self.NAME = self._request("příprava", {
                "agent": entry.agent, "save": entry.save, "seed": seed,
                "test": test, "methods": REQUIRED_AGENT_METHODS,
            }, START_TIMEOUT)
            if not isinstance(self.NAME, str):
                raise AgentError("Neplatný popisek mozku.")
        except BaseException:
            self.close()
            raise

    def _read_windows(self):
        try:
            while line := self._process.stdout.readline(8192):
                self._inbox.put(line)
        finally:
            self._inbox.put(b"")

    def _read(self, timeout):
        if self._inbox is not None:
            return self._inbox.get(timeout=timeout)
        fd = self._process.stdout.fileno()
        deadline = time.monotonic() + timeout
        line = bytearray()
        while len(line) < 8192:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
                raise Empty
            chunk = os.read(fd, 8192)
            if not chunk:
                raise AgentError("Proces agenta předčasně skončil.")
            line.extend(chunk)
            if line.endswith(b"\n"):
                return line
        raise AgentError("Příliš dlouhá odpověď.")

    def _request(self, method, data, timeout=STEP_TIMEOUT):
        try:
            msg = json.dumps(data, allow_nan=False, ensure_ascii=True).encode() + b"\n"
            self._process.stdin.write(msg)
            self._process.stdin.flush()
            response = json.loads(self._read(timeout))
            if not isinstance(response, dict) or "result" not in response:
                raise AgentError(str(response.get("error", "Neplatná odpověď."))[:600])
            return response["result"]
        except Empty as exc:
            raise AgentError(f"{method} překročil limit {timeout:g} s.") from exc
        except (OSError, ValueError, AttributeError, RecursionError, TypeError) as exc:
            raise AgentError(f"{method} · komunikace s agentem: {exc}") from exc

    def passcardata(self, x, y, speed):
        self._position = x, y, speed

    def decide(self, rays):
        values = self._request("decide", ["decide", (self._position, rays)])
        if not isinstance(values, list) or len(values) != 4 or any(
                type(x) is not float or not math.isfinite(x) for x in values):
            raise AgentError("Neplatné řídicí hodnoty.")
        return values

    def calculate_score(self, distance, seconds, no):
        self._request("calculate_score", ["calculate_score", (distance, seconds, no)])

    def close(self):
        p = self._process
        if p is not None:
            if p.poll() is None:
                p.kill()
            p.wait()
            p.stdin.close()
            p.stdout.close()
            self._process = None
        self._tmp.cleanup()


def _open(entry: Entry, seed: int, test: bool) -> RaceBrain:
    try:
        return RaceBrain(entry, seed, test=test)
    except (OSError, ValueError, RuntimeError) as exc:
        raise AgentError(str(exc)) from exc


def _probe(entry: Entry, seed: int) -> str:
    # Samotné otisky ještě nedokládají úspěch tří zkušebních kroků.
    entry.checked_seed = None
    probe = _open(entry, seed, True)
    try:
        entry.checked_seed = seed
        return probe.NAME
    finally:
        probe.close()


def check_brain(entry: Entry, seed: int = 42) -> str:
    # Nová kontrola (také při opakovaném duelu) čte aktuální soubory.
    entry.py_hash = entry.npz_hash = ""
    return _probe(entry, seed)


def start_brain(entry: Entry, seed: int = 42, *, checked: bool = False) -> RaceBrain:
    if not checked:
        check_brain(entry, seed)
    elif entry.checked_seed != seed or not entry.py_hash:
        # Jiný seed znamená novou zkoušku, původní otisky však musí platit.
        _probe(entry, seed)
    return _open(entry, seed, False)

