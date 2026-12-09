# Optional small EMR cluster. enable_emr defaults to false.

resource "aws_emr_cluster" "spark" {
  count              = var.enable_emr ? 1 : 0
  name               = "${local.name}-emr"
  release_label      = var.emr_release_label
  applications       = ["Spark", "Hadoop"]
  service_role       = aws_iam_role.emr_service.arn
  log_uri            = "s3://${aws_s3_bucket.data.id}/logs/"
  visible_to_all_users = true

  termination_protection            = false
  keep_job_flow_alive_when_no_steps = var.keep_job_flow_alive_when_no_steps

  ec2_attributes {
    subnet_id        = var.subnet_id
    instance_profile = aws_iam_instance_profile.emr_ec2.arn
    key_name         = var.ec2_key_name != "" ? var.ec2_key_name : null
  }

  master_instance_group {
    instance_type = var.master_instance_type
  }

  core_instance_group {
    instance_type  = var.core_instance_type
    instance_count = var.core_instance_count
  }

  configurations_json = jsonencode([
    {
      Classification = "spark-env"
      Configurations = [
        {
          Classification = "export"
          Properties = {
            PYSPARK_PYTHON = "/usr/bin/python3"
          }
        }
      ]
    },
    {
      Classification = "spark-defaults"
      Properties = {
        "spark.sql.session.timeZone" = "UTC"
      }
    }
  ])

  dynamic "auto_termination_policy" {
    for_each = var.idle_timeout_seconds > 0 ? [var.idle_timeout_seconds] : []
    content {
      idle_timeout = auto_termination_policy.value
    }
  }

  # Example EMR Step: Spark job on S3. Off unless enable_emr_step is true.
  dynamic "step" {
    for_each = var.enable_emr_step ? [1] : []
    content {
      name              = "trips-csv-json-to-parquet"
      action_on_failure = "CONTINUE"
      hadoop_jar_step {
        jar = "command-runner.jar"
        args = [
          "spark-submit",
          "--deploy-mode",
          "cluster",
          "--master",
          "yarn",
          "--name",
          "emr-spark-trips",
          "--py-files",
          "s3://${aws_s3_bucket.data.id}/scripts/spark.zip",
          "s3://${aws_s3_bucket.data.id}/scripts/spark/job.py",
          "--input",
          "s3://${aws_s3_bucket.data.id}/raw/csv",
          "--input",
          "s3://${aws_s3_bucket.data.id}/raw/json",
          "--output",
          "s3://${aws_s3_bucket.data.id}/warehouse/trips",
          "--input-format",
          "auto",
        ]
      }
    }
  }

  tags = local.tags

  lifecycle {
    precondition {
      condition     = var.subnet_id != ""
      error_message = "subnet_id is required when enable_emr is true."
    }
  }
}
