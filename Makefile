PYTHON ?= python

.PHONY: help install test lint fmt run spark package

help:
	@echo "install  pip install requirements-dev.txt"
	@echo "test     pytest (pandas/pyarrow, no AWS)"
	@echo "lint     ruff check"
	@echo "fmt      ruff format"
	@echo "run      local CSV/JSON -> parquet (no Spark)"
	@echo "spark    pyspark job on local files (needs PySpark + Java 8/11/17)"
	@echo "package  zip spark/ for EMR --py-files"

install:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .

fmt:
	$(PYTHON) -m ruff format .

run:
	$(PYTHON) -m spark.local_run

spark:
	$(PYTHON) -m spark.job --master local[*]

package:
	$(PYTHON) scripts/package_spark.py
