# Tactical Route Harness

Tactical Route Harness is a deterministic Python/Pygame autonomous planning simulator that generates, navigates, and evaluates tactical environments from bounded natural-language prompts.

The system supports six deterministic environment families—Warehouse, Office, Laboratory, Research Facility, Training Facility, and Bunker—while preserving identical planning logic, reproducible generation, and deterministic evaluation.

Each validated scene presents a meaningful tradeoff between a short exposed route and a longer safer route, requires collecting a keycard before extraction, and can be solved by three inspectable planning strategies. The same simulation runs graphically, headlessly, or across reproducible multi-seed batch evaluations with CSV and JSON exports.

No network connection, API key, hosted model, or hidden randomness is required.

## Demo

Run these commands from the repository root after completing [Installation](#installation).

```powershell
python main.py --agent tactical --prompt "Generate a compact warehouse with a dangerous shortcut" --seed 42
```

Opens the strongest graphical demo: a prompt-configured map, guard vision, replay path, objective state, route scores, and a concise tactical explanation.

```powershell
python main.py --headless --agent tactical --seed 42
```

Runs the same deterministic planning and simulation stack without initializing Pygame, then prints the selected route, measured tradeoff, terminal state, and reward.

```powershell
python main.py --batch --seeds 25 --prompt-set standard --output results/evaluation
```

Evaluates all three agents over seeds `0` through `24` for five prompt families (375 isolated runs), prints an aggregate comparison, and writes `results/evaluation.csv` and `results/evaluation.json`.

## Key Features

- Deterministic semantic-graph and tile-map generation with bounded validation retries.
- Local natural-language prompt compilation into a typed `SceneConfig`.
- Two internally disjoint tactical branches: short/exposed and long/safer.
- Static guard vision with direction, range, and wall occlusion.
- Keycard collection and a locked extraction objective.
- Three strategies: shortest-path, risk-aware, and explicitly scored tactical.
- Structured route assessments and concise fact-derived tactical explanations.
- Pygame replay with prompt metadata, vision overlay, objective state, and controls.
- Display-independent headless simulation.
- Deterministic multi-seed and multi-prompt batch evaluation.
- Stable per-run CSV and structured JSON exports.
- Failure isolation: one failed experiment does not abort the batch.
- Automated coverage for generation, perception, planning, simulation, prompting, tactical reasoning, evaluation, and exports.


## Architecture

```mermaid
flowchart LR
    A["CLI: prompt, seed, agent"] --> B{"Single run or batch"}
    B -->|"one specification"| C["Local prompt compiler"]
    B -->|"prompt x seed x agent"| D["Batch evaluator"]
    D --> C
    C --> E["Validated SceneConfig"]
    E --> F["Semantic graph + prefab composer"]
    F --> G["Scene validator"]
    G --> H["Immutable TacticalScene"]

    H --> I["Shortest-path agent"]
    H --> J["Risk-aware agent"]
    H --> K["Tactical agent"]
    I --> L["SimulationEngine"]
    J --> L
    K --> L

    L --> M["RunResult"]
    M --> N["Headless summary"]
    M --> O["Replay frames + Pygame"]
    M --> P["Aggregate metrics"]
    P --> Q["CSV + JSON exports"]
```

The generated `TacticalScene` is the source of truth. Planning and simulation do not depend on Pygame, and the renderer never decides movement, detection, rewards, or success.

| Component | Responsibility |
| --- | --- |
| `src/prompting` | Compiles supported prompt concepts, defaults, warnings, and seed precedence. |
| `src/config.py` | Validates all bounded scene-generation inputs. |
| `src/generation` | Builds the semantic two-branch graph, composes tiles, validates invariants, and retries deterministically. |
| `src/perception` | Computes guard field of view and wall-blocked line of sight. |
| `src/planning` | Supplies deterministic four-direction A* and risk cost functions. |
| `src/agents` | Plans complete keycard-to-extraction routes with three strategies. |
| `src/simulation` | Executes movement and objective rules and produces typed results/replay frames. |
| `src/evaluation` | Expands batches, isolates failures, aggregates metrics, formats tables, and exports results. |
| `src/rendering` | Draws the already-computed scene, replay, prompt metadata, and tactical explanation. |

## Scene and Objective

Every accepted scene guarantees:

- exactly one spawn, keycard, locked extraction, and static guard;
- one fork and merge connected by two internally disjoint branches;
- a short branch that is measurably threatened by guard vision;
- a longer branch with lower measured visibility exposure;
- a keycard on the long branch;
- a valid spawn-to-keycard-to-extraction solution.

All agents must collect the keycard before entering extraction. Movement is four-directional, guards are impassable, and walking into a wall or a locked extraction door cannot complete the objective.

Rewards are explicit: `+100` for extraction, `+15` for the keycard, `-40` for detection, `-1` per step, `-100` for mission failure, `-10` per locked-door attempt, and an additional `-20` for exceeding the step budget.

## Agent Strategies

### Shortest-path agent

`shortest` uses uniform-cost A* and optimizes movement distance. It deliberately ignores visibility risk, making it a useful efficiency baseline. On seed 42 it takes 30 steps, is detected, and earns 45 reward.

### Risk-aware agent

`risk` uses risk-weighted A*: visible tiles receive a large cost and proximity to the guard receives a smaller cost. It can accept a longer path to reduce exposure. On seed 42 it takes 40 steps, avoids detection, and earns 75 reward.

### Tactical agent

`tactical` constructs and independently assesses two complete objective routes. Its typed assessments include path length, exposed tiles, exposure ratio, cumulative risk, closest guard distance, keycard complexity, estimated penalty/success, strengths, weaknesses, and final score.

The lower score wins:

```text
score =
    0.50 * normalized path length
  + 0.28 * exposure ratio
  + 0.15 * normalized cumulative risk
  + 0.05 * guard proximity penalty
  + 0.02 * keycard detour penalty
```

Weights are centralized in `TacticalWeights`. Cumulative risk is exposed-tile count multiplied by configured route risk. Exact score ties select the short route deterministically. The explanation is assembled from the measured route facts and confidence margin; it is not hidden chain-of-thought or free-form model output.

## Prompt System

Prompt interpretation is intentionally local, bounded, and inspectable. Matching is case-insensitive and recognizes:

| Concept | Supported terms |
| --- | --- |
| Map size | `compact`, `small`, `medium`, `large` |
| Theme | `warehouse`, `laboratory`, `lab`, `bunker`, `office`, `training facility`, `research facility` |
| Difficulty | `easy`, `moderate`, `difficult`, `hard` |
| Exposed shortcut | `dangerous shortcut`, `heavily guarded shortcut`, `highly exposed`, `exposed shortcut`, `risky short route` |
| Safer branch | `safer keycard route`, `safer route`, `protected route`, `long safe route`, `cautious route` |
| Seed | `seed 42`, `with seed 7`, `using seed 18`, and equivalent separators |

Missing or unrecognized concepts produce warnings and safe defaults: medium training facility, moderate difficulty, and seed 42. An explicit `--seed` always overrides a seed embedded in the prompt, and the headless summary reports that override.

This is a deterministic scene compiler, not a general natural-language model.

## Determinism

The reproducibility contract is:

1. The same prompt and effective seed compile to the same `SceneConfig`.
2. The same configuration produces the same accepted tile map, entities, and guard state.
3. The same scene and agent produce the same route decision, trajectory, objective outcome, and reward.
4. The same batch arguments produce the same ordered raw records, aggregates, CSV, and JSON.

Generation retries use a deterministic derived seed. A* neighbor order and tactical tie-breaking are fixed. Batch exports contain no timestamps, and no API call contributes nondeterministic data. Wall-clock execution timing exists only as single-run telemetry and is not part of deterministic batch records.

## Installation

Python 3.11 or newer is recommended; validation was performed with Python 3.13.12. Runtime and test dependencies are pinned in `requirements.txt`.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

All commands below assume the virtual environment is active and the current directory is the repository root (the directory containing `main.py`).

## Usage

### Graphical single run

```powershell
python main.py
python main.py --agent shortest --seed 42
python main.py --agent risk --seed 42
python main.py --agent tactical --seed 42
python main.py --agent tactical --prompt "Generate a compact warehouse with a dangerous shortcut" --seed 42
```

The default agent is `risk` and the default seed is `42`.

Replay controls:

| Key | Action |
| --- | --- |
| `Space` | Play or pause. |
| `Right Arrow` / `N` | Advance one replay step. |
| `R` | Regenerate with the next seed. |
| `1`, `2`, `3` | Select shortest, risk-aware, or tactical. |
| `Tab` | Cycle agents. |
| `Enter` | Rerun the selected agent. |
| `H` | Toggle help. |
| `Escape` | Close the application. |

### Headless single run

```powershell
python main.py --headless --agent shortest --seed 42
python main.py --headless --agent risk --seed 42
python main.py --headless --agent tactical --seed 42
python main.py --headless --agent tactical --prompt "Generate a compact warehouse with a dangerous shortcut and a safer keycard route" --seed 42
```

Headless mode uses the same generator, planners, and simulation rules as graphical mode; it only skips display initialization.

### Batch evaluation

```powershell
python main.py --batch --seeds 25
python main.py --batch --seeds 50 --agents shortest risk tactical
python main.py --batch --seeds 25 --prompt "Generate a compact warehouse with a dangerous shortcut"
python main.py --batch --seeds 5 --prompt-set standard
python main.py --batch --seeds 5 --prompt-set standard --output results/evaluation
```

Use `python main.py --help` for the complete CLI. Batch mode is always headless. `--seed`/`--agent` are single-run options; `--seeds`/`--agents` are their batch counterparts, and invalid combinations fail with a clear parser error.

## Batch Evaluation Methodology

`--seeds N` evaluates seeds `0` through `N-1`. With no `--agents`, the order is `shortest`, `risk`, `tactical`. A supplied `--prompt` is compiled separately for every seed; `--prompt-set standard` expands to five centralized prompt families. Each prompt/seed/agent combination receives a fresh scene and planner instance.

Each experiment records configuration metadata, outcome, detection, steps, reward, terminal reason, path/exposure metrics, route classification, prompt warnings, and any exception. Tactical score fields are populated only for `tactical`; they are empty in CSV and `null` in JSON for other agents.

Metrics use explicit denominators:

- **Success rate:** successful missions / all scheduled runs, including execution exceptions.
- **Detection rate:** detected runs / completed executions.
- **Short/long selection rate:** selections / completed executions with a classified route.
- **Averages and reward range:** completed executions with an applicable non-null value.
- **Execution failures:** exceptions caught at the individual-run boundary.

An execution exception records its seed, prompt, agent, exception type, and message; subsequent combinations still run. Terminal tables round only for readability. Raw CSV/JSON floating-point values retain useful precision.

`--output PATH` creates `PATH.csv` and `PATH.json`. CSV contains one stable row per run. JSON contains the configuration summary, totals, raw runs, agent aggregates, and prompt aggregates. Parent directories are created automatically.

The built-in standard prompt set covers:

1. Compact warehouse with a dangerous shortcut and safer keycard route.
2. Difficult bunker with a heavily guarded shortcut.
3. Easy office with a risky short route.
4. Large research facility with a protected route.
5. Medium laboratory.

### Example output

```text
Tactical Route Harness - Batch Evaluation
Agent       Runs   Success  Detected  Avg Steps  Avg Reward    Short     Long  Errors
-------------------------------------------------------------------------------------
shortest       5    100.0%    100.0%       30.0        45.0   100.0%     0.0%       0
risk           5    100.0%      0.0%       40.0        75.0     0.0%   100.0%       0
tactical       5    100.0%      0.0%       40.0        75.0     0.0%   100.0%       0

Seeds: 5
Prompts: 1
Agents: 3
Total runs: 15
Failed executions: 0
```

## Repository Structure

```text
.
|-- main.py                 # Stable CLI entry point
|-- requirements.txt        # Pinned runtime and test dependencies
|-- pytest.ini              # Test discovery and src import configuration
|-- src/
|   |-- agents/             # Shortest, risk-aware, and tactical planners
|   |-- evaluation/         # Batch runner, models, metrics, tables, exporters
|   |-- generation/         # Semantic graph, prefab composition, validation
|   |-- models/             # Immutable scene, entity, tactical, result types
|   |-- perception/         # Guard field of view and line of sight
|   |-- planning/           # A*, route analysis, risk costs
|   |-- prompting/          # Local prompt-to-SceneConfig compiler
|   |-- rendering/          # Pygame renderer, HUD, replay application
|   `-- simulation/         # Environment state, execution engine, replay frames
`-- tests/                  # Headless unit, integration, reliability, CLI tests
```

Generated batch files belong under `results/`, which is intentionally ignored by Git.

## Testing

Run the complete suite:

```powershell
python -m pytest -q
```

Run the explicit generation reliability gate:

```powershell
python -m pytest -q tests/test_reliability.py
```

The current verified suite contains **95 passing tests**. Coverage includes:

- the original 25-seed generation/validation reliability range;
- prompt compilation, defaults, seed precedence, determinism, and validated prompt scenes;
- tactical measurements, both route choices, deterministic ties, explanations, and successful simulation across representative seeds;
- batch determinism, aggregation denominators, route rates, failure isolation, prompt-set expansion, CLI behavior, and byte-deterministic exports;
- configuration, A*, vision direction/occlusion, locked objectives, rewards, replay state, and all three single-run modes.

Tests are headless and do not require an active display.

## Design Decisions

- **Controlled procedural generation over unrestricted random dungeons.** A semantic two-branch graph and bounded prefab composer make tactical invariants testable and reviewer-visible.
- **Local prompt compilation over mandatory APIs.** The demo works offline, has explicit fallback behavior, and is reproducible in CI.
- **Typed structured reasoning over hidden chain-of-thought.** Route metrics and decisions are serializable facts; the human explanation is derived from those facts.
- **Measured scoring over hard-coded route selection.** Central weights compare both complete routes, and tests demonstrate both long- and short-route outcomes.
- **Display-independent simulation.** Pygame visualizes results but does not own game rules, enabling fast headless testing and evaluation.
- **Sequential evaluation over premature parallelism.** The batch runner favors clear failure isolation, stable ordering, and deterministic exports at the current workload size.

## Limitations

- One static guard and one vision cone.
- A controlled two-route topology rather than arbitrary maps.
- Keyword-based prompt parsing rather than general language understanding.
- Plans are computed before execution; there is no dynamic replanning.
- No combat, weapons, health, sound, physics, or multiplayer.
- Batch evaluation is sequential and held in memory.
- Pygame visualization is functional and readable, not production-polished.

## Future Extensions

These are possible follow-on directions, not implemented features:

- an optional LLM-backed scene compiler behind the existing typed configuration boundary;
- moving or multiple guards;
- dynamic replanning as perception changes;
- richer validated environment templates;
- parallel evaluation while preserving ordered deterministic output;
- learned policies evaluated through the existing planner/simulation interface.

## Troubleshooting

### Virtual environment will not activate on Windows

PowerShell execution policy may block `Activate.ps1`. Temporarily allow scripts for the current shell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Alternatively, skip activation and invoke the environment directly:

```powershell
.\.venv\Scripts\python.exe main.py --help
```

### `ModuleNotFoundError: No module named 'src'`

Run commands from the repository root, not from inside `src/` or `tests/`:

```powershell
cd path\to\tactical-route-harness
python main.py --help
python -m pytest -q
```

`src` is a package and `pytest.ini` adds the repository root to pytest's import path.

### Pygame or another dependency is missing

Confirm the intended environment is active, then reinstall the pinned dependencies:

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

For servers or CI without a display, use `--headless` or `--batch`; neither mode initializes Pygame's window.

### The Pygame window appears paused or stays open

Replay completion pauses on the final frame by design. Press `Enter` to rerun, `R` for the next seed, or `Escape` to close normally. The operating-system close button is also supported.

### Batch exports are not where expected

`--output` accepts a path prefix, not a directory-only destination. For example, `--output results/evaluation` writes `results/evaluation.csv` and `results/evaluation.json`. The parent directory is created automatically.
