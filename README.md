# Slay the Spire RL — Phase 0

Combat-scoped reinforcement learning scaffolding for [Slay the Spire](https://www.megacrit.com/), built on [gamerpuppy/sts_lightspeed](https://github.com/gamerpuppy/sts_lightspeed). Phase 0 covers a resettable combat environment, action masking, clone/restore, tests, and a random-policy baseline. **No RL algorithms or neural networks yet.**

## Prerequisites

- macOS or Linux (tested on macOS arm64)
- Python 3.9+
- C++17 compiler (Apple Clang or GCC)
- CMake 3.19+ (`brew install cmake`)
- Git

## Setup

### 1. Clone and install Python deps

```bash
git clone <your-repo-url> slay-the-spire-rl
cd slay-the-spire-rl
git submodule update --init --recursive
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Set `PYTHONPATH` when running scripts (or rely on `env/sts_loader.py` auto-discovery):

```bash
export PYTHONPATH=$PWD/third_party/sts_lightspeed/build:$PWD
```

### 2. Build sts_lightspeed (with combat bindings)

The upstream Python module exposes `GameContext` but **not** `BattleContext`. This repo adds minimal pybind11 combat bindings at build time:

```bash
./scripts/build_sts_lightspeed.sh
```

This will:
1. Init `third_party/sts_lightspeed` submodules (`json`, `pybind11`)
2. Copy `third_party/rl_combat_bindings.cpp` into the build
3. Produce `third_party/sts_lightspeed/build/slaythespire*.so`

Verify:

```bash
export PYTHONPATH=$PWD/third_party/sts_lightspeed/build
python3 -c "import slaythespire; print(slaythespire.BattleContext)"
```

The Python loader (`env/sts_loader.py`) auto-detects that build directory. Override with:

```bash
export STS_LIGHTSPEED_BUILD=/path/to/sts_lightspeed/build
```

### Build troubleshooting

| Issue | Fix |
|-------|-----|
| `cmake not found` | `brew install cmake` |
| `Could NOT find PythonInterp` | Pass `-DPYTHON_EXECUTABLE=$(which python3)` (handled by build script) |
| CMake json policy error | Build script passes `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` |
| `small-test` target fails | Safe to ignore — only `slaythespire` module is required |
| Windows | Upstream targets MinGW/MSYS2; native Windows build not tested here |

## Project layout

```
env/          CombatEnv wrapper, actions, encoding, sts loader
models/       (Phase 1+) neural networks
algos/        (Phase 1+) PPO, MCTS
imitation/    (future)
train/        Config + logging skeleton
eval/         Eval ladder interface + baseline stubs
play/         Random baseline runner
configs/      YAML configs
tests/        Unit tests
docs/         DRAFT schemas for your review
third_party/  sts_lightspeed submodule + RL combat bindings
```

## Usage

### Run tests

```bash
pytest -q
```

### Random baseline

```bash
python play/random_baseline.py --config configs/combat_random.yaml
```

Logs to TensorBoard (`runs/random_baseline`) or falls back to `metrics.jsonl`.

### CombatEnv API

```python
from env import CombatEnv
from env.actions import EnvAction, ActionKind

env = CombatEnv(seed=0, encounter="CULTIST")
obs = env.reset()

legal = env.legal_actions()
mask = env.legal_action_mask()

clone = env.clone()
result = env.step(legal[0])

obs_dict = env.encode_state().to_dict()
```

## Scope (Phase 0)

- **Character:** Ironclad
- **Encounters:** Act 1 regular + elite pool (see `configs/combat_random.yaml`)
- **Deck:** Starter deck from `GameContext` (5 Strikes, 4 Defends, Bash + Burning Blood)
- **Ascension:** 0

## Decisions flagged for your review

See these docs before Phase 1:

1. **Feature schema (DRAFT):** [`docs/FEATURE_SCHEMA.md`](docs/FEATURE_SCHEMA.md) — observation fields, flat vector layout, action space indexing
2. **Test invariants (DRAFT):** additional proposed tests listed in `docs/FEATURE_SCHEMA.md`
3. **Eval ladder (DRAFT):** [`docs/EVAL_LADDER.md`](docs/EVAL_LADDER.md) — baselines, metrics, episode counts

## Notes on sts_lightspeed bindings

Stock upstream bindings cover full-run `GameContext`, cards, relics, and MCTS `Agent`. Combat stepping requires the added bindings in `third_party/rl_combat_bindings.cpp`:

- `BattleContext` — init, clone, restore, state getters
- `CombatAction` — play card / potion / end turn / card select
- `enumerate_legal_actions()` — validated action enumeration
- `create_combat_game_context()` — Ironclad setup for single fights

If you prefer upstream-only bindings, options are: (a) contribute combat bindings upstream, (b) fork sts_lightspeed, or (c) subprocess to the C++ `test` binary (not implemented here).

## AI assistance disclaimer

This is a personal learning / portfolio project. **Phase 0 scaffolding was built with AI coding assistance (Cursor)** — I directed the goals, reviewed the design, and validated outputs, but did not hand-write every line of the initial boilerplate.

**What AI helped scaffold (Phase 0):**
- Repo layout, `CombatEnv` wrapper, action masking, state encoding drafts
- Minimal C++ pybind11 combat bindings layered on sts_lightspeed
- Unit tests, random baseline runner, config/logging skeleton, eval ladder stubs
- README and draft docs (`docs/FEATURE_SCHEMA.md`, `docs/EVAL_LADDER.md`)

**What I am writing myself (Phase 1+):**
- RL algorithms (PPO, MCTS) and neural network code in `algos/` and `models/`
- Training loops, experiment design, and eval methodology beyond the skeleton
- Final decisions on observation schema, action space, and baselines (flagged as DRAFT in docs)

**Third-party (not AI-generated):**
- [sts_lightspeed](https://github.com/gamerpuppy/sts_lightspeed) — C++ Slay the Spire simulator used as the training environment

If you spot an issue or have questions about what was AI-assisted vs authored manually, open an issue or reach out.

## License

MIT (project). sts_lightspeed is MIT — see `third_party/sts_lightspeed/LICENSE.md`.
