#!/usr/bin/env python3
"""
Interactive test script for the Bike Builder LangGraph with LLM-as-a-Judge validation.
This script lets you test the complete flow from user input to validated bike specification.
"""

import asyncio
import os
import sys
from datetime import datetime
from typing import Dict, Any

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph
from bike_builder.llm_factory import create_llm
from bike_builder.config import LLMConfig


def print_section(title: str, content: str = ""):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f"🔧 {title}")
    print(f"{'='*60}")
    if content:
        print(content)


def print_subsection(title: str):
    """Print a formatted subsection header."""
    print(f"\n📋 {title}")
    print("-" * 40)


async def test_bike_builder_flow(user_input: str, verbose: bool = True):
    """Test the complete bike builder flow with a user input."""
    
    print_section("BIKE BUILDER FLOW TEST")
    print(f"🎯 Testing with input: '{user_input}'")
    
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found!")
        print("   Please set your OpenAI API key:")
        print("   export OPENAI_API_KEY='your-api-key-here'")
        return None
    
    try:
        # Create configuration
        config = BikeBuilderConfig(verbose=verbose)
        
        # Create LLM
        llm_config = LLMConfig(
            api_key=os.getenv("OPENAI_API_KEY"),
            model_name=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
            temperature=0.1,
            max_tokens=2000
        )
        llm = create_llm(llm_config)
        
        print_subsection("INITIALIZING BIKE BUILDER GRAPH")
        print("✅ LLM created successfully")
        print(f"   Model: {llm_config.model_name}")
        print(f"   Temperature: {llm_config.temperature}")
        
        # Create the graph
        graph = BikeBuilderGraph(llm=llm, config=config)
        print("✅ BikeBuilderGraph initialized")
        print("   - All tools loaded")
        print("   - State machine compiled")
        print("   - LLM-as-a-Judge validator ready")
        
        # Run the complete flow
        print_subsection("EXECUTING BIKE BUILDER WORKFLOW")
        start_time = datetime.now()
        
        result = await graph.run(user_input)
        
        end_time = datetime.now()
        execution_time = (end_time - start_time).total_seconds()
        
        print(f"✅ Workflow completed in {execution_time:.2f} seconds")
        
        # Analyze and display results
        print_section("EXECUTION RESULTS")
        
        # Basic execution info
        errors = result.get('errors', [])
        warnings = result.get('warnings', [])
        completed_steps = result.get('completed_steps', [])
        
        print(f"📊 Execution Summary:")
        print(f"   ⏱️  Total time: {execution_time:.2f}s")
        print(f"   ✅ Steps completed: {len(completed_steps)}")
        print(f"   ⚠️  Warnings: {len(warnings)}")
        print(f"   ❌ Errors: {len(errors)}")
        
        if completed_steps:
            print(f"\n📝 Completed Steps:")
            for i, step in enumerate(completed_steps, 1):
                print(f"   {i}. {step}")
        
        if warnings:
            print(f"\n⚠️  Warnings:")
            for warning in warnings:
                print(f"   • {warning}")
        
        if errors:
            print(f"\n❌ Errors:")
            for error in errors:
                print(f"   • {error}")
        
        # Display parsed requirements
        print_subsection("PARSED REQUIREMENTS")
        rider_weight = result.get('rider_weight')
        peak_gradient = result.get('peak_gradient')
        optimal_cadence = result.get('optimal_cadence')
        climbing_cadence = result.get('climbing_cadence')
        budget = result.get('budget')
        target_speeds = result.get('target_speeds')
        rider_category = result.get('rider_category')
        priorities = result.get('priorities')
        
        print(f"👤 Rider Profile:")
        print(f"   Weight: {rider_weight} kg" if rider_weight else "   Weight: Not specified")
        print(f"   Category: {rider_category}" if rider_category else "   Category: Not determined")
        print(f"   Optimal Cadence: {optimal_cadence} RPM" if optimal_cadence else "   Optimal Cadence: Not specified")
        print(f"   Climbing Cadence: {climbing_cadence} RPM" if climbing_cadence else "   Climbing Cadence: Not specified")
        
        print(f"\n🚵 Riding Requirements:")
        print(f"   Peak Gradient: {peak_gradient}%" if peak_gradient else "   Peak Gradient: Not specified")
        print(f"   Target Speeds: {target_speeds} kph" if target_speeds else "   Target Speeds: Not specified")
        print(f"   Budget: ${budget:.2f}" if budget else "   Budget: Not specified")
        print(f"   Priorities: {priorities}" if priorities else "   Priorities: Not specified")
        
        # Display calculations
        print_subsection("CALCULATIONS")
        gear_ratios = result.get('calculated_gear_ratios')
        cadence_table = result.get('cadence_table')
        power_requirements = result.get('power_requirements')
        
        if gear_ratios:
            print(f"⚙️  Gear Ratios: {[f'{ratio:.2f}' for ratio in gear_ratios[:5]]}{'...' if len(gear_ratios) > 5 else ''}")
        
        if power_requirements:
            print(f"⚡ Power Requirements: {power_requirements:.0f}W")
        
        if cadence_table:
            print(f"🔄 Cadence Table: {len(cadence_table)} speed points calculated")
        
        # Display final specification
        final_spec = result.get('final_specification')
        if final_spec:
            print_subsection("FINAL BIKE SPECIFICATION")
            
            if hasattr(final_spec, 'total_cost'):
                # It's a BikeSpecification object
                print(f"💰 Total Cost: ${final_spec.total_cost:.2f}")
                print(f"⚖️  Total Weight: {final_spec.total_weight:.0f}g")
                
                print(f"\n🚲 Components:")
                components = [
                    ("Frame", final_spec.frame),
                    ("Chainring", final_spec.chainring),
                    ("Cassette", final_spec.cassette),
                    ("Chain", final_spec.chain),
                    ("Derailleur", final_spec.derailleur),
                    ("Wheels", final_spec.wheels),
                    ("Tires", final_spec.tires),
                    ("Brakes", final_spec.brakes)
                ]
                
                for comp_name, component in components:
                    if component:
                        price_str = f"${component.price:.2f}" if component.price else "N/A"
                        weight_str = f"{component.weight:.0f}g" if component.weight else "N/A"
                        print(f"   {comp_name}: {component.name} ({price_str}, {weight_str})")
                
                # Display reasoning
                if hasattr(final_spec, 'reasoning') and final_spec.reasoning:
                    print(f"\n💭 Component Reasoning:")
                    for comp_name, reasoning in final_spec.reasoning.items():
                        if reasoning:
                            print(f"   {comp_name.title()}: {reasoning}")
            
            else:
                # It's a dictionary (legacy format)
                print("📄 Specification generated (legacy format)")
                if isinstance(final_spec, dict):
                    for key, value in final_spec.items():
                        print(f"   {key}: {str(value)[:100]}{'...' if len(str(value)) > 100 else ''}")
        
        # Display validation results
        validation_result = result.get('validation_result')
        if validation_result:
            print_subsection("LLM-AS-A-JUDGE VALIDATION")
            
            print(f"🎯 Overall Validation:")
            print(f"   Score: {validation_result.overall_score:.1%}")
            print(f"   Confidence: {validation_result.overall_confidence:.1%}")
            print(f"   Passed: {'✅ Yes' if validation_result.passed else '❌ No'}")
            
            if hasattr(validation_result, 'criteria_results'):
                print(f"\n📊 Criteria Breakdown:")
                for criterion in validation_result.criteria_results:
                    status = "✅" if criterion.passed else "❌"
                    print(f"   {status} {criterion.name.replace('_', ' ').title()}: {criterion.score:.1%}")
                    if not criterion.passed and criterion.feedback:
                        print(f"      💬 {criterion.feedback[:80]}{'...' if len(criterion.feedback) > 80 else ''}")
            
            if hasattr(validation_result, 'summary_feedback'):
                print(f"\n💬 Summary: {validation_result.summary_feedback}")
            
            # Display refinement info
            requires_refinement = result.get('requires_refinement')
            if requires_refinement:
                print(f"\n🔄 Refinement Required:")
                refinement_priorities = result.get('refinement_priorities', [])
                for priority in refinement_priorities:
                    print(f"   • {priority}")
        
        # Display alternative builds
        alternative_builds = result.get('alternative_builds')
        if alternative_builds:
            print_subsection("ALTERNATIVE BUILD OPTIONS")
            for i, build in enumerate(alternative_builds[:3], 1):  # Show top 3
                if hasattr(build, 'name'):
                    print(f"🏗️  Option {i}: {build.name}")
                    print(f"   Cost: ${build.total_cost:.2f}")
                    print(f"   Weight: {build.total_weight:.0f}g")
                    print(f"   Suitability: {build.suitability_score:.1%}")
                    if build.pros:
                        print(f"   Pros: {', '.join(build.pros[:2])}")
        
        # Display recommendations
        recommendations = result.get('recommendations')
        if recommendations:
            print_subsection("RECOMMENDATIONS")
            for rec in recommendations[:3]:  # Show top 3
                print(f"💡 {rec}")
        
        print_section("TEST COMPLETED SUCCESSFULLY! 🎉")
        
        return result
        
    except Exception as e:
        print_section("ERROR OCCURRED", f"❌ {str(e)}")
        import traceback
        traceback.print_exc()
        return None


async def interactive_test():
    """Run an interactive test session."""
    print_section("INTERACTIVE BIKE BUILDER TEST")
    print("This will test the complete LangGraph flow with LLM-as-a-Judge validation.")
    print("You can enter your own bike requirements and see the full process.")
    
    # Predefined test cases
    test_cases = [
        "I'm a 70kg climber who needs a bike for 20% gradients. Budget is $3000 and I prefer lightweight components.",
        "I'm a 65kg sprinter, need a bike for flat roads and criteriums. Budget $4000, prioritize power transfer.",
        "I'm 80kg, ride mixed terrain with 15% hills, prefer 90 RPM cadence, speeds 20-30 kph, budget $2500.",
        "Need a time trial bike, I'm 72kg, mostly flat courses, budget $5000, aerodynamics is key.",
        "I'm a recreational rider, 75kg, occasional hills up to 10%, budget $1500, comfort important."
    ]
    
    print("\n🎯 Choose a test option:")
    print("0. Enter your own custom input")
    for i, case in enumerate(test_cases, 1):
        print(f"{i}. {case}")
    
    try:
        choice = input("\nEnter your choice (0-5): ").strip()
        
        if choice == "0":
            user_input = input("\nEnter your bike requirements: ").strip()
            if not user_input:
                print("❌ No input provided. Exiting.")
                return
        elif choice in ["1", "2", "3", "4", "5"]:
            user_input = test_cases[int(choice) - 1]
            print(f"\n✅ Selected: {user_input}")
        else:
            print("❌ Invalid choice. Using default test case.")
            user_input = test_cases[0]
        
        # Ask about verbosity
        verbose_choice = input("\nEnable verbose output? (y/N): ").strip().lower()
        verbose = verbose_choice in ['y', 'yes']
        
        # Run the test
        result = await test_bike_builder_flow(user_input, verbose=verbose)
        
        if result:
            print("\n🎉 Test completed successfully!")
            
            # Ask if user wants to see raw result
            show_raw = input("\nShow raw result data? (y/N): ").strip().lower()
            if show_raw in ['y', 'yes']:
                print_section("RAW RESULT DATA")
                import json
                try:
                    # Try to serialize the result for display
                    serializable_result = {}
                    for key, value in result.items():
                        try:
                            json.dumps(value)  # Test if serializable
                            serializable_result[key] = value
                        except:
                            serializable_result[key] = str(value)
                    
                    print(json.dumps(serializable_result, indent=2, default=str))
                except Exception as e:
                    print(f"Could not serialize result: {e}")
                    print("Raw result keys:", list(result.keys()))
        else:
            print("\n❌ Test failed. Check the errors above.")
            
    except KeyboardInterrupt:
        print("\n\n👋 Test cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


async def quick_test():
    """Run a quick test with a predefined input."""
    user_input = "I'm a 70kg climber who needs a bike for 20% gradients. Budget is $3000."
    print("🚀 Running quick test with predefined input...")
    result = await test_bike_builder_flow(user_input, verbose=False)
    return result is not None


def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        if sys.argv[1] == "--quick":
            # Quick test mode
            success = asyncio.run(quick_test())
            sys.exit(0 if success else 1)
        elif sys.argv[1] == "--help":
            print("Bike Builder Flow Test")
            print("Usage:")
            print("  python test_bike_builder_flow.py           # Interactive mode")
            print("  python test_bike_builder_flow.py --quick   # Quick test")
            print("  python test_bike_builder_flow.py --help    # Show this help")
            print("\nEnvironment variables:")
            print("  OPENAI_API_KEY     # Required: Your OpenAI API key")
            print("  OPENAI_MODEL_NAME  # Optional: Model to use (default: gpt-4o-mini)")
            print("  LANGSMITH_API_KEY  # Optional: For tracing (set LANGCHAIN_TRACING_V2=true)")
            sys.exit(0)
    
    # Interactive mode
    asyncio.run(interactive_test())


if __name__ == "__main__":
    main()