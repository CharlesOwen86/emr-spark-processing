"""Shared schema and write layout for local pandas and EMR Spark."""

from __future__ import annotations

REQUIRED_COLUMNS = (
    "trip_id",
    "rider_id",
    "started_at",
    "ended_at",
    "start_station",
    "end_station",
    "mode",
    "city",
    "fare_usd",
    "distance_km",
    "is_member",
)

DETAIL_COLUMNS = (
    *REQUIRED_COLUMNS,
    "duration_min",
    "dt",
)

SUMMARY_COLUMNS = (
    "city",
    "dt",
    "mode",
    "trip_count",
    "total_fare_usd",
    "avg_duration_min",
    "member_trips",
)

DETAIL_PARTITIONS = ("city", "dt")

MAX_DURATION_MIN = 24 * 60
TRUE_TOKENS = frozenset({"true", "1", "yes", "t", "y"})

DETAIL_SUBDIR = "detail"
SUMMARY_SUBDIR = "summary"
