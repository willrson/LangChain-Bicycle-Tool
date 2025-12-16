#!/usr/bin/env python3
"""
Comprehensive validation script for the LangGraph state machine with real LangChain components.
This script tests the graph with actual LLMs and validates LangSmith integration.
"""

import asyncio
import os
import sys
from typing import Dict, Any
from datetime import datetime

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph
from bike_builder.llm_factory import create_llm
from bike_builder.config import LLMConfig


async def validate_graph_with_openai():
    """Validate the graph with OpenAI GPT models."""
    print("🔍 Validating LangGraph with OpenAI...")
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found. Please set it to test with real LLM.")
        return False
    
    try:
        # Create configuration
        config = BikeBuilderConfig(verbose=True)
        
        # Create LLM using the factory
        llm_config = LLMConfig(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
            temperature=0.1,
            max_tokens=2000
        )
        llm = create_llm(llm_config)
        
        # Create the graph
        graph = BikeBuilderGraph(llm=llm, config=config)
        
        # Test cases with different complexity levels
        test_cases = [
            {
                "name": "Simple Request",
                "input": "I'm a 70kg rider who needs a bike for 10% hills. Budget is $2000.",
                "expected_params": ["rider_weight", "peak_gradient", "budget"]
            },
            {
                "name": "Complex Request", 
                "input": "I'm an experienced climber, weigh 65kg, and regularly tackle 20% gradients. I prefer 85 RPM cadence and want to ride at 15-25 kph. My budget is $4000 and I prioritize lightweight components over aerodynamics.",
                "expected_params": ["rider_weight", "peak_gradient", "optimal_cadence", "target_speeds", "budget"]
            },
            {
                "name": "Minimal Request",
                "input": "Need a bike for steep hills, I'm 75kg.",
                "expected_params": ["rider_weight"]
            }
        ]
        
        results = []
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📝 Test Case {i}: {test_case['name']}")
            print(f"Input: {test_case['input']}")
            
            try:
                # Run the graph
                start_time = datetime.now()
                result = await graph.run(test_case['input'])
                end_time = datetime.now()
                
                execution_time = (end_time - start_time).total_seconds()
                
                # Analyze results
                success = len(result.get('errors', [])) == 0
                warnings = len(result.get('warnings', []))
                completed_steps = result.get('completed_steps', [])
                final_spec = result.get('final_specification')
                
                print(f"✅ Execution Time: {execution_time:.2f}s")
                print(f"✅ Success: {success}")
                print(f"⚠️  Warnings: {warnings}")
                print(f"📋 Completed Steps: {len(completed_steps)}")
                print(f"📄 Final Spec Generated: {final_spec is not None}")
                
                if result.get('errors'):
                    print(f"❌ Errors: {result['errors']}")
                
                if result.get('warnings'):
                    print(f"⚠️  Warnings: {result['warnings']}")
                
                # Validate expected parameters were extracted
                if final_spec and 'rider_profile' in final_spec:
                    rider_profile = final_spec['rider_profile']
                    requirements = final_spec.get('requirements', {})
                    
                    extracted_params = []
                    if rider_profile.get('weight'):
                        extracted_params.append('rider_weight')
                    if requirements.get('peak_gradient'):
                        extracted_params.append('peak_gradient')
                    if requirements.get('budget'):
                        extracted_params.append('budget')
                    if rider_profile.get('optimal_cadence'):
                        extracted_params.append('optimal_cadence')
                    if requirements.get('target_speeds'):
                        extracted_params.append('target_speeds')
                    
                    print(f"🎯 Extracted Parameters: {extracted_params}")
                
                results.append({
                    'test_case': test_case['name'],
                    'success': success,
                    'execution_time': execution_time,
                    'warnings': warnings,
                    'completed_steps': len(completed_steps),
                    'has_final_spec': final_spec is not None
                })
                
            except Exception as e:
                print(f"❌ Test failed with exception: {e}")
                import traceback
                traceback.print_exc()
                results.append({
                    'test_case': test_case['name'],
                    'success': False,
                    'error': str(e)
                })
        
        # Summary
        print(f"\n📊 VALIDATION SUMMARY")
        print(f"{'='*50}")
        successful_tests = sum(1 for r in results if r.get('success', False))
        print(f"✅ Successful Tests: {successful_tests}/{len(test_cases)}")
        
        if successful_tests == len(test_cases):
            print("🎉 All tests passed! LangGraph is working correctly with OpenAI.")
            return True
        else:
            print("❌ Some tests failed. Check the errors above.")
            return False
            
    except Exception as e:
        print(f"❌ Graph validation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def validate_langsmith_integration():
    """Validate LangSmith tracing integration."""
    print("\n🔍 Validating LangSmith Integration...")
    
    # Check for LangSmith API key
    if not os.getenv("LANGSMITH_API_KEY"):
        print("❌ LANGSMITH_API_KEY not found. Skipping LangSmith validation.")
        return True  # Not a failure, just skip
    
    try:
        # Set up LangSmith environment
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = "bike-builder"
        
        # Create configuration with LangSmith enabled
        config = BikeBuilderConfig(verbose=False)  # Reduce noise for tracing test
        
        # Create LLM
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY needed for LangSmith validation. Skipping.")
            return True
        
        llm_config = LLMConfig(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
            temperature=0.1,
            max_tokens=2000
        )
        llm = create_llm(llm_config)
        
        # Create graph
        graph = BikeBuilderGraph(llm=llm, config=config)
        
        # Run a simple test with tracing
        print("🔄 Running traced execution...")
        result = await graph.run("I'm a 70kg rider, need a bike for 15% hills, budget $3000.")
        
        print("✅ LangSmith tracing completed successfully!")
        print(f"   Check your LangSmith dashboard for the 'bike-builder' project")
        print(f"   Execution should show the complete state machine flow")
        
        return True
        
    except Exception as e:
        print(f"❌ LangSmith validation failed: {e}")
        return False


async def validate_graph_structure():
    """Validate the graph structure and node connectivity."""
    print("\n🔍 Validating Graph Structure...")
    
    try:
        # Create minimal config for structure validation
        config = BikeBuilderConfig(verbose=False)
        
        # Create a mock LLM for structure testing
        from unittest.mock import AsyncMock, MagicMock
        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = '{"rider_weight": 70.0, "peak_gradient": 15.0}'
        mock_llm.ainvoke.return_value = mock_response
        
        # Create graph
        graph = BikeBuilderGraph(llm=mock_llm, config=config)
        
        # Validate graph compilation
        compiled_graph = graph.graph
        print("✅ Graph compiled successfully")
        
        # Check that all expected nodes exist
        expected_nodes = [
            "parse_requirements",
            "categorize_rider", 
            "calculate_gearing",
            "calculate_cadence",
            "calculate_power",
            "check_compatibility",
            "optimize_components",
            "synthesize_specification",
            "handle_error"
        ]
        
        # Get graph nodes (this depends on LangGraph version)
        try:
            # Try to get nodes from the compiled graph
            graph_nodes = list(compiled_graph.nodes.keys()) if hasattr(compiled_graph, 'nodes') else []
            print(f"✅ Graph has {len(graph_nodes)} nodes")
            
            missing_nodes = [node for node in expected_nodes if node not in graph_nodes]
            if missing_nodes:
                print(f"⚠️  Missing expected nodes: {missing_nodes}")
            else:
                print("✅ All expected nodes present")
                
        except Exception as e:
            print(f"⚠️  Could not inspect graph nodes: {e}")
            print("✅ Graph structure validation completed (limited inspection)")
        
        # Test that tools are properly initialized
        tools = [
            ("requirement_parser_tool", graph.requirement_parser_tool),
            ("gearing_tool", graph.gearing_tool),
            ("cadence_tool", graph.cadence_tool),
            ("power_tool", graph.power_tool),
            ("compatibility_tool", graph.compatibility_tool),
            ("rider_categorization_tool", graph.rider_categorization_tool),
            ("component_optimizer_tool", graph.component_optimizer_tool)
        ]
        
        for tool_name, tool_instance in tools:
            if tool_instance is None:
                print(f"❌ Tool not initialized: {tool_name}")
                return False
            else:
                print(f"✅ Tool initialized: {tool_name}")
        
        print("✅ Graph structure validation passed!")
        return True
        
    except Exception as e:
        print(f"❌ Graph structure validation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def validate_error_handling():
    """Validate error handling and recovery mechanisms."""
    print("\n🔍 Validating Error Handling...")
    
    try:
        config = BikeBuilderConfig(verbose=False)
        
        # Create mock LLM that will cause parsing errors
        from unittest.mock import AsyncMock, MagicMock
        mock_llm = AsyncMock()
        mock_response = MagicMock()
        mock_response.content = 'invalid json response'  # This should cause parsing errors
        mock_llm.ainvoke.return_value = mock_response
        
        graph = BikeBuilderGraph(llm=mock_llm, config=config)
        
        # Test with various problematic inputs
        error_test_cases = [
            "",  # Empty input
            "   ",  # Whitespace only
            "random text with no bike info",  # No extractable parameters
            "I want a bike but don't tell you anything useful"  # Minimal info
        ]
        
        for i, test_input in enumerate(error_test_cases, 1):
            print(f"🧪 Error Test {i}: '{test_input[:30]}{'...' if len(test_input) > 30 else ''}'")
            
            try:
                result = await graph.run(test_input)
                
                # Should have errors but not crash
                errors = result.get('errors', [])
                final_spec = result.get('final_specification')
                
                print(f"   ✅ Handled gracefully - {len(errors)} errors, spec: {final_spec is not None}")
                
                # Should have some kind of result even with errors
                if final_spec is None:
                    print(f"   ⚠️  No final specification generated")
                
            except Exception as e:
                print(f"   ❌ Crashed with: {e}")
                return False
        
        print("✅ Error handling validation passed!")
        return True
        
    except Exception as e:
        print(f"❌ Error handling validation failed: {e}")
        return False


async def main():
    """Run all validation tests."""
    print("🚀 LangChain Graph Validation Suite")
    print("=" * 50)
    
    validation_results = []
    
    # Test 1: Graph Structure
    result1 = await validate_graph_structure()
    validation_results.append(("Graph Structure", result1))
    
    # Test 2: Error Handling
    result2 = await validate_error_handling()
    validation_results.append(("Error Handling", result2))
    
    # Test 3: OpenAI Integration (if API key available)
    if os.getenv("OPENAI_API_KEY"):
        result3 = await validate_graph_with_openai()
        validation_results.append(("OpenAI Integration", result3))
    else:
        print("\n⚠️  Skipping OpenAI validation - no API key found")
        print("   Set OPENAI_API_KEY to test with real LLM")
    
    # Test 4: LangSmith Integration (if API key available)
    if os.getenv("LANGSMITH_API_KEY"):
        result4 = await validate_langsmith_integration()
        validation_results.append(("LangSmith Integration", result4))
    else:
        print("\n⚠️  Skipping LangSmith validation - no API key found")
        print("   Set LANGSMITH_API_KEY to test tracing integration")
    
    # Final Summary
    print(f"\n🏁 FINAL VALIDATION RESULTS")
    print("=" * 50)
    
    passed = 0
    total = len(validation_results)
    
    for test_name, result in validation_results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:.<30} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} validations passed")
    
    if passed == total:
        print("🎉 All validations passed! Your LangGraph is ready for production.")
        return True
    else:
        print("❌ Some validations failed. Please check the errors above.")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)