# Scripts Directory

This directory contains utility scripts for the bike-builder project.

## 📁 Current Scripts

### **`test_system.py`** - Integration Testing
Runs integration tests that require external services (Aurora, OpenAI, LangSmith).

```bash
# Run all integration tests
python scripts/test_system.py

# Test specific components
python scripts/test_system.py --component database
python scripts/test_system.py --component llm
```

**Note**: Use the root `test.py` script instead for better experience.

### **`get_db_info.py`** - Database Connection Helper
Retrieves Aurora database connection information from Terraform outputs.

```bash
# Show connection information
python scripts/get_db_info.py

# Update .env file with connection details
python scripts/get_db_info.py --update-env
```

## 🎯 Recommended Workflow

### **For Testing**
Use the root test runner instead of scripts directly:
```bash
python test.py --database    # Instead of scripts/test_system.py --component database
python test.py --llm         # Instead of scripts/test_system.py --component llm
```

### **For Database Setup**
1. Deploy with Terraform:
   ```bash
   cd terraform
   terraform apply
   ```

2. Get connection info:
   ```bash
   python scripts/get_db_info.py
   ```

3. Update .env file (optional):
   ```bash
   python scripts/get_db_info.py --update-env
   ```

4. Test connection:
   ```bash
   python test.py --database
   ```

## 🗑️ Removed Scripts

The following scripts were removed as they're redundant when using Terraform directly:

- ❌ `deploy_aurora.sh` - Use `terraform apply` instead
- ❌ `create_aurora_cluster.sh` - Use `terraform apply` instead  
- ❌ `update_env_from_aurora.sh` - Replaced with `get_db_info.py`

## 💡 Why This is Better

### **Before** (Redundant)
```bash
./scripts/deploy_aurora.sh           # Wrapper around terraform
./scripts/update_env_from_aurora.sh  # Complex bash script
```

### **After** (Direct)
```bash
cd terraform && terraform apply     # Direct Terraform usage
python scripts/get_db_info.py      # Simple Python helper
```

### **Benefits**
- ✅ **Less Complexity**: Fewer scripts to maintain
- ✅ **Direct Control**: Use Terraform commands directly
- ✅ **Better Tooling**: Python scripts are more reliable than bash
- ✅ **Clear Purpose**: Each script has a single, focused responsibility