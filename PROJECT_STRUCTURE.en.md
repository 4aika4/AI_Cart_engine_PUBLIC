# AI Cart V2 · Project structure

[Česká verze](PROJECT_STRUCTURE.md) · [Student guide](STUDENT_GUIDE.en.md) · [Agent interface](AGENT_INTERFACE.en.md)

Students train an agent and submit two files, the Python source and their chosen parameters. A teacher can run the entire class on one track in **Benchmark**. The project loads agents in two places. During training the registry selects a class. During a race the roster identifies the exact pair of files for each participant.

## Files and ownership

| Location | Purpose |
|---|---|
| `students/agents/` | Student source files. Each class must have the same name as its Python file without `.py`. |
| `students/saves/` | Training reads and writes parameters as `.npz` files. |
| `students/maps/` | The editor saves custom tracks as CSV files. |
| `students/submissions/<team>/` | The teacher puts one team's `.py` and `.npz` files here under their original names. |
| `students/*.yaml` | Custom rosters prepared by the instructor, for example `students/finale.yaml`. |
| `students/results/` | Benchmark result CSVs, generation logs in `training_logs/` and optional charts in `training_plots/`. |
| `Brain_template/` | Contains only the [AIbrain_TeamName template](Brain_template/AIbrain_TeamName.py), which demonstrates the agent interface. |
| `DefaultSettings/` | The preset circuit `DefaultRace.csv` and the blank map with a start tile `DefaultReset.csv`. |
| `PPT/` | Three PDF slide decks in Czech on evolutionary training, driving algorithms and building an AI Cart agent. |

A fresh copy offers two classes. The default [AIbrain_linear](students/agents/AIbrain_linear.py) steers using sensor readings. To build your own agent, copy the `AIbrain_TeamName` template to `students/agents/MujMozek.py`, rename the class and constructor call to `MujMozek` and add your algorithm. Restart the game after editing the code.

