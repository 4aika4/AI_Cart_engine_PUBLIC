# AI Cart · From training your agent to racing the class

[Student guide](../STUDENT_GUIDE.en.md) · [Agent interface](../AGENT_INTERFACE.en.md) · [Česky](README.md)

## Where files belong

| Folder | Purpose |
|---|---|
| `agents/` | Place your project alongside [AIbrain_linear.py](agents/AIbrain_linear.py). Keep `__init__.py` here. |
| `saves/` | Training writes `.npz` models here. The folder starts empty. |
| `maps/` | Custom tracks from the editor. The built-in maps `DefaultRace` and `DefaultReset` are in `DefaultSettings/`. |
| `submissions/` | [Race submissions](submissions/README.md#english). Use one subfolder per team. |
| `results/` | New race results, training logs and optional plots. |

## First race with your own NPZ

1. Keep **Agent** set to `AIbrain_linear` and **Mapa** (Map) to `DefaultRace`. Open **Trénuj** (Train).
2. Enter `moje_vahy` in **Uložit jako** (`save_as`) and press **START**. Once all generations finish, a fresh installation saves the final generation’s winner to `students/saves/moje_vahy.npz`.
3. Press **Esc**, open **Benchmark** and clear **Soupiska** (Roster). Enter `AIbrain_linear:moje_vahy.npz` in **Ručně** (Manual) and choose **KONTROLA → START**. If the file already existed, enter the actual name of the newly saved NPZ.

## Your own agent

You can start with a copy of the [AIbrain_TeamName template](../Brain_template/AIbrain_TeamName.py) or the [linear project](agents/AIbrain_linear.py). Save the copy under a new name in `students/agents/`. The filename and class name must match exactly, including case, for example `MujMozek.py` and `MujMozek`. Rename the constructor call at the end of the file too. The `AIbrain_` prefix is optional. Restart the game after adding or editing code and enter the class name without `.py` in the menu.

The game must be able to create your agent without arguments. Set its `NAME` and initial numeric `score`. Keep the methods `decide`, `mutate`, `store`, `get_parameters`, `set_parameters`, `calculate_score`, `passcardata` and `getscore`. See [AgentProtocol](../core/protocols.py) for the signatures. Type annotations are optional. Design your own steering logic, scoring, mutations and parameter format. Check that the values and dimensions match your algorithm inside `set_parameters`.

## Training

In the menu enter `DefaultRace` as the map and `MujMozek` as the agent. Select **Trénuj** and press **START**. The defaults are 10 cars, 3 generations of 5 simulated seconds each and 3 parents. Enter fractional seconds with a dot or comma, such as `2.5` or `2,5`.

After saving your model, click **Uložit jako** (`save_as`). Press **Ctrl+A**, then **Ctrl+C** to copy the full filename, such as `pokus_07.npz`. Click **Načíst z** (`load_from`) and press **Ctrl+A**, then **Ctrl+V**. On a Mac, use **⌘** instead of Ctrl.

Switch to **0,5×** to watch the first turn. You can change the [training speed](../STUDENT_GUIDE.en.md#training-speed) without restarting, even while paused. **MAX** draws fewer frames. Even at higher speeds your agent makes a decision at every simulation step and receives its own list of nine distances.

Watch the car’s colour in **Trénuj**. It stays **green** while moving or briefly stopped. After a full simulated second at rest, it turns **orange**. The controller keeps making decisions, and the car turns green when it moves again. **Red** means a crash. **Grey** means the car crossed the gate the wrong way or left the map. **Aktivní celkem** (Active total) counts both green and orange cars. Paused time does not count towards time at rest.

| Control | Effect |
|---|---|
| Postupuje (`cars_to_next`) | Choose between 1 and `pocet_aut` parents. The game adjusts out-of-range values. If the population stays the same size and every car advances, the next generation has no mutations. If you increase the population with `RELOAD SET`, the previous generation may contain fewer parents than requested. Mutated offspring fill the remaining places. |
| `NEXT GEN` | Ends the current generation. The run ends after the final generation. |
| `RELOAD SET` | Ends the generation just like `NEXT GEN`. Applies `pocet_aut`, `cars_to_next`, `max_time`, `save_as` and `load_from` to the next generation. Only `LOAD` reads a saved model. |
| `SAVE` | Saves the car with the highest score at the moment you press the button to `students/saves/`. Start or load a run first. |
| `SAVE BEST` | Saves the best model across all **completed** generations in this run. |
| `LOAD` | Loads a model for the selected class and starts a new run. Enter a filename in `load_from` with or without `.npz`. A blank field selects the last model successfully saved for this class during this application session. |

Leave `save_as` blank to generate a unique filename. At the end of training the application saves the winner of the final generation and keeps existing files intact. To confirm a manual overwrite, press the same save button again within five seconds.

Each completed generation adds one row to a CSV in `students/results/training_logs/`. With `matplotlib` installed, the default settings update a PNG plot in `students/results/training_plots/` every five generations and at the end of the run. CSV logging works independently. Use **Mapa** (Map) to save custom tracks in `students/maps/`, then enter the map name in the menu.

On a closed circuit, **Trénuj** lets cars complete multiple laps per generation. Cross the green arrows from right to left. A reverse crossing stops that car only. Increase **Čas v s** to allow more laps. Watch the **Nejvíc celých kol** (Most complete laps) counter. In the editor, red marks a dead end and orange marks an open exit from the map.

## What to submit

To submit the best model, wait for `MujMozek` training to finish, replace the contents of `save_as` with `pokus_07` and press **SAVE BEST**. Check the actual filename.

For the workshop, submit **one tested pair per team** to [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions) by **16:30**. Include one `.py` file and its matching `.npz` file.

For example, pair `students/agents/MujMozek.py` containing the class `MujMozek` with your own `students/saves/pokus_07.npz`. Restart the game, enter `MujMozek` in **Agent**, select **Trénuj**, enter `pokus_07.npz` in `load_from` and press **LOAD**. For the race, the instructor stores the pair in a local team folder.

```text
students/submissions/Novak/
├── MujMozek.py
└── pokus_07.npz
```

In **TŘÍDA** the game pairs files in the same team folder. Only the Python filename must match the class name. Any compatible model filename works. Omit extra models and subfolders. Before submitting, also try the pair in **Benchmark** with **Soupiska** blank and **Ručně** set to `MujMozek:pokus_07.npz`. See the [submission steps](../STUDENT_GUIDE.en.md#how-to-submit-the-two-files).

## Running one race for the whole class

1. As the instructor, place each team's submission in a separate folder under `students/submissions/`. Each folder should contain one `.py` and one `.npz` file. Different teams can use identical filenames.
2. Open **Benchmark → TŘÍDA** (Class). This sets **Soupiska** (Roster) to `trida`. The check will read only team folders under `students/submissions/`. With no teams, the roster stays empty.
3. Choose a map and a race mode. In `OKRUH` (Lap) mode on `DefaultRace`, cars must head left from (8, 4) and pass through 47 successive tiles to (8, 5). In `POLÍČKO` (Tile) mode, choose the row and column of a road tile other than the start. Both indices start at zero. The default time limit is 50 seconds.
4. Press `KONTROLA` (Check) and compare the roster with the submitted teams. If all checks pass, press `START`. Click a row to inspect an error. Repeat the check after correcting files or changing settings. If only some teams pass, `VYNECHAT + START` (Skip and start) lets those teams race. The skipped teams appear in the CSV with status `DNS`.
5. All cars, including stopped cars, keep their starting numbers on screen until the results appear. During the race, the mouse wheel or `PgUp` and `PgDn` only change the team progress list on the right. Overlapping cars at the start share a panel showing all their numbers.
6. Find the results CSV in `students/results/`. The starting number `benchmark_order` links each car to its team. The finish time determines `rank`, with equal times sharing the same place. For cars that did not finish, check the reason in the `status` field. The `distance_tiles` column records distance travelled.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

The `source` column identifies pairs from a team folder (`submissions`) or a local class using weights in `saves/` (`local`).

### Custom rosters and duels

To select specific pairs from the folders above, save the following text in UTF-8 as `students/finale.yaml`. Enter `finale.yaml` in the benchmark's **Soupiska** (Roster) field and press **KONTROLA**. Keep each field on a separate line.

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

- Set `agent` to the class name without `.py` and `save` to the exact model filename **including** `.npz`. Both fields are required. This selects one model even if the folder contains several versions.
- The optional `folder` names a team folder under `students/submissions/` containing both files. If you omit it, the game looks for the class in `students/agents/` or `Brain_template/` and always reads the model from `students/saves/`.
- The optional `team` sets the team name on screen and in the CSV. It defaults to the folder name or, if absent, the class name. List each team and each file pair once. Duplicate checks ignore case. Different team folders may contain identical filenames.

To race two cars, choose a roster in the benchmark, press **Esc** to return to the menu and open **Souboj** (Duel). Use the `<` and `>` buttons to select teams, or enter each class and filename manually. Use the arrows when teams have matching filenames. Press `START DUEL` for one complete lap. Cars must return from the right and cross the green gate. Crossing the red gate in the wrong direction ends the car's run. Cars finishing in the same step share first place. If neither car finishes, there is no winner.
