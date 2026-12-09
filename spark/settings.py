"""Environment-driven settings. No secrets are stored in this module."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional at runtime
    load_dotenv = None

_DOTENV_LOADED = False
REPO_ROOT = Path(__file__).resolve().parents[1]


def _ensure_dotenv() -> None:
    global _DOTENV_LOADED
    if _DOTENV_LOADED or load_dotenv is None:
        return
    env_path = REPO_ROOT / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    _DOTENV_LOADED = True


def _env(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return default if value is None or value == "" else value


@dataclass(frozen=True)
class Settings:
    aws_region: str
    s3_bucket: str
    emr_cluster_id: str
    spark_master: str
    input_uri: str
    output_uri: str
    input_format: str
    app_name: str

    @property
    def uses_s3(self) -> bool:
        return bool(self.s3_bucket) or self.input_uri.startswith("s3") or self.output_uri.startswith("s3")


def load_settings() -> Settings:
    _ensure_dotenv()
    return Settings(
        aws_region=_env("AWS_REGION", _env("AWS_DEFAULT_REGION", "us-east-1")),
        s3_bucket=_env("S3_BUCKET"),
        emr_cluster_id=_env("EMR_CLUSTER_ID"),
        spark_master=_env("SPARK_MASTER", "local[*]"),
        input_uri=_env("INPUT_URI", str(REPO_ROOT / "data" / "raw")),
        output_uri=_env("OUTPUT_URI", str(REPO_ROOT / "data" / "warehouse" / "trips")),
        input_format=_env("INPUT_FORMAT", "auto"),
        app_name=_env("SPARK_APP_NAME", "emr-spark-trips"),
    )
