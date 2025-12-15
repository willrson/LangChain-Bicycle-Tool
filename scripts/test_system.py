#!/usr/bin/env python3
"""
System test runner for bike-builder project.
Usage: python scripts/test_system.py [--component COMPONENT]
"""

import asyncio
import sys
import os
import argparse
from pathlib import Path

# Add the project root to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

async def run_database_test():
    """Run database connectivity test."""
    print("🗄️  Testing Database Connection")
    print("=" * 40)
    
    # Import and run the database test
    sys.path.insert(0, str(Path(__file__).parent.parent / "tests" / "integration"))
    from test_aurora_connection import test_aurora_connection
    
    return await test_aurora_connection()

async def run_llm_test():
    """Run LLM and tracing test."""
    print("🤖 Testing LLM and Tracing")
    print("=" * 40)
    
    # Import and run the tracing test
    sys.path.insert(0, str(Path(__file__).parent.parent / "tests" / "integration"))
    from test_tracing import test_tracing, test_multiple_calls
    
    success = await test_tracing()
    if success:
        await test_multiple_calls()
    return success

async def run_all_tests():
    """Run all system tests."""
    print("🧪 Running All System Tests")
    print("=" * 50)
    
    tests = [
        ("Database", run_database_test),
        ("LLM & Tracing", run_llm_test),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            results[test_name] = await test_func()
        except Exception as e:
            print(f"❌ {test_name} test failed with error: {e}")
            results[test_name] = False
        print()
    
    # Summary
    print("📊 Test Results Summary")
    print("=" * 30)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print(f"\nOverall: {'✅ ALL TESTS PASSED' if all_passed else '❌ SOME TESTS FAILED'}")
    return all_passed

async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Run bike-builder system tests")
    parser.add_argument(
        "--component", 
        choices=["database", "llm", "all"], 
        default="all",
        help="Component to test (default: all)"
    )
    
    args = parser.parse_args()
    
    if args.component == "database":
        success = await run_database_test()
    elif args.component == "llm":
        success = await run_llm_test()
    else:
        success = await run_all_tests()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    asyncio.run(main())