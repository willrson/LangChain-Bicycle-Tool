#!/usr/bin/env python3
"""
Get database connection information from Terraform outputs.
Usage: python scripts/get_db_info.py [--update-env]
"""

import subprocess
import sys
import json
import argparse
from pathlib import Path

def run_terraform_output(output_name):
    """Get a specific Terraform output."""
    try:
        result = subprocess.run(
            ["terraform", "output", "-raw", output_name],
            cwd="terraform",
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None

def get_db_password():
    """Get database password from AWS SSM."""
    ssm_param = run_terraform_output("database_password_ssm_parameter")
    if not ssm_param:
        return None
    
    try:
        result = subprocess.run(
            ["aws", "ssm", "get-parameter", "--name", ssm_param, "--with-decryption", "--query", "Parameter.Value", "--output", "text"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None

def show_connection_info():
    """Display database connection information."""
    print("🔗 Aurora Database Connection Information")
    print("=" * 50)
    
    # Get Terraform outputs
    endpoint = run_terraform_output("aurora_cluster_endpoint")
    port = run_terraform_output("aurora_cluster_port")
    database = run_terraform_output("database_name")
    username = run_terraform_output("database_username")
    password = get_db_password()
    
    if not all([endpoint, port, database, username]):
        print("❌ Could not retrieve connection information from Terraform")
        print("   Make sure you've deployed the Aurora cluster with Terraform")
        return False
    
    print(f"Host:     {endpoint}")
    print(f"Port:     {port}")
    print(f"Database: {database}")
    print(f"Username: {username}")
    
    if password:
        print(f"Password: {password}")
    else:
        print("Password: ❌ Could not retrieve from SSM")
    
    print("\n📋 Connection String:")
    if password:
        print(f"postgresql://{username}:{password}@{endpoint}:{port}/{database}?sslmode=require")
    else:
        print(f"postgresql://{username}:PASSWORD@{endpoint}:{port}/{database}?sslmode=require")
    
    print("\n📝 Environment Variables:")
    print(f"POSTGRES_HOST={endpoint}")
    print(f"POSTGRES_PORT={port}")
    print(f"POSTGRES_DATABASE={database}")
    print(f"POSTGRES_USERNAME={username}")
    if password:
        print(f"POSTGRES_PASSWORD={password}")
    else:
        print("POSTGRES_PASSWORD=<get_from_ssm>")
    print("POSTGRES_SSL_MODE=require")
    
    return True

def update_env_file():
    """Update .env file with database connection information."""
    print("🔄 Updating .env file with Aurora connection details")
    print("=" * 55)
    
    # Get connection details
    endpoint = run_terraform_output("aurora_cluster_endpoint")
    port = run_terraform_output("aurora_cluster_port")
    database = run_terraform_output("database_name")
    username = run_terraform_output("database_username")
    password = get_db_password()
    
    if not all([endpoint, port, database, username, password]):
        print("❌ Could not retrieve complete connection information")
        return False
    
    # Read current .env file
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file not found")
        return False
    
    # Create backup
    backup_file = Path(f".env.backup.{int(__import__('time').time())}")
    env_file.rename(backup_file)
    print(f"📁 Created backup: {backup_file}")
    
    # Update .env file
    with open(backup_file, 'r') as f:
        content = f.read()
    
    # Replace database configuration
    import re
    
    content = re.sub(r'^POSTGRES_HOST=.*$', f'POSTGRES_HOST={endpoint}', content, flags=re.MULTILINE)
    content = re.sub(r'^POSTGRES_PORT=.*$', f'POSTGRES_PORT={port}', content, flags=re.MULTILINE)
    content = re.sub(r'^POSTGRES_DATABASE=.*$', f'POSTGRES_DATABASE={database}', content, flags=re.MULTILINE)
    content = re.sub(r'^POSTGRES_USERNAME=.*$', f'POSTGRES_USERNAME={username}', content, flags=re.MULTILINE)
    content = re.sub(r'^POSTGRES_PASSWORD=.*$', f'POSTGRES_PASSWORD={password}', content, flags=re.MULTILINE)
    
    # Write updated content
    with open(env_file, 'w') as f:
        f.write(content)
    
    print("✅ .env file updated successfully!")
    print(f"📋 Updated database configuration:")
    print(f"   POSTGRES_HOST={endpoint}")
    print(f"   POSTGRES_PORT={port}")
    print(f"   POSTGRES_DATABASE={database}")
    print(f"   POSTGRES_USERNAME={username}")
    print(f"   POSTGRES_PASSWORD=***hidden***")
    
    return True

def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Get Aurora database connection information from Terraform")
    parser.add_argument('--update-env', action='store_true', help='Update .env file with connection details')
    
    args = parser.parse_args()
    
    if args.update_env:
        success = update_env_file()
        if success:
            print("\n🧪 Test the connection with:")
            print("   python test.py --database")
    else:
        success = show_connection_info()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()