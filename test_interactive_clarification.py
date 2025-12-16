#!/usr/bin/env python3
"""
Interactive test script that demonstrates the LLM asking clarification questions.
This shows how the system can query users for missing details.
"""

import asyncio
import os
import sys
from datetime import datetime
from typing import List

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph
from bike_builder.llm_factory import create_llm
from bike_builder.config import LLMConfig


class InteractiveBikeBuilder:
    """Interactive bike builder that asks clarification questions."""
    
    def __init__(self, verbose: bool = True):
        self.verbose = verbose
        self.graph = None
        
    async def initialize(self):
        """Initialize the bike builder with interactive capabilities."""
        
        # Check for API key
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not found!")
            print("   Please set your OpenAI API key:")
            print("   export OPENAI_API_KEY='your-api-key-here'")
            return False
        
        try:
            # Create configuration with interactive mode enabled
            config = BikeBuilderConfig(verbose=self.verbose, interactive=True)
            
            # Create LLM
            llm_config = LLMConfig(
                api_key=os.getenv("OPENAI_API_KEY"),
                model_name=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
                temperature=0.1,
                max_tokens=2000
            )
            llm = create_llm(llm_config)
            
            # Create the interactive graph
            self.graph = InteractiveBikeBuilderGraph(llm=llm, config=config)
            
            print("✅ Interactive Bike Builder initialized successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Failed to initialize: {e}")
            return False
    
    async def build_bike_interactively(self, initial_input: str):
        """Build a bike specification with interactive clarification."""
        
        if not self.graph:
            print("❌ Bike builder not initialized. Call initialize() first.")
            return None
        
        print(f"\n🚀 INTERACTIVE BIKE BUILDING SESSION")
        print(f"{'='*60}")
        print(f"📝 Your initial request: '{initial_input}'")
        print(f"🤔 I'll ask you questions to clarify any missing details...")
        
        try:
            result = await self.graph.run(initial_input)
            
            print(f"\n🎉 BIKE SPECIFICATION COMPLETE!")
            print(f"{'='*60}")
            
            # Display the results
            self._display_results(result)
            
            return result
            
        except Exception as e:
            print(f"\n❌ Error during interactive session: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _display_results(self, result):
        """Display the final results in a user-friendly format."""
        
        # Show what was clarified
        clarification_questions = result.get("clarification_questions", [])
        if clarification_questions:
            print(f"\n💬 CLARIFICATION QUESTIONS ASKED:")
            for i, question in enumerate(clarification_questions, 1):
                priority = question.get("priority", "unknown")
                priority_emoji = {"critical": "🔴", "important": "🟡", "optional": "🟢"}.get(priority, "⚪")
                print(f"   {i}. {priority_emoji} {question.get('question', 'Unknown question')}")
        
        # Show final parameters
        print(f"\n👤 FINAL RIDER PROFILE:")
        print(f"   Weight: {result.get('rider_weight', 'Not specified')} kg")
        print(f"   Category: {result.get('rider_category', 'Not determined')}")
        print(f"   Peak Gradient: {result.get('peak_gradient', 'Not specified')}%")
        print(f"   Budget: ${result.get('budget', 'Not specified')}")
        print(f"   Target Speeds: {result.get('target_speeds', 'Not specified')} kph")
        
        # Show final specification
        final_spec = result.get("final_specification")
        if final_spec and hasattr(final_spec, 'total_cost'):
            print(f"\n🚲 RECOMMENDED BIKE SPECIFICATION:")
            print(f"   💰 Total Cost: ${final_spec.total_cost:.2f}")
            print(f"   ⚖️  Total Weight: {final_spec.total_weight:.0f}g")
            
            print(f"\n🔧 KEY COMPONENTS:")
            components = [
                ("Frame", final_spec.frame),
                ("Wheels", final_spec.wheels),
                ("Drivetrain", f"{final_spec.chainring.name} + {final_spec.cassette.name}")
            ]
            
            for comp_name, component in components:
                if hasattr(component, 'name'):
                    price = f"${component.price:.2f}" if component.price else "N/A"
                    print(f"   • {comp_name}: {component.name} ({price})")
                else:
                    print(f"   • {comp_name}: {component}")
        
        # Show validation results
        validation_result = result.get("validation_result")
        if validation_result:
            print(f"\n🎯 SPECIFICATION VALIDATION:")
            print(f"   Score: {validation_result.overall_score:.1%}")
            print(f"   Status: {'✅ Passed' if validation_result.passed else '❌ Needs refinement'}")


class InteractiveBikeBuilderGraph(BikeBuilderGraph):
    """Extended BikeBuilderGraph with real interactive capabilities."""
    
    def __init__(self, llm, config):
        super().__init__(llm, config)
        self.user_responses = {}
    
    def _generate_default_response(self, question: str, options: List[str]) -> str:
        """Override to provide real interactive input."""
        
        print(f"\n🤔 CLARIFICATION NEEDED:")
        print(f"   {question}")
        
        if options:
            print(f"\n   📋 Options:")
            for i, option in enumerate(options, 1):
                print(f"      {i}. {option}")
            print(f"      0. Enter custom response")
            
            try:
                choice = input(f"\n   Your choice (0-{len(options)}): ").strip()
                
                if choice == "0":
                    return input("   Enter your custom response: ").strip()
                elif choice.isdigit() and 1 <= int(choice) <= len(options):
                    selected = options[int(choice) - 1]
                    print(f"   ✅ You selected: {selected}")
                    return selected
                else:
                    print(f"   ⚠️  Invalid choice, using first option: {options[0]}")
                    return options[0]
                    
            except (KeyboardInterrupt, EOFError):
                print(f"\n   ⚠️  Using default option: {options[0]}")
                return options[0]
        else:
            try:
                response = input(f"\n   Your response: ").strip()
                if response:
                    print(f"   ✅ You entered: {response}")
                    return response
                else:
                    print(f"   ⚠️  No response provided, using default")
                    return "moderate"
                    
            except (KeyboardInterrupt, EOFError):
                print(f"\n   ⚠️  Using default response")
                return "moderate"


async def test_interactive_scenarios():
    """Test various scenarios that require clarification."""
    
    builder = InteractiveBikeBuilder(verbose=True)
    
    if not await builder.initialize():
        return
    
    # Test scenarios with missing information
    test_cases = [
        {
            "name": "Ultra Triathlon (Your Original)",
            "input": "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist",
            "missing_info": "Weight, gradient, budget, speeds"
        },
        {
            "name": "Minimal Information",
            "input": "I need a bike for hills",
            "missing_info": "Weight, specific gradients, budget, riding style"
        },
        {
            "name": "Partial Information",
            "input": "I'm 70kg and need a bike for steep climbs, budget around $2000",
            "missing_info": "Specific gradients, cadence preferences, speeds"
        }
    ]
    
    print(f"🧪 INTERACTIVE CLARIFICATION TEST SCENARIOS")
    print(f"{'='*60}")
    print(f"Choose a scenario to test interactive clarification:")
    
    for i, case in enumerate(test_cases, 1):
        print(f"{i}. {case['name']}")
        print(f"   Input: '{case['input']}'")
        print(f"   Will ask about: {case['missing_info']}")
        print()
    
    try:
        choice = input("Enter your choice (1-3): ").strip()
        
        if choice in ["1", "2", "3"]:
            selected_case = test_cases[int(choice) - 1]
            print(f"\n✅ Testing: {selected_case['name']}")
            
            result = await builder.build_bike_interactively(selected_case['input'])
            
            if result:
                print(f"\n🎉 Interactive test completed successfully!")
            else:
                print(f"\n❌ Interactive test failed.")
        else:
            print("❌ Invalid choice.")
            
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n👋 Test cancelled by user.")


async def custom_interactive_test():
    """Allow user to enter their own bike requirements."""
    
    builder = InteractiveBikeBuilder(verbose=True)
    
    if not await builder.initialize():
        return
    
    print(f"🎯 CUSTOM INTERACTIVE TEST")
    print(f"{'='*40}")
    print(f"Enter your bike requirements (can be vague - I'll ask for details!):")
    print(f"Examples:")
    print(f"  - 'I need a bike'")
    print(f"  - 'Want something for racing'") 
    print(f"  - 'Need a bike for mountain roads'")
    print(f"  - Your ultra triathlon statement")
    
    try:
        user_input = input(f"\nYour requirements: ").strip()
        
        if user_input:
            result = await builder.build_bike_interactively(user_input)
            
            if result:
                print(f"\n🎉 Your custom bike specification is ready!")
            else:
                print(f"\n❌ Failed to create specification.")
        else:
            print("❌ No input provided.")
            
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n👋 Test cancelled by user.")


def main():
    """Main entry point."""
    
    print(f"🤖 INTERACTIVE BIKE BUILDER WITH LLM CLARIFICATION")
    print(f"{'='*60}")
    print(f"This demonstrates how the LLM can ask you questions to clarify missing details.")
    print(f"The system will analyze your input and ask for any missing critical information.")
    
    print(f"\n🎯 Choose test mode:")
    print(f"1. Test predefined scenarios")
    print(f"2. Enter your own requirements")
    print(f"3. Quick test with ultra triathlon example")
    
    try:
        choice = input(f"\nEnter your choice (1-3): ").strip()
        
        if choice == "1":
            asyncio.run(test_interactive_scenarios())
        elif choice == "2":
            asyncio.run(custom_interactive_test())
        elif choice == "3":
            # Quick test with the original ultra triathlon statement
            async def quick_test():
                builder = InteractiveBikeBuilder(verbose=True)
                if await builder.initialize():
                    await builder.build_bike_interactively(
                        "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
                    )
            asyncio.run(quick_test())
        else:
            print("❌ Invalid choice.")
            
    except (KeyboardInterrupt, EOFError):
        print(f"\n\n👋 Goodbye!")


if __name__ == "__main__":
    main()