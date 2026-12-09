# Cloud9 + EMR Spark / Hadoop UI

The CodeWithYu video uses **AWS Cloud9** as a Linux IDE in the same account (often the same VPC) to SSH onto the EMR **primary** node and submit Spark jobs by hand before switching to **EMR Steps**.

This repo does **not** create a Cloud9 environment (another always-on EC2 box). Use Cloud9 only if you want the video’s SSH workflow.

## One-time Cloud9 setup (matches the video)

1. Create a Cloud9 environment in the same region as the EMR cluster.
2. Upload your `.pem` (the `ec2_key_name` pair from Terraform) into Cloud9. Never commit it.
3. Lock down the key and SSH to the EMR primary DNS (`terraform output emr_master_public_dns`):

```bash
chmod 400 emr-spark-key.pem
ssh -i emr-spark-key.pem hadoop@ec2-xx-xx-xx-xx.compute-1.amazonaws.com
```

4. On the primary node, the sample interactive submit looks like:

```bash
spark-submit --master yarn --deploy-mode client \
  s3://YOUR_BUCKET/scripts/spark/job.py \
  --py-files s3://YOUR_BUCKET/scripts/spark.zip \
  --input s3://YOUR_BUCKET/raw/csv \
  --input s3://YOUR_BUCKET/raw/json \
  --output s3://YOUR_BUCKET/warehouse/trips
```

Prefer **EMR Steps** (`scripts/submit_emr_step.ps1`) for anything you want to repeat. Steps use `command-runner.jar` on the cluster so you do not need SSH.

Session Manager is already allowed on the instance profile (`AmazonSSMManagedInstanceCore`) if you would rather skip Cloud9 and PEM files.

## Spark and Hadoop UIs

Open these from an SSH tunnel (Cloud9 or local) to the primary node, or from the EMR console **Application user interfaces** / **Persistent Spark History Server**.

| UI | Default port | What you see |
| --- | --- | --- |
| YARN ResourceManager (Hadoop) | 8088 | Apps, containers, cluster memory |
| HDFS NameNode | 9870 | Filesystem (ephemeral; we write to S3 instead) |
| Spark History Server | 18080 | Completed Spark jobs, stages, SQL |
| Running Spark app | 4040 | Live stages for a `spark-submit` still in flight |
| MapReduce JobHistory | 19888 | Hadoop MR history (this job is Spark-only) |

Example tunnel from Cloud9 or your PC:

```bash
ssh -i emr-spark-key.pem -N \
  -L 8088:localhost:8088 \
  -L 18080:localhost:18080 \
  -L 4040:localhost:4040 \
  hadoop@ec2-xx-xx-xx-xx.compute-1.amazonaws.com
```

Then browse http://localhost:8088 and http://localhost:18080.

EMR logs also land in `s3://<bucket>/logs/` (Terraform `log_uri`). Step stdout/stderr is under `containers/` and `steps/`.
