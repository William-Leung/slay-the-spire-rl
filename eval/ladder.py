"""Policy interfaces and evaluation ladder skeleton.

>>> DRAFT DESIGN — metrics and baseline roster need your sign-off.
See docs/EVAL_LADDER.md
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Protocol

import numpy as np

from env.actions import EnvAction
from env.combat_env import CombatEnv
from env.encoding import CombatObservation


class Policy(Protocol):
    def __call__(self, obs: CombatObservation, legal_mask: np.ndarray) -> EnvAction: ...


@dataclass
class EvalResult:
    name: str
    win_rate: float
    avg_hp_retained: float
    episodes: int
    extra: dict = field(default_factory=dict)


def random_policy(_obs: CombatObservation, legal_mask: np.ndarray, rng: np.random.Generator) -> EnvAction:
    legal_indices = np.flatnonzero(legal_mask)
    if len(legal_indices) == 0:
        raise RuntimeError("No legal actions")
    from env.actions import EnvAction

    return EnvAction.from_index(int(rng.choice(legal_indices)))


def evaluate_policy(
    policy: Policy,
    *,
    episodes: int = 100,
    seed: int = 0,
    env_factory: Callable[[], CombatEnv] | None = None,
) -> EvalResult:
    rng = np.random.default_rng(seed)
    wins = 0
    hp_sum = 0.0

    for ep in range(episodes):
        env = env_factory() if env_factory else CombatEnv(seed=seed + ep)
        obs = env.reset()
        while True:
            mask = env.legal_action_mask()
            action = policy(obs, mask) if not hasattr(policy, "__self__") else policy(obs, mask, rng)  # type: ignore[misc]
            result = env.step(action)
            obs = result.observation
            if result.terminated:
                if result.reward > 0:
                    wins += 1
                    hp_sum += result.info.get("hp_retained", 0.0)
                break

    return EvalResult(
        name=getattr(policy, "__name__", "policy"),
        win_rate=wins / max(episodes, 1),
        avg_hp_retained=hp_sum / max(wins, 1),
        episodes=episodes,
    )


@dataclass
class EvalLadder:
    """Compare a candidate policy against named baselines."""

    baselines: dict[str, Policy] = field(default_factory=dict)

    def add_baseline(self, name: str, policy: Policy) -> None:
        self.baselines[name] = policy

    def run(
        self,
        candidate: Policy,
        *,
        candidate_name: str = "candidate",
        episodes: int = 100,
        seed: int = 0,
    ) -> dict[str, EvalResult]:
        results = {
            candidate_name: evaluate_policy(candidate, episodes=episodes, seed=seed),
        }
        for name, policy in self.baselines.items():
            results[name] = evaluate_policy(policy, episodes=episodes, seed=seed)
        return results
