"""Locations inside the repository checkout.

``fetch-spec`` and ``generate`` are developer tools that run from a source
checkout (``uv sync`` installs this project in editable mode), so paths are
resolved relative to this file: ``python/src/i6_example/paths.py``.
"""

from __future__ import annotations

from pathlib import Path

PYTHON_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = PYTHON_DIR.parent
SPEC_PATH = REPO_DIR / "openapi" / "i6-api.openapi.json"
GENERATOR_CONFIG = PYTHON_DIR / "openapi-python-client.yaml"
GENERATED_DIR = PYTHON_DIR / "generated" / "i6-api-client"
