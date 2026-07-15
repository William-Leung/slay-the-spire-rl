"""Heuristic baseline placeholder for eval ladder (Phase 1+)."""

from __future__ import annotations

import numpy as np

from env.actions import ActionKind, EnvAction
from env.encoding import CombatObservation


def simple_heuristic_policy(obs: CombatObservation, legal_mask: np.ndarray) -> EnvAction:
    """Very naive heuristic: play first legal card, else end turn.

    >>> DRAFT — replace with a meaningful heuristic you approve.
    """
    from env.actions import END_TURN_INDEX, EnvAction, NUM_CARD_ACTIONS

    legal_indices = np.flatnonzero(legal_mask)
    card_indices = legal_indices[legal_indices < NUM_CARD_ACTIONS]
    if len(card_indices):
        return EnvAction.from_index(int(card_indices[0]))
    if END_TURN_INDEX in legal_indices:
        return EnvAction(ActionKind.END_TURN)
    return EnvAction.from_index(int(legal_indices[0]))
