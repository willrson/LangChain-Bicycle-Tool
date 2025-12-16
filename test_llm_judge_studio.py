#!/usr/bin/env python3
"""
Test script to verify LLM-As-A-Judge function through LangGraph Studio.

This script sends a request to the running LangGraph Studio server
and examines the validation results in the workflow.
"""

import asyncio
import json
import aiohttp
from typing import Dict, Any


async def test_llm_judge_through_studio():
    """Test the LLM-As-A-Judge function through the Studio API."""
    
    print("🔍 Testing LLM-As-A-Judge through LangGraph Studio")
    print("=" * 55)
    
    # Studio server URL
    studio_url = "http://127.0.0.1:2024"
    
    # Test input that will trigger validation
    test_input = {
        "user_input": "I'm 70kg, ultra triathlon, aerodynamic bike, 8% max hills, 85 RPM cadence, $4000 budget"
    }
    
    print(f"📤 Sending request to Studio: {test_input['user_input']}")
    
    try:
        async with aiohttp.ClientSession() as session:
            # Create a new thread
            async with session.post(
                f"{studio_url}/threads",
                json={"metadata": {"test": "llm_judge_validation"}}
            ) as response:
                if response.status != 200:
                    print(f"❌ Failed to create thread: {response.status}")
                    return
                
                thread_data = await response.json()
                thread_id = thread_data["thread_id"]
                print(f"✅ Created thread: {thread_id}")
            
            # Run the bike builder graph
            async with session.post(
                f"{studio_url}/threads/{thread_id}/runs",
                json={
                    "assistant_id": "bike_builder",
                    "input": test_input
                }
            ) as response:
                if response.status != 200:
                    print(f"❌ Failed to start run: {response.status}")
                    return
                
                run_data = await response.json()
                run_id = run_data["run_id"]
                print(f"✅ Started run: {run_id}")
            
            # Wait for completion and get results
            print("⏳ Waiting for workflow completion...")
            
            max_attempts = 60  # 60 seconds timeout
            for attempt in range(max_attempts):
                await asyncio.sleep(1)
                
                # Check run status
                async with session.get(
                    f"{studio_url}/threads/{thread_id}/runs/{run_id}"
                ) as response:
                    if response.status != 200:
                        continue
                    
                    run_status = await response.json()
                    status = run_status.get("status")
                    
                    if status == "success":
                        print("✅ Workflow completed successfully!")
                        
                        # Get the final state
                        async with session.get(
                            f"{studio_url}/threads/{thread_id}/state"
                        ) as state_response:
                            if state_response.status == 200:
                                state_data = await state_response.json()
                                await analyze_validation_results(state_data)
                            else:
                                print(f"❌ Failed to get state: {state_response.status}")
                        
                        return
                    
                    elif status == "error":
                        print(f"❌ Workflow failed: {run_status.get('error', 'Unknown error')}")
                        return
                    
                    elif status in ["pending", "running"]:
                        if attempt % 10 == 0:  # Print every 10 seconds
                            print(f"   Still running... (attempt {attempt + 1}/{max_attempts})")
                        continue
            
            print("⏰ Timeout waiting for workflow completion")
    
    except Exception as e:
        print(f"❌ Error testing through Studio: {str(e)}")


