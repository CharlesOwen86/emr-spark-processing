"""Pandas transforms used by the no-Spark local runner and unit tests."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from spark.contract import (
    MAX_DURATION_MIN,
    REQUIRED_COLUMNS,
    SUMMARY_COLUMNS,
    TRUE_TOKENS,
)


def read_json_table(path: Path) -> pd.DataFrame:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return pd.DataFrame()
    if text.startswith("["):
        return pd.DataFrame(json.loads(text))
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return pd.DataFrame(rows)


def read_trips_table(path: Path, fmt: str) -> pd.DataFrame:
    if fmt == "csv":
        return pd.read_csv(path)
    if fmt == "json":
        return read_json_table(path)
    raise ValueError(f"unsupported format: {fmt}")


def _as_bool(series: pd.Series) -> pd.Series:
    return series.map(lambda value: str(value).strip().lower() in TRUE_TOKENS)


def clean_trips(frame: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"missing required columns: {missing}")
    out = frame.loc[:, list(REQUIRED_COLUMNS)].copy()
    out["trip_id"] = out["trip_id"].astype(str).str.strip()
    out = out[~out["trip_id"].isin(["", "nan", "None", "<NA>"])]
    out["started_at"] = pd.to_datetime(out["started_at"], utc=True, errors="coerce")
    out["ended_at"] = pd.to_datetime(out["ended_at"], utc=True, errors="coerce")
    out = out.dropna(subset=["started_at", "ended_at", "city", "mode"])
    duration = (out["ended_at"] - out["started_at"]).dt.total_seconds() / 60.0
    out["duration_min"] = duration
    out = out[(out["duration_min"] > 0) & (out["duration_min"] <= MAX_DURATION_MIN)]
    out["fare_usd"] = pd.to_numeric(out["fare_usd"], errors="coerce").fillna(0.0)
    out["distance_km"] = pd.to_numeric(out["distance_km"], errors="coerce")
    out["is_member"] = _as_bool(out["is_member"])
    out["city"] = out["city"].astype(str).str.strip()
    out["mode"] = out["mode"].astype(str).str.strip().str.lower()
    out["dt"] = out["started_at"].dt.strftime("%Y-%m-%d")
    return out.reset_index(drop=True)


def summarize_trips(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=list(SUMMARY_COLUMNS))
    grouped = (
        frame.groupby(["city", "dt", "mode"], as_index=False)
        .agg(
            trip_count=("trip_id", "count"),
            total_fare_usd=("fare_usd", "sum"),
            avg_duration_min=("duration_min", "mean"),
            member_trips=("is_member", "sum"),
        )
        .sort_values(["city", "dt", "mode"])
        .reset_index(drop=True)
    )
    grouped["member_trips"] = grouped["member_trips"].astype(int)
    grouped["trip_count"] = grouped["trip_count"].astype(int)
    return grouped.loc[:, list(SUMMARY_COLUMNS)]
