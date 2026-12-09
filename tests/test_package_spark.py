from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path


def _load_package_spark():
    path = Path(__file__).resolve().parents[1] / "scripts" / "package_spark.py"
    spec = importlib.util.spec_from_file_location("package_spark", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_package_spark_includes_job_and_transforms(tmp_path: Path) -> None:
    module = _load_package_spark()
    dest = tmp_path / "spark.zip"
    zip_path = module.package_spark(dest)
    assert zip_path.is_file()
    with zipfile.ZipFile(zip_path) as archive:
        names = set(archive.namelist())
    assert "spark/job.py" in names
    assert "spark/transforms.py" in names
    assert "spark/contract.py" in names
    assert not any("__pycache__" in name for name in names)