async def analyze_validation_results(state_data: Dict[str, Any]):
    """Analyze the validation results from the workflow state."""
    
    print(f"\n📊 Analyzing LLM-As-A-Judge Results")
    print("-" * 40)
    
    # Extract validation results from state
    validation_result = state_data.get("values", {}).get("validation_result")
    
    if not validation_result:
        print("❌ No validation result found in state")
        return
    
    print(f"✅ Validation result found!")
    
    # Display validation metrics
    overall_score = validation_result.get("overall_score", 0)
    overall_confidence = validation_result.get("overall_confidence", 0)
    passed = validation_result.get("passed", False)
    
    print(f"   📈 Overall Score: {overall_score:.1%}")
    print(f"   🎯 Confidence: {overall_confidence:.1%}")
    print(f"   ✅ Passed: {'Yes' if passed else 'No'}")
    
    # Display criteria results
    criteria_results = validation_result.get("criteria_results", [])
    if criteria_results:
        print(f"\n   📋 Individual Criteria ({len(criteria_results)} evaluated):")
        for criterion in criteria_results:
            name = criterion.get("name", "Unknown")
            score = criterion.get("score", 0)
            criterion_passed = criterion.get("passed", False)
            feedback = criterion.get("feedback", "No feedback")
            
            status = "✅" if criterion_passed else "❌"
            print(f"      {status} {name.replace('_', ' ').title()}: {score:.1%}")
            print(f"         💬 {feedback}")
    
    # Display summary feedback
    summary_feedback = validation_result.get("summary_feedback")
    if summary_feedback:
        print(f"\n   📝 Summary: {summary_feedback}")
    
    # Display improvement suggestions
    improvement_suggestions = validation_result.get("improvement_suggestions", [])
    if improvement_suggestions:
        print(f"\n   💡 Improvement Suggestions:")
        for suggestion in improvement_suggestions:
            print(f"      • {suggestion}")
    
    # Check refinement requirements
    requires_refinement = state_data.get("values", {}).get("requires_refinement", False)
    refinement_priorities = state_data.get("values", {}).get("refinement_priorities", [])
    
    print(f"\n   🔄 Requires Refinement: {'Yes' if requires_refinement else 'No'}")
    if refinement_priorities:
        print(f"   🎯 Refinement Priorities:")
        for priority in refinement_priorities:
            print(f"      • {priority}")
    
    # Verify LLM-As-A-Judge functionality
    print(f"\n🔍 LLM-As-A-Judge Verification:")
    
    # Check that validation was performed
    if validation_result:
        print(f"   ✅ Validation executed successfully")
    else:
        print(f"   ❌ No validation performed")
        return
    
    # Check score validity
    if 0.0 <= overall_score <= 1.0:
        print(f"   ✅ Overall score in valid range (0.0-1.0)")
    else:
        print(f"   ❌ Overall score out of range: {overall_score}")
    
    # Check criteria evaluation
    if len(criteria_results) >= 2:
        print(f"   ✅ Multiple criteria evaluated ({len(criteria_results)})")
    else:
        print(f"   ❌ Too few criteria evaluated: {len(criteria_results)}")
    
    # Check feedback completeness
    if summary_feedback and len(summary_feedback.strip()) > 0:
        print(f"   ✅ Summary feedback provided")
    else:
        print(f"   ❌ No summary feedback provided")
    
    # Check individual criterion feedback
    all_have_feedback = all(
        criterion.get("feedback") and len(criterion.get("feedback", "").strip()) > 0
        for criterion in criteria_results
    )
    if all_have_feedback:
        print(f"   ✅ All criteria have detailed feedback")
    else:
        print(f"   ❌ Some criteria missing feedback")
    
    # Check refinement logic
    if not passed and requires_refinement:
        print(f"   ✅ Refinement correctly required for failed validation")
    elif passed and not requires_refinement:
        print(f"   ✅ Refinement correctly not required for passed validation")
    else:
        print(f"   ⚠️  Refinement logic may need review")
    
    print(f"\n🎉 LLM-As-A-Judge verification through Studio complete!")


async def check_studio_availability():
    """Check if LangGraph Studio is available."""
    
    studio_url = "http://127.0.0.1:2024"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{studio_url}/ok") as response:
                if response.status == 200:
                    print(f"✅ LangGraph Studio is running at {studio_url}")
                    return True
                else:
                    print(f"❌ LangGraph Studio returned status {response.status}")
                    return False
    except Exception as e:
        print(f"❌ Cannot connect to LangGraph Studio: {str(e)}")
        print(f"   Make sure the server is running with: langgraph dev")
        return False


if __name__ == "__main__":
    print("🚀 LLM-As-A-Judge Studio Verification")
    print("=" * 40)
    
    async def main():
        # Check if Studio is available
        if await check_studio_availability():
            await test_llm_judge_through_studio()
        else:
            print("\n💡 To start LangGraph Studio, run:")
            print("   source venv/bin/activate && langgraph dev")
    
    asyncio.run(main())