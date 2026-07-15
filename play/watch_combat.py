#!/usr/bin/env python3
"""Run a single combat and print a step-by-step text log."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from env.combat_env import CombatEnv
from play.combat_log import format_action, format_observation


def watch_combat(
    *,
    seed: int = 0,
    encounter: str | None = None,
    policy: str = "random",
    max_steps: int = 500,
    json_out: Path | None = None,
) -> dict:
    env = CombatEnv(seed=seed, encounter=encounter)
    obs = env.reset()
    encounter_name = obs.meta.get("encounter")

    trace: list[dict] = [
        {
            "step": 0,
            "phase": "start",
            "observation": obs.to_dict(),
        }
    ]

    print(f"=== Combat seed={seed} encounter={encounter_name} ===")
    print(format_observation(obs))
    print()

    steps = 0
    total_reward = 0.0
    while steps < max_steps:
        legal = env.legal_actions()
        if not legal:
            env._resolve_pending()
            if env._is_terminal():
                break
            if not env.legal_actions():
                break
            legal = env.legal_actions()

        if policy == "random":
            action = env.rng.choice(legal)
        elif policy == "first":
            action = legal[0]
        else:
            raise ValueError(f"Unknown policy: {policy}")

        print(f"--- step {steps + 1}: {format_action(action)} ---")
        result = env.step(action)
        total_reward += result.reward
        steps += 1

        trace.append(
            {
                "step": steps,
                "action": {
                    "kind": action.kind.name,
                    "source": action.source,
                    "target": action.target,
                },
                "reward": result.reward,
                "observation": result.observation.to_dict(),
                "info": result.info,
            }
        )

        print(format_observation(result.observation))
        print()

        if result.terminated:
            outcome = "WIN" if result.reward > 0 else "LOSS"
            print(f"=== {outcome} in {steps} steps (total reward {total_reward:.1f}) ===")
            summary = {
                "seed": seed,
                "encounter": encounter_name,
                "steps": steps,
                "outcome": outcome,
                "total_reward": total_reward,
                "final_hp": result.observation.player["hp"],
            }
            if json_out:
                json_out.parent.mkdir(parents=True, exist_ok=True)
                json_out.write_text(json.dumps({"summary": summary, "trace": trace}, indent=2))
                print(f"Wrote trace to {json_out}")
            return summary

    print(f"=== Stopped after {steps} steps (not terminal) ===")
    return {"seed": seed, "encounter": encounter_name, "steps": steps, "outcome": "INCOMPLETE"}


def main() -> None:
    parser = argparse.ArgumentParser(description="Watch a single combat with step-by-step logging")
    parser.add_argument("--seed", type=int, default=0, help="Episode seed (same as baseline: cfg.seed + episode)")
    parser.add_argument("--encounter", type=str, default=None, help="Fixed encounter e.g. CULTIST (default: random from pool)")
    parser.add_argument("--policy", choices=["random", "first"], default="random")
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--json-out", type=Path, default=None, help="Save full trace as JSON")
    args = parser.parse_args()

    watch_combat(
        seed=args.seed,
        encounter=args.encounter,
        policy=args.policy,
        max_steps=args.max_steps,
        json_out=args.json_out,
    )


if __name__ == "__main__":
    main()
