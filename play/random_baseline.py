#!/usr/bin/env python3
"""Random-policy combat baseline."""

from __future__ import annotations

import argparse
from pathlib import Path

from env.combat_env import CombatEnv
from train.config import load_combat_config
from train.logging_utils import init_logger, log_scalar


def run_random_baseline(cfg_path: str) -> dict[str, float]:
    cfg = load_combat_config(cfg_path)
    logger = init_logger(cfg.logging)

    wins = 0
    hp_sum = 0.0
    steps_sum = 0

    for episode in range(cfg.num_episodes):
        env = CombatEnv(
            seed=cfg.seed + episode,
            encounter=cfg.encounter,
            ascension=cfg.ascension,
            player_hp=cfg.player_hp,
            player_max_hp=cfg.player_max_hp,
            floor_num=cfg.floor_num,
            encounter_pool=cfg.encounter_pool or None,
        )
        env.reset()
        result = env.playout_random()
        won = result.terminated and result.reward > 0
        if won:
            wins += 1
            hp_sum += result.info.get("hp_retained", 0.0)
        steps_sum += result.info.get("steps", 0)

        log_scalar(logger, "episode/win", float(won), episode)
        if won:
            log_scalar(logger, "episode/hp_retained", result.info.get("hp_retained", 0.0), episode)

    win_rate = wins / max(cfg.num_episodes, 1)
    avg_hp = hp_sum / max(wins, 1)
    avg_steps = steps_sum / max(cfg.num_episodes, 1)

    summary = {
        "win_rate": win_rate,
        "avg_hp_retained_on_wins": avg_hp,
        "avg_steps": avg_steps,
        "episodes": cfg.num_episodes,
        "wins": wins,
    }

    print("Random baseline results:")
    for key, value in summary.items():
        print(f"  {key}: {value}")

    if logger is not None and hasattr(logger, "close"):
        logger.close()

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run random combat baseline")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("configs/combat_random.yaml"),
        help="Path to YAML config",
    )
    args = parser.parse_args()
    run_random_baseline(str(args.config))


if __name__ == "__main__":
    main()
