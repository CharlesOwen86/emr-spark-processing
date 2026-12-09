# Apache Spark processing on AWS EMR

Batch job that reads **city transit trips** from CSV and JSON, drops bad rows, and writes **Snappy parquet** partitioned by `city` and `dt`. The same `spark/job.py` runs on this PC (`local[*]`, file paths) or on **Amazon EMR** (`yarn`, `s3://` via EMRFS). **EMR Steps** submit the job through `command-runner.jar` so you do not need SSH.

This repository recreates the architecture from CodeWithYu’s [Apache Spark Processing with AWS EMR | Data Engineering Project](https://www.youtube.com/playlist?list=PL_Ct8Cox2p8WjETeFftZePYTvuTRDx5h-) (~39 min) on the playlist [AWS End to End Data Engineering Projects](https://www.youtube.com/watch?v=LSlt6iVI_9Y&list=PL_Ct8Cox2p8WjETeFftZePYTvuTRDx5h-). Syllabus coverage: EMR setup, Cloud9, Spark job with S3, submit jobs, Spark/Hadoop UI, EMR Steps, results. It is **original code**, not a copy of paid/buymeacoffee sources.

Sibling of `C:\Users\thoma\OneDrive\Documents\data-projects\reddit-aws-pipeline` and `C:\Users\thoma\OneDrive\Documents\data-projects\smart-city-realtime-pipeline`. Do not mix the trees.

## Architecture

```mermaid
flowchart LR
  subgraph Samples["Sample data"]
    CSV[data/raw/trips.csv<br/>Baltimore]
    JSON[data/raw/trips.json<br/>Seattle]
  end

  subgraph Local["This Windows PC — no AWS"]
    Pandas["python -m spark.local_run<br/>pandas + pyarrow"]
    Pytest[pytest + ruff]
    ParquetLocal[data/warehouse/trips<br/>detail + summary parquet]
  end

  subgraph AWS["AWS — optional"]
    S3[S3 raw/csv raw/json<br/>scripts/ warehouse/ logs/]
    EMR[EMR cluster Spark + Hadoop]
    Steps[EMR Steps<br/>command-runner.jar spark-submit]
    C9[Cloud9 SSH to primary]
    UI[Spark History :18080<br/>YARN RM :8088]
  end

  CSV --> Pandas
  JSON --> Pandas
  Pandas --> ParquetLocal
  Pytest --> Pandas
  CSV --> S3
  JSON --> S3
  S3 --> EMR
  Steps --> EMR
  C9 --> EMR
  EMR --> S3
  EMR --> UI
```

## How to run locally without AWS

Unit tests and the parquet demo need only Python 3.11 (3.10 works on this machine). **No EMR, no keys, no Java, no PySpark.**

```powershell
cd C:\Users\thoma\OneDrive\Documents\data-projects\emr-spark-processing
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements-dev.txt
copy .env.example .env
python -m pytest
python -m spark.local_run
```

That unions `data/raw/trips.csv` + `data/raw/trips.json`, drops empty ids / negative durations / >24h trips, and writes:

- `data/warehouse/trips/detail/` partitioned by `city=Baltimore|Seattle` and `dt=YYYY-MM-DD`
- `data/warehouse/trips/summary/part-00000.parquet` (`city`, `dt`, `mode`, counts, fares)

Optional PySpark on the same files (needs a JDK Spark accepts, typically 8/11/17 — Java 25 on this PC may not work):

```powershell
python -m pip install pyspark==3.5.3
python -m spark.job --master local[*] --input data/raw --output data/warehouse/trips
```

## How EMR Steps work

An **EMR Step** is a unit of work the cluster runs on YARN. You do not SSH in. The control plane copies your args to the primary node and executes them.

This project uses `command-runner.jar` (EMR-provided) with a `spark-submit` argument list:

1. Upload `spark/job.py`, `dist/spark.zip` (`--py-files` so `import spark.*` works), and sample objects to S3.
2. Call `aws emr add-steps --cluster-id j-xxx --steps file://payload.json`.
3. EMR launches a Spark application in **cluster** deploy mode on **YARN**.
4. The job reads `s3://bucket/raw/csv` and `s3://bucket/raw/json`, writes parquet under `s3://bucket/warehouse/trips/`.
5. Watch **Steps** in the EMR console. Logs go to `s3://bucket/logs/`. Spark History Server (`:18080`) and YARN ResourceManager (`:8088`) show stages and containers — see [cloud9/NOTES.md](cloud9/NOTES.md).

Generate the JSON (no AWS call):

```powershell
python -m spark.emr_step --bucket YOUR_BUCKET
```

Submit (needs a running cluster id):

```powershell
.\scripts\submit_emr_step.ps1 -Bucket YOUR_BUCKET -ClusterId j-XXXXXXXX
.\scripts\submit_emr_step.ps1 -Bucket YOUR_BUCKET -DryRun
```

Bash equivalent: `scripts/submit_emr_step.sh`. Terraform can attach the same step at cluster create time (`enable_emr_step = true`).

## Playlist coverage

| Source | What this repo implements |
| --- | --- |
| Setting up EMR on AWS | Terraform `aws_emr_cluster` (default **off**), small 1 master + 1 core `m5.xlarge`, Spark + Hadoop, idle timeout |
| Setting up Cloud9 | Notes only — [cloud9/NOTES.md](cloud9/NOTES.md) PEM, SSH, UI tunnels. No Cloud9 resource (extra EC2) |
| Spark job with S3 | `spark/job.py` reads CSV/JSON, writes parquet; S3 prefixes `raw/`, `scripts/`, `warehouse/` |
| Submitting jobs | Interactive `spark-submit` from Cloud9 **or** `python -m spark.job` locally |
| Spark and Hadoop UI | Ports and tunnels documented (History 18080, YARN 8088, HDFS 9870) |
| EMR Steps | `command-runner.jar` payload, `.ps1` / `.sh` submit scripts, Terraform `step` block |
| Results | Partitioned parquet detail + city/day/mode summary |

## Repository layout

```
spark/           PySpark job, pandas local_run, EMR step JSON builder
data/raw         committed CSV (Baltimore) + JSON (Seattle) samples
data/warehouse   local parquet output (gitignored)
scripts/         package zip, submit_emr_step.ps1 / .sh, step JSON example
terraform/       S3, IAM, optional EMR cluster + optional step
cloud9/          SSH and Spark/Hadoop UI notes
tests/           fixtures; no live EMR
```

## AWS (optional)

S3 + IAM always; the cluster stays off until you set `enable_emr = true` and pass a `subnet_id`.

```powershell
cd terraform
copy terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
```

**Always created:** S3 lake (`raw/csv/`, `raw/json/`, `scripts/`, `warehouse/`, `logs/`), EMR service role (`AmazonEMRServicePolicy_v2`), EC2 instance profile with bucket access + SSM.

**Parameterized (default off / small):**

| Variable | Default | Meaning |
| --- | --- | --- |
| `enable_emr` | `false` | Create the cluster (EC2 charges) |
| `enable_emr_step` | `false` | Attach the sample Spark step at launch |
| `core_instance_count` | `1` | Single core node |
| `master_instance_type` / `core_instance_type` | `m5.xlarge` | Smallest practical Spark pair |
| `idle_timeout_seconds` | `3600` | Auto-terminate when idle |
| `ec2_key_name` | `""` | Only if you SSH from Cloud9 |

Then upload and submit:

```powershell
.\scripts\submit_emr_step.ps1 -Bucket (terraform -chdir=terraform output -raw s3_bucket) -ClusterId (terraform -chdir=terraform output -raw emr_cluster_id)
```

Terminate the cluster when you are done. EMR is billed for every hour the master/core instances run.

## Configuration

| File | Purpose |
| --- | --- |
| `.env.example` | Local paths and optional AWS. Copy to `.env` (gitignored) |
| `terraform/terraform.tfvars.example` | Region, enable flags, subnet. Copy to `terraform.tfvars` |
| `scripts/emr_step.json.example` | `REPLACE_BUCKET` template matching `spark.emr_step` |

## License

MIT — see [LICENSE](LICENSE).
