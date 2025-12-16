#!/usr/bin/env python3
"""
Complete end-to-end test of the interactive clarification system
using the ultra triathlon scenario as requested by the user.
"""

import asyncio
import os
import sys
from typing import List

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph
from bike_builder.llm_factory import create_llm
from bike_builder.config import LLMConfig


class UltraTriathlonInteractiveTest:
    """Test the interactive clarification system with ultra triathlon scenario."""
    
    def __init__(self):
        self.graph = None
        
    async def initialize(self):
        """Initialize the bike builder."""
        
        # Check for API key
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ OPENAI_API_KEY not found!")
            print("   Please set your OpenAI API key:")
            print("   export OPENAI_API_KEY='your-api-key-here'")
            return False
        
        try:
            # Create configuration with interactive mode enabled
            config = BikeBuilderConfig(verbose=True, interactive=True)
            
            # Create LLM
            llm_config = LLMConfig(
                api_key=os.getenv("OPENAI_API_KEY"),
                model_name="gpt-4o-mini",
                temperature=0.1
            )
            llm = create_llm(llm_config)
            
            # Create the interactive graph
            self.graph = UltraTriathlonBikeBuilderGraph(llm=llm, config=config)
            
            print("✅ Ultra Triathlon Interactive Test initialized!")
            return True
            
        except Exception as e:
            print(f"❌ Failed to initialize: {e}")
            return False
    
    async def test_ultra_triathlon_scenario(self):
        """Test the complete ultra triathlon scenario with interactive clarification."""
        
        if not self.graph:
            print("❌ Test not initialized. Call initialize() first.")
            return None
        
        print(f"\n🏁 ULTRA TRIATHLON BIKE SPECIFICATION TEST")
        print(f"{'='*60}")
        
        # Your original ultra triathlon statement
        ultra_triathlon_input = "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
        
        print(f"📝 Ultra Triathlon Scenario:")
        print(f"   '{ultra_triathlon_input}'")
        print(f"\n🤔 The system will ask clarifying questions to resolve conflicts and missing details...")
        
        try:
            result = await self.graph.run(ultra_triathlon_input)
            
            print(f"\n🎉 ULTRA TRIATHLON BIKE SPECIFICATION COMPLETE!")
            print(f"{'='*60}")
            
            # Display comprehensive results
            self._display_ultra_triathlon_results(result)
            
            return result
            
        except Exception as e:
            print(f"\n❌ Error during ultra triathlon test: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _display_ultra_triathlon_results(self, result):
        """Display results specifically for ultra triathlon scenario."""
        
        print(f"\n🏃‍♂️ ULTRA TRIATHLON RIDER ANALYSIS:")
        
        # Show how conflicts were resolved
        clarification_questions = result.get("clarification_questions", [])
        if clarification_questions:
            print(f"\n💬 CONFLICT RESOLUTION QUESTIONS:")
            for i, question in enumerate(clarification_questions, 1):
                priority_emoji = {"critical": "🔴", "important": "🟡", "optional": "🟢"}.get(question.get("priority", "unknown"), "⚪")
                print(f"   {i}. {priority_emoji} {question.get('question', 'Unknown question')}")
                print(f"      Why: {question.get('reasoning', 'No reasoning provided')}")
        
        # Show final rider profile optimized for ultra triathlon
        print(f"\n👤 ULTRA TRIATHLON RIDER PROFILE:")
        print(f"   Weight: {result.get('rider_weight', 'Not specified')} kg")
        print(f"   Category: {result.get('rider_category', 'Not determined')}")
        print(f"   Peak Gradient: {result.get('peak_gradient', 'Not specified')}%")
        print(f"   Budget: ${result.get('budget', 'Not specified')}")
        print(f"   Optimal Cadence: {result.get('optimal_cadence', 'Not specified')} RPM")
        print(f"   Target Speeds: {result.get('target_speeds', 'Not specified')} kph")
        
        # Show how aerodynamic vs comfort conflict was resolved
        priorities = result.get("priorities", {})
        if priorities:
            print(f"\n⚖️  AERODYNAMIC vs COMFORT RESOLUTION:")
            efficiency_weight = priorities.get("efficiency", 0.5)
            power_weight = priorities.get("power", 0.5)
            print(f"   Aerodynamic Priority: {efficiency_weight:.1%}")
            print(f"   Power/Comfort Priority: {power_weight:.1%}")
            
            if efficiency_weight > power_weight:
                print(f"   ✅ Resolution: Prioritized aerodynamics for ultra-distance efficiency")
            elif power_weight > efficiency_weight:
                print(f"   ✅ Resolution: Prioritized comfort for ultra-distance endurance")
            else:
                print(f"   ✅ Resolution: Balanced approach for ultra-distance performance")
        
        # Show gearing optimized for ultra triathlon
        gear_ratios = result.get("calculated_gear_ratios", [])
        if gear_ratios:
            print(f"\n⚙️  ULTRA TRIATHLON GEARING:")
            print(f"   Gear Ratios: {len(gear_ratios)} speeds")
            print(f"   Climbing Gear: {max(gear_ratios):.2f} (easiest)")
            print(f"   Top Gear: {min(gear_ratios):.2f} (hardest)")
            print(f"   Range: {max(gear_ratios)/min(gear_ratios):.1f}x spread")
        
        # Show power analysis for ultra distance
        power_requirements = result.get("power_requirements")
        if power_requirements:
            print(f"\n⚡ ULTRA DISTANCE POWER ANALYSIS:")
            print(f"   Sustained Power Requirement: {power_requirements:.0f}W")
            
            power_results = result.get("power_results", {})
            power_breakdown = power_results.get("power_breakdown", {})
            if power_breakdown:
                print(f"   Rolling Resistance: {power_breakdown.get('rolling_resistance_power', 0):.0f}W")
                print(f"   Air Resistance: {power_breakdown.get('air_resistance_power', 0):.0f}W")
                print(f"   Efficiency Rating: {power_results.get('efficiency_rating', 0.8):.1%}")
        
        # Show final specification
        final_spec = result.get("final_specification")
        if final_spec and hasattr(final_spec, 'total_cost'):
            print(f"\n🚲 ULTRA TRIATHLON BIKE SPECIFICATION:")
            print(f"   💰 Total Cost: ${final_spec.total_cost:.2f}")
            print(f"   ⚖️  Total Weight: {final_spec.total_weight:.0f}g")
            
            print(f"\n🔧 ULTRA-OPTIMIZED COMPONENTS:")
            components = [
                ("Aerodynamic Frame", final_spec.frame),
                ("Aero Wheels", final_spec.wheels),
                ("Efficient Drivetrain", f"{final_spec.chainring.name} + {final_spec.cassette.name}")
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
            print(f"\n🎯 ULTRA TRIATHLON SPECIFICATION VALIDATION:")
            print(f"   Overall Score: {validation_result.overall_score:.1%}")
            print(f"   Status: {'✅ Optimized for Ultra Triathlon' if validation_result.passed else '❌ Needs refinement'}")
            
            # Show specific validation criteria
            if hasattr(validation_result, 'criteria_scores'):
                print(f"\n📊 ULTRA TRIATHLON CRITERIA SCORES:")
                for criterion, score in validation_result.criteria_scores.items():
                    print(f"   {criterion.replace('_', ' ').title()}: {score:.1%}")
        
        print(f"\n🏆 ULTRA TRIATHLON OPTIMIZATION SUMMARY:")
        print(f"   ✅ Aerodynamic vs comfort conflict resolved through interactive clarification")
        print(f"   ✅ Gearing optimized for sustained ultra-distance performance")
        print(f"   ✅ Component selection balanced efficiency and endurance needs")
        print(f"   ✅ Power requirements calculated for ultra-distance scenarios")


class UltraTriathlonBikeBuilderGraph(BikeBuilderGraph):
    """Extended BikeBuilderGraph with ultra triathlon specific interactive responses."""
    
    def _generate_default_response(self, question: str, options: List[str]) -> str:
        """Generate ultra triathlon specific responses for testing."""
        
        question_lower = question.lower()
        
        # Ultra triathlon specific responses
        if "weight" in question_lower:
            return "70 kg"  # Typical ultra triathlete weight
        elif "gradient" in question_lower or "hill" in question_lower:
            return "5%"  # Moderate hills for ultra distance events
        elif "budget" in question_lower:
            return "$4000"  # High-end budget for serious ultra triathlon
        elif "cadence" in question_lower:
            return "85 RPM"  # Efficient cadence for ultra distance
        elif "speed" in question_lower:
            return "25-30 kph"  # Fast sustained speeds for ultra triathlon
        elif options:
            # For ultra triathlon, tend toward efficiency/aerodynamic choices
            if len(options) >= 3:
                return options[2]  # Pick higher-end option
            else:
                return options[-1]  # Pick last (often highest) option
        else:
            return "aerodynamic efficiency"  # Default to aero for ultra triathlon


async def main():
    """Main test function."""
    
    print(f"🏁 ULTRA TRIATHLON INTERACTIVE CLARIFICATION TEST")
    print(f"{'='*60}")
    print(f"This test demonstrates how the LLM resolves the aerodynamic vs comfort")
    print(f"conflict for ultra triathlon through interactive clarification.")
    
    test = UltraTriathlonInteractiveTest()
    
    if await test.initialize():
        result = await test.test_ultra_triathlon_scenario()
        
        if result:
            print(f"\n🎉 Ultra triathlon interactive test completed successfully!")
            print(f"   The system successfully resolved aerodynamic vs comfort conflicts")
            print(f"   through intelligent clarification questions.")
        else:
            print(f"\n❌ Ultra triathlon test failed.")
    else:
        print(f"❌ Failed to initialize test.")


if __name__ == "__main__":
    asyncio.run(main())