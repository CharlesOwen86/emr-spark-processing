from __future__ import annotations

from spark.cli import DEFAULT_INPUT, parse_args
from spark.settings import load_settings


def test_parse_args_defaults() -> None:
    args = parse_args([])
    assert args.inputs == [DEFAULT_INPUT]
    assert args.input_format == "auto"
    assert args.master == "local[*]"
    assert args.output.endswith("warehouse\\trips") or args.output.endswith("warehouse/trips")


def test_parse_args_repeatable_inputs() -> None:
    args = parse_args(
        [
            "--input",
            "s3://bucket/raw/csv",
            "--input",
            "s3://bucket/raw/json",
            "--output",
            "s3://bucket/warehouse/trips",
            "--input-format",
            "auto",
        ]
    )
    assert args.inputs == ["s3://bucket/raw/csv", "s3://bucket/raw/json"]
    assert args.output == "s3://bucket/warehouse/trips"


def test_load_settings_defaults(monkeypatch) -> None:
    monkeypatch.delenv("S3_BUCKET", raising=False)
    monkeypatch.delenv("EMR_CLUSTER_ID", raising=False)
    monkeypatch.setenv("AWS_REGION", "us-west-2")
    settings = load_settings()
    assert settings.aws_region == "us-west-2"
    assert settings.s3_bucket == ""
    assert settings.uses_s3 is False
