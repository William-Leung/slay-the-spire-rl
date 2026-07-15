"""Single-combat Gym-like environment over sts_lightspeed."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Optional

import numpy as np

from env.actions import (
    ACTION_SPACE_SIZE,
    EnvAction,
    env_action_to_sts,
    legal_actions_to_mask,
    sts_action_to_env,
)
from env.encoding import CombatObservation, encode_state, flatten_observation
from env.sts_loader import import_sts


# Act 1 regular + elite encounters for Ironclad (Phase 0 scope).
ACT1_ENCOUNTERS = [
    "CULTIST",
    "JAW_WORM",
    "TWO_LOUSE",
    "SMALL_SLIMES",
    "BLUE_SLAVER",
    "GREMLIN_GANG",
    "LOOTER",
    "LARGE_SLIME",
    "LOTS_OF_SLIMES",
    "EXORDIUM_THUGS",
    "EXORDIUM_WILDLIFE",
    "RED_SLAVER",
    "THREE_LOUSE",
    "TWO_FUNGI_BEASTS",
    "GREMLIN_NOB",
    "LAGAVULIN",
    "THREE_SENTRIES",
]


@dataclass
class CombatStepResult:
    observation: CombatObservation
    reward: float
    terminated: bool
    truncated: bool
    info: dict[str, Any]


class CombatEnv:
    """Combat-scoped environment with exact clone/restore for search."""

    def __init__(
        self,
        *,
        seed: Optional[int] = None,
        encounter: Optional[str] = None,
        ascension: int = 0,
        player_hp: int = 80,
        player_max_hp: int = 80,
        floor_num: int = 1,
        encounter_pool: Optional[list[str]] = None,
    ) -> None:
        self.sts = import_sts()
        self.rng = random.Random(seed)
        self.base_seed = seed if seed is not None else self.rng.randrange(1 << 30)
        self.encounter_name = encounter
        self.ascension = ascension
        self.player_hp = player_hp
        self.player_max_hp = player_max_hp
        self.floor_num = floor_num
        self.encounter_pool = encounter_pool or ACT1_ENCOUNTERS

        self._game_context = None
        self._battle: Any = None
        self._starting_hp = player_hp

    @property
    def action_space_size(self) -> int:
        return ACTION_SPACE_SIZE

    def _resolve_encounter(self) -> Any:
        name = self.encounter_name or self.rng.choice(self.encounter_pool)
        if not hasattr(self.sts.MonsterEncounter, name):
            raise ValueError(f"Unknown encounter: {name}")
        return getattr(self.sts.MonsterEncounter, name)

    def _new_game_context(self, combat_seed: int):
        return self.sts.create_combat_game_context(
            self.sts.CharacterClass.IRONCLAD,
            combat_seed,
            self.ascension,
            self.floor_num,
            self.player_hp,
            self.player_max_hp,
        )

    def reset(self, *, seed: Optional[int] = None) -> CombatObservation:
        if seed is not None:
            self.base_seed = seed
            self.rng.seed(seed)

        combat_seed = self.base_seed + self.rng.randrange(1 << 20)
        self._game_context = self._new_game_context(combat_seed)
        self._starting_hp = self.player_hp

        self._battle = self.sts.BattleContext()
        self._battle.init(self._game_context, self._resolve_encounter())
        return encode_state(self._battle, self._game_context)

    def legal_actions(self) -> list[EnvAction]:
        raw = self.sts.enumerate_legal_actions(self._battle)
        return [sts_action_to_env(self.sts, action) for action in raw]

    def legal_action_mask(self) -> np.ndarray:
        return legal_actions_to_mask(self.legal_actions())

    def clone(self):
        """Return an independent env whose battle state matches this one."""
        cloned = CombatEnv(
            seed=self.base_seed,
            encounter=self.encounter_name,
            ascension=self.ascension,
            player_hp=self.player_hp,
            player_max_hp=self.player_max_hp,
            floor_num=self.floor_num,
            encounter_pool=list(self.encounter_pool),
        )
        cloned.sts = self.sts
        cloned._game_context = self._game_context
        cloned._battle = self._battle.clone()
        cloned._starting_hp = self._starting_hp
        return cloned

    def restore(self, snapshot) -> None:
        """Restore battle state from another env's clone snapshot."""
        if not isinstance(snapshot, CombatEnv):
            raise TypeError("restore expects a CombatEnv clone")
        self._battle.restore(snapshot._battle)
        self._game_context = snapshot._game_context
        self._starting_hp = snapshot._starting_hp

    def encode_state(self) -> CombatObservation:
        return encode_state(self._battle, self._game_context)

    def flatten_state(self) -> np.ndarray:
        return flatten_observation(self.encode_state())

    def _is_terminal(self) -> bool:
        return self._battle.outcome != self.sts.BattleOutcome.UNDECIDED

    def _resolve_pending(self, max_ticks: int = 256) -> None:
        """Advance EXECUTING_ACTIONS until player can act or combat ends."""
        for _ in range(max_ticks):
            if self._is_terminal():
                return
            if self._battle.input_state != self.sts.InputState.EXECUTING_ACTIONS:
                return
            self._battle.execute_actions()

    def step(self, action: EnvAction | int) -> CombatStepResult:
        if isinstance(action, int):
            action = EnvAction.from_index(action)

        legal = {a.to_index(): a for a in self.legal_actions()}
        idx = action.to_index()
        if idx not in legal:
            raise ValueError(f"Illegal action index {idx}: {action}")

        sts_action = env_action_to_sts(self.sts, action)
        sts_action.execute(self._battle)
        self._resolve_pending()

        terminated = self._is_terminal()
        reward = 0.0
        info: dict[str, Any] = {"outcome": int(self._battle.outcome)}

        if terminated:
            if self._battle.outcome == self.sts.BattleOutcome.PLAYER_VICTORY:
                reward = 1.0
                info["hp_retained"] = self._battle.player_hp / max(self._starting_hp, 1)
            else:
                reward = -1.0
                info["hp_retained"] = 0.0

        return CombatStepResult(
            observation=self.encode_state(),
            reward=reward,
            terminated=terminated,
            truncated=False,
            info=info,
        )

    def playout_random(self, max_steps: int = 10_000) -> CombatStepResult:
        """Run until terminal using uniform random legal actions."""
        steps = 0
        total_reward = 0.0
        while steps < max_steps:
            if self._is_terminal():
                return CombatStepResult(
                    observation=self.encode_state(),
                    reward=total_reward,
                    terminated=True,
                    truncated=False,
                    info={"steps": steps, "outcome": int(self._battle.outcome)},
                )
            legal = self.legal_actions()
            if not legal:
                self._resolve_pending()
                if self._is_terminal():
                    return CombatStepResult(
                        observation=self.encode_state(),
                        reward=total_reward,
                        terminated=True,
                        truncated=False,
                        info={"steps": steps, "outcome": int(self._battle.outcome)},
                    )
                break
            result = self.step(self.rng.choice(legal))
            total_reward += result.reward
            steps += 1
            if result.terminated:
                return CombatStepResult(
                    observation=result.observation,
                    reward=total_reward,
                    terminated=True,
                    truncated=False,
                    info={**result.info, "steps": steps},
                )
        return CombatStepResult(
            observation=self.encode_state(),
            reward=total_reward,
            terminated=False,
            truncated=True,
            info={"steps": steps},
        )
