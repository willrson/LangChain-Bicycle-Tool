# Variables for Aurora PostgreSQL configuration

variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "bike-builder"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "postgres_version" {
  description = "Aurora PostgreSQL version"
  type        = string
  default     = "17.4"
}

variable "instance_class" {
  description = "Aurora instance class (use db.serverless for Serverless v2)"
  type        = string
  default     = "db.serverless"  # Serverless v2
}

variable "instance_count" {
  description = "Number of Aurora instances (1 for single-AZ, 2+ for multi-AZ)"
  type        = number
  default     = 1
}

# Serverless v2 scaling configuration
variable "serverless_min_capacity" {
  description = "Minimum Aurora Serverless v2 capacity (0.5 to 128 ACUs). Set to 0 for scale-to-zero"
  type        = number
  default     = 0  # Scale to zero when not in use
}

variable "serverless_max_capacity" {
  description = "Maximum Aurora Serverless v2 capacity (0.5 to 128 ACUs)"
  type        = number
  default     = 4  # Up to 4 ACUs for development
}

variable "database_name" {
  description = "Name of the database to create"
  type        = string
  default     = "bike_builder"
}

variable "database_username" {
  description = "Master username for the database"
  type        = string
  default     = "bike_builder_admin"
}

variable "backup_retention_period" {
  description = "Number of days to retain backups"
  type        = number
  default     = 7
}

variable "deletion_protection" {
  description = "Enable deletion protection"
  type        = bool
  default     = false  # Set to true for production
}

variable "final_snapshot_enabled" {
  description = "Create final snapshot when deleting"
  type        = bool
  default     = false  # Set to true for production
}

variable "allowed_cidr_blocks" {
  description = "CIDR blocks allowed to access the database"
  type        = list(string)
  default     = ["0.0.0.0/0"]  # WARNING: Open access - restrict for production
}

variable "publicly_accessible" {
  description = "Whether Aurora instances should be publicly accessible"
  type        = bool
  default     = true  # Required for external access
}