# AI Cart · From your first controller to a class race

[Česky](STUDENT_GUIDE.md) · [Installation and rules](README.en.md) · [Agent interface](AGENT_INTERFACE.en.md) · [Quick reference](students/README.en.md)

Your goal is to design a controller for a racing car. You can use rules, a neural network, an algorithm of your own or a combination of these. The game provides the car, the track, distance sensors, parent selection and a common way to judge the race.

**Submit exactly two files.** One Python file contains your code. The other file contains the set of trained parameters you choose. The pair must work in a clean copy of the game without any of your other working files.

## 1. Getting started

Follow the [installation instructions](README.en.md#installation) to set up Python, `pygame-ce` and NumPy. Keep `import pygame` in your code. Do not install `pygame` alongside `pygame-ce`. For later sessions, run one command from the folder containing `main.py`.

- macOS and Linux · `.venv/bin/python main.py`
- Windows in PowerShell · `.\.venv\Scripts\python.exe main.py`

Use the arrow keys to navigate the menu and press Enter to select an item, or click it. Esc returns you to the menu. Pressing Esc in the menu closes the application.

Try **Hraj** (Play) on `DefaultRace`. The up and down arrows control acceleration and braking. Use the left and right arrows to steer. Head left from the starting line. Notice how early you need to slow down before a turn. The car stops if it hits a wall or leaves the map. Press **R** to return to the start at any time, even while driving. Both **Esc** and **Backspace** return you to the menu from this mode.

### First drive with the linear controller

The game comes with the `AIbrain_TeamName` template and a working `AIbrain_linear` controller. Both start with random parameters. Training creates your first NPZ file.

1. Enter `AIbrain_linear` in **Agent** and `DefaultRace` in **Mapa** (Map). Choose **Trénuj** (Train).
2. Enter `moje_vahy` in **Uložit jako** (Save as). Leave the other fields blank. Press **START** and wait for the third generation to finish.
3. Look for `moje_vahy.npz` in `students/saves/`. If that name was already taken, use the actual new filename in the next step.
4. Press **Esc** to return to the menu and open **Benchmark**. Clear **Soupiska** (Roster) completely, including `trida`. Enter `AIbrain_linear:moje_vahy.npz` in **Ručně** (Manual). Press **KONTROLA** (Check) and then **START** once the check passes.

This short run lets you practise saving and reloading your weights. At this stage the car may stay in place or crash. Section 4 shows how to set a shorter race to the neighbouring tile.

### Copying and pasting text

After saving a model in section 4, copy its filename, such as `pokus_07.npz`, from `students/saves/`. Select the matching class. In training, click **Načíst z** (`load_from`), paste just the filename without its path and press **LOAD**. In the main menu, **Agent** takes the class name, such as `MujMozek` without the `.py` extension.

| Action | Mac | Windows and Linux |
|---|---|---|
| Select the entire value | ⌘A | Ctrl+A |
| Select part of the text | Shift + ← or → | Shift + ← or → |
| Copy the selection to the clipboard | ⌘C | Ctrl+C |
| Paste at the cursor | ⌘V | Ctrl+V or Shift+Insert |
| Replace the entire value | ⌘A, then ⌘V | Ctrl+A, then Ctrl+V |

You can also copy the filename directly in the game. After saving a model with **SAVE BEST**, click **Uložit jako** (`save_as`) and select the entire filename. Copy the highlighted text to the clipboard. In **Načíst z**, select the previous value and paste the filename.

In training, you can also select and copy numbers and filenames shown in gray. Labels such as “Jméno modelu” and “Automatický název” cannot be copied. Copying with nothing selected leaves the clipboard unchanged.

These shortcuts also work in number fields. Typing or pasting replaces the selection. Fields accept a single line, so a multiline paste uses the first nonempty line. Model filenames can include spaces and accents. You can paste a value such as `2.5` into the time field. Run **KONTROLA** again after editing the benchmark roster or settings.

## 2. Creating your file and class

First open the [AIbrain_TeamName template](Brain_template/AIbrain_TeamName.py). Its `decide` method alternates between two sets of commands regardless of the sensors. Then open the first project, [AIbrain_linear](students/agents/AIbrain_linear.py). Its `decide` method uses weights `W` and biases `b` to turn nine distance readings into four commands. Close the game before creating your own file.

1. Copy `Brain_template/AIbrain_TeamName.py` to `students/agents/MujMozek.py`. In your copy, replace `AIbrain_TeamName` with `MujMozek` in the class definition and the constructor call at the end of the file. Keep `__init__.py` in place.
2. In this example the class must be named `MujMozek` and you must be able to create it with `MujMozek()`. If you choose a different name, change the filename to match and substitute your class name for `MujMozek` throughout this guide. The `AIbrain_` prefix is optional.
3. Restart the game whenever you add or change source code. Enter `MujMozek` without the extension in the upper **Agent** field. Enter `DefaultRace` in **Mapa** (Map). Choose **Trénuj** (Train).
4. The menu offers `AIbrain_linear` by default when available. If two classes have the same name, training gives priority to the one in `students/agents/`. If your code fails to load, the game reports the problem instead of substituting an example.

Try running your copy of the template first. Then write your own driving logic in `decide`. Design your own inherited parameters, mutations and score. You can also start from the linear controller or write one from scratch. Keep your work under `students/`. The `agents/`, `saves/`, `maps/` and `results/` folders are enough for experiments.

### What the controller receives

Each step starts with a call to `passcardata(x, y, speed)`. The car's centre coordinates are in pixels and its speed is in pixels per simulated second. Next, `decide(data)` receives nine distances to obstacles, measured in tiles. The first decision receives nine zeros. The first measurement comes at the end of the first step, even if the car is stationary. The rays point at angles of `[-90, -45, -20, -5, 0, 5, 20, 45, 90]` degrees relative to the car's heading.

The first four outputs must be finite numbers in the order **accelerate, brake, steer left, steer right**. A value greater than 0.5 activates the corresponding action. You may return extra outputs. After the car moves, the game calls `calculate_score(distance, time, no)`. Training favours a higher `score`. Check that your score rewards the behaviour you want. Distance alone, for example, can reward driving in circles.

Also implement `store`, `get_parameters`, `set_parameters`, `mutate` and `getscore`, and provide the attributes `NAME` and `score`. The [agent interface](AGENT_INTERFACE.en.md) describes each method and explains how parameters pass to the next generation. Type annotations and inheritance from a shared base class are optional.

## 3. Training your own controller

With `MujMozek` selected for training, enter `pokus_07` in **Uložit jako**. Leave the other fields blank and press **START**. The game creates ten cars. After each generation except the last, the three best parents advance and the game creates seven offspring by calling `mutate()`. The run ends after the third generation. The default five simulated seconds per generation are enough for a quick test. Allow more time when training a car to complete the whole track.

| Car colour in **Trénuj** | What it means |
|---|---|
| **Green** | The car is starting, moving or briefly stopped. |
| **Orange** | The car has been stationary for at least one full simulated second. Pauses do not count. The controller keeps making decisions, and the car turns green when it moves again. |
| **Red** | The car hit a barrier and its run ended. |
| **Grey** | The car crossed the gate the wrong way or left the map. Its run ended. |

**Aktivní celkem** (total active) includes both green and orange cars. When cars overlap, the game draws moving cars on top. The counts beside the coloured dots include hidden cars. Colours have no effect on controller inputs, scores or parameters saved in NPZ files.

| Field in the game | Default | Purpose |
|---|---|---|
| Počet aut | 10 | Number of cars per generation. |
| Generace | 3 | Total generations, including the initial population. |
| Postupuje | 3 | Number of parents retained, from 1 to the number of cars. With a fixed population size, retaining every car leaves no room for mutated offspring. |
| Čas v s | 5 | Time limit per generation in simulated seconds. Use a positive number. Both `2,5` and `2.5` work. |
| Uložit jako · `save_as` | Automatic | Output filename in `students/saves/`. |
| Načíst z · `load_from` | Most recent save for this class in the current session | The first time you load a model from disk, enter its exact name. |

The game adjusts counts below 1 to 1. With at least two cars, the default parent count leaves room for at least one offspring, even in a small population. When you increase the population using **RELOAD SET**, the previous generation limits how many parents can advance. Mutated offspring fill the remaining places. Enter whole numbers for all counts.

| Button | What it does |
|---|---|
| **START** | Starts a new training run with fresh instances, replacing any current run. |
| **PAUSE / RESUME** | Pauses the run and resumes it from the same point. |
| **NEXT GEN** | Ends the current generation. If it is the last one, training ends. |
| **RELOAD SET** | Logs the generation that is ending with its original settings. Applies the new numbers of cars and parents, time limit and filenames to the next generation. The total generation count stays the same. No weights are loaded from disk. |
| **SAVE** | Saves the leading car in the current generation at the moment you press the button. |
| **SAVE BEST** | Saves the best model across all completed generations in this run. |
| **LOAD** | Checks the selected model and starts a new run from it. The first car gets the saved parameters. The other cars also undergo mutation. |
| **RESET** | Clears the current run and its record from memory. Saved files remain on disk. |

Save the model you want to keep before returning to the menu. Opening training again clears the previous run.

Each car in the next generation starts as a fresh instance. Include everything the offspring should inherit in `get_parameters()`, including the mutation size if appropriate. You will usually reset short-term driving memory in the constructor. Your `mutate()` method decides which parameters change and how.

### Training speed

Each time you enter **Trénuj**, the speed starts at **1×**. Change it while driving or paused without restarting the generation. **RESET**, **START** and **LOAD** keep your choice until you leave training. The setting affects training only.

| Speed | When to use it |
|---|---|
| **0,5×** | Watch at half speed to see how a car handles a turn. |
| **1×** | The default for watching in real time. |
| **2×** and **4×** | The game computes up to two or four separate steps between frames. |
| **MAX** | The game runs without waiting for the next frame and redraws less often. |

**Skutečné tempo** (actual speed) shows simulated seconds per second of real time, measured over roughly the last second of active training. With many cars, actual speed may fall below your target. As cars crash, the computer has less work and the pace may pick up again. The game never tries to catch up on lost time. For a smoother demonstration, try reducing **Počet aut**.

**Čas v s** sets the simulation time limit. With a 45-second limit, a car that lasts to the end makes 2,025 decisions at any speed setting. Choose **MAX** to see a full generation's results sooner. **NEXT GEN** ends the evaluation early.

### Training over multiple laps

1. Once you have saved your own `pokus_07.npz` as described in section 4, select `MujMozek` and the `DefaultRace` track.
2. Open **Trénuj**. Set **Počet aut** (Cars) to 1, **Generace** (Generations) to 1, **Čas v s** (Time in seconds) to 90 and **Načíst z** (Load from) to `pokus_07.npz`. Press **LOAD**. If your car completes the circuit, watch it cross the green arrows and continue straight into its second lap.
3. For further training, increase the number of cars and generations. Each car can complete multiple laps within the time limit if it stays on the track.

On a closed circuit, a lap counts after all checkpoints and a right-to-left gate crossing. Speed, elapsed time, distance and the agent's memory carry over. Crossing the gate in reverse stops only that car. The green arrows do not affect the sensors. On an unfinished track, training runs without a gate and the lap counter shows a dash.

**Nejvíc celých kol** shows the most laps completed by any one car in the current generation. Your `score` still determines which parents advance. The training CSV includes `max_laps` and separate counts for collisions (`crashed_count`), wrong-way crossings (`wrong_way_count`) and exits from the map (`out_count`).

Training and races both use 1/45 s steps. The final step may be shorter to match the time limit. On **LOAD**, the first car uses the saved weights and the race starting position and angle. Other cars get mutations and randomized starts. **START** uses randomized starts for the whole population. In later generations, the winner and new offspring start in the race position, while the other retained parents start with a random offset. Agents using randomness may drive differently even with the same weights.

### Evaluating a run

Watch the generation number, elapsed time, numbers of active and crashed cars, current best score, overall record, mean, median and number of generations without improvement. If the leading car improves while the median stays low, repeat the run with smaller mutations and compare the results.

Each successful **START** or **LOAD** creates a separate CSV in `students/results/training_logs/`. Each completed generation adds one row. For three generations, the internal indices are 0, 1, 2 and the completed generation counts are 1, 2, 3. With Matplotlib installed, the game also updates a PNG in `students/results/training_plots/` every five generations and at the end of the run. The `TRAINING_PLOT_EVERY` setting in `constants.py` controls the interval. Zero disables plots.

## 4. Choosing and testing your submission

When `MujMozek` finishes training, the game automatically saves the winner of the final generation to `students/saves/pokus_07.npz` if that name is available. A different car may hold the overall record. To keep both results, enter a new name in **Uložit jako** (`save_as`) and press **SAVE BEST**. The steps below use `pokus_07.npz`. Substitute the filename of the model you choose.

A blank **Uložit jako** field generates a unique name. Automatic saving picks a new name if a file already exists. To confirm a manual overwrite, press the same save button again within five seconds. Always check the actual output filename.

1. Restart the game, enter `MujMozek` in **Agent** and choose **Trénuj**. Enter `pokus_07` or `pokus_07.npz` in `load_from`. Press **LOAD**. If loading fails, any previous run keeps its state, including its pause status and log.
2. Watch the cars, press **NEXT GEN** and check that the second generation starts successfully. Keep the original file you chose for the race. Further training produces additional results.
3. Press **Esc** and open **Benchmark**. Clear **Soupiska** (Roster), enter `MujMozek:pokus_07.npz` in **Ručně** (Manual) and press **KONTROLA → START**. Benchmark requires the `.npz` extension. Substitute your own names when testing your project.
4. Hand in the two files you just tested. The instructor will prepare the roster and starting numbers.

**A short race on `DefaultRace`.** The `CRASH` status indicates a collision and `TIMEOUT` means the time limit expired. To try a shorter course, press **OKRUH** to switch to **POLÍČKO**, set **Cíl · řádek** (finish row) to `8` and **Sloupec** (column) to `3`, then repeat **KONTROLA → START**. The finish is one tile to the left of the start. When the car arrives, the CSV shows `FINISHED`.

### How to submit the two files

For the workshop, submit **one tested pair per team** to [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions) by **16:30**. Include one `.py` file and its matching `.npz` file.

For example, team `Novak` chooses `students/agents/MujMozek.py` and `students/saves/pokus_07.npz`. The instructor stores them in this local folder for the race.

```text
Novak/
├── MujMozek.py
└── pokus_07.npz
```

- **Code.** `MujMozek.py` must define `class MujMozek`. If you rename the file, update the class name and the constructor call too.
- **Parameters.** You can choose any filename for `pokus_07.npz`. Its contents must work with your controller. Include only the model you tested. The `moje_vahy.npz` weights from section 1 belong to `AIbrain_linear`.
- **Pairing.** The instructor places both files into `students/submissions/Novak/`. In **TŘÍDA**, the game pairs the only `.py` with the only `.npz` directly in that folder. Another team can use identical filenames in its own folder. Extra models, missing files or a nested folder such as `Novak/Novak/` prevent automatic pairing.

Leave out the game, logs and roster. This is how your instructor arranges files from your team and a second team, `Svoboda`.

```text
students/submissions/
├── Novak/
│   ├── MujMozek.py
│   └── pokus_07.npz
└── Svoboda/
    ├── Auto.py
    └── vitez.npz
```

**Your parameter format.** Choose your own keys, matrix shapes and number of layers. By default, `set_parameters` receives an open NPZ archive that closes when the method returns. Copy the data you need into memory. For a dictionary, set `PARAMETER_FORMAT = "dict"` on your class. Use values that can be read without pickle. Raise an exception with a clear explanation if the file structure is wrong. Driving with random weights after a loading error would distort the result.

## 5. Class races and duels

**Benchmark** lets the whole class race together. The instructor prepares a local folder `students/submissions/<team>/` for each team. Different teams can therefore use identical class names and parameter filenames. You can change `NAME` during evolution. Results identify your team by its stable folder name or roster entry.

- **TŘÍDA** (Class) sets **Soupiska** (Roster) to `trida`. The game expects a separate folder for each team under `students/submissions/`. Place the two files inside that folder. A fresh copy contains only instructions there, so the first class roster is empty.
- To compare both of your local models after saving them, clear **Soupiska** and paste `AIbrain_linear:moje_vahy.npz|MujMozek:pokus_07.npz` into **Ručně**.
- For a custom roster, save a file such as `students/finale.yaml` and enter `finale.yaml` in **Soupiska**. The [YAML example](students/README.en.md#custom-rosters-and-duels) shows how to select a particular model. To enter pairs manually, clear **Soupiska**. Separate multiple pairs with `|` or `;`. A manual roster uses the class name as the team name. To compare two versions of the same class, use YAML with different `team` names and different models. If a roster file fails to load, the game reports the problem and keeps your selection.
- **KONTROLA** (Check) tests each pair separately. Click a row for details. Repeat the check after correcting any errors. **START** launches the verified roster. **VYNECHAT + START** (Skip and start) explicitly skips invalid pairs and keeps them in the results.
- In **OKRUH** (Lap) mode on `DefaultRace`, head left from the start at (8, 4) and pass through 47 tiles in sequence, ending at (8, 5). Going directly to the adjacent finish tile does not count. Press **OKRUH** to switch to **POLÍČKO** (Tile) for an exercise where reaching the selected tile is enough. Coordinates use (row, column), starting at zero. The default limit is 50 seconds. **NAČÍST** (Load) checks the track and finish again.
- All cars start from the same position and can pass through each other. The simulation uses steps of 1/45 second. Your controller can remember information and learn within a race. Each new race starts with the submitted parameters. Valid finish times determine the ranking. Exact ties share a place. Cars that do not finish receive a reason and no place.
- Find your team’s starting number during **KONTROLA** (Check). All car numbers stay visible until the results appear, even if a car stops. Cars sharing a position at the start have separate numbers in a single group. Lines connect the numbers to their cars as they spread out. During the race, use the mouse wheel or **PgUp / PgDn** to browse team names and progress in the right panel without hiding any numbers.
- The CSV in `students/results/` includes all teams. The `benchmark_order` column gives the starting number and `rank` gives the finishing place. The `source` column identifies the files as `local` for local pairs or `submissions` for team folders. The [status reference](README.en.md#rules-and-results) explains the reasons a car may fail to finish.

**Souboj** (Duel) is for two cars. Select a roster in Benchmark first, then press Esc to return to the menu. Open **Souboj** and select two pairs using the `<` and `>` buttons or enter class names and `.npz` filenames manually. If teams use identical filenames, select the team with the arrows. Choose the track and limit, then press **LOAD MAP → START DUEL**. After completing the circuit, cars must cross the green line from right to left. Crossing the red line in the opposite direction ends the car's run. If neither car finishes, the duel has no winner.

## 6. Building your own track

Open **Mapa** (Map) and click a tile repeatedly to cycle through the available types. The editor protects the start tile `road_dirt42` at (8, 4). The grid is 10 × 10. A dot or an empty CSV cell represents grass. To build a circuit, connect the road tiles so that a car can leave the start to the left and return from the right.

**Save map** saves to `students/maps/`. Enter a name with or without `.csv` and leave out the path. To overwrite an existing map, confirm with **Přepsat?** (Overwrite?). **Load** opens a track. **RESET** restores the blank `DefaultReset` map. Save any changes to a preset under your own filename. Check the track by driving it manually and running a benchmark. Enter your saved map name in each mode. To check the full circuit, open **Benchmark** in **OKRUH** mode and press **NAČÍST**.

**Reading the barriers.** A red bar marks a dead end where the neighboring tiles do not connect. Change one of the tiles. An orange bar marks a road leading off the map. For a closed circuit, turn the road back into the map. The preview updates after every click.

## 7. Troubleshooting

| Problem | What to check |
|---|---|
| The game cannot find the class | Put the file in `students/agents/`. Match the filename and class name exactly, including capitalisation. Restart the game, check your imports and implement all eight methods. |
| The model will not load | Check the selected class, the file in `students/saves/`, keys and array shapes. Two agents can expect different parameters even when their model filenames match. |
| Cars stay the same from one generation to the next | Check the number of parents, `mutate` and whether `get_parameters` returns the updated values. |
| Training works but the race reports an error | Your controller must run without other files of your own. Its process has access to your pair, `constants.py`, `core.parameters` and installed libraries. Avoid disk writes, network access and interactive input. The check runs in a separate process. Preparation allows 15 seconds per process. Each response during a race has a one-second deadline. |
| The roster is empty | **TŘÍDA** needs team submissions. To run a local pair after your first training session, clear **Soupiska** and enter `AIbrain_linear:moje_vahy.npz` in **Ručně**. |
| The map will not load | Check the name, grid size and single start tile at (8, 4). If the circuit check fails, verify the road connections and the finish at (8, 5). `DefaultReset` has no complete circuit. |

See [AgentProtocol](core/protocols.py) for method signatures. Audio is off by default to simplify classroom setup.
