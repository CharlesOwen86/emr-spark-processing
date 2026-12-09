variable "project_name" {
  type        = string
  description = "Name prefix for AWS resources"
  default     = "emr-spark"
}

variable "environment" {
  type        = string
  description = "Environment tag (dev, staging, prod)"
  default     = "dev"
}

variable "aws_region" {
  type        = string
  description = "AWS region for all resources"
  default     = "us-east-1"
}

variable "bucket_name" {
  type        = string
  description = "Optional S3 bucket name. Leave empty to generate a unique name."
  default     = ""
}

variable "enable_emr" {
  type        = bool
  description = "Create a small EMR Spark cluster. Default off to avoid EC2 charges."
  default     = false
}

variable "enable_emr_step" {
  type        = bool
  description = "Attach a sample Spark EMR Step when the cluster is created."
  default     = false
}

variable "subnet_id" {
  type        = string
  description = "Subnet for EMR EC2 instances. Required when enable_emr is true."
  default     = ""
}

variable "ec2_key_name" {
  type        = string
  description = "Optional EC2 key pair for SSH from Cloud9 to the EMR primary node."
  default     = ""
}

variable "emr_release_label" {
  type        = string
  description = "EMR release with Spark + Hadoop"
  default     = "emr-6.15.0"
}

variable "master_instance_type" {
  type        = string
  default     = "m5.xlarge"
}

variable "core_instance_type" {
  type        = string
  default     = "m5.xlarge"
}

variable "core_instance_count" {
  type        = number
  description = "Keep at 1 for the small default cluster"
  default     = 1
}

variable "keep_job_flow_alive_when_no_steps" {
  type        = bool
  description = "Leave the cluster running after steps (needed for SSH / Spark UI). Set false for step-only jobs."
  default     = true
}

variable "idle_timeout_seconds" {
  type        = number
  description = "EMR auto-termination idle timeout (60–604800). 0 disables the policy."
  default     = 3600
}

variable "tags" {
  type    = map(string)
  default = {}
}
