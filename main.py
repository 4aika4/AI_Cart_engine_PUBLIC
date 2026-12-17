from __future__ import annotations

import pygame, sys, os
from scenes.MenuScene import MenuScene
from scenes.SceneManager import SceneManager
from scenes.MapEditorScene import MapEditor
from scenes.PlayGameScene import PlayGame
from scenes.TrainingScene import Training
from core.TextureAtlas import TextureAtlas
from core.CsvTilemap import CsvTileMap
from core.AgentRegistry import AgentRegistry
from scenes.DuelScene import DuelScene
from scenes.BenchmarkScene import BenchmarkScene
# Hra nevyžaduje zvukový výstup.
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
pygame.init()

# Spouštějte ze složky s main.py. Postup pro každý systém najdete v README.md.
# Ve VS Code vyberte přes Python: Select Interpreter prostředí .venv této hry.
from constants import WIDTH, HEIGHT, FPS, tile_path_png, tile_path_xml, tile_path_default_setting_csv, TILESIZE
from constants import tilecicle, EMPTY_TILE, car_path_png, car_path_xml


# Okno hry
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI engines training")

# Dlaždice a výchozí mapa
atlas = TextureAtlas(tile_path_png, tile_path_xml, scale_to=(TILESIZE, TILESIZE), scale_mode="smooth")
atlas.load()
atlas.convert_all()
tmap = CsvTileMap(
    atlas,
    tile_path_default_setting_csv,
    tile_w=TILESIZE,
    tile_h=TILESIZE,
    base_tile=EMPTY_TILE,   #  základní výplň mapy
    empty_symbol="."            #  POZOR! prázdné buňky v CSV znamenají „jen base“
)
tmap.prerender()

# Obrázky aut

vehicles_atlas = TextureAtlas(
    image_path=car_path_png,
    xml_path=car_path_xml,
    add_alias_without_ext=True,      # pak můžete psát jméno bez .png
    scale_to=(64, 128),              # nebo None pokud nechcete škálovat
    scale_mode="smooth",
)

vehicles_atlas.load()
vehicles_atlas.convert_all()


# Čas mezi snímky
clock = pygame.time.Clock()

# Kolekce spritů
my_sprites = pygame.sprite.Group()

# Stav hlavní smyčky
running = True

# Nejprve připravíme mapu a grafiku společnou pro všechny scény.
scene_manager = SceneManager(screen)
scene_manager.set_cur_tmap(tmap)
scene_manager.set_atlas_tmap(atlas)
scene_manager.set_default_tmap_name(tile_path_default_setting_csv)
scene_manager.set_TILESIZE(TILESIZE)
scene_manager.set_vehicle_atlas(vehicles_atlas)

# Trénink nabízí projekty ze students/agents/ a šablonu z Brain_template/.
# Benchmark v režimu TŘÍDA používá samostatné složky v students/submissions/.
agent_registry = AgentRegistry().discover(lazy=True)
print("Nalezeni agenti:", ", ".join(agent_registry.names()) or "zadni")
scene_manager.add_agent_registry(agent_registry)

# Každá scéna získá odkaz na správce pro návrat do menu.
scene_manager.add_menu(MenuScene(scene_manager))
scene_manager.add_mapeditor(MapEditor(scene_manager, tilecicle))
scene_manager.add_playgame(PlayGame(scene_manager))
training = Training(scene_manager)
scene_manager.add_training(training)

scene_manager.add_duel(DuelScene(scene_manager))
scene_manager.add_benchmark(BenchmarkScene(scene_manager))


# Když je zvolen závod celé třídy, komunikuje každé auto se svým procesem.
# I při zavření okna za jízdy zapíšeme rozjetý závod a ukončíme všechny procesy.
try:
    while running:
        if scene_manager.cur_scene is training and training.driving:
            training.clock.wait_for_frame()
            dt = clock.tick(0) / 1000.0  # čas pro ovládání, bez druhého čekání
        else:
            dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            scene_manager.event(event)
            if not scene_manager.is_active():
                running = False
                break
        if not running:
            break
        scene_manager.update(dt, pygame.key.get_pressed())
        if scene_manager.cur_scene is not training or training.should_draw():
            scene_manager.draw()
            pygame.display.flip()
finally:
    try:
        scene_manager.benchmark_scene.finish_run()
    finally:
        scene_manager.benchmark_scene.close()
        scene_manager.duel_scene.close()
        pygame.quit()

sys.exit(0)
