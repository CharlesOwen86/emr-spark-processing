# Contributing

Thanks for improving this pipeline. Keep changes small, tested, and free of secrets.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
make install
```

Copy examples, never commit the filled-in files:

```bash
cp .env.example .env
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

## Checks to run locally

```bash
make lint
make test
```

GitHub Actions runs the same Ruff + Pytest job on Python 3.11. Unit tests must pass without PySpark, Java, EMR, or AWS credentials. `python -m spark.local_run` is the no-cluster path.

## Project conventions

- `spark/transforms.py` is the pandas implementation used by tests and `spark.local_run`.
- `spark/job.py` is the PySpark implementation submitted to EMR. Keep filter rules and output layout in `spark/contract.py`.
- Sample Baltimore trips live in `data/raw/trips.csv`; Seattle trips in `data/raw/trips.json`. Extra edge rows stay in `tests/fixtures/`.
- EMR Step JSON is produced by `python -m spark.emr_step --bucket <name>` so scripts and Terraform stay aligned.
- Do not commit `.env`, `terraform.tfvars`, `.pem` keys, tokens, or warehouse dumps.

## Pull requests

1. Branch from `main`.
2. Include tests for transform, path, or EMR step-argument changes.
3. Describe whether you touched the local pandas run, the PySpark job, or AWS Terraform/Steps.
