"""Soupiska bez importu soutěžních souborů. Podporuje původní malou podmnožinu YAML."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import re
import shlex
import unicodedata

from constants import PATH_BENCHMARK_AGENTS, PATH_BRAIN_TEMPLATE, PATH_SAVES, PATH_STUDENT_AGENTS

SUBMISSIONS = Path("students/submissions")
EXAMPLES = Path(PATH_BENCHMARK_AGENTS)


def simple_name(value: str) -> bool:
    return bool(value and not value.startswith(".") and not any(
        c in value for c in "/\\:\0\r\n") and value == value.strip())


@dataclass
class Entry:
    agent: str = ""
    save: str = ""
    team: str = ""
    folder: str = ""
    line: int = 0
    error: str = ""
    py_hash: str = ""
    npz_hash: str = ""
    archived: bool = False
    checked_seed: int | None = field(default=None, init=False, compare=False, repr=False)

    def __post_init__(self):
        self.team = self.team or self.folder or self.agent or f"řádek {self.line}"

    def reject(self, issue: str):
        self.error = " · ".join(filter(None, (self.error, issue)))

    @property
    def source(self) -> str:
        if self.archived:
            return "ukazky"
        return "submissions" if self.folder else "local"

    def files(self) -> tuple[Path, Path]:
        if not self.agent.isidentifier():
            raise ValueError("Chybí platný název třídy bez .py.")
        if not simple_name(self.save) or not self.save.lower().endswith(".npz"):
            raise ValueError("Zadejte název souboru .npz bez cesty.")
        if self.archived or self.folder:
            if not simple_name(self.folder):
                raise ValueError("Neplatná složka týmu.")
            src = weights = (EXAMPLES.parent if self.archived else SUBMISSIONS) / self.folder
        else:
            src, weights = Path(PATH_STUDENT_AGENTS), Path(PATH_SAVES)
            template = Path(PATH_BRAIN_TEMPLATE) / (self.agent + ".py")
            if template.is_file():
                if (src / template.name).exists():
                    raise ValueError(f"Kolize {src / template.name} a {template}. Použijte vlastní složku týmu.")
                src = template.parent
        paths = src / (self.agent + ".py"), weights / self.save
        for path in paths:
            if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents):
                raise ValueError(f"Chybějící nebo nepovolený soubor {path}.")
        return paths

    def snapshot(self) -> tuple[bytes, bytes]:
        source, weights = (p.read_bytes() for p in self.files())
        hashes = hashlib.sha256(source).hexdigest(), hashlib.sha256(weights).hexdigest()
        if self.py_hash and hashes != (self.py_hash, self.npz_hash):
            raise ValueError("Od kontroly se změnil soubor týmu. Opakujte kontrolu.")
        self.py_hash, self.npz_hash = hashes
        return source, weights


def validate(entries: list[Entry]) -> list[Entry]:
    if not entries:
        raise ValueError("Prázdná soupiska. Vložte týmy do students/submissions nebo vyberte jiný seznam.")
    for item in entries:
        if not item.agent:
            item.reject("Chybí třída.")
        elif not item.agent.isidentifier():
            item.reject("Neplatný název třídy.")
        if not simple_name(item.save) or not item.save.lower().endswith(".npz"):
            item.reject("Chybí platné jméno .npz.")
    for key, label in ((lambda x: x.team, "tým"),
                       (lambda x: f"{x.folder}/{x.agent}/{x.save}", "dvojice")):
        groups: dict[str, list[Entry]] = defaultdict(list)
        for item in entries:
            groups[unicodedata.normalize("NFC", key(item)).casefold()].append(item)
        for group in groups.values():
            if len(group) > 1:
                numbers = ", ".join(str(item.line) for item in group)
                for item in group:
                    item.reject(f"Duplicita ({label}) na řádcích {numbers}.")
    return entries


def scan_submissions() -> list[Entry]:
    """Jeden tým v každém adresáři, bez přejmenování nebo spojování souborů."""
    if not SUBMISSIONS.is_dir() or SUBMISSIONS.is_symlink():
        raise ValueError("Chybí složka students/submissions.")
    entries = []
    for path in sorted(SUBMISSIONS.iterdir()):
        if path.name.startswith(".") or path.name == "__pycache__":
            continue
        if not path.is_dir() and path.suffix.lower() not in (".npz", ".py"):
            continue
        entry = Entry(folder=path.name, line=len(entries) + 1)
        entries.append(entry)
        if path.is_symlink() or not path.is_dir():
            entry.reject("Pro každý tým použijte vlastní složku.")
            continue
        try:
            files = [p for p in path.iterdir() if not p.name.startswith(".")]
            sources = [p.stem for p in files if p.suffix == ".py" and p.name != "__init__.py"]
            saves = [p.name for p in files if p.suffix.lower() == ".npz"]
            if len(sources) == 1:
                entry.agent = sources[0]
            if len(saves) == 1:
                entry.save = saves[0]
            if not entry.agent or not entry.save:
                entry.reject(f"Nalezeno {len(sources)} × .py a {len(saves)} × .npz. Vyberte dvojici v YAML.")
        except OSError as exc:
            entry.reject(str(exc))
    return validate(entries)


def parse_manual(text: str) -> list[Entry]:
    entries = []
    for n, line in enumerate(re.split(r"[;|\n]", text), 1):
        if line.strip():
            parts = re.split(r"\s*[:,]\s*|\s+", line.strip(), maxsplit=1)
            entries.append(Entry(agent=parts[0], save=parts[1] if len(parts) == 2 else "", line=n))
    return validate(entries)


def parse_yaml(text: str) -> list[Entry]:
    aliases = {"engine": "agent", "class": "agent", "name": "agent",
               "save_file": "save", "file": "save", "npz": "save"}
    entries: list[Entry] = []
    fields: dict[str, str] = {}
    errors: list[str] = []
    start = 0

    def finish():
        if start:
            entries.append(Entry(**fields, line=start, error=" · ".join(errors)))

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.split("#")[0].strip() == "agents:":
            continue
        new = line.startswith("-")
        if new:
            finish()
            start, fields, errors = n, {}, []
            line = line[1:].strip()
            if not line:
                continue
        if not start:
            start = n
            errors.append(f"Řádek {n} musí začínat pomlčkou.")
        key, delim, value = line.partition(":")
        key = aliases.get(key.strip(), key.strip())
        if not delim and new:
            key, value = "agent", line
        elif key not in ("agent", "save", "folder", "team") or not delim:
            if new and delim and key.isidentifier():  # Starý krátký zápis - Mozek: vahy.npz
                fields["agent"] = key
                key = "save"
            else:
                errors.append(f"Neznámý údaj na řádku {n} ({key}).")
                continue
        if key in fields:
            errors.append(f"Řádek {n} opakuje {key}.")
        value = value.strip()
        if value.startswith(("'", '"')):
            try:
                value, = shlex.split(value, comments=True)
            except ValueError:
                errors.append(f"Chybné uvozovky na řádku {n}.")
                continue
        else:
            # V neuzavřeném názvu zachovat i dvě mezery a # uvnitř slova.
            value = re.split(r"(?:^|\s)#", value, maxsplit=1)[0].rstrip()
        if key == "folder" and not value:
            errors.append(f"Prázdná složka týmu na řádku {n}. Pro místní dvojici vynechte folder.")
        fields[key] = value
    finish()
    return validate(entries)


def _roster_available(path: Path) -> bool:
    return path.is_file() and not path.is_symlink() and not any(p.is_symlink() for p in path.parents)


def examples_available() -> bool:
    return _roster_available(EXAMPLES)


def read_roster(name: str) -> list[Entry]:
    name = name.strip()
    try:
        if name == "trida":
            return scan_submissions()
        # Starý název ukázkové soupisky funguje i po přesunu. Vlastní
        # students/benchmark_agents.yaml lze určit výslovně včetně students/.
        archived = name in ("ukazky", EXAMPLES.name, EXAMPLES.as_posix())
        if archived:
            path = EXAMPLES
        else:
            name = name.removeprefix("students/")
            if not simple_name(name):
                raise ValueError("Soubor soupisky musí být v students/.")
            path = Path("students") / name
        if not _roster_available(path):
            if archived:
                raise ValueError(f"Nelze otevřít {path}. Zvolte TŘÍDA nebo zadejte dvojici ručně.")
            raise ValueError(f"Nelze otevřít {path}.")
        text = path.read_text(encoding="utf-8-sig")
        entries = parse_yaml(text) if path.suffix.lower() in (".yaml", ".yml") else parse_manual(text)
        if archived:
            for entry in entries:
                entry.archived = True
                if not entry.folder:
                    entry.reject("V soupisce ukázek chybí složka týmu (folder).")
        return entries
    except OSError as exc:
        raise ValueError(f"Chyba při čtení soupisky: {exc}") from exc

