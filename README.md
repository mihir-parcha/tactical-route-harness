# Tactical Route Harness

Tactical Route Harness is a deterministic environment-generation and agent-evaluation harness. It builds a small tactical map with an explicit route-risk tradeoff, validates the map in code, runs an agent headlessly, and replays the completed trajectory in Pygame.

Checkpoint 2B is complete. A deterministic local parser converts bounded prompt concepts into `SceneConfig`, and a tactical agent compares both objective routes with explicit metrics and a documented score. No network or API key is needed. Batch evaluation is intentionally not implemented yet.

## What the scene guarantees

Every accepted scene contains:

- one spawn, fork, merge, locked extraction, keycard, and static guard;
- exactly two internally disjoint fork-to-merge branches;
- a short branch threatened by the guard's vision cone;
- a longer branch with lower measured visibility risk and the keycard;
- a valid spawn-to-keycard-to-extraction solution.

The generator starts with an explicit semantic graph rather than placing random walls and hoping two routes appear. A controlled prefab composer maps graph nodes onto rooms and orthogonal corridors. A structured validator rejects invalid scenes and retries with a derived deterministic seed up to a bounded attempt limit.

## Architecture

```text
Local prompt (optional)
    -> PromptCompilationResult
    -> validated SceneConfig
    -> semantic two-branch graph
    -> prefab tile composition
    -> ValidationReport
    -> tile-level A* planner
    -> deterministic SimulationEngine
    -> RunResult + RewardBreakdown
    -> headless summary or Pygame replay
```

Important modules:

- `src/config.py`: bounded, typed scene inputs.
- `src/prompting/`: offline keyword parsing, defaults, warnings, and seed precedence.
- `src/generation/`: semantic graph, prefabs, composition, retry loop, and validation.
- `src/perception/vision.py`: discrete forward cone with Bresenham wall occlusion.
- `src/planning/`: deterministic four-direction A* and risk costs.
- `src/agents/`: shortest-path, risk-aware, and explicitly scored tactical planners.
- `src/simulation/`: display-independent step rules, terminal conditions, rewards, and replay frames.
- `src/rendering/`: Pygame map, trajectory, entities, HUD, and controls.

The immutable generated scene is the source of truth. Pygame never decides movement, detection, success, or reward.

## Agents and outcomes

All agents first plan to the required keycard and then to extraction:

- `shortest` minimizes movement distance and ignores guard exposure. With seed 42 it takes the short route after collecting the card and is detected.
- `risk` adds large visible-tile and smaller guard-proximity costs. With seed 42 it stays on the longer branch and avoids detection.
- `tactical` independently assesses the complete short and long objective routes, selects the lower score, and reports the measured tradeoff. With seed 42 it selects the long route.

The tactical score is lower-is-better:

```text
0.50 * normalized path length
+ 0.28 * exposure ratio
+ 0.15 * normalized cumulative risk
+ 0.05 * guard proximity penalty
+ 0.02 * keycard-detour complexity
```

Cumulative risk is the exposed-tile count multiplied by the configured route risk. Exact score ties deterministically prefer the short route. The explanation is assembled from route length, exposure, cumulative risk, selected route, and confidence margin—not hidden reasoning.

Movement is four-directional. Guards are impassable, and the extraction door is impassable until the keycard is collected.

The reward breakdown is explicit: `+100` successful extraction, `+15` keycard, `-40` detection, `-1` per step, `-100` failure, `-10` per locked-door attempt, and an additional `-20` for exceeding the step budget.

## Setup on Windows

Python 3.13.12 and the pinned dependencies in `requirements.txt` were used for verification.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

Open the graphical replay:

```powershell
python main.py
python main.py --seed 42 --agent shortest
python main.py --seed 42 --agent risk
python main.py --seed 42 --agent tactical
python main.py --prompt "Generate a compact warehouse with a dangerous shortcut" --seed 42
```

Run without a display:

```powershell
python main.py --headless --agent shortest --seed 42
python main.py --headless --agent risk --seed 42
python main.py --headless --agent tactical --seed 42
python main.py --headless --agent tactical --prompt "Generate a compact warehouse with a dangerous shortcut" --seed 42
python main.py --headless --prompt "Create a difficult bunker with a heavily guarded shortcut" --seed 7
python main.py --headless --prompt "Create a medium laboratory with seed 18"
python main.py --help
```

Headless mode prints the objective outcome, steps, keycard/detection state, locked-door attempts, and total reward. It exits `0` on success, `1` on a completed run failure, and `2` on a handled configuration/generation/rendering error.

## Replay controls

- `Space`: play or pause
- `Right Arrow` or `N`: advance one step
- `R`: regenerate with the next seed
- `1`: shortest-path agent
- `2`: risk-aware agent
- `3`: tactical agent
- `Tab`: switch agent
- `Enter`: rerun the selected agent
- `H`: toggle help
- `Escape`: quit

## Tests

```powershell
python -m pytest -q
```

The suite is headless and covers prompt compilation and fallback behavior, configuration validation, deterministic generation, route structure, keycard reachability, guard cone direction and wall blocking, A*, locked doors, all three agent behaviors, tactical metrics and explanations, simulation failures, reward/JSON output, replay state, and 25 generated seeds.

## Limitations

- Prompt interpretation is intentionally keyword-based; unrecognized language uses documented safe defaults.
- Variation remains controlled through bounded sizes, route lengths, risks, vision ranges, theme orientation, and seeded guard placement rather than free-form dungeon generation.
- There is one static guard; there is no combat, patrol AI, sound, physics, or probabilistic stealth.
- Batch comparison output and optional external model providers are not implemented yet.

## Two-minute demo

1. Run `python main.py --headless --agent shortest --seed 42` and note 30 steps, detection, and reward 45.
2. Run `python main.py --headless --agent risk --seed 42` and note 40 steps, no detection, and reward 75.
3. Run `python main.py --seed 42 --agent risk` and point out the two branches, keycard, locked door, guard cone, planned path, and HUD.
4. Press `Tab` to replay the shortest baseline, then `R` to show deterministic seeded variation.
5. Run `python -m pytest -q` to show the reliability gate.
