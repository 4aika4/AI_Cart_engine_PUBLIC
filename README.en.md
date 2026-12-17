# AI Cart V2 · Student edition

Karel Šafr, PhD · [Česky](README.md) · [Student guide](STUDENT_GUIDE.en.md) · [Agent interface](AGENT_INTERFACE.en.md) · [Project structure](PROJECT_STRUCTURE.en.md)

Teach your car to complete a lap. Try the [linear agent](students/agents/AIbrain_linear.py) first, then build your own from the [template](Brain_template/AIbrain_TeamName.py). Both start with random parameters. Training creates your first weights file. The game interface is in Czech.

**Lecture slides** · The `PPT/` folder contains three PDFs in Czech. Start with [Evolutionary training](PPT/01_Evolucni_trenink.pdf), then explore [How to design a driving algorithm](PPT/02_Metody_rizeni.pdf). Follow [Your own AI Cart agent](PPT/03_Pruvodce_AI_Cart.pdf) as you work on the project.

## Installation

Clone [AI_Cart_engine_PUBLIC](https://github.com/karelsafr/AI_Cart_engine_PUBLIC) for the game code and slides. Run these commands in a writable folder.

```bash
git clone https://github.com/karelsafr/AI_Cart_engine_PUBLIC
cd AI_Cart_engine_PUBLIC
```

If Git is unavailable, extract the student ZIP and open a terminal in the folder containing `main.py`.

We recommend Python 3.12. On macOS and Linux, check the version with `python3 --version`. If you have multiple versions, you can use `python3.12` when creating the virtual environment.

For AI Cart we recommend **`pygame-ce`** ([Pygame Community Edition](https://pyga.me/docs/index.html)). The game uses its support for copying and pasting text. Keep writing `import pygame` in Python. The original `pygame` package uses the same module name, so install only one of the two packages per environment.

**Already using the original `pygame` in `.venv`?** To try the new installation, replace `.venv` in every command with a fresh name such as `.venv-ce`. This leaves your existing environment intact.

**First run on macOS or Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pygame-ce numpy
.venv/bin/python main.py
```

**First run on Windows in PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame-ce numpy
.\.venv\Scripts\python.exe main.py
```

**For later sessions**, reopen a terminal in the folder containing `main.py`. Your environment and packages are already installed. Use the command for your system.

| Task | macOS and Linux | Windows in PowerShell |
|---|---|---|
| Run the game | `.venv/bin/python main.py` | `.\.venv\Scripts\python.exe main.py` |
| Check the installed version | `.venv/bin/python -m pip show pygame-ce` | `.\.venv\Scripts\python.exe -m pip show pygame-ce` |
| Add training plots | `.venv/bin/python -m pip install matplotlib` | `.\.venv\Scripts\python.exe -m pip install matplotlib` |

Plots are optional. The game and CSV logging work without Matplotlib. For a first check, select **Hraj** (Play) on `DefaultRace`. Use the up arrow to accelerate, **R** to restart after a crash and **Esc** to return to the menu.

**Copying and pasting** · Click a text or number field. Use **Ctrl+A** to select all, **Ctrl+C** to copy the selection and **Ctrl+V** to paste. On a Mac, use **⌘A**, **⌘C** and **⌘V**. [How to copy a model filename](STUDENT_GUIDE.en.md#copying-and-pasting-text)

## First training run and weight check

1. Keep **Agent** set to `AIbrain_linear` and **Mapa** (map) to `DefaultRace`. Open **Trénuj** (Train).
2. Enter `moje_vahy` in **Uložit jako** (Save as). Leave the other fields blank. Press **START** and wait for generation three to finish. The game automatically saves the winner of the final generation to `students/saves/moje_vahy.npz`. If that file already existed, use the actual new filename below.
3. Press **Esc** and open **Benchmark**. Clear **Soupiska** (roster) completely, including `trida`. Enter `AIbrain_linear:moje_vahy.npz` in **Ručně** (manual). Select **KONTROLA** (check), then **START**. Your car may still crash after a short training run.

A green car is moving or has stopped briefly. After one simulated second at rest it turns orange and can still move off. Red indicates a crash. Grey indicates leaving the map or crossing the gate the wrong way. After a valid lap the car continues through the green arrows into the next lap. Change [training speed](STUDENT_GUIDE.en.md#training-speed) during a run with **0.5×**, **1×**, **2×**, **4×** or **MAX**.

Use **Mapa** to create a track and save it under a new name. In the main menu enter its name without `.csv` in the **Mapa** field. See the [student guide](STUDENT_GUIDE.en.md) for map editing instructions.

## Building and submitting your agent

Copy `Brain_template/AIbrain_TeamName.py` to `students/agents/MujMozek.py`. Replace every occurrence of `AIbrain_TeamName` in the copy with `MujMozek`. The filename stem must match the class name exactly, including case. Restart the game and enter the new name in **Agent**. The [agent interface](AGENT_INTERFACE.en.md) covers sensors, actions, scoring and storing your own parameters.

By **16:30**, each team must [submit one tested pair](STUDENT_GUIDE.en.md#how-to-submit-the-two-files) to [AI_Cart_Submissions](https://github.com/karelsafr/AI_Cart_Submissions). Include one `.py` file and its matching `.npz` file. For example, team Novak submits `MujMozek.py` and `pokus_07.npz`. Choose any suitable NPZ filename. Test the exact pair in Benchmark with `MujMozek:pokus_07.npz` before submitting it. Another model with matching shapes may also pass the check.

## Class race

For the race, the instructor copies each team's two files from GitHub to [its own local folder](students/submissions/README.md#english) under `students/submissions/`. **TŘÍDA** (class) starts empty.

```text
students/submissions/
  Novak/
    MujMozek.py
    pokus_07.npz
  Svoboda/
    Auto.py
    vitez.npz
```

- Select **Benchmark → TŘÍDA → KONTROLA → START** for a class race. Find your team's number before the start. All car numbers stay visible until the results appear, even for stopped cars. **PgUp / PgDn** and the scroll wheel change only the team list on the right. The CSV records each starting number as `benchmark_order` and finishing place as `rank`.
- **Souboj** (Duel) compares two cars. Select a roster in Benchmark, return with **Esc** and use the arrows in Souboj to choose two teams. Press **LOAD MAP → START DUEL**. See [custom rosters and duels](students/README.en.md#custom-rosters-and-duels) for manual selection.

## Rules and results

On `DefaultRace` the cars start towards the left. **OKRUH** requires all 47 tiles in the correct order and direction, including the finish. Toggle to **POLÍČKO** for an exercise where just reaching a given tile is enough. Rows and columns start at zero. The default start is (8, 4) and finish (8, 5). A duel measures crossing the green line after visiting all tiles, so times can differ slightly.

Cars share a starting position and heading, without blocking one another. The simulation uses steps of 1/45 s and accepts a finish exactly at the limit. Memory and learning within a run are allowed. Each new run starts from the submitted files. The seed initializes `random` and the standard `numpy.random` generator. Students can use other random sources. For multiple runs, announce the number of races and scoring method up front. Each run produces a separate CSV.

| Status | Meaning |
|---|---|
| `FINISHED` | Valid finish. Equal times share a rank, for example 1, 1, 3. |
| `CRASH` / `OUT` | Collision or leaving the map. |
| `TIMEOUT` | Race time limit reached. |
| `DNS` | Instructor confirmed that the team would not start. |
| `ERROR` | Agent failure or response timeout. |
| `STOP` | Manual interruption while the car was running. |

The CSV in `students/results/` includes times, progress, team, run ID, race settings and available SHA-256 digests of the track and both files. Only finishers receive a `rank`. Distance is a diagnostic. When the filename exists, a numeric suffix protects the original. If writing fails, keep the application open, correct permissions or the name and press **ULOŽIT ZNOVU**. Unsaved results are lost on application exit.

The `source` column identifies local agents with weights in `students/saves/` (`local`) and submissions from team folders (`submissions`).

**Checking the results.** Each entry gets one row, including skipped teams. A valid finish has `status = FINISHED`, matching `checkpoints` and `checkpoints_required`, and a `finish_time_s` within the limit. Rank equals one plus the number of faster cars. Two first places are followed by third place. All other statuses have blank finish times and ranks. The distance in `distance_tiles` includes turns and backtracking. The checkpoint count is tracked separately. The `py_sha256` and `npz_sha256` hashes identify the contents of the checked files.

### What the checks cover

The check imports and constructs each agent, loads its NPZ and runs three test steps in a separate process. Each car gets a fresh process for the race. Preparation allows 15 seconds per process, with a one-second response deadline during a race. Exceptions and endless loops in one car do not terminate the other cars. Each `set_parameters` must validate its own values and shapes. The check cannot detect a controller that silently ignores its weights.

**Classroom setup.** Student Python files contain executable code. Racing uses temporary copies, limits file operations in Python and separates processes. These measures cannot guarantee containment of malicious code. Use a dedicated, restricted environment without personal data for untrusted submissions. **Trénuj** imports the selected local training class directly into the game.
