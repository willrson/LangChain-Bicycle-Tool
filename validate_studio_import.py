#!/usr/bin/env python3
"""
Validation script for LangGraph Studio import.
Run this before importing to ensure everything works correctly.
"""

import asyncio
import os
import sys
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def check_environment():
    """Check if required environment variables are set."""
    print("🔍 Checking Environment Variables...")
    
    required_vars = ["OPENAI_API_KEY"]
    optional_vars = ["LANGSMITH_API_KEY", "LANGSMITH_PROJECT"]
    
    missing_required = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_required.append(var)
        else:
            print(f"   ✅ {var}: Set")
    
    for var in optional_vars:
        if os.getenv(var):
            print(f"   ✅ {var}: Set")
        else:
            print(f"   ⚠️  {var}: Not set (optional)")
    
    if missing_required:
        print(f"   ❌ Missing required variables: {missing_required}")
        return False
    
    return True


def test_imports():
    """Test that all required modules can be imported."""
    print("\n📦 Testing Imports...")
    
    try:
        # Test main graph import
        from studio_graph import graph, GRAPH_METADATA
        print("   ✅ studio_graph: Imported successfully")
        
        # Test alternative import
        from langgraph_studio_app import create_bike_builder_graph
        print("   ✅ langgraph_studio_app: Imported successfully")
        
        # Test core components
        from bike_builder.agents.state import BikeBuilderState, StateManager
        print("   ✅ BikeBuilderState: Imported successfully")
        
        from bike_builder.config import BikeBuilderConfig
        print("   ✅ BikeBuilderConfig: Imported successfully")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Import error: {e}")
        return False


async def test_graph_execution():
    """Test that the graph can execute successfully."""
    print("\n🚀 Testing Graph Execution...")
    
    try:
        from studio_graph import graph
        from bike_builder.agents.state import StateManager
        
        # Test with ultra triathlon scenario
        test_input = "I need a bike for ultra triathlon with aerodynamic priorities"
        initial_state = StateManager.initialize_state(test_input)
        
        print(f"   📝 Test input: '{test_input}'")
        print("   ⏳ Running graph...")
        
        # Execute the graph
        result = await graph.ainvoke(initial_state)
        
        # Check results
        if result.get("final_specification"):
            print("   ✅ Final specification generated")
        else:
            print("   ⚠️  No final specification (may be due to errors)")
        
        if result.get("errors"):
            print(f"   ⚠️  Errors encountered: {len(result['errors'])}")
            for error in result["errors"][:3]:  # Show first 3 errors
                print(f"      - {error}")
        else:
            print("   ✅ No errors")
        
        if result.get("rider_weight"):
            print(f"   ✅ Rider weight determined: {result['rider_weight']} kg")
        
        if result.get("calculated_gear_ratios"):
            print(f"   ✅ Gear ratios calculated: {len(result['calculated_gear_ratios'])} gears")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Execution error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_studio_compatibility():
    """Test LangGraph Studio specific compatibility."""
    print("\n🎨 Testing LangGraph Studio Compatibility...")
    
    try:
        # Test langgraph.json exists and is valid
        import json
        
        if os.path.exists("langgraph.json"):
            with open("langgraph.json", "r") as f:
                config = json.load(f)
            print("   ✅ langgraph.json: Valid JSON")
            
            if "graphs" in config:
                print(f"   ✅ Graphs defined: {list(config['graphs'].keys())}")
            else:
                print("   ⚠️  No graphs defined in langgraph.json")
        else:
            print("   ⚠️  langgraph.json not found")
        
        # Test pyproject.toml exists
        if os.path.exists("pyproject.toml"):
            print("   ✅ pyproject.toml: Found")
        else:
            print("   ⚠️  pyproject.toml not found")
        
        # Test graph metadata
        from studio_graph import GRAPH_METADATA
        
        required_metadata = ["title", "description", "input_schema", "output_schema"]
        for key in required_metadata:
            if key in GRAPH_METADATA:
                print(f"   ✅ Metadata.{key}: Present")
            else:
                print(f"   ❌ Metadata.{key}: Missing")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Compatibility error: {e}")
        return False


def print_import_instructions():
    """Print final import instructions for LangGraph Studio."""
    print("\n📋 LangGraph Studio Import Instructions:")
    print("=" * 50)
    print("1. Import Method 1 (Recommended):")
    print("   - Import file: studio_graph.py")
    print("   - Graph object: graph")
    print("")
    print("2. Import Method 2 (Alternative):")
    print("   - Use langgraph.json configuration")
    print("   - Points to: langgraph_studio_app.py:graph")
    print("")
    print("3. Required Environment Variables:")
    print("   - OPENAI_API_KEY (required)")
    print("   - LANGSMITH_API_KEY (optional)")
    print("   - LANGSMITH_PROJECT (optional)")
    print("")
    print("4. Test Input Example:")
    print('   {"user_input": "I need a bike for ultra triathlon"}')
    print("")
    print("5. Expected Output:")
    print("   - Complete BikeBuilderState with final_specification")
    print("   - Rider analysis and component recommendations")
    print("   - Validation results and quality scores")


async def main():
    """Run all validation tests."""
    print("🧪 LangGraph Studio Import Validation")
    print("=" * 40)
    
    # Run all tests
    env_ok = check_environment()
    imports_ok = test_imports()
    
    if env_ok and imports_ok:
        execution_ok = await test_graph_execution()
        studio_ok = test_studio_compatibility()
        
        print(f"\n📊 Validation Results:")
        print(f"   Environment: {'✅' if env_ok else '❌'}")
        print(f"   Imports: {'✅' if imports_ok else '❌'}")
        print(f"   Execution: {'✅' if execution_ok else '❌'}")
        print(f"   Studio Compatibility: {'✅' if studio_ok else '❌'}")
        
        if all([env_ok, imports_ok, execution_ok, studio_ok]):
            print(f"\n🎉 Ready for LangGraph Studio Import! 🚲✨")
            print_import_instructions()
        else:
            print(f"\n❌ Issues found. Please fix before importing to LangGraph Studio.")
            
    else:
        print(f"\n❌ Basic setup issues. Please fix environment and imports first.")


if __name__ == "__main__":
    asyncio.run(main())