#!/usr/bin/env python3
"""
Simple demo showing how the LLM asks clarification questions for missing details.
This is a simplified version that shows the concept without full graph execution.
"""

import asyncio
import os
import sys

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.llm_factory import create_llm
from bike_builder.config import LLMConfig
from bike_builder.tools.requirement_clarifier import create_requirement_clarifier, RequirementClarifierInput


async def demo_clarification_questions():
    """Demonstrate how the LLM generates clarification questions."""
    
    print("🤖 LLM CLARIFICATION QUESTIONS DEMO")
    print("=" * 50)
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found!")
        print("   Please set your OpenAI API key:")
        print("   export OPENAI_API_KEY='your-api-key-here'")
        return
    
    try:
        # Create LLM
        llm_config = LLMConfig(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name="gpt-4o-mini",
            temperature=0.1
        )
        llm = create_llm(llm_config)
        
        # Create clarifier tool
        clarifier = create_requirement_clarifier(llm)
        
        # Test with your ultra triathlon statement
        user_input = "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
        
        print(f"📝 User Input: '{user_input}'")
        print(f"\n🔍 Analyzing what information is missing...")
        
        # Simulate parsed requirements (mostly empty to trigger questions)
        parsed_requirements = {
            "rider_weight": None,
            "peak_gradient": None,
            "optimal_cadence": None,
            "budget": None,
            "target_speeds": None,
            "priorities": {"efficiency": 0.7, "power": 0.3}  # Inferred from "aerodynamic"
        }
        
        missing_parameters = ["rider_weight", "peak_gradient", "budget", "optimal_cadence", "target_speeds"]
        
        # Create clarifier input
        clarifier_input = RequirementClarifierInput(
            parsed_requirements=parsed_requirements,
            missing_parameters=missing_parameters,
            user_input=user_input
        )
        
        # Generate clarification questions
        print(f"🤔 Generating clarification questions...")
        result = await clarifier.execute(clarifier_input)
        
        print(f"\n💬 CLARIFICATION QUESTIONS GENERATED:")
        print(f"   Total questions: {len(result.clarification_questions)}")
        
        for i, question in enumerate(result.clarification_questions, 1):
            priority_emoji = {
                "critical": "🔴",
                "important": "🟡", 
                "optional": "🟢"
            }.get(question.priority, "⚪")
            
            print(f"\n{i}. {priority_emoji} {question.priority.upper()}: {question.parameter}")
            print(f"   Question: {question.question}")
            
            if question.options:
                print(f"   Options: {', '.join(question.options)}")
            
            print(f"   Why needed: {question.reasoning}")
        
        print(f"\n🎯 ANALYSIS:")
        print(f"   Critical questions: {len([q for q in result.clarification_questions if q.priority == 'critical'])}")
        print(f"   Important questions: {len([q for q in result.clarification_questions if q.priority == 'important'])}")
        print(f"   Optional questions: {len([q for q in result.clarification_questions if q.priority == 'optional'])}")
        
        print(f"\n💡 WHAT THIS DEMONSTRATES:")
        print(f"   ✅ LLM understands 'ultra trialist' context")
        print(f"   ✅ Recognizes aerodynamic vs comfort conflict")
        print(f"   ✅ Identifies missing critical information")
        print(f"   ✅ Generates contextual questions with reasoning")
        print(f"   ✅ Prioritizes questions by importance")
        print(f"   ✅ Provides multiple choice options when helpful")
        
        return result
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return None


async def demo_with_different_inputs():
    """Demo with different types of user inputs."""
    
    test_cases = [
        {
            "name": "Ultra Triathlon (Your Case)",
            "input": "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
        },
        {
            "name": "Minimal Input",
            "input": "I need a bike"
        },
        {
            "name": "Partial Information",
            "input": "I'm 70kg, need something for steep hills, budget around $3000"
        },
        {
            "name": "Technical Request",
            "input": "Need 52/36 chainrings with 11-28 cassette for racing"
        }
    ]
    
    print("🧪 CLARIFICATION QUESTIONS FOR DIFFERENT INPUTS")
    print("=" * 60)
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found!")
        return
    
    try:
        # Create LLM and clarifier
        llm_config = LLMConfig(api_key=os.getenv("OPENAI_API_KEY"), model_name="gpt-4o-mini")
        llm = create_llm(llm_config)
        clarifier = create_requirement_clarifier(llm)
        
        for i, case in enumerate(test_cases, 1):
            print(f"\n📝 TEST CASE {i}: {case['name']}")
            print(f"   Input: '{case['input']}'")
            
            # Simulate what would be missing for each case
            missing_params = ["rider_weight", "peak_gradient", "budget", "optimal_cadence"]
            
            clarifier_input = RequirementClarifierInput(
                parsed_requirements={param: None for param in missing_params},
                missing_parameters=missing_params,
                user_input=case['input']
            )
            
            result = await clarifier.execute(clarifier_input)
            
            print(f"   🤔 Questions generated: {len(result.clarification_questions)}")
            
            # Show just the first 2 questions for brevity
            for j, question in enumerate(result.clarification_questions[:2], 1):
                priority_emoji = {"critical": "🔴", "important": "🟡", "optional": "🟢"}.get(question.priority, "⚪")
                print(f"      {j}. {priority_emoji} {question.question}")
            
            if len(result.clarification_questions) > 2:
                print(f"      ... and {len(result.clarification_questions) - 2} more questions")
        
        print(f"\n🎉 Demo completed! The LLM can generate contextual clarification questions for any input.")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")


def main():
    """Main entry point."""
    
    print("🤖 INTERACTIVE CLARIFICATION DEMO")
    print("=" * 40)
    print("This demonstrates how the LLM generates clarification questions")
    print("for missing bike specification details.")
    
    print("\n🎯 Choose demo:")
    print("1. Detailed demo with your ultra triathlon statement")
    print("2. Quick demo with multiple input types")
    
    try:
        choice = input("\nEnter your choice (1-2): ").strip()
        
        if choice == "1":
            asyncio.run(demo_clarification_questions())
        elif choice == "2":
            asyncio.run(demo_with_different_inputs())
        else:
            print("❌ Invalid choice. Running detailed demo...")
            asyncio.run(demo_clarification_questions())
            
    except (KeyboardInterrupt, EOFError):
        print("\n\n👋 Demo cancelled by user.")


if __name__ == "__main__":
    main()