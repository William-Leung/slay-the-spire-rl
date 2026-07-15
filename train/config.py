"""Minimal YAML/dataclass configuration loading."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml


@dataclass
class LoggingConfig:
    backend: str = "tensorboard"
    log_dir: str = "runs/default"
    project: str = "slay-the-spire-rl"
    run_name: str = "run"


@dataclass
class CombatConfig:
    seed: int = 0
    num_episodes: int = 100
    ascension: int = 0
    player_hp: int = 80
    player_max_hp: int = 80
    floor_num: int = 1
    encounter: Optional[str] = None
    encounter_pool: list[str] = field(default_factory=list)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


def load_combat_config(path: str | Path) -> CombatConfig:
    data = yaml.safe_load(Path(path).read_text())
    logging_cfg = data.pop("logging", {})
    cfg = CombatConfig(**data)
    cfg.logging = LoggingConfig(**logging_cfg)
    return cfg


from train.logging_utils import init_logger, log_scalar  # noqa: E402,F401