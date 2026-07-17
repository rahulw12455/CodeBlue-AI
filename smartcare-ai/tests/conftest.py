"""Pytest configuration.

Ensures the project root is importable and that tests run fully offline
(no Anthropic API key required — all LLM calls are faked).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA_DIR = ROOT / "data"


@pytest.fixture
def appointments_copy(tmp_path) -> Path:
    """A writable copy of appointments.csv so CRUD tests don't touch real data."""
    dst = tmp_path / "appointments.csv"
    shutil.copy(DATA_DIR / "appointments.csv", dst)
    return dst


@pytest.fixture
def documents_dir(tmp_path) -> tuple[Path, Path]:
    """Isolated (csv_path, storage_dir) for document repository tests."""
    return tmp_path / "documents.csv", tmp_path / "files"
