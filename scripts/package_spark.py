"""Zip spark/*.py so EMR ``spark-submit --py-files`` can import the package."""

from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPARK_DIR = ROOT / "spark"
DIST = ROOT / "dist"


def package_spark(dest: Path | None = None) -> Path:
    DIST.mkdir(parents=True, exist_ok=True)
    zip_path = dest or (DIST / "spark.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(SPARK_DIR.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            archive.write(path, path.relative_to(ROOT).as_posix())
    return zip_path


def main() -> int:
    zip_path = package_spark()
    print(zip_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
