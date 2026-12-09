from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from spark.contract import REQUIRED_COLUMNS, SUMMARY_COLUMNS
from spark.transforms import clean_trips, read_trips_table, summarize_trips


def test_clean_drops_bad_rows_and_adds_duration(sample_csv: Path) -> None:
    raw = read_trips_table(sample_csv, "csv")
    cleaned = clean_trips(raw)
    assert set(cleaned["trip_id"]) == {"T-FIX-1", "T-FIX-2"}
    by_id = cleaned.set_index("trip_id")
    assert by_id.loc["T-FIX-1", "duration_min"] == pytest.approx(10.0)
    assert by_id.loc["T-FIX-2", "duration_min"] == pytest.approx(40.0)
    assert bool(by_id.loc["T-FIX-1", "is_member"]) is True
    assert bool(by_id.loc["T-FIX-2", "is_member"]) is False
    assert set(by_id["dt"]) == {"2026-03-02"}


def test_json_array_and_member_tokens(sample_json: Path) -> None:
    raw = read_trips_table(sample_json, "json")
    cleaned = clean_trips(raw)
    assert len(cleaned) == 2
    assert set(cleaned["mode"]) == {"ferry", "bus"}
    yes_row = cleaned.set_index("trip_id").loc["T-FIX-J2"]
    assert bool(yes_row["is_member"]) is True


def test_summarize_groups_city_dt_mode(sample_csv: Path) -> None:
    cleaned = clean_trips(read_trips_table(sample_csv, "csv"))
    summary = summarize_trips(cleaned)
    assert list(summary.columns) == list(SUMMARY_COLUMNS)
    bus = summary[(summary["mode"] == "bus")].iloc[0]
    assert int(bus["trip_count"]) == 1
    assert float(bus["total_fare_usd"]) == pytest.approx(1.50)
    rail = summary[(summary["mode"] == "rail")].iloc[0]
    assert int(rail["member_trips"]) == 0


def test_missing_columns_raise() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        clean_trips(pd.DataFrame({"trip_id": ["x"]}))


def test_required_columns_match_sample(raw_dir: Path) -> None:
    csv_cols = list(pd.read_csv(raw_dir / "trips.csv").columns)
    assert csv_cols == list(REQUIRED_COLUMNS)
