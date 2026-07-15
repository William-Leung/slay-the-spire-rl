"""Structured combat observation encoding.

>>> DRAFT SCHEMA — review before Phase 1 training. See docs/FEATURE_SCHEMA.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from env.actions import MAX_HAND, MAX_TARGETS

MAX_MONSTERS = 5
MAX_PILE_SIZE = 64
MAX_RELICS = 32
MAX_POTIONS = 5
MAX_PLAYER_POWERS = 32


@dataclass
class CombatObservation:
    """Structured observation returned by encode_state()."""

    player: dict[str, Any]
    enemies: list[dict[str, Any]]
    hand: list[dict[str, Any]]
    draw_pile: list[dict[str, Any]]
    discard_pile: list[dict[str, Any]]
    exhaust_pile: list[dict[str, Any]]
    relics: list[int]
    potions: list[int]
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "player": self.player,
            "enemies": self.enemies,
            "hand": self.hand,
            "draw_pile": self.draw_pile,
            "discard_pile": self.discard_pile,
            "exhaust_pile": self.exhaust_pile,
            "relics": self.relics,
            "potions": self.potions,
            "meta": self.meta,
        }


def encode_state(bc, game_context=None) -> CombatObservation:
    """Extract a structured observation from a BattleContext snapshot."""
    player = {
        "hp": bc.player_hp,
        "max_hp": bc.player_max_hp,
        "block": bc.player_block,
        "energy": bc.player_energy,
        "strength": bc.player_strength,
        "dexterity": bc.player_dexterity,
        "artifact": bc.player_artifact,
        "powers": dict(bc.get_player_powers()),
    }

    relics = []
    if game_context is not None:
        relics = [int(r.id) for r in game_context.relics]

    return CombatObservation(
        player=player,
        enemies=[dict(m) for m in bc.get_monsters()],
        hand=[dict(c) for c in bc.get_hand()],
        draw_pile=[dict(c) for c in bc.get_draw_pile()],
        discard_pile=[dict(c) for c in bc.get_discard_pile()],
        exhaust_pile=[dict(c) for c in bc.get_exhaust_pile()],
        relics=relics,
        potions=[int(p) for p in bc.get_potions()],
        meta={
            "turn": bc.turn,
            "encounter": int(bc.encounter),
            "input_state": int(bc.input_state),
            "seed": int(bc.seed),
            "floor_num": bc.floor_num,
        },
    )


def flatten_observation(obs: CombatObservation) -> np.ndarray:
    """Optional flat vector for quick baselines (not for production training).

    >>> DRAFT — dimensions and normalization are placeholders for your review.
    """
    vec: list[float] = [
        obs.player["hp"] / 200.0,
        obs.player["max_hp"] / 200.0,
        obs.player["block"] / 999.0,
        obs.player["energy"] / 10.0,
        obs.player["strength"] / 50.0,
        obs.player["dexterity"] / 50.0,
        obs.meta.get("turn", 0) / 50.0,
    ]

    for slot in range(MAX_MONSTERS):
        if slot < len(obs.enemies):
            enemy = obs.enemies[slot]
            vec.extend(
                [
                    enemy.get("hp", 0) / 500.0,
                    enemy.get("max_hp", 1) / 500.0,
                    enemy.get("block", 0) / 999.0,
                    enemy.get("intent_damage", 0) / 100.0,
                    float(enemy.get("targetable", False)),
                    enemy.get("poison", 0) / 50.0,
                    enemy.get("vulnerable", 0) / 10.0,
                    enemy.get("weak", 0) / 10.0,
                ]
            )
        else:
            vec.extend([0.0] * 8)

    for slot in range(MAX_HAND):
        if slot < len(obs.hand):
            card = obs.hand[slot]
            vec.extend(
                [
                    card.get("id", 0) / 500.0,
                    card.get("cost", 0) / 10.0,
                    float(card.get("upgraded", False)),
                ]
            )
        else:
            vec.extend([0.0, 0.0, 0.0])

    vec.append(len(obs.draw_pile) / MAX_PILE_SIZE)
    vec.append(len(obs.discard_pile) / MAX_PILE_SIZE)
    vec.append(len(obs.exhaust_pile) / MAX_PILE_SIZE)

    return np.asarray(vec, dtype=np.float32)
