"""Pytest configuration — ensure sts_lightspeed is importable."""

from env.sts_loader import ensure_sts_importable


def pytest_configure(config):
    ensure_sts_importable()
