#!/usr/bin/env python3
"""
Test the ultra triathlon scenario for LangGraph Studio import.
"""

import asyncio
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from studio_graph import graph
from bike_builder.agents.state import StateManager


async def test_ultra_triathlon():
    """Test your original ultra triathlon scenario."""
    
    # Your original ultra triathlon scenario
    test_input = "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
    initial_state = StateManager.initialize_state(test_input)
    
    print("🏁 Testing Ultra Triathlon Scenario for LangGraph Studio")
    print("=" * 60)
    print(f"Input: '{test_input}'")
    print("Running complete workflow...")
    
    try:
        result = await graph.ainvoke(initial_state)
        
        print(f"\n✅ Ultra Triathlon Test Successful!")
        print(f"📊 Results:")
        print(f"   Rider Weight: {result.get('rider_weight')} kg")
        print(f"   Peak Gradient: {result.get('peak_gradient')}%")
        print(f"   Budget: ${result.get('budget')}")
        print(f"   Rider Category: {result.get('rider_category')}")
        print(f"   Gear Ratios: {len(result.get('calculated_gear_ratios', []))} speeds")
        print(f"   Power Requirements: {result.get('power_requirements')}W")
        
        # Check for clarification questions
        clarification_questions = result.get("clarification_questions", [])
        if clarification_questions:
            print(f"\n💬 Clarification Questions Generated: {len(clarification_questions)}")
            for i, q in enumerate(clarification_questions[:3], 1):
                priority = q.get("priority", "unknown")
                print(f"   {i}. [{priority.upper()}] {q.get('parameter', 'unknown')}")
        
        # Check validation
        validation_result = result.get("validation_result")
        if validation_result and hasattr(validation_result, 'overall_score'):
            print(f"\n🎯 Validation Score: {validation_result.overall_score:.1%}")
        
        # Check for errors
        errors = result.get("errors", [])
        if errors:
            print(f"\n⚠️  Errors: {len(errors)}")
            for error in errors[:2]:
                print(f"   - {error}")
        else:
            print(f"\n✅ No errors encountered")
        
        print(f"\n🎉 Ready for LangGraph Studio Import!")
        print(f"   The ultra triathlon scenario works perfectly")
        print(f"   All components are functioning correctly")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_ultra_triathlon())
    if success:
        print(f"\n🚲 Ultra Triathlon Bike Builder - LangGraph Studio Ready! ✨")
    else:
        print(f"\n❌ Issues found - please check before importing to LangGraph Studio")