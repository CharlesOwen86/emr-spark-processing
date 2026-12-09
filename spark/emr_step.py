"""Build the EMR Steps ``spark-submit`` argument list (no AWS calls)."""

from __future__ import annotations

import argparse
import json

from spark.paths import to_s3_uri


def spark_submit_args(
    bucket: str,
    *,
    deploy_mode: str = "cluster",
    app_name: str = "emr-spark-trips",
) -> list[str]:
    if not bucket:
        raise ValueError("bucket is required")
    return [
        "spark-submit",
        "--deploy-mode",
        deploy_mode,
        "--master",
        "yarn",
        "--name",
        app_name,
        "--py-files",
        to_s3_uri(bucket, "scripts/spark.zip"),
        to_s3_uri(bucket, "scripts/spark/job.py"),
        "--input",
        to_s3_uri(bucket, "raw/csv"),
        "--input",
        to_s3_uri(bucket, "raw/json"),
        "--output",
        to_s3_uri(bucket, "warehouse/trips"),
        "--input-format",
        "auto",
    ]


def emr_step_payload(bucket: str, *, name: str = "trips-csv-json-to-parquet") -> dict:
    return {
        "Name": name,
        "ActionOnFailure": "CONTINUE",
        "Type": "CUSTOM_JAR",
        "Jar": "command-runner.jar",
        "Args": spark_submit_args(bucket),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print an EMR Steps JSON payload for this job.")
    parser.add_argument("--bucket", required=True, help="S3 bucket that holds scripts/ and raw/")
    parser.add_argument("--name", default="trips-csv-json-to-parquet")
    args = parser.parse_args(argv)
    print(json.dumps([emr_step_payload(args.bucket, name=args.name)], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
