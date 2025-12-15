#!/usr/bin/env python3
"""
Bike Builder Test Runner

A comprehensive test runner for the bike-builder project that provides easy access
to unit tests, integration tests, and system verification.

Usage:
    python test.py                    # Run all tests (unit + integration)
    python test.py --unit             # Run unit tests only
    python test.py --integration      # Run integration tests only
    python test.py --system           # Run system tests (same as integration)
    python test.py --quick            # Run unit tests (alias for --unit)
    python test.py --database         # Test database connectivity only
    python test.py --llm              # Test LLM and tracing only
    python test.py --help             # Show this help message
"""

import sys
import subprocess
import argparse
import asyncio
from pathlib import Path

# Colors for output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    """Print a colored header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")

def print_success(text):
    """Print success message."""
    print(f"{Colors.OKGREEN}✅ {text}{Colors.ENDC}")

def print_error(text):
    """Print error message."""
    print(f"{Colors.FAIL}❌ {text}{Colors.ENDC}")

def print_info(text):
    """Print info message."""
    print(f"{Colors.OKBLUE}ℹ️  {text}{Colors.ENDC}")

def run_command(cmd, description, cwd=None):
    """Run a command and return success status."""
    print(f"{Colors.OKCYAN}🔄 {description}...{Colors.ENDC}")
    
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode == 0:
            print_success(f"{description} completed successfully")
            if result.stdout.strip():
                print(f"{Colors.OKBLUE}{result.stdout}{Colors.ENDC}")
            return True
        else:
            print_error(f"{description} failed")
            if result.stderr.strip():
                print(f"{Colors.FAIL}{result.stderr}{Colors.ENDC}")
            if result.stdout.strip():
                print(f"{Colors.WARNING}{result.stdout}{Colors.ENDC}")
            return False
            
    except subprocess.TimeoutExpired:
        print_error(f"{description} timed out after 5 minutes")
        return False
    except Exception as e:
        print_error(f"{description} failed with error: {e}")
        return False

def check_environment():
    """Check if the environment is properly set up."""
    print_header("Environment Check")
    
    # Check if virtual environment is activated
    if not hasattr(sys, 'real_prefix') and not (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix):
        print_error("Virtual environment not activated")
        print_info("Please run: source venv/bin/activate")
        return False
    
    print_success("Virtual environment is activated")
    
    # Check if .env file exists
    if not Path('.env').exists():
        print_error(".env file not found")
        print_info("Please create .env file with your configuration")
        return False
    
    print_success(".env file found")
    
    # Check if required packages are installed
    try:
        import pytest
        import asyncpg
        import langchain
        print_success("Required packages are installed")
    except ImportError as e:
        print_error(f"Missing required package: {e}")
        print_info("Please run: pip install -r requirements.txt")
        return False
    
    return True

def run_unit_tests():
    """Run unit tests."""
    print_header("Unit Tests")
    print_info("Running fast unit tests (no external dependencies)")
    
    cmd = "pytest tests/ --ignore=tests/integration/ -v --tb=short"
    return run_command(cmd, "Unit tests")

def run_integration_tests():
    """Run integration tests."""
    print_header("Integration Tests")
    print_info("Running integration tests (requires external services)")
    
    cmd = "python scripts/test_system.py"
    return run_command(cmd, "Integration tests")

def run_database_tests():
    """Run database connectivity tests."""
    print_header("Database Tests")
    print_info("Testing Aurora Serverless v2 connectivity")
    
    cmd = "python scripts/test_system.py --component database"
    return run_command(cmd, "Database connectivity tests")

def run_llm_tests():
    """Run LLM and tracing tests."""
    print_header("LLM & Tracing Tests")
    print_info("Testing OpenAI and LangSmith integration")
    
    cmd = "python scripts/test_system.py --component llm"
    return run_command(cmd, "LLM and tracing tests")

def run_all_tests():
    """Run all tests."""
    print_header("Complete Test Suite")
    print_info("Running all unit and integration tests")
    
    results = []
    
    # Run unit tests first (fast)
    results.append(("Unit Tests", run_unit_tests()))
    
    # Run integration tests
    results.append(("Integration Tests", run_integration_tests()))
    
    # Print summary
    print_header("Test Results Summary")
    
    all_passed = True
    for test_name, passed in results:
        if passed:
            print_success(f"{test_name}: PASSED")
        else:
            print_error(f"{test_name}: FAILED")
            all_passed = False
    
    if all_passed:
        print_success("🎉 All tests passed!")
    else:
        print_error("💥 Some tests failed!")
    
    return all_passed

def show_help():
    """Show help message."""
    print(__doc__)

def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description="Bike Builder Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python test.py                 # Run all tests
  python test.py --unit          # Quick unit tests only
  python test.py --integration   # Integration tests only
  python test.py --database      # Database connectivity only
  python test.py --llm           # LLM and tracing only
        """
    )
    
    parser.add_argument('--unit', '--quick', action='store_true', 
                       help='Run unit tests only (fast)')
    parser.add_argument('--integration', '--system', action='store_true',
                       help='Run integration tests only')
    parser.add_argument('--database', action='store_true',
                       help='Test database connectivity only')
    parser.add_argument('--llm', action='store_true',
                       help='Test LLM and tracing only')
    parser.add_argument('--no-env-check', action='store_true',
                       help='Skip environment validation')
    
    args = parser.parse_args()
    
    # Show help if no arguments
    if len(sys.argv) == 1:
        args.unit = False
        args.integration = False
        run_all = True
    else:
        run_all = False
    
    # Environment check
    if not args.no_env_check:
        if not check_environment():
            print_error("Environment check failed. Use --no-env-check to skip.")
            sys.exit(1)
    
    # Determine what to run
    success = True
    
    if args.unit:
        success = run_unit_tests()
    elif args.integration:
        success = run_integration_tests()
    elif args.database:
        success = run_database_tests()
    elif args.llm:
        success = run_llm_tests()
    elif run_all:
        success = run_all_tests()
    else:
        show_help()
        sys.exit(0)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()