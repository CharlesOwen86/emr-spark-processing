#!/usr/bin/env bash
# Upload sample data + Spark job to S3 and submit an EMR Step.
#   ./scripts/submit_emr_step.sh --bucket your-bucket --cluster-id j-XXXXXXXX
#   ./scripts/submit_emr_step.sh --bucket your-bucket --dry-run
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BUCKET=""
CLUSTER_ID="${EMR_CLUSTER_ID:-}"
REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-us-east-1}}"
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --bucket) BUCKET="$2"; shift 2 ;;
    --cluster-id) CLUSTER_ID="$2"; shift 2 ;;
    --region) REGION="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$BUCKET" ]]; then
  echo "--bucket is required" >&2
  exit 2
fi

python scripts/package_spark.py >/dev/null

aws s3 cp "$ROOT/dist/spark.zip" "s3://$BUCKET/scripts/spark.zip" --region "$REGION"
aws s3 cp "$ROOT/spark/job.py" "s3://$BUCKET/scripts/spark/job.py" --region "$REGION"
aws s3 cp "$ROOT/data/raw/trips.csv" "s3://$BUCKET/raw/csv/trips.csv" --region "$REGION"
aws s3 cp "$ROOT/data/raw/trips.json" "s3://$BUCKET/raw/json/trips.json" --region "$REGION"

TMP="$(mktemp)"
python -m spark.emr_step --bucket "$BUCKET" > "$TMP"
echo "EMR step payload: $TMP"
cat "$TMP"

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "Dry run: not calling aws emr add-steps"
  exit 0
fi

if [[ -z "$CLUSTER_ID" ]]; then
  echo "--cluster-id is required unless --dry-run" >&2
  exit 2
fi

aws emr add-steps --cluster-id "$CLUSTER_ID" --steps "file://$TMP" --region "$REGION"
echo "Submitted. Watch EMR Steps, Spark History :18080, and YARN :8088."
