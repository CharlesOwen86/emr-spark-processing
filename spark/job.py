"""PySpark batch job: transit CSV/JSON -> partitioned parquet.

The same script runs on this PC (``local[*]``, file paths) and on EMR
(``yarn``, ``s3://`` via EMRFS). PySpark is imported only when the job runs.

Upload this file plus ``spark.zip`` (see ``scripts/package_spark.py``) and submit
with EMR Steps / ``spark-submit --py-files``.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent if _HERE.name == "spark" else _HERE
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from spark.cli import parse_args  # noqa: E402
from spark.contract import (  # noqa: E402
    MAX_DURATION_MIN,
    REQUIRED_COLUMNS,
    TRUE_TOKENS,
)
from spark.paths import expand_inputs, join_output, to_spark_uri  # noqa: E402

LOGGER = logging.getLogger("emr_spark.job")


def build_spark(app_name: str, master: str):
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName(app_name)
        .master(master)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def read_source(spark, uri: str, fmt: str):
    spark_uri = to_spark_uri(uri)
    if fmt == "csv":
        return spark.read.option("header", True).option("multiLine", False).csv(spark_uri)
    if fmt == "json":
        return spark.read.option("mode", "PERMISSIVE").json(spark_uri)
    raise ValueError(f"unsupported format: {fmt}")


def read_all(spark, inputs: list[str], input_format: str):
    frames = []
    for uri, fmt in expand_inputs(inputs, input_format):
        frames.append(read_source(spark, uri, fmt))
    combined = frames[0]
    for extra in frames[1:]:
        combined = combined.unionByName(extra, allowMissingColumns=True)
    return combined


def transform_spark(frame):
    """Spark equivalent of ``spark.transforms.clean_trips`` + ``summarize_trips``."""
    from pyspark.sql import functions as F

    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"missing required columns: {missing}")
    true_list = list(TRUE_TOKENS)
    detail = (
        frame.select(*REQUIRED_COLUMNS)
        .withColumn("trip_id", F.trim(F.col("trip_id").cast("string")))
        .filter(F.col("trip_id").isNotNull() & ~F.col("trip_id").isin("", "nan", "None"))
        .withColumn("started_at", F.to_timestamp("started_at"))
        .withColumn("ended_at", F.to_timestamp("ended_at"))
        .filter(F.col("started_at").isNotNull() & F.col("ended_at").isNotNull())
        .filter(F.col("city").isNotNull() & F.col("mode").isNotNull())
        .withColumn(
            "duration_min",
            (F.unix_timestamp("ended_at") - F.unix_timestamp("started_at")) / F.lit(60.0),
        )
        .filter((F.col("duration_min") > 0) & (F.col("duration_min") <= F.lit(MAX_DURATION_MIN)))
        .withColumn("fare_usd", F.coalesce(F.col("fare_usd").cast("double"), F.lit(0.0)))
        .withColumn("distance_km", F.col("distance_km").cast("double"))
        .withColumn(
            "is_member",
            F.lower(F.trim(F.col("is_member").cast("string"))).isin(true_list),
        )
        .withColumn("city", F.trim(F.col("city").cast("string")))
        .withColumn("mode", F.lower(F.trim(F.col("mode").cast("string"))))
        .withColumn("dt", F.date_format("started_at", "yyyy-MM-dd"))
    )
    summary = (
        detail.groupBy("city", "dt", "mode")
        .agg(
            F.count("trip_id").alias("trip_count"),
            F.sum("fare_usd").alias("total_fare_usd"),
            F.avg("duration_min").alias("avg_duration_min"),
            F.sum(F.col("is_member").cast("int")).alias("member_trips"),
        )
        .orderBy("city", "dt", "mode")
    )
    return detail, summary


def write_outputs(detail, summary, output_uri: str) -> None:
    dest = to_spark_uri(output_uri)
    (
        detail.write.mode("overwrite")
        .partitionBy("city", "dt")
        .parquet(join_output(dest, "detail"))
    )
    summary.write.mode("overwrite").parquet(join_output(dest, "summary"))


def run(spark, inputs: list[str], output_uri: str, input_format: str) -> tuple[int, int]:
    raw = read_all(spark, inputs, input_format)
    detail, summary = transform_spark(raw)
    write_outputs(detail, summary, output_uri)
    detail_count = detail.count()
    summary_count = summary.count()
    LOGGER.info("wrote %s trips and %s summary rows to %s", detail_count, summary_count, output_uri)
    return detail_count, summary_count


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args(argv)
    try:
        spark = build_spark(args.app_name, args.master)
    except ImportError:
        LOGGER.error("PySpark is not installed. For a no-Java run use: python -m spark.local_run")
        return 2
    try:
        run(spark, args.inputs, args.output, args.input_format)
    finally:
        spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
