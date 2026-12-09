from __future__ import annotations

from pathlib import Path

import pytest

from spark.paths import expand_inputs, guess_format, is_s3_uri, join_output, to_spark_uri


def test_guess_format_from_file_and_prefix() -> None:
    assert guess_format("trips.csv") == "csv"
    assert guess_format("s3://bucket/raw/json") == "json"
    assert guess_format("s3://bucket/raw/csv/trips.csv") == "csv"
    assert guess_format("notes.txt") == "unknown"


def test_s3_uri_and_spark_scheme() -> None:
    assert is_s3_uri("s3://lake/raw")
    assert is_s3_uri("s3a://lake/raw")
    assert not is_s3_uri("data/raw")
    assert to_spark_uri("s3://lake/raw", emr=True) == "s3://lake/raw"
    assert to_spark_uri("s3://lake/raw", emr=False) == "s3a://lake/raw"
    assert to_spark_uri("C:/tmp/raw", emr=False) == "C:/tmp/raw"


def test_join_output() -> None:
    assert join_output("s3://b/warehouse/trips", "detail") == "s3://b/warehouse/trips/detail"
    assert join_output("data/warehouse/trips/", "summary") == "data/warehouse/trips/summary"


def test_expand_local_directory(raw_dir: Path) -> None:
    pairs = expand_inputs([str(raw_dir)], "auto")
    formats = {fmt for _, fmt in pairs}
    names = {Path(uri).name for uri, _ in pairs}
    assert formats == {"csv", "json"}
    assert names == {"trips.csv", "trips.json"}


def test_expand_s3_prefix_needs_hint() -> None:
    with pytest.raises(ValueError, match="Cannot infer format"):
        expand_inputs(["s3://demo-bucket/raw"], "auto")
    assert expand_inputs(["s3://demo-bucket/raw/csv"], "auto") == [("s3://demo-bucket/raw/csv", "csv")]


def test_expand_missing_path(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        expand_inputs([str(tmp_path / "nope")], "auto")
