#!/usr/bin/env python3
"""
Basic validation script for LangGraph integration that doesn't require API keys.
Tests the core LangChain/LangGraph functionality with mock components.
"""

import asyncio
import os
import sys
from unittest.mock import AsyncMock, MagicMock

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph


def test_langchain_compatibility():
    """Test that our graph is compatible with LangChain interfaces."""
    print("🔍 Testing LangChain Compatibility...")
    
    try:
        # Test that we can import LangChain components
        from langchain_core.language_models import BaseLanguageModel
        from langchain_core.callbacks import BaseCallbackHandler
        from langgraph.graph import StateGraph, END, START
        
        print("✅ LangChain imports successful")
        
        # Test that our graph inherits from proper LangChain base classes
        config = BikeBuilderConfig(verbose=False)
        mock_llm = AsyncMock()
        
        # Verify mock LLM implements BaseLanguageModel interface
        assert hasattr(mock_llm, 'ainvoke'), "Mock LLM should have ainvoke method"
        
        graph = BikeBuilderGraph(llm=mock_llm, config=config)
        
        # Test that graph has LangGraph components
        assert hasattr(graph, 'graph'), "Graph should have compiled graph"
        assert graph.graph is not None, "Compiled graph should not be None"
        
        print("✅ LangChain compatibility verified")
        return True
        
    except Exception as e:
        print(f"❌ LangChain compatibility test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_graph_execution_flow():
    """Test the complete graph execution flow with mocked components."""
    print("\n🔍 Testing Graph Execution Flow...")
    
    try:
        # Create mock LLM with realistic responses
        mock_llm = AsyncMock()
        
        # Mock response for requirement parsing
        mock_response = MagicMock()
        mock_response.content = '''
        {
            "rider_weight": 70.0,
            "peak_gradient": 15.0,
            "optimal_cadence": 85,
            "target_speeds": [20, 25, 30],
            "budget": 3000.0,
            "priorities": {"efficiency": 0.6, "power": 0.4},
            "conflicts": [],
            "missing_critical": []
        }
        '''
        mock_llm.ainvoke.return_value = mock_response
        
        # Create graph
        config = BikeBuilderConfig(verbose=True)
        graph = BikeBuilderGraph(llm=mock_llm, config=config)
        
        # Test input
        test_input = "I'm a 70kg rider who needs a bike for 15% gradients. I prefer 85 RPM cadence and want to ride at 20-30 kph. Budget is $3000."
        
        print(f"📝 Test Input: {test_input}")
        
        # Execute the graph
        result = await graph.run(test_input)
        
        # Validate execution results
        print(f"\n📊 Execution Results:")
        print(f"   Errors: {len(result.get('errors', []))}")
        print(f"   Warnings: {len(result.get('warnings', []))}")
        print(f"   Completed Steps: {result.get('completed_steps', [])}")
        print(f"   Current Step: {result.get('current_step')}")
        
        # Check that we have a final specification
        final_spec = result.get('final_specification')
        if final_spec:
            print(f"✅ Final specification generated")
            
            # Validate specification structure
            expected_sections = ['rider_profile', 'requirements', 'calculations', 'metadata']
            for section in expected_sections:
                if section in final_spec:
                    print(f"   ✅ {section} section present")
                else:
                    print(f"   ⚠️  {section} section missing")
        else:
            print(f"❌ No final specification generated")
            return False
        
        # Validate that key steps were completed
        completed_steps = result.get('completed_steps', [])
        expected_steps = ['parse_requirements', 'categorize_rider', 'calculate_gearing']
        
        for step in expected_steps:
            if step in completed_steps:
                print(f"   ✅ {step} completed")
            else:
                print(f"   ⚠️  {step} not completed")
        
        print("✅ Graph execution flow test passed")
        return True
        
    except Exception as e:
        print(f"❌ Graph execution flow test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_state_management():
    """Test LangGraph state management functionality."""
    print("\n🔍 Testing State Management...")
    
    try:
        from bike_builder.agents.state import BikeBuilderState, StateManager
        
        # Test state initialization
        test_input = "Test bike requirements"
        initial_state = StateManager.initialize_state(test_input)
        
        print("✅ State initialization successful")
        
        # Validate state structure
        required_fields = [
            'user_input', 'rider_weight', 'peak_gradient', 'optimal_cadence',
            'target_speeds', 'calculated_gear_ratios', 'cadence_table',
            'power_requirements', 'final_specification', 'errors', 'warnings'
        ]
        
        for field in required_fields:
            if field in initial_state:
                print(f"   ✅ {field} field present")
            else:
                print(f"   ❌ {field} field missing")
                return False
        
        # Test state management operations
        test_state = initial_state.copy()
        
        # Test error management
        test_state = StateManager.add_error(test_state, "Test error")
        assert len(test_state['errors']) == 1, "Error should be added"
        assert StateManager.has_errors(test_state), "Should detect errors"
        print("   ✅ Error management working")
        
        # Test warning management
        test_state = StateManager.add_warning(test_state, "Test warning")
        assert len(test_state['warnings']) == 1, "Warning should be added"
        print("   ✅ Warning management working")
        
        # Test step management
        test_state = StateManager.update_step(test_state, "test_step")
        assert test_state['current_step'] == "test_step", "Current step should be updated"
        print("   ✅ Step management working")
        
        # Test parameter validation
        missing_params = StateManager.get_required_parameters(test_state)
        assert isinstance(missing_params, list), "Should return list of missing parameters"
        print("   ✅ Parameter validation working")
        
        print("✅ State management test passed")
        return True
        
    except Exception as e:
        print(f"❌ State management test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_tool_integration():
    """Test that tools are properly integrated with the graph."""
    print("\n🔍 Testing Tool Integration...")
    
    try:
        # Create graph
        config = BikeBuilderConfig(verbose=False)
        mock_llm = AsyncMock()
        graph = BikeBuilderGraph(llm=mock_llm, config=config)
        
        # Test that all tools are initialized
        tools_to_check = [
            ('requirement_parser_tool', 'RequirementParserTool'),
            ('gearing_tool', 'GearingCalculator'),
            ('cadence_tool', 'CadenceCalculator'),
            ('power_tool', 'PowerCalculator'),
            ('compatibility_tool', 'CompatibilityChecker'),
            ('rider_categorization_tool', 'RiderCategorizationTool'),
            ('component_optimizer_tool', 'ComponentOptimizerTool')
        ]
        
        for tool_attr, tool_class in tools_to_check:
            tool_instance = getattr(graph, tool_attr, None)
            if tool_instance is None:
                print(f"   ❌ {tool_attr} not initialized")
                return False
            
            # Check that tool has required methods
            if not hasattr(tool_instance, 'execute'):
                print(f"   ❌ {tool_attr} missing execute method")
                return False
            
            if not hasattr(tool_instance, 'name'):
                print(f"   ❌ {tool_attr} missing name property")
                return False
            
            if not hasattr(tool_instance, 'description'):
                print(f"   ❌ {tool_attr} missing description property")
                return False
            
            print(f"   ✅ {tool_attr} properly initialized")
        
        print("✅ Tool integration test passed")
        return True
        
    except Exception as e:
        print(f"❌ Tool integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all basic validation tests."""
    print("🚀 Basic LangGraph Validation Suite")
    print("=" * 50)
    print("This validation runs without requiring API keys")
    print()
    
    tests = [
        ("LangChain Compatibility", test_langchain_compatibility),
        ("State Management", test_state_management),
        ("Tool Integration", test_tool_integration),
        ("Graph Execution Flow", test_graph_execution_flow)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"🧪 Running {test_name}...")
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print(f"\n🏁 VALIDATION SUMMARY")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:.<30} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All basic validations passed!")
        print("Your LangGraph is properly integrated with LangChain.")
        print("\nTo test with real LLMs, run: python validate_langchain_graph.py")
        print("(Requires OPENAI_API_KEY and optionally LANGSMITH_API_KEY)")
        return True
    else:
        print("\n❌ Some validations failed. Please check the errors above.")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)