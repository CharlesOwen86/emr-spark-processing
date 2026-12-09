from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from spark.local_run import load_inputs, run
from spark.transforms import clean_trips


def test_local_run_writes_partitioned_parquet(raw_dir: Path, tmp_path: Path) -> None:
    dest = tmp_path / "warehouse" / "trips"
    stats = run([str(raw_dir)], str(dest), "auto")
    assert stats["detail_rows"] == 12
    assert stats["summary_rows"] == 10
    detail = pd.read_parquet(dest / "detail")
    summary = pd.read_parquet(dest / "summary")
    assert set(detail["city"]) == {"Baltimore", "Seattle"}
    assert {"city", "dt"}.issubset(detail.columns)
    assert int(summary["trip_count"].sum()) == 12
    assert (dest / "detail" / "city=Baltimore").is_dir()
    assert (dest / "detail" / "city=Seattle").is_dir()


def test_local_run_rejects_s3() -> None:
    with pytest.raises(ValueError, match="local files"):
        load_inputs(["s3://bucket/raw/csv"], "csv")


def test_sample_raw_union_matches_clean_count(raw_dir: Path) -> None:
    raw = load_inputs([str(raw_dir)], "auto")
    cleaned = clean_trips(raw)
    assert len(raw) == 16
    assert len(cleaned) == 12
    assert set(cleaned["trip_id"]) == {
        "T-1001",
        "T-1002",
        "T-1003",
        "T-1004",
        "T-1005",
        "T-1006",
        "T-2001",
        "T-2002",
        "T-2003",
        "T-2004",
        "T-2005",
        "T-2006",
    }
