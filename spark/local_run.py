"""Run the transit job with pandas + pyarrow. No Spark, Java, or AWS required."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from spark.cli import parse_args
from spark.contract import DETAIL_PARTITIONS, DETAIL_SUBDIR, SUMMARY_SUBDIR
from spark.paths import expand_inputs, is_s3_uri, join_output
from spark.transforms import clean_trips, read_trips_table, summarize_trips

LOGGER = logging.getLogger("emr_spark.local")


def load_inputs(inputs: list[str], input_format: str) -> pd.DataFrame:
    frames = []
    for uri, fmt in expand_inputs(inputs, input_format):
        if is_s3_uri(uri):
            raise ValueError("spark.local_run only reads local files; use spark.job on EMR/S3")
        frames.append(read_trips_table(Path(uri), fmt))
    if not frames:
        raise FileNotFoundError("no input rows")
    return pd.concat(frames, ignore_index=True)


def write_parquet(detail: pd.DataFrame, summary: pd.DataFrame, output_uri: str) -> tuple[Path, Path]:
    if is_s3_uri(output_uri):
        raise ValueError("spark.local_run only writes local parquet; use spark.job on EMR/S3")
    root = Path(output_uri)
    detail_dir = Path(join_output(str(root), DETAIL_SUBDIR))
    summary_dir = Path(join_output(str(root), SUMMARY_SUBDIR))
    detail_dir.parent.mkdir(parents=True, exist_ok=True)
    if detail.empty:
        raise ValueError("no trips remained after cleaning")
    detail.to_parquet(detail_dir, index=False, partition_cols=list(DETAIL_PARTITIONS))
    summary_dir.mkdir(parents=True, exist_ok=True)
    summary_path = summary_dir / "part-00000.parquet"
    summary.to_parquet(summary_path, index=False)
    return detail_dir, summary_path


def run(inputs: list[str], output_uri: str, input_format: str = "auto") -> dict[str, int | str]:
    raw = load_inputs(inputs, input_format)
    detail = clean_trips(raw)
    summary = summarize_trips(detail)
    detail_dir, summary_path = write_parquet(detail, summary, output_uri)
    LOGGER.info("wrote %s detail rows -> %s", len(detail), detail_dir)
    LOGGER.info("wrote %s summary rows -> %s", len(summary), summary_path)
    return {
        "input_rows": int(len(raw)),
        "detail_rows": int(len(detail)),
        "summary_rows": int(len(summary)),
        "detail_dir": str(detail_dir),
        "summary_path": str(summary_path),
    }


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args(argv)
    stats = run(args.inputs, args.output, args.input_format)
    print(
        f"local_run: {stats['detail_rows']} trips, {stats['summary_rows']} summary rows -> {stats['detail_dir']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
