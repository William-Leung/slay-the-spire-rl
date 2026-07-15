"""Action space layout and legal-action masking for combat."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING, Iterable

import numpy as np

if TYPE_CHECKING:
    from env.combat_env import CombatEnv


class ActionKind(IntEnum):
    PLAY_CARD = 0
    USE_POTION = 1
    END_TURN = 2
    SINGLE_CARD_SELECT = 3


# Fixed action-space layout (DRAFT — see docs/FEATURE_SCHEMA.md).
MAX_HAND = 10
MAX_TARGETS = 5
MAX_POTIONS = 5
# Potion targets: 0-4 monsters, 5 = discard / no-target use
MAX_POTION_TARGETS = 6

NUM_CARD_ACTIONS = MAX_HAND * MAX_TARGETS
NUM_POTION_ACTIONS = MAX_POTIONS * MAX_POTION_TARGETS
END_TURN_INDEX = NUM_CARD_ACTIONS + NUM_POTION_ACTIONS
# Card-select actions share indices after end turn (one index per selectable slot).
MAX_CARD_SELECT = 20
ACTION_SPACE_SIZE = END_TURN_INDEX + 1 + MAX_CARD_SELECT


@dataclass(frozen=True)
class EnvAction:
    """Python-side action representation."""

    kind: ActionKind
    source: int = 0
    target: int = 0

    def to_index(self) -> int:
        if self.kind == ActionKind.PLAY_CARD:
            return self.source * MAX_TARGETS + self.target
        if self.kind == ActionKind.USE_POTION:
            return NUM_CARD_ACTIONS + self.source * MAX_POTION_TARGETS + self.target
        if self.kind == ActionKind.END_TURN:
            return END_TURN_INDEX
        if self.kind == ActionKind.SINGLE_CARD_SELECT:
            return END_TURN_INDEX + 1 + self.source
        raise ValueError(f"Unknown action kind: {self.kind}")

    @classmethod
    def from_index(cls, index: int) -> EnvAction:
        if index < NUM_CARD_ACTIONS:
            return cls(ActionKind.PLAY_CARD, index // MAX_TARGETS, index % MAX_TARGETS)
        index -= NUM_CARD_ACTIONS
        if index < NUM_POTION_ACTIONS:
            return cls(ActionKind.USE_POTION, index // MAX_POTION_TARGETS, index % MAX_POTION_TARGETS)
        index -= NUM_POTION_ACTIONS
        if index == 0:
            return cls(ActionKind.END_TURN)
        return cls(ActionKind.SINGLE_CARD_SELECT, index - 1)


def sts_action_to_env(sts, combat_action) -> EnvAction:
    action_type = combat_action.action_type()
    if action_type == sts.ActionType.CARD:
        return EnvAction(ActionKind.PLAY_CARD, combat_action.source_idx(), combat_action.target_idx())
    if action_type == sts.ActionType.POTION:
        target = combat_action.target_idx()
        if target < 0:
            target = MAX_POTION_TARGETS - 1
        return EnvAction(ActionKind.USE_POTION, combat_action.source_idx(), target)
    if action_type == sts.ActionType.END_TURN:
        return EnvAction(ActionKind.END_TURN)
    if action_type == sts.ActionType.SINGLE_CARD_SELECT:
        return EnvAction(ActionKind.SINGLE_CARD_SELECT, combat_action.select_idx())
    raise ValueError(f"Unsupported sts action type: {action_type}")


def env_action_to_sts(sts, action: EnvAction):
    if action.kind == ActionKind.PLAY_CARD:
        return sts.CombatAction(sts.ActionType.CARD, action.source, action.target)
    if action.kind == ActionKind.USE_POTION:
        target = action.target
        if target == MAX_POTION_TARGETS - 1:
            target = -1
        return sts.CombatAction(sts.ActionType.POTION, action.source, target)
    if action.kind == ActionKind.END_TURN:
        return sts.CombatAction(sts.ActionType.END_TURN)
    if action.kind == ActionKind.SINGLE_CARD_SELECT:
        return sts.CombatAction(sts.ActionType.SINGLE_CARD_SELECT, action.source)
    raise ValueError(f"Unsupported env action: {action}")


def legal_actions_to_mask(legal: Iterable[EnvAction]) -> np.ndarray:
    mask = np.zeros(ACTION_SPACE_SIZE, dtype=bool)
    for action in legal:
        idx = action.to_index()
        if 0 <= idx < ACTION_SPACE_SIZE:
            mask[idx] = True
    return mask
