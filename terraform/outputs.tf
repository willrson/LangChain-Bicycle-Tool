# Outputs for Aurora PostgreSQL configuration

output "aurora_cluster_endpoint" {
  description = "Aurora cluster writer endpoint"
  value       = aws_rds_cluster.aurora.endpoint
}

output "aurora_cluster_reader_endpoint" {
  description = "Aurora cluster reader endpoint"
  value       = aws_rds_cluster.aurora.reader_endpoint
}

output "aurora_cluster_port" {
  description = "Aurora cluster port"
  value       = aws_rds_cluster.aurora.port
}

output "database_name" {
  description = "Database name"
  value       = aws_rds_cluster.aurora.database_name
}

output "database_username" {
  description = "Database master username"
  value       = aws_rds_cluster.aurora.master_username
}

output "database_password_ssm_parameter" {
  description = "SSM parameter name containing the database password"
  value       = aws_ssm_parameter.aurora_password.name
}

output "security_group_id" {
  description = "Security group ID for the Aurora cluster"
  value       = aws_security_group.aurora.id
}

output "vpc_id" {
  description = "VPC ID where Aurora cluster is deployed"
  value       = data.aws_vpc.default.id
}

output "connection_string" {
  description = "PostgreSQL connection string (without password)"
  value       = "postgresql://${aws_rds_cluster.aurora.master_username}:PASSWORD@${aws_rds_cluster.aurora.endpoint}:${aws_rds_cluster.aurora.port}/${aws_rds_cluster.aurora.database_name}?sslmode=require"
}

# Output for .env file configuration
output "env_configuration" {
  description = "Environment variables for .env file"
  value = <<-EOT
# Aurora PostgreSQL Database Configuration
POSTGRES_HOST=${aws_rds_cluster.aurora.endpoint}
POSTGRES_PORT=${aws_rds_cluster.aurora.port}
POSTGRES_DATABASE=${aws_rds_cluster.aurora.database_name}
POSTGRES_USERNAME=${aws_rds_cluster.aurora.master_username}
POSTGRES_PASSWORD=<get_from_ssm_parameter>
POSTGRES_SSL_MODE=require
EOT
}

output "cluster_summary" {
  description = "Summary of Aurora cluster configuration"
  value = {
    cluster_identifier      = aws_rds_cluster.aurora.cluster_identifier
    engine                 = aws_rds_cluster.aurora.engine
    engine_version         = aws_rds_cluster.aurora.engine_version
    endpoint               = aws_rds_cluster.aurora.endpoint
    reader_endpoint        = aws_rds_cluster.aurora.reader_endpoint
    port                   = aws_rds_cluster.aurora.port
    database_name          = aws_rds_cluster.aurora.database_name
    instance_count         = var.instance_count
    instance_class         = var.instance_class
    serverless_min_capacity = var.serverless_min_capacity
    serverless_max_capacity = var.serverless_max_capacity
    scaling_enabled        = "Scale-to-zero enabled"
  }
}