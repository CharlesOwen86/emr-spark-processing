"""Argparse shared by ``python -m spark.job`` and ``python -m spark.local_run``."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = str(REPO_ROOT / "data" / "raw")
DEFAULT_OUTPUT = str(REPO_ROOT / "data" / "warehouse" / "trips")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read transit CSV/JSON and write partitioned parquet (local or S3/EMR).",
    )
    parser.add_argument(
        "--input",
        action="append",
        dest="inputs",
        default=None,
        help="File, folder, or s3:// prefix. Repeatable. Default: data/raw",
    )
    parser.add_argument(
        "--output",
        default=os.environ.get("OUTPUT_URI", DEFAULT_OUTPUT),
        help="Parquet destination (local path or s3://bucket/prefix)",
    )
    parser.add_argument(
        "--input-format",
        choices=("auto", "csv", "json"),
        default=os.environ.get("INPUT_FORMAT", "auto"),
        help="auto infers from filename or a csv/json prefix",
    )
    parser.add_argument(
        "--app-name",
        default=os.environ.get("SPARK_APP_NAME", "emr-spark-trips"),
    )
    parser.add_argument(
        "--master",
        default=os.environ.get("SPARK_MASTER", "local[*]"),
        help="Spark master. Ignored by pandas local_run.",
    )
    args = parser.parse_args(argv)
    if not args.inputs:
        args.inputs = [os.environ.get("INPUT_URI", DEFAULT_INPUT)]
    return args
