output "s3_bucket" {
  value       = aws_s3_bucket.data.id
  description = "Lake bucket (raw/, scripts/, warehouse/, logs/)"
}

output "raw_csv_prefix" {
  value = "s3://${aws_s3_bucket.data.id}/raw/csv/"
}

output "raw_json_prefix" {
  value = "s3://${aws_s3_bucket.data.id}/raw/json/"
}

output "scripts_prefix" {
  value = "s3://${aws_s3_bucket.data.id}/scripts/"
}

output "warehouse_prefix" {
  value = "s3://${aws_s3_bucket.data.id}/warehouse/trips/"
}

output "emr_logs" {
  value = "s3://${aws_s3_bucket.data.id}/logs/"
}

output "emr_service_role_arn" {
  value = aws_iam_role.emr_service.arn
}

output "emr_ec2_instance_profile_arn" {
  value = aws_iam_instance_profile.emr_ec2.arn
}

output "emr_cluster_id" {
  value       = try(aws_emr_cluster.spark[0].id, null)
  description = "Null unless enable_emr is true"
}

output "emr_master_public_dns" {
  value       = try(aws_emr_cluster.spark[0].master_public_dns, null)
  description = "Primary node DNS for Spark History :18080 and YARN :8088"
}

output "emr_step_example" {
  value = [
    "spark-submit",
    "--deploy-mode", "cluster",
    "--master", "yarn",
    "--py-files", "s3://${aws_s3_bucket.data.id}/scripts/spark.zip",
    "s3://${aws_s3_bucket.data.id}/scripts/spark/job.py",
    "--input", "s3://${aws_s3_bucket.data.id}/raw/csv",
    "--input", "s3://${aws_s3_bucket.data.id}/raw/json",
    "--output", "s3://${aws_s3_bucket.data.id}/warehouse/trips",
  ]
}
