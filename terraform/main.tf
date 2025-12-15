# Terraform configuration for Aurora PostgreSQL cluster
terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.1"
    }
  }
}

# Configure the AWS Provider
provider "aws" {
  region = var.aws_region
}

# Data source to get available AZs
data "aws_availability_zones" "available" {
  state = "available"
}

# Data source to get default VPC
data "aws_vpc" "default" {
  default = true
}

# Data source to get default subnets
data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

# Generate random password for Aurora cluster
resource "random_password" "aurora_password" {
  length  = 16
  special = true
}

# Create DB subnet group for Aurora
resource "aws_db_subnet_group" "aurora" {
  name       = "${var.project_name}-aurora-subnet-group"
  subnet_ids = data.aws_subnets.default.ids

  tags = {
    Name        = "${var.project_name}-aurora-subnet-group"
    Project     = var.project_name
    Environment = var.environment
  }
}

# Create security group for Aurora cluster
resource "aws_security_group" "aurora" {
  name_prefix = "${var.project_name}-aurora-"
  vpc_id      = data.aws_vpc.default.id

  # Allow PostgreSQL access from specified IP ranges
  dynamic "ingress" {
    for_each = var.allowed_cidr_blocks
    content {
      from_port   = 5432
      to_port     = 5432
      protocol    = "tcp"
      cidr_blocks = [ingress.value]
      description = "PostgreSQL access from ${ingress.value}"
    }
  }

  # Allow all outbound traffic
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "${var.project_name}-aurora-sg"
    Project     = var.project_name
    Environment = var.environment
  }
}

# Create Aurora PostgreSQL cluster
resource "aws_rds_cluster" "aurora" {
  cluster_identifier = "${var.project_name}-aurora"
  
  # Engine configuration
  engine         = "aurora-postgresql"
  engine_version = var.postgres_version
  engine_mode    = "provisioned"
  
  # Serverless v2 scaling configuration
  serverlessv2_scaling_configuration {
    max_capacity = var.serverless_max_capacity
    min_capacity = var.serverless_min_capacity
  }
  
  # Database configuration
  database_name   = var.database_name
  master_username = var.database_username
  master_password = random_password.aurora_password.result
  port           = 5432
  
  # Network configuration
  db_subnet_group_name   = aws_db_subnet_group.aurora.name
  vpc_security_group_ids = [aws_security_group.aurora.id]
  
  # Backup configuration
  backup_retention_period = var.backup_retention_period
  preferred_backup_window = "03:00-04:00"  # UTC
  preferred_maintenance_window = "sun:04:00-sun:05:00"  # UTC
  
  # Storage configuration
  storage_encrypted = true
  

  
  # Security
  deletion_protection = var.deletion_protection
  skip_final_snapshot = !var.final_snapshot_enabled
  final_snapshot_identifier = var.final_snapshot_enabled ? "${var.project_name}-aurora-final-snapshot-${formatdate("YYYY-MM-DD-hhmm", timestamp())}" : null

}

# Create Aurora cluster instances (Serverless v2)
resource "aws_rds_cluster_instance" "aurora_instances" {
  count              = var.instance_count
  identifier         = "${var.project_name}-aurora-${count.index + 1}"
  cluster_identifier = aws_rds_cluster.aurora.id
  instance_class     = "db.serverless"  # Required for Serverless v2
  engine             = aws_rds_cluster.aurora.engine
  engine_version     = aws_rds_cluster.aurora.engine_version
  
  # Network configuration
  publicly_accessible = var.publicly_accessible
  
  # Enable automated minor version upgrades
  auto_minor_version_upgrade = true
  
  tags = {
    Name        = "${var.project_name}-aurora-serverless-${count.index + 1}"
    Project     = var.project_name
    Environment = var.environment
  }
}

# Store database password in AWS Systems Manager Parameter Store
resource "aws_ssm_parameter" "aurora_password" {
  name  = "/${var.project_name}/${var.environment}/aurora/password"
  type  = "SecureString"
  value = random_password.aurora_password.result

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}