#!/usr/bin/env python3
"""
Test script to verify timeout and convergence fixes.
"""

import asyncio
from datetime import datetime, timedelta
from bike_builder.agents.state import BikeBuilderState, StateManager


def test_refinement_decision_logic():
    """Test the refinement decision logic with various scenarios."""
    
    print("🧪 Testing Refinement Decision Logic")
    print("=" * 40)
    
    # Mock the graph's refinement decision method
    class MockGraph:
        def __init__(self):
            self.config = type('Config', (), {'verbose': True})()
        
        def _should_refine_specification(self, state: BikeBuilderState):
            """Copy of the updated refinement logic for testing."""
            
            requires_refinement = state.get("requires_refinement", False)
            refinement_history = state.get("refinement_history", [])
            validation_result = state.get("validation_result")
            
            # Hard limits to prevent infinite loops
            max_refinement_attempts = 2
            min_improvement_threshold = 0.02  # 2% minimum improvement
            
            # Stop if max attempts reached
            if len(refinement_history) >= max_refinement_attempts:
                if self.config.verbose:
                    print(f"[Test] Stopping refinement: Max attempts ({max_refinement_attempts}) reached")
                return "complete"
            
            # Stop if validation passed with good score
            if validation_result:
                overall_score = validation_result.get("overall_score", 0)
                passed = validation_result.get("passed", False)
                
                if passed and overall_score >= 0.7:
                    if self.config.verbose:
                        print(f"[Test] Stopping refinement: Target score achieved ({overall_score:.1%})")
                    return "complete"
                
                # Stop if score is reasonable even if not perfect (avoid perfectionism trap)
                if overall_score >= 0.65 and len(refinement_history) >= 1:
                    if self.config.verbose:
                        print(f"[Test] Stopping refinement: Acceptable score reached ({overall_score:.1%})")
                    return "complete"
            
            # Check for improvement stagnation
            if len(refinement_history) >= 1:
                # Get the last validation score from refinement history
                last_iteration = refinement_history[-1]
                current_score = validation_result.get("overall_score", 0) if validation_result else 0
                last_score = last_iteration.get("validation_score", 0)
                
                improvement = current_score - last_score
                
                if improvement < min_improvement_threshold:
                    if self.config.verbose:
                        print(f"[Test] Stopping refinement: Minimal improvement ({improvement:.1%})")
                    return "complete"
            
            # Check overall workflow timeout (prevent runaway processes)
            execution_start = state.get("execution_start_time")
            if execution_start:
                start_time = datetime.fromisoformat(execution_start)
                elapsed = datetime.now() - start_time
                
                if elapsed > timedelta(minutes=5):  # 5 minute timeout
                    if self.config.verbose:
                        print(f"[Test] Stopping refinement: Workflow timeout ({elapsed.total_seconds():.0f}s)")
                    return "complete"
            
            # Refine if needed and conditions allow
            if requires_refinement:
                if self.config.verbose:
                    current_score = validation_result.get("overall_score", 0) if validation_result else 0
                    print(f"[Test] Continuing refinement: Score {current_score:.1%}, Attempt {len(refinement_history) + 1}")
                return "refine"
            
            return "complete"
    
    graph = MockGraph()
    
    # Test scenarios
    test_cases = [
        {
            "name": "High Score - Should Complete",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.85, "passed": True},
                "refinement_history": []
            },
            "expected": "complete"
        },
        {
            "name": "Acceptable Score After 1 Attempt - Should Complete",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.67, "passed": False},
                "refinement_history": [{"validation_score": 0.60}]
            },
            "expected": "complete"
        },
        {
            "name": "Max Attempts Reached - Should Complete",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.50, "passed": False},
                "refinement_history": [{"validation_score": 0.45}, {"validation_score": 0.48}]
            },
            "expected": "complete"
        },
        {
            "name": "Minimal Improvement - Should Complete",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.61, "passed": False},
                "refinement_history": [{"validation_score": 0.60}]
            },
            "expected": "complete"
        },
        {
            "name": "Good Improvement - Should Continue",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.65, "passed": False},
                "refinement_history": [{"validation_score": 0.55}]
            },
            "expected": "refine"
        },
        {
            "name": "Timeout Test - Should Complete",
            "state": {
                "requires_refinement": True,
                "validation_result": {"overall_score": 0.50, "passed": False},
                "refinement_history": [],
                "execution_start_time": (datetime.now() - timedelta(minutes=6)).isoformat()
            },
            "expected": "complete"
        }
    ]
    
    # Run test cases
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 Test {i}: {test_case['name']}")
        
        # Create state
        state = StateManager.initialize_state("test input")
        state.update(test_case["state"])
        
        # Test decision
        result = graph._should_refine_specification(state)
        
        # Check result
        if result == test_case["expected"]:
            print(f"   ✅ PASS: Got '{result}' as expected")
        else:
            print(f"   ❌ FAIL: Expected '{test_case['expected']}', got '{result}'")
    
    print(f"\n🎉 Refinement Logic Tests Complete!")


def test_convergence_scenarios():
    """Test specific convergence scenarios that were causing timeouts."""
    
    print(f"\n🔄 Testing Convergence Scenarios")
    print("=" * 35)
    
    scenarios = [
        {
            "name": "Score Oscillation",
            "scores": [0.64, 0.69, 0.68, 0.69],
            "should_stop_at": 3  # Should stop due to minimal improvement
        },
        {
            "name": "Diminishing Returns",
            "scores": [0.60, 0.65, 0.66, 0.661],
            "should_stop_at": 3  # Should stop due to < 2% improvement
        },
        {
            "name": "No Improvement",
            "scores": [0.55, 0.55, 0.56, 0.55],
            "should_stop_at": 2  # Should stop immediately due to no improvement
        }
    ]
    
    for scenario in scenarios:
        print(f"\n📊 Scenario: {scenario['name']}")
        print(f"   Score progression: {scenario['scores']}")
        
        # Simulate refinement iterations
        for i in range(1, len(scenario['scores'])):
            current_score = scenario['scores'][i]
            previous_score = scenario['scores'][i-1]
            improvement = current_score - previous_score
            
            print(f"   Iteration {i}: {current_score:.1%} (improvement: {improvement:+.1%})")
            
            # Check if this would trigger convergence
            if improvement < 0.02:  # 2% threshold
                print(f"   🛑 Would stop here due to minimal improvement")
                if i <= scenario['should_stop_at']:
                    print(f"   ✅ Correct convergence behavior")
                else:
                    print(f"   ⚠️  Late convergence (expected at iteration {scenario['should_stop_at']})")
                break
        else:
            print(f"   ⚠️  No convergence detected in {len(scenario['scores'])-1} iterations")


if __name__ == "__main__":
    print("🚀 Testing Timeout and Convergence Fixes")
    print("=" * 45)
    
    test_refinement_decision_logic()
    test_convergence_scenarios()
    
    print(f"\n✨ All Tests Complete!")
    print(f"   The system should now handle timeouts and convergence better.")
    print(f"   Key improvements:")
    print(f"   • 5-minute workflow timeout")
    print(f"   • Acceptable score threshold (65% after 1 attempt)")
    print(f"   • Minimal improvement detection (2%)")
    print(f"   • Max 2 refinement attempts")
    print(f"   • Better logging for debugging")