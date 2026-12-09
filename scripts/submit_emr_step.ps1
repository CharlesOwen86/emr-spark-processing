# Upload sample data + Spark job to S3 and submit an EMR Step.
# Requires AWS CLI credentials. Does not create a cluster.
#
#   .\scripts\submit_emr_step.ps1 -Bucket your-bucket -ClusterId j-XXXXXXXX
#   .\scripts\submit_emr_step.ps1 -Bucket your-bucket -DryRun

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Bucket,

    [string]$ClusterId = $env:EMR_CLUSTER_ID,

    [string]$Region = $(if ($env:AWS_REGION) { $env:AWS_REGION } elseif ($env:AWS_DEFAULT_REGION) { $env:AWS_DEFAULT_REGION } else { "us-east-1" }),

    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "Packaging spark.zip"
python scripts/package_spark.py | Out-Null

Write-Host "Uploading scripts and sample data to s3://$Bucket"
aws s3 cp "$Root\dist\spark.zip" "s3://$Bucket/scripts/spark.zip" --region $Region
aws s3 cp "$Root\spark\job.py" "s3://$Bucket/scripts/spark/job.py" --region $Region
aws s3 cp "$Root\data\raw\trips.csv" "s3://$Bucket/raw/csv/trips.csv" --region $Region
aws s3 cp "$Root\data\raw\trips.json" "s3://$Bucket/raw/json/trips.json" --region $Region

$StepJson = python -m spark.emr_step --bucket $Bucket
$Tmp = Join-Path $env:TEMP "emr-step-$Bucket.json"
Set-Content -Path $Tmp -Value $StepJson -Encoding utf8

Write-Host "EMR step payload written to $Tmp"
Get-Content $Tmp

if ($DryRun) {
    Write-Host "Dry run: not calling aws emr add-steps"
    exit 0
}

if (-not $ClusterId) {
    throw "ClusterId is required unless -DryRun is set. Pass -ClusterId or set EMR_CLUSTER_ID."
}

aws emr add-steps --cluster-id $ClusterId --steps "file://$Tmp" --region $Region
Write-Host "Submitted. Watch the EMR console Steps tab, Spark History Server :18080, and YARN :8088."
