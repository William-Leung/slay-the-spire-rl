"""Combat environment tests."""

from __future__ import annotations

import copy

import numpy as np
import pytest

from env.actions import env_action_to_sts, sts_action_to_env
from env.combat_env import CombatEnv
from env.sts_loader import import_sts


@pytest.fixture(scope="module")
def sts():
    return import_sts()


def _sample_envs(n: int = 5, seed: int = 0):
    envs = []
    for i in range(n):
        env = CombatEnv(seed=seed + i * 9973, encounter="CULTIST")
        env.reset()
        for _ in range(i * 3):
            legal = env.legal_actions()
            if not legal:
                break
            env.step(legal[0])
        envs.append(env)
    return envs


def test_legal_actions_are_valid(sts):
    """Every action from legal_actions() must pass simulator validation."""
    for env in _sample_envs(n=8, seed=42):
        for action in env.legal_actions():
            sts_action = env_action_to_sts(sts, action)
            assert sts_action.is_valid(env._battle), f"Illegal action exposed: {action}"


def test_legal_mask_matches_enumeration():
    for env in _sample_envs(n=5, seed=7):
        legal = env.legal_actions()
        mask = env.legal_action_mask()
        assert mask.sum() == len(legal)
        for action in legal:
            assert mask[action.to_index()]


def test_clone_mutate_original_unchanged():
    """clone() -> mutate clone -> original battle state unchanged."""
    env = CombatEnv(seed=123, encounter="JAW_WORM")
    env.reset()

    snapshot = env.clone()
    original_obs = copy.deepcopy(env.encode_state().to_dict())
    original_legal = [a.to_index() for a in env.legal_actions()]

    clone = snapshot.clone()
    steps = 0
    while clone.legal_actions() and not clone._is_terminal() and steps < 50:
        clone.step(clone.legal_actions()[0])
        steps += 1

    after_obs = env.encode_state().to_dict()
    after_legal = [a.to_index() for a in env.legal_actions()]

    assert after_obs == original_obs
    assert after_legal == original_legal


def test_restore_round_trip():
    env = CombatEnv(seed=999, encounter="SMALL_SLIMES")
    env.reset()
    checkpoint = env.clone()

    while env.legal_actions() and not env._is_terminal():
        env.step(env.legal_actions()[0])

    restored = CombatEnv(seed=999, encounter="SMALL_SLIMES")
    restored.reset()
    restored.restore(checkpoint)

    assert restored.encode_state().to_dict() == checkpoint.encode_state().to_dict()
    assert [a.to_index() for a in restored.legal_actions()] == [
        a.to_index() for a in checkpoint.legal_actions()
    ]


def test_step_rejects_illegal_action():
    env = CombatEnv(seed=1, encounter="CULTIST")
    env.reset()
    mask = env.legal_action_mask()
    illegal = int(np.flatnonzero(~mask)[0])
    with pytest.raises(ValueError):
        from env.actions import EnvAction

        env.step(EnvAction.from_index(illegal))


def test_combat_terminates():
    env = CombatEnv(seed=2024, encounter="CULTIST")
    env.reset()
    result = env.playout_random(max_steps=5000)
    assert result.terminated or result.truncated