The `students/saves/`, `students/maps/` and `students/results/` folders start empty. Create your first NPZ by training on `DefaultRace`. Initially, `students/submissions/` contains only [submission instructions](students/submissions/README.md#english). See the [student workflow](students/README.en.md) for the next steps.

Students can change their driving algorithm by editing their own agent. Changes to physics, checkpoints or competition rules affect everyone. [AgentProtocol](core/protocols.py) lists the required methods.

## From startup to driving

1. [main.py](main.py) imports `pygame` from the recommended `pygame-ce` package, loads artwork from `assets/racing-pack/` with `core/TextureAtlas.py` and prepares a map for the editor. [constants.py](constants.py) defines dimensions, tile names, speeds and ray angles.
2. [AgentRegistry](core/AgentRegistry.py) lists files on startup. It searches `students/agents/` before `Brain_template/` and selects `AIbrain_linear` by default when available. Choosing **Trénuj** imports the selected class in the game process and checks the required methods. On failure the menu shows the reason and keeps the entered name for correction.
3. [SceneManager](scenes/SceneManager.py) routes events, updates and drawing to the active scene. [MenuScene](scenes/MenuScene.py) uses the **Mapa** (Map) field for manual driving and training. A blank field selects `DefaultRace`. Only training uses the **Agent** field. The `UI/` directory holds buttons, text fields and the editor grid.
4. During training, duels and class races, [AI_car](my_sprites/AI_car.py) passes position and speed to `passcardata` and calls `decide` with nine ray distances. The first four outputs control acceleration, braking, left and right. Values above 0.5 trigger the corresponding action. After moving, the car updates its rays and calls `calculate_score`.

### Menu and controls

Click an item or select it with ↑ and ↓ and press Enter. Esc returns to the main menu. Pressing Esc in the main menu closes the game.

| Menu item | What it opens |
|---|---|
| **Hraj** (Play) | [Manual driving](scenes/PlayGameScene.py) on the map selected in the menu. The car starts facing left. |
| **Mapa** (Map) | The [editor](scenes/MapEditorScene.py) with its own map in progress. It opens on `DefaultReset` the first time. |
| **Trénuj** (Train) | [Training](scenes/TrainingScene.py) with the agent and map selected in the menu. Choose **START** for a fresh population or **LOAD** to continue from a model. |
| **Souboj** (Duel) | [Two cars](scenes/DuelScene.py) selected from the current Benchmark roster or entered manually. |
| **Benchmark** | A [race](scenes/BenchmarkScene.py) with its own roster, track and finish rules. |
| **Konec** (Quit) | Closes the game. |

In **Hraj**, use the arrow keys to drive the [car](my_sprites/car.py). Press ↑ to accelerate and ↓ to brake to a stop. Steer with ← and → while moving. Releasing the accelerator slows the car. Hitting a wall or leaving the map stops it. Press **R** to return to the start at any time, including after a crash. **Esc** or **Backspace** returns to the menu. Manual driving has no timer or ranking.

Clicking a [text field](UI/TextInput.py) moves the cursor to the end. Use Ctrl+A (⌘A on Mac) to select all and Ctrl+C (⌘C) to copy the selection. Ctrl+V, ⌘V or Shift+Insert pastes one line and replaces the selected text.

## Tracks and the editor

`SceneManager.prepare_track()` builds a [Track](core/tracks.py) containing the name, path, SHA-256 digest of the original CSV, rendered map, obstacles and start position. The scene manager calls `use_track()` after the checks pass. An invalid map selected from the menu leaves the user at the input fields.

- [CsvTileMap](core/CsvTilemap.py) expects a 10 × 10 grid in a comma-separated UTF-8 file. A dot or an empty cell represents grass. The tile names must appear in `tilesides`. Exactly one `road_dirt42` tile must occupy zero-based cell `(8, 4)`, the ninth row and fifth column of the CSV.
- [Blocks](my_sprites/block.py) builds the collision edges and the raycasting mask from that same grid. Each driving scene uses the track prepared for its current run.
- [TrainingSensors](core/training_sensors.py) reads the `Blocks` mask during training. The game groups eight one-pixel advances only where it has already verified that the surrounding area is clear. Near walls and map edges it checks every pixel. After a tile change the editor calls `Blocks.constructBG()` to rebuild the mask and invalidate cached measurements and the background. Use the same method when extending the editor.
- **Mapa** keeps your work in progress when you return to the menu. Repeated left clicks on the same cell use [VectorIterator](core/VectorIterator.py) to cycle through the `tilecicle` list in [constants.py](constants.py). Grass is the last option. The start tile is fixed.
- **Load** opens a named map. **RESET** restores the blank map with a start tile. Either action replaces your work on success, so use **Save map** first to keep changes. Enter a name without a path, with or without the `.csv` extension. Click **Přepsat?** (Overwrite?) to confirm replacement of an existing custom map. Use a new name to save a modified preset.
- To try a saved track, press Esc, enter its name in the **Mapa** field in the menu and choose **Hraj** or **Trénuj**. In Duel or Benchmark, enter the name in that scene’s **Trať** (Track) field.
- [course.py](core/course.py) checks for a closed circuit in Duel and in the **OKRUH** (Lap) mode of Benchmark. The values in `tilesides` identify blocked tile edges. The game follows the open edges to the left from the start and back from the right via the last tile `(8, 5)`. **Hraj**, **Trénuj** and the editor can also open unfinished tracks.

The editor rebuilds the same wall geometry as the game after each change. Adjacent closed sides share a single wall with the original collision footprint inside the map. A red bar marks a dead end where sides disagree. An orange bar marks an open exit. Sensors measure the distance to the edge there, and leaving the map counts as `OUT`. Collision detection uses tile edges and the car's bounding rectangle. The rounded bends are visual detail.

## Training and parameter transfer

[TrainingScene](scenes/TrainingScene.py) handles controls and live statistics. [TrainingClock](core/training_clock.py) schedules updates at the [selected training speed](STUDENT_GUIDE.en.md#training-speed). The game does not try to catch up after a pause or slowdown. At **2×** and **4×**, it can process several separate steps between frames. **MAX** also redraws less often.

[TrainingCar](core/training_lap.py) measures time spent stationary in simulation time. Cars of the same size share coloured images. Rotated images retain the exact angle because the image dimensions determine the collision rectangle. Each car has its own position and rectangle. All cars use the same list of wall rectangles for one training step. Drawing order has no effect on scoring order.

A moving or briefly stopped car is green. After one simulated second at rest it turns orange, keeps making decisions and turns green again when moving. Paused time does not count. Red marks a crash and grey marks a wrong-way crossing or departure from the map. **Aktivní celkem** (Active total) counts both green and orange cars.

[Car_manager](core/car_manager.py) uses 1/45 s steps and shortens the final step to match the time limit. It evaluates each active car on every step. At the end of a generation, it selects parents by the student's `score`. For the next generation it creates new instances, restores the selected parents' parameters and mutates the offspring outside the retained group. With a fixed population size, retaining every car leaves no room for mutations. If you use **RELOAD SET** to increase the population beyond the number of available parents, mutated offspring fill the extra places.

When position, heading, ray angles and the track mask match, the game can reuse sensor measurements. Each agent receives its own list. At every training speed the game sends position and speed before each decision.

[parameters.py](core/parameters.py) handles inheritance and file restoration through the same interface. `get_parameters()` returns a dictionary suitable for NPZ storage. `set_parameters()` receives an open NPZ file or a dictionary if the agent sets `PARAMETER_FORMAT = "dict"`. Loading uses `allow_pickle=False`. Each agent defines its own keys and validates array shapes. State from a previous drive persists across generations only if the agent includes it in the saved parameters.

An automatic save at the end of training captures the final generation's winner. **SAVE** captures the current leader. **SAVE BEST** saves the best agent across completed generations in the current run. [TrainingLogger](core/TrainingLogger.py) writes one CSV row per completed generation. The CSV keeps `load_from` tied to the weights actually loaded at the start of the run, including after **RELOAD SET**. Plots use optional Matplotlib. The `TRAINING_PLOT_EVERY` setting controls their frequency.

The [one-way training gate](core/training_lap.py) is active on closed training circuits. The car's centre crosses the line on the start tile. Passing from the right after all checkpoints adds a lap. Crossing the other way results in `WRONG_WAY`. The arrows in the [training scene](scenes/TrainingScene.py) are excluded from the sensor mask. Time and distance accumulate across laps within a generation.

## Racing the class

### Building a roster

[BenchmarkScene](scenes/BenchmarkScene.py) separates review from race start. [roster.py](core/roster.py) selects the source according to the **Soupiska** (Roster) field.

- **TŘÍDA** (Class) sets the field to `trida`. The game scans `students/submissions/` and looks for one extracted `.py` file and one `.npz` file directly inside each team folder. Different teams can use identical filenames. Loose `.py` or `.npz` files outside a team folder trigger an error.
- To use a custom roster, enter its filename from `students/`. To enter pairs manually, clear **Soupiska** and use **Ručně** (Manual). For a first local race, train `AIbrain_linear` with `save_as` set to `moje_vahy` and wait for the run to finish. In **Benchmark**, enter `AIbrain_linear:moje_vahy.npz` in **Ručně**. If the game assigned a different filename to avoid a conflict, use that filename.

If a folder contains multiple models, specify the pair in a separate list such as `students/finale.yaml`. Then enter `finale.yaml` in **Soupiska**.

```yaml
agents:
  - team: Novak
    folder: Novak
    agent: MujMozek
    save: pokus_07.npz
  - team: Svoboda
    folder: Svoboda
    agent: Auto
    save: vitez.npz
```

The first entry selects `students/submissions/Novak/MujMozek.py` and `students/submissions/Novak/pokus_07.npz`. Omitting `team` uses the folder name or, if absent, the class name. Without `folder`, the game looks for the class in `students/agents/` or `Brain_template/` and for its parameters in `students/saves/`. If a student's class and the template share a name, place the submission in its own team folder. The reader accepts a simple YAML list or a text list of pairs.

### Review, simulation and results

- **KONTROLA** displays every pair and any problems. **START** begins a reviewed race. When part of the roster is invalid, **VYNECHAT + START** explicitly excludes those teams and keeps them in the results as `DNS`. The NPZ filename is flexible. Review checks that the agent can load the parameters. Verify the file against the original submission because several agents can use the same keys and dimensions.
- [race.py](core/race.py) launches [race_worker.py](core/race_worker.py) in a separate process for each entrant. Review checks the import, constructor, interface, parameters and three trial steps. A new process starts the race from the reviewed pair. Any change to either file's digest requires a new review.
- The game owns physics, timing and checkpoints. Each team process receives car data and returns four control values. An agent error or response timeout ends that car's run. Separate processes and Python operation restrictions help contain mistakes. Use operating-system isolation for untrusted code.
- **OKRUH** (Lap) requires the car to cross the ordered checkpoints in the prescribed direction. The clock stops when the centre of the car enters the final tile `(8, 5)`. **POLÍČKO** (Tile) requires only arrival at the chosen road tile, which must differ from the start. The default finish is `(8, 5)` and the time limit is 50 seconds. The simulation uses steps of 1/45 second and shortens the final step to the remaining time. A finish exactly at the limit counts.
- [BenchmarkScene](scenes/BenchmarkScene.py) displays each car’s number from the start until the results appear, even after the car stops. During the race, the mouse wheel or **PgUp / PgDn** only changes the team progress list on the right. [Number placement](scenes/benchmark_labels.py) accounts for track boundaries, car positions and other labels. At the shared start, a single panel displays all racing numbers.
- [results.py](core/results.py) provides the same ranking for the screen and CSV. Only finishers receive a place, based on time. Equal times share a place. `benchmark_order` is the starting number and `rank` is the finishing place. The report also records non-starters, errors, race settings and available file digests. The final column, `source`, records where the pair came from. `submissions` identifies a team folder under `students/submissions/` and `local` a local pair without `folder`.

### Two-car duel

1. Select a roster in **Benchmark**, such as **TŘÍDA** (Class) with two submissions. Press Esc and open **Souboj**. [DuelScene](scenes/DuelScene.py) reads the current roster and selects the first two available pairs. You can skip the class race.
2. Use the `<` and `>` buttons beside a car number to change teams, or enter the class name and `.npz` filename manually. Use the buttons to distinguish teams with identical filenames. You can enter local pairs even if the roster is empty.
3. Set **Trať** (Track) and **Limit v sekundách** (Time limit in seconds). The defaults are `DefaultRace` and 50 seconds. **LOAD MAP** checks the circuit. **START DUEL** reloads the track, checks both pairs and starts the cars from the same position.

After visiting all checkpoints, a car finishes when it crosses the green line from right to left. Crossing the red line from left to right ends its run for driving the wrong way. Cars that finish at the same time share first place. If neither car finishes, the duel has no winner. Duel results appear only on screen. To compare the same teams in a CSV file, run a separate race in **Benchmark**.
