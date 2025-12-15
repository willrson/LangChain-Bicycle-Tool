# Aurora Serverless v2 PostgreSQL Configuration

This Terraform configuration creates an AWS Aurora Serverless v2 PostgreSQL cluster with scale-to-zero capabilities for the bike-builder project.

## 🎯 What This Creates

- **Aurora Serverless v2 PostgreSQL 17.4** cluster
- **Scale-to-Zero**: Automatically scales down to 0 ACUs when idle (saves money!)
- **Auto-Scaling**: Scales from 0-4 ACUs based on demand
- **Encrypted Storage**: All data encrypted at rest
- **Secure Access**: Security group configured for your IP
- **No Monitoring**: Clean, simple setup without extra costs

## Prerequisites

1. **AWS CLI configured** with your IAM user credentials
2. **Terraform installed** (version >= 1.0)
3. **Appropriate IAM permissions** for creating Aurora Serverless resources

## Required IAM Permissions

Your IAM user needs the following permissions:
- `rds:*`
- `ec2:DescribeVpcs`
- `ec2:DescribeSubnets`
- `ec2:DescribeAvailabilityZones`
- `ec2:CreateSecurityGroup`
- `ec2:AuthorizeSecurityGroupIngress`
- `ec2:DescribeSecurityGroups`
- `ssm:PutParameter`
- `ssm:GetParameter`

## Quick Start

1. **Initialize Terraform**:
   ```bash
   terraform init
   ```

3. **Plan the deployment**:
   ```bash
   terraform plan
   ```

4. **Apply the configuration**:
   ```bash
   terraform apply
   ```

5. **Get the database password**:
   ```bash
   aws ssm get-parameter --name "/bike-builder/dev/aurora/password" --with-decryption --query "Parameter.Value" --output text
   ```

## Aurora Serverless v2 Configuration

### Serverless Scaling (ACUs - Aurora Capacity Units)
- **0 ACUs**: Paused state (scale-to-zero) - **$0 cost**
- **0.5 ACUs**: ~0.25 vCPU, 1GB RAM
- **1 ACU**: ~0.5 vCPU, 2GB RAM  
- **4 ACUs**: ~2 vCPU, 8GB RAM (default max for development)

### Scaling Behavior
- **Automatic**: Scales up/down based on CPU and memory usage
- **Fast Wake-up**: Resumes from zero in 15-30 seconds
- **Cost Efficient**: Pay only for actual usage (~$0.12/ACU-hour)

### Storage & Backup
- **Auto-Scaling Storage**: Starts at 1GB, grows as needed
- **Encrypted by Default**: All data encrypted at rest
- **Point-in-Time Recovery**: 7-day backup retention
- **No Storage Costs**: Until you exceed free tier limits

## Security Configuration

⚠️ **IMPORTANT**: The default configuration allows database access from your IP only.

### Override Variables (Optional)

If you need to customize settings, create a `terraform.tfvars` file:

```hcl
# terraform.tfvars (only if you need to override defaults)

# For production
deletion_protection = true
final_snapshot_enabled = true
serverless_max_capacity = 8

# For different IP access
allowed_cidr_blocks = ["YOUR.IP.ADDRESS/32"]
```

### Production Considerations
```hcl
# Production overrides in terraform.tfvars
deletion_protection = true
final_snapshot_enabled = true
serverless_max_capacity = 16  # Higher capacity for production
backup_retention_period = 30
```

## Outputs

After deployment, Terraform will output:
- Aurora cluster endpoints (writer and reader)
- Database connection details
- SSM parameter name for password
- Environment variables for your `.env` file

## Updating Your .env File

After deployment, update your `.env` file:

```bash
# Get the password from SSM
PASSWORD=$(aws ssm get-parameter --name "/bike-builder/dev/aurora/password" --with-decryption --query "Parameter.Value" --output text)

# Get connection details
terraform output env_configuration
```

## 💰 Cost Benefits (Serverless v2)

### **Scale-to-Zero Savings**
- **Development**: $0 when you're not coding (nights, weekends)
- **Testing**: Only pay during actual test execution
- **Staging**: Automatically pauses between deployments

### **Usage-Based Pricing**
- **Compute**: ~$0.12 per ACU-hour (only when active)
- **Storage**: Pay for actual data stored (~$0.10/GB/month)
- **Backup**: First 100% of storage is free
- **Typical Dev Cost**: $5-50/month vs $200+ for traditional Aurora

### **Cost Examples**
- **Idle 20 hours/day**: ~$15/month (vs $200+ always-on)
- **Light development**: ~$25/month
- **Heavy usage**: ~$100/month (still cheaper than provisioned)

## 📊 Serverless v2 Features

### **Automatic Scaling**
- **CPU-Based**: Scales up when CPU usage is high
- **Memory-Based**: Scales up when memory pressure increases  
- **Connection-Based**: Handles connection spikes automatically
- **Predictive**: Can pre-scale based on patterns

### **Monitoring (Disabled for Simplicity)**
- **CloudWatch Metrics**: Basic metrics included
- **Performance Insights**: Disabled to reduce costs
- **Enhanced Monitoring**: Disabled to keep it simple
- **Custom Metrics**: Available if needed

### **Backup & Recovery**
- **Automated Backups**: 7-day point-in-time recovery
- **Continuous Backup**: Transaction log backup to S3
- **Cross-Region**: Can be configured for disaster recovery

## Cleanup

To destroy the infrastructure:

```bash
terraform destroy
```

⚠️ **Warning**: This will permanently delete your Aurora Serverless v2 cluster unless you have snapshots enabled.

## Troubleshooting

### Connection Issues
1. **Wait for Wake-up**: Aurora Serverless v2 may take 15-30 seconds to wake from zero
2. **Check Security Group**: Ensure port 5432 is open from your IP
3. **Verify Status**: Cluster should be in "available" state
4. **Test Connection**: Use `python test.py --database`

### Scaling Issues
1. **Slow Response**: May indicate scaling up from zero (normal)
2. **Capacity Limits**: Check if hitting max_capacity (4 ACUs default)
3. **Scaling Frequency**: Frequent scaling may indicate need for higher min_capacity

### Cost Optimization
1. **Monitor Usage**: Check ACU-hours in CloudWatch
2. **Adjust Capacity**: Tune min/max capacity based on usage patterns
3. **Development**: Keep min_capacity = 0 for maximum savings
4. **Production**: Set min_capacity > 0 for consistent performance