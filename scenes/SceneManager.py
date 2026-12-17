from __future__ import annotations

from pathlib import Path

from core.AgentRegistry import AgentRegistry, AgentClass
from core.CsvTilemap import CsvTileMap
from core.protocols import MapSceneProtocol, RestartableSceneProtocol, SceneProtocol
from core.tracks import Track, load_track, map_path


class SceneManager:
    def __init__(self, screen):
        self.screen = screen
        self.cur_scene: SceneProtocol
        self.menu_scene: SceneProtocol
        self.mapeditor_scene: RestartableSceneProtocol
        self.playgame_scene: MapSceneProtocol
        self.training_scene: MapSceneProtocol
        self.duel_scene: RestartableSceneProtocol
        self.benchmark_scene: RestartableSceneProtocol
        self.cur_tmap: CsvTileMap
        self.atlas_tmap = None
        self.tile_path_default_setting_csv = ""
        self.TILESIZE = 0
        self.agent_registry: AgentRegistry
        self.brain: AgentClass | None = None
        self.brain_name: str | None = None
        self.last_error = ""

    def add_menu(self, menu_scene: SceneProtocol) -> None:
        self.cur_scene = menu_scene
        self.menu_scene = menu_scene

    def set_menu(self) -> None:
        self.cur_scene = self.menu_scene

    def add_mapeditor(self, mapeditor_scene: RestartableSceneProtocol) -> None:
        self.mapeditor_scene = mapeditor_scene

    def set_mapa(self) -> None:
        self.mapeditor_scene.restart()
        self.cur_scene = self.mapeditor_scene

    def add_playgame(self, playgame_scene: MapSceneProtocol) -> None:
        self.playgame_scene = playgame_scene

    def set_playgame(self, mapname: str | Path) -> bool:
        return self._open_map_scene(self.playgame_scene, mapname)

    def add_training(self, training_scene: MapSceneProtocol) -> None:
        self.training_scene = training_scene

    def set_training(self, mapname: str | Path, agent_name: str | None = None) -> bool:
        name = self.brain_name if agent_name is None else agent_name
        return self._open_map_scene(self.training_scene, mapname, name or "")

    def _open_map_scene(self, scene: MapSceneProtocol, mapname: str | Path,
                        agent_name: str | None = None) -> bool:
        self.last_error = ""
        try:
            track = self.prepare_track(mapname)
        except ValueError as exc:
            self.last_error = str(exc)
            return False
        if agent_name is not None and not self.set_brain(agent_name):
            return False
        self.use_track(track)
        scene.set_track(track)
        scene.restart()
        self.cur_scene = scene
        return True

    def set_cur_tmap(self, tmap: CsvTileMap) -> None:
        self.cur_tmap = tmap

    def set_atlas_tmap(self,atlas) -> None:
        self.atlas_tmap = atlas

    def set_default_tmap_name(self, tile_path_default_setting_csv: str) -> None:
        self.tile_path_default_setting_csv = tile_path_default_setting_csv

    def set_TILESIZE(self,TILESIZE: int) -> None:
        self.TILESIZE = TILESIZE

    def set_vehicle_atlas(self, vehicles_atlas) -> None:
        self.vehicles_atlas = vehicles_atlas

    def prepare_track(self, map_name: str | Path) -> Track:
        return load_track(self.resolve_map_path(map_name), self.atlas_tmap, self.TILESIZE)

    def use_track(self, track: Track) -> None:
        self.cur_tmap = track.tmap

    def load_tmap(self, map_file: str | Path) -> None:
        """Kompatibilita s voláním nad cestou vrácenou resolve_map_path."""
        self.use_track(self.prepare_track(Path(map_file)))

    def draw(self) -> None:
        self.cur_scene.draw(self.screen)

    def update(self, dt: float, keys) -> None:
        if not self.cur_scene.is_active():
            self.active = False
        self.cur_scene.update(dt, keys)

    def event(self, event) -> None:
        self.cur_scene.event(event)

    def is_active(self) -> bool:
        return self.cur_scene.is_active()

    def add_agent_registry(self, agent_registry: AgentRegistry) -> None:
        self.agent_registry = agent_registry
        self.brain_name = agent_registry.default_name()
        self.brain = None

        if self.brain_name is None:
            print("Žádný agent pro trénink. Benchmark může načíst odevzdání ze složek týmů.")
        else:
            print(f"Vychozi agent pro trening: {self.brain_name}")

    def add_brain(self,brain: AgentClass) -> None:
        self.brain = brain

    def get_brain(self) -> AgentClass | None:
        return self.brain

    def set_brain(self, brain_name: str | None) -> bool:
        self.last_error = ""
        if not hasattr(self, "agent_registry"):
            self.last_error = "Registr agentů není připravený."
            return False

        selected_name = (brain_name or "").strip()
        if not selected_name:
            self.last_error = "Zadejte název agenta pro trénink."
            return False
        brain = self.agent_registry.get(selected_name)
        if brain is None:
            reason = next((error for key, error in self.agent_registry.errors.items()
                           if key == selected_name or key.endswith("." + selected_name)),
                          "Agent nebyl nalezen. Zkontrolujte název třídy a souboru.")
            self.last_error = f"{selected_name} – {reason}"
            print(self.last_error)
            return False

        self.brain = brain
        self.brain_name = selected_name
        print(f"Agent pro trening nastaven: {self.brain_name}")
        return True

    def get_brain_name(self) -> str | None:
        return getattr(self, "brain_name", None)

    def get_agent_names(self) -> list[str]:
        if not hasattr(self, "agent_registry"):
            return []
        return self.agent_registry.names()

    def get_agent_class(self, agent_name: str | None) -> AgentClass | None:
        if not hasattr(self, "agent_registry"):
            return None
        return self.agent_registry.get(agent_name)

    def resolve_map_path(self, map_name: str | Path) -> Path:
        if isinstance(map_name, Path) and map_name.parent != Path("."):
            if map_path(map_name.name) != map_name:
                raise ValueError("Mapa musí být ve složce students/maps nebo DefaultSettings.")
            return map_name
        return map_path(str(map_name or "").strip() or "DefaultRace")

    def add_duel(self, duel_scene: RestartableSceneProtocol) -> None:
        self.duel_scene = duel_scene

    def set_duel(self) -> None:
        self.cur_scene = self.duel_scene
        self.duel_scene.restart()

    def add_benchmark(self, benchmark_scene: RestartableSceneProtocol) -> None:
        self.benchmark_scene = benchmark_scene

    def set_benchmark(self) -> None:
        self.cur_scene = self.benchmark_scene
        self.benchmark_scene.restart()
