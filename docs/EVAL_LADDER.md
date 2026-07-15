# DRAFT — Eval ladder design for your review

## Purpose

`eval/ladder.py` provides a minimal interface to compare a **candidate policy** against **baselines** on the same combat distribution.

## API sketch

```python
from eval.ladder import EvalLadder, evaluate_policy
from eval.baselines import simple_heuristic_policy

ladder = EvalLadder()
ladder.add_baseline("random", random_policy)
ladder.add_baseline("heuristic", simple_heuristic_policy)

results = ladder.run(my_policy, candidate_name="ppo_v3", episodes=500, seed=0)
```

Each `EvalResult` currently reports:
- `win_rate`
- `avg_hp_retained` (wins only)
- `episodes`

## Proposed baselines (you choose roster)

| Name | Status | Description |
|------|--------|-------------|
| `random` | ✅ wired in play/random_baseline.py | Uniform over legal actions |
| `heuristic` | 🚧 stub in eval/baselines.py | First legal card, else end turn |
| `checkpoint` | ❌ not implemented | Load saved policy weights |
| `expert` | ❌ not implemented | sts_lightspeed ScumSearchAgent (future) |

## Proposed metrics (you choose final set)

**Combat-scoped (Phase 0):**
- Win rate
- Avg HP retained on wins
- Avg turns to win/loss

**Future full-run metrics (Phase 2+):**
- Floor reached, gold, deck quality, Ascension level

## Open decisions

1. Fixed encounter per eval vs sampled Act 1 pool?
2. How many episodes for “official” eval (100? 1000?)?
3. Report confidence intervals (bootstrap)?
4. Should heuristic baseline be smarter (e.g. target lowest HP enemy)?
5. Checkpoint baseline interface: path-based loader in `eval/checkpoints.py`?

**Please sign off on metrics + baseline roster before Phase 1.**
