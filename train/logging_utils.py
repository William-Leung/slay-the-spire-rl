"""Simple scalar logging (TensorBoard / W&B skeleton)."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any


class JsonlLogger:
    """Fallback logger that always works without extra deps."""

    def __init__(self, log_dir: str) -> None:
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.metrics_path = self.log_dir / "metrics.jsonl"

    def add_scalar(self, tag: str, value: float, step: int) -> None:
        record = {"step": step, "tag": tag, "value": float(value)}
        with self.metrics_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

    def close(self) -> None:
        return None


def init_logger(cfg) -> Any:
    backend = cfg.backend
    if backend == "none":
        return None
    if backend == "wandb":
        try:
            import wandb
        except ImportError as exc:
            raise ImportError("Install wandb to use wandb logging backend") from exc
        return wandb.init(project=cfg.project, name=cfg.run_name, config=asdict(cfg))
    if backend == "tensorboard":
        try:
            from tensorboard.summary.writer.event_file_writer import EventFileWriter
            from tensorboard.compat.proto.event_pb2 import Event
            from tensorboard.compat.proto.summary_pb2 import Summary

            class TBLogger:
                def __init__(self, log_dir: str):
                    Path(log_dir).mkdir(parents=True, exist_ok=True)
                    self._writer = EventFileWriter(log_dir)

                def add_scalar(self, tag: str, value: float, step: int) -> None:
                    summary = Summary(value=[Summary.Value(tag=tag, simple_value=float(value))])
                    self._writer.add_event(Event(step=step, summary=summary))

                def close(self) -> None:
                    self._writer.close()

            return TBLogger(cfg.log_dir)
        except Exception:
            return JsonlLogger(cfg.log_dir)
    raise ValueError(f"Unknown logging backend: {backend}")


def log_scalar(logger: Any, tag: str, value: float, step: int) -> None:
    if logger is None:
        return
    if hasattr(logger, "add_scalar"):
        logger.add_scalar(tag, value, step)
    elif hasattr(logger, "log"):
        logger.log({tag: value, "step": step})
