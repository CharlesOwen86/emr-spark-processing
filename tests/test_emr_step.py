from __future__ import annotations

import json
from pathlib import Path

from spark.emr_step import emr_step_payload, spark_submit_args
from spark.job import transform_spark


def test_spark_submit_args_use_yarn_and_s3() -> None:
    args = spark_submit_args("demo-emr-lake")
    assert args[0] == "spark-submit"
    assert "--deploy-mode" in args
    assert args[args.index("--deploy-mode") + 1] == "cluster"
    assert args[args.index("--master") + 1] == "yarn"
    assert "s3://demo-emr-lake/scripts/spark.zip" in args
    assert "s3://demo-emr-lake/scripts/spark/job.py" in args
    assert "s3://demo-emr-lake/raw/csv" in args
    assert "s3://demo-emr-lake/raw/json" in args
    assert "s3://demo-emr-lake/warehouse/trips" in args


def test_emr_step_payload_is_command_runner() -> None:
    step = emr_step_payload("demo-emr-lake")
    assert step["Jar"] == "command-runner.jar"
    assert step["Type"] == "CUSTOM_JAR"
    assert step["ActionOnFailure"] == "CONTINUE"
    assert step["Args"][0] == "spark-submit"


def test_example_step_json_matches_builder(project_root: Path) -> None:
    example = json.loads((project_root / "scripts" / "emr_step.json.example").read_text(encoding="utf-8"))
    assert len(example) == 1
    rendered = json.dumps(example).replace("REPLACE_BUCKET", "demo-emr-lake")
    from_file = json.loads(rendered)[0]
    built = emr_step_payload("demo-emr-lake")
    assert from_file["Jar"] == built["Jar"]
    assert from_file["Args"] == built["Args"]


def test_transform_spark_is_importable_without_pyspark() -> None:
    assert callable(transform_spark)


def test_package_script_exists(project_root: Path) -> None:
    assert (project_root / "scripts" / "package_spark.py").is_file()
    assert (project_root / "scripts" / "submit_emr_step.ps1").is_file()
    assert (project_root / "scripts" / "submit_emr_step.sh").is_file()
