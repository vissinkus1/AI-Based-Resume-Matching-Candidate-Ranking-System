"""
backend/tests/conftest.py — Pytest root configuration.
Sets TESTING=1 so lifespan skips redundant warmup during test execution.
"""

import os

os.environ["TESTING"] = "1"
