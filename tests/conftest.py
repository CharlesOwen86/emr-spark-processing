from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
RAW = ROOT / "data" / "raw"


@pytest.fixture
def project_root() -> Path:
    return ROOT


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def sample_csv() -> Path:
    return FIXTURES / "trips.csv"


@pytest.fixture
def sample_json() -> Path:
    return FIXTURES / "trips.json"


@pytest.fixture
def raw_dir() -> Path:
    return RAW
