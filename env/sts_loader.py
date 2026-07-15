"""Locate and import the sts_lightspeed Python extension."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _candidate_paths() -> list[Path]:
    root = Path(__file__).resolve().parents[1]
    env_path = os.environ.get("STS_LIGHTSPEED_BUILD")
    paths = []
    if env_path:
        paths.append(Path(env_path))
    paths.extend(
        [
            root / "third_party" / "sts_lightspeed" / "build",
            root / "build",
        ]
    )
    return paths


def ensure_sts_importable() -> None:
    for path in _candidate_paths():
        if path.is_dir() and any(path.glob("slaythespire*.so")):
            if str(path) not in sys.path:
                sys.path.insert(0, str(path))
            return
    raise ImportError(
        "Could not find slaythespire module. Build sts_lightspeed first:\n"
        "  ./scripts/build_sts_lightspeed.sh\n"
        "Then set STS_LIGHTSPEED_BUILD if needed."
    )


def import_sts():
    ensure_sts_importable()
    import slaythespire  # noqa: WPS433 — dynamic import after path setup

    return slaythespire
