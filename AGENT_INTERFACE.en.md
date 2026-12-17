# Connecting your own controller to AI Cart

[Česká verze](AGENT_INTERFACE.md) · [Student guide](STUDENT_GUIDE.en.md)

**Submit two files.** Your `.py` file contains the controller. Your `.npz` file contains the parameters you want to race with. You can use driving rules, a neural network, or both. You choose the mutation algorithm, training score and parameter names.

## Names and locations

In **TŘÍDA** (`trida`), the game pairs files by extension within `students/submissions/<team>/`. You can choose the team name, class name and model filename independently. See the [sample submission](STUDENT_GUIDE.en.md#how-to-submit-the-two-files).

| Component | Example for local training | Rule |
|---|---|---|
| Source code | `students/agents/MujMozek.py` | The file stem must match the class name, including case. |
| Class | `class MujMozek` | Enter `MujMozek` without the extension in the menu. The class must support `MujMozek()`. |
| Parameters | `students/saves/pokus_07.npz` | Choose your own filename. Check that the selected class can load it. |

The `AIbrain_` prefix is optional. Use a valid Python identifier for the class name. The registry skips `__init__.py`. Training searches `students/agents/` before `Brain_template/`. If both folders contain a file with the same name, Benchmark rejects the local pair. Give your copy of the template a new filename and matching class name. Restart the game after changing the source code.

The [AIbrain_TeamName template](Brain_template/AIbrain_TeamName.py) shows the required methods. [AIbrain_linear](students/agents/AIbrain_linear.py) is the first project in `students/agents/`. Each agent checks its own parameters on load. You choose the names and shapes for your own agent.

| Supplied agent | What it expects in its NPZ file |
|---|---|
| `AIbrain_TeamName` | Two arrays, `w1` and `w2`, each containing four finite numbers. `NAME` is optional. |
| `AIbrain_linear` | A weight matrix `W` with four rows and at least one column, four biases `b` and a label `NAME`. The default matrix has nine columns for the nine sensors. |

Both supplied controllers start with random parameters. Saving a training result creates your first NPZ. Train your own controller to obtain its own set of parameters.

Provide a readable `NAME` and a finite numeric `score` on each instance. Inheritance and type annotations are optional. Classes using `__slots__` are supported. See [AgentProtocol](core/protocols.py) for the signatures of the eight methods.

## One simulation step

The game calls the following methods on every step for each active car, even if it is stationary. A step lasts 1/45 of a simulated second. The last step may be shorter to match the time limit. The agent interface and NPZ format are the same at all [training speeds](STUDENT_GUIDE.en.md#training-speed).

1. **`passcardata(x, y, speed)`** receives the car's position and speed before it moves. The position is the centre of the car in pixels. Speed is in pixels per simulated second. The origin is at the top left. You may use or ignore these inputs.
2. **`decide(data)`** receives nine distances to obstacles, measured in tiles. The angles relative to the direction of travel are `[-90, -45, -20, -5, 0, 5, 20, 45, 90]` degrees. `data[0]` points right, `data[4]` straight ahead and `data[8]` left. The first decision receives nine initial zeros. These tell you nothing about nearby walls. Subsequent readings come from the position reached in the previous step. They may repeat as the car starts moving because sensors measure in whole pixels. Return a sequence whose first four entries are finite real numbers in the order **accelerate, brake, left, right**. The game activates each action above `0.5`. For example, `[1.2, 0, -1, 0.8]` accelerates and turns right. The game ignores extra entries.
3. After moving the car and measuring the rays, the game calls **`calculate_score(distance, time, no)`**. Distance is the total number of tiles travelled. Time is in simulated seconds since the start. You can ignore the auxiliary argument `no`. Set `self.score`. Higher scores are better when selecting parents.

**Acceleration** can be estimated from the second step onwards as `(speed - previous_speed) * 45` in px/s². Keep the previous speed for this purpose. The interval between displayed frames varies with training speed.

The required method **`getscore()`** returns the current `self.score`. For parent selection, the game reads the `score` attribute directly. The competition uses common track rules and times measured by the game. It does not compare the training scores of different teams.

## What the next generation inherits

| Method | Responsibility |
|---|---|
| `mutate()` | Change the offspring's parameters and prepare the updated values for saving. |
| `store()` | Prepare parameters in memory. Call this method in your own code as needed. The game calls `get_parameters()` to obtain the values to save. |
| `get_parameters()` | Return an up-to-date dictionary containing everything the next generation should inherit. |
| `set_parameters(parameters)` | Check and restore the parameters on a new instance. Raise an informative exception if the data is incompatible. |

**Each car in a new generation gets a fresh instance.** The game turns each parent's dictionary into an NPZ archive in memory and loads it separately for each new controller. It also calls `mutate()` on offspring. Include any mutation settings that should be inherited. Usually you would reset lap counts, past steering decisions or speed history in the constructor.

The defaults are 10 cars, 3 generations including the initial population, 3 parents and 5 simulated seconds per generation. Each transition produces 3 copies of the parents and 7 mutated offspring. LOAD gives the first car the saved parameters and the other cars mutated copies.

## The NPZ format

Choose your own string keys and use values supported by `numpy.savez`, such as numbers, strings or numeric arrays. Avoid `file` and `allow_pickle` as keys because they have special meanings in this function. Each value must load with `allow_pickle=False`. Avoid nested dictionaries and arrays of type `object`. Whether to save the `NAME` label depends on your `set_parameters` method. The supplied `AIbrain_linear` requires it. The `AIbrain_TeamName` template treats it as optional.

- The default `PARAMETER_FORMAT = "npz"` passes a real `numpy.lib.npyio.NpzFile` to `set_parameters`. The archive closes when the method returns. Copy the values you need.
- For a dictionary, set `PARAMETER_FORMAT = "dict"` on your class. Values loaded from a file may include zero-dimensional NumPy arrays. Use `.item()` to retrieve a scalar.
- The same format applies to LOAD, inheritance and racing. Raise an exception such as `ValueError` on invalid data. Returning `None` indicates success. Returning `False` explicitly rejects the data. Never substitute random weights for an incompatible save.

**Verifying restored weights.** The game rejects duplicate keys, ambiguous pairs such as `k` and `k.npy`, and the reserved names `file` and `allow_pickle` on save. Signal a failure by raising an exception or returning `False`, including `np.bool_(False)`. Training checks the NPZ contents on a trial car and loads the same bytes separately into each new instance. Racing checks the Python and NPZ hashes after review. If either file changes, repeat **KONTROLA**.

Restore the weights into a new instance. Supply the same sequence of positions, speeds and sensor readings before and after restoring, then compare the outputs of `decide`. For a stochastic controller, use the same initial random state for the comparison. Change an important weight on a copy and find an input that should be affected. The game cannot tell whether two networks with similar keys use different activations or whether the controller uses every value.

**Training laps.** Lap counts are tracked per car. Crossing in the correct direction preserves `distance`, `time`, driving history and learned parameters. Your algorithm still controls the score. [Multiple-lap example](STUDENT_GUIDE.en.md#training-over-multiple-laps)

## Checking the linear controller’s format

Select `AIbrain_linear`, open **Trénuj**, enter `moje_vahy` in **Uložit jako** and press **START**. When training finishes, `students/saves/moje_vahy.npz` contains a `W` matrix of shape `(4, 9)`, a `b` vector of shape `(4,)` and the `NAME` label. In `decide`, each matrix row corresponds to one command. For nine sensor readings `x`, the output is `W @ x + b`.

Open **Benchmark**, clear **Soupiska**, enter `AIbrain_linear:moje_vahy.npz` in **Ručně** and press **KONTROLA → START**. For your own class and its saved parameters, use a pair such as `MujMozek:pokus_07.npz`. Always use the actual saved filename.

## Before submission

1. Choose the parameters to submit. **SAVE** saves the best car in the current generation. **SAVE BEST** saves the record from completed generations. Automatic saving selects the winner of the final generation. Look in `students/saves/`.
2. Restart the game. Select your class, enter the exact model name in `load_from` and press **LOAD**. Check both driving and the transition to the next generation. If loading fails, check the source and parameters together.
3. Submit your own `.py` and the verified `.npz`. The instructor identifies teams by their `students/submissions/<team>/` folder or the roster. `NAME` is a display label only.

## What a racing controller can access

Before the race, the game checks the import, instance creation, model loading and three trial steps. The actual race starts a new process from the original files. You can keep state during a single run. Each new run begins with the submitted parameters.

The process can access your two files, `constants.py`, `core.parameters` and installed libraries. File access is limited and writing files is disabled. Put all your own code in one module. Avoid imports from game scenes, network calls and interactive input. Check any extra dependencies with the instructor beforehand. Errors or slow responses may end your car's run.
