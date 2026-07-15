"""Format combat state and actions for human-readable logs."""

from __future__ import annotations

from env.actions import ActionKind
from env.encoding import CombatObservation


def _fmt_card(card: dict) -> str:
    name = card.get("name", "?")
    cost = card.get("cost", "?")
    upgraded = "+" if card.get("upgraded") else ""
    return f"{name}{upgraded}({cost})"


def format_observation(obs: CombatObservation) -> str:
    p = obs.player
    lines = [
        f"  turn {obs.meta.get('turn', '?')} | "
        f"HP {p['hp']}/{p['max_hp']} | energy {p['energy']} | block {p['block']}",
    ]
    if obs.hand:
        hand = ", ".join(_fmt_card(c) for c in obs.hand)
        lines.append(f"  hand: {hand}")
    for enemy in obs.enemies:
        if not enemy.get("alive", True):
            continue
        intent = enemy.get("intent_damage", 0)
        hits = enemy.get("intent_hits", 1)
        lines.append(
            f"  enemy {enemy.get('idx')}: {enemy.get('name')} "
            f"HP {enemy.get('hp')}/{enemy.get('max_hp')} block {enemy.get('block')} "
            f"intent ~{intent}x{hits}"
        )
    return "\n".join(lines)


def format_action(action) -> str:
    if action.kind == ActionKind.PLAY_CARD:
        return f"PLAY card[{action.source}] -> target {action.target}"
    if action.kind == ActionKind.USE_POTION:
        return f"POTION slot[{action.source}] -> target {action.target}"
    if action.kind == ActionKind.END_TURN:
        return "END TURN"
    if action.kind == ActionKind.SINGLE_CARD_SELECT:
        return f"SELECT card option {action.source}"
    return str(action)
