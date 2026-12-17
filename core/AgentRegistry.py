from __future__ import annotations

import importlib
import importlib.util
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

from constants import PATH_BRAIN_TEMPLATE, PATH_STUDENT_AGENTS
from core.protocols import AgentProtocol


AgentClass: TypeAlias = type[AgentProtocol]


REQUIRED_AGENT_METHODS = (
    "decide",
    "mutate",
    "store",
    "get_parameters",
    "set_parameters",
    "calculate_score",
    "passcardata",
    "getscore",
)


@dataclass(frozen=True)
class AgentInfo:
    name: str
    module_name: str
    class_name: str
    path: Path
    source: str


def _load_agent(info: AgentInfo) -> AgentClass:
    """Stejně jako závod vždy použít zdrojový soubor zvoleného mozku."""
    # Změna jediného čísla ve stejné sekundě může zachovat čas i délku
    # souboru. Běžný import by pak i po restartu použil staré .pyc.
    parent = importlib.import_module(info.source)
    spec = importlib.util.spec_from_file_location(info.module_name, info.path)
    if spec is None:
        raise ImportError(f"Nelze načíst {info.path}.")
    module = importlib.util.module_from_spec(spec)
    code = compile(info.path.read_bytes(), str(info.path), "exec", dont_inherit=True)
    previous = sys.modules.get(info.module_name)
    # Modul musí existovat už při vyhodnocení dekorátorů, např. dataclass.
    sys.modules[info.module_name] = module
    try:
        exec(code, module.__dict__)
        cls = getattr(module, info.class_name)
        missing = [m for m in REQUIRED_AGENT_METHODS if not callable(getattr(cls, m, None))]
        if missing:
            raise TypeError("Chybí metody " + ", ".join(missing))
    except BaseException:
        if previous is None:
            sys.modules.pop(info.module_name, None)
        else:
            sys.modules[info.module_name] = previous
        raise
    setattr(parent, info.path.stem, module)
    return cls


class AgentRegistry:
    def __init__(self, sources: list[tuple[str, str | Path]] | None = None):
        if sources is None:
            sources = [
                ("students.agents", PATH_STUDENT_AGENTS),
                (PATH_BRAIN_TEMPLATE, PATH_BRAIN_TEMPLATE),
            ]
        self.sources = [(package_name, Path(directory)) for package_name, directory in sources]
        self.agents: dict[str, AgentClass] = {}
        self.infos: dict[str, AgentInfo] = {}
        self.errors: dict[str, str] = {}

    def discover(self, *, lazy: bool = False) -> "AgentRegistry":
        self.agents.clear()
        self.infos.clear()
        self.errors.clear()

        for package_name, directory in self.sources:
            if not directory.is_dir():
                continue

            for path in sorted(directory.glob("*.py")):
                if path.name == "__init__.py" or not path.stem.isidentifier():
                    continue

                agent_name = unicodedata.normalize("NFKC", path.stem)
                if agent_name in self.infos:
                    continue

                module_name = f"{package_name}.{path.stem}"

                self.infos[agent_name] = AgentInfo(agent_name, module_name, agent_name, path.absolute(), package_name)
        self.lazy = lazy
        if not lazy:
            for name in self.infos:
                self.get(name)
        return self

    def names(self) -> list[str]:
        return sorted(self.infos if getattr(self, "lazy", False) else self.agents)

    def get(self, name: str | None) -> AgentClass | None:
        if not name:
            return self.default_agent()
        name = unicodedata.normalize("NFKC", name.strip())
        info = self.infos.get(name)
        if info and name not in self.agents:
            try:
                self.agents[name] = _load_agent(info)
                self.errors.pop(info.module_name, None)
            except (Exception, SystemExit) as exc:
                self.errors[info.module_name] = f"{info.path}: {exc}"
        return self.agents.get(name)

    def default_name(self) -> str | None:
        names = self.names()
        if not names:
            return None
        if "AIbrain_linear" in names:
            return "AIbrain_linear"
        if "AIbrain_TeamName" in names:
            return "AIbrain_TeamName"
        return names[0]

    def default_agent(self) -> AgentClass | None:
        name = self.default_name()
        if name is None:
            return None
        return self.get(name)
