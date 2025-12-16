#!/usr/bin/env python3
"""
Test script specifically for ultra triathlon bike requirements.
This tests how the system handles conflicting priorities between aerodynamics and comfort.
"""

import asyncio
import os
import sys

# Ensure we can import bike_builder
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from test_bike_builder_flow import test_bike_builder_flow


async def test_ultra_triathlon_scenarios():
    """Test various ultra triathlon scenarios with conflicting priorities."""
    
    print("🏊‍♂️🚴‍♂️🏃‍♂️ ULTRA TRIATHLON BIKE BUILDER TEST")
    print("=" * 60)
    print("Testing how the system handles aerodynamic vs comfort conflicts")
    
    # Different ways to express the ultra triathlon conflict
    test_scenarios = [
        {
            "name": "Direct Conflict Statement",
            "input": "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist",
            "expected_handling": "Should recognize ultra triathlon needs and balance aero vs comfort"
        },
        {
            "name": "Detailed Ultra Tri Requirements", 
            "input": "I'm an ultra triathlete, 72kg, need maximum aerodynamics for speed but also comfort for 112+ mile bike legs. Budget $6000. Prioritize aero but can't sacrifice too much comfort.",
            "expected_handling": "Should create aero-focused build with comfort considerations"
        },
        {
            "name": "Ironman Distance Specific",
            "input": "Training for Ironman, need aero bike for 112 mile bike leg, but comfort is crucial for the run after. 70kg rider, flat to rolling courses, $5000 budget.",
            "expected_handling": "Should balance aero and comfort for long-distance performance"
        },
        {
            "name": "Ultra Distance Emphasis",
            "input": "Ultra distance triathlete, races 6-12 hours on bike, need aerodynamics but comfort is critical for performance over time. 68kg, mostly flat courses.",
            "expected_handling": "Should prioritize sustainable comfort while maintaining aero benefits"
        }
    ]
    
    results = []
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n🧪 TEST SCENARIO {i}: {scenario['name']}")
        print(f"📝 Input: {scenario['input']}")
        print(f"🎯 Expected: {scenario['expected_handling']}")
        print("-" * 60)
        
        try:
            result = await test_bike_builder_flow(scenario['input'], verbose=False)
            
            if result:
                # Analyze how well the system handled the conflict
                analysis = analyze_ultra_tri_result(result, scenario)
                results.append({
                    'scenario': scenario['name'],
                    'success': True,
                    'analysis': analysis
                })
                
                print(f"\n✅ Scenario completed successfully")
                print(f"📊 Analysis: {analysis['summary']}")
                
            else:
                print(f"\n❌ Scenario failed")
                results.append({
                    'scenario': scenario['name'], 
                    'success': False,
                    'analysis': {'summary': 'Test execution failed'}
                })
                
        except Exception as e:
            print(f"\n❌ Scenario failed with error: {e}")
            results.append({
                'scenario': scenario['name'],
                'success': False, 
                'analysis': {'summary': f'Error: {str(e)}'}
            })
    
    # Summary of all tests
    print(f"\n🏁 ULTRA TRIATHLON TEST SUMMARY")
    print("=" * 60)
    
    successful_tests = sum(1 for r in results if r['success'])
    print(f"✅ Successful scenarios: {successful_tests}/{len(test_scenarios)}")
    
    for result in results:
        status = "✅" if result['success'] else "❌"
        print(f"{status} {result['scenario']}: {result['analysis']['summary']}")
    
    return results


def analyze_ultra_tri_result(result, scenario):
    """Analyze how well the system handled ultra triathlon requirements."""
    analysis = {
        'aero_focus': False,
        'comfort_consideration': False,
        'conflict_resolution': False,
        'category_recognition': False,
        'component_balance': False,
        'summary': ''
    }
    
    # Check rider categorization
    rider_category = result.get('rider_category')
    if rider_category in ['time_triallist', 'pursuiter']:
        analysis['category_recognition'] = True
    
    # Check if priorities were extracted
    priorities = result.get('priorities', {})
    if priorities:
        efficiency_priority = priorities.get('efficiency', 0)
        if efficiency_priority > 0.6:  # High efficiency suggests aero focus
            analysis['aero_focus'] = True
    
    # Check final specification for aero vs comfort balance
    final_spec = result.get('final_specification')
    if final_spec and hasattr(final_spec, 'reasoning'):
        reasoning_text = ' '.join(final_spec.reasoning.values()).lower()
        
        # Look for aero-related terms
        aero_terms = ['aero', 'aerodynamic', 'wind', 'drag', 'efficiency']
        if any(term in reasoning_text for term in aero_terms):
            analysis['aero_focus'] = True
        
        # Look for comfort-related terms
        comfort_terms = ['comfort', 'endurance', 'long', 'distance', 'sustainable']
        if any(term in reasoning_text for term in comfort_terms):
            analysis['comfort_consideration'] = True
        
        # Check if both are mentioned (conflict resolution)
        if analysis['aero_focus'] and analysis['comfort_consideration']:
            analysis['conflict_resolution'] = True
    
    # Check validation results for conflict handling
    validation_result = result.get('validation_result')
    if validation_result and hasattr(validation_result, 'summary_feedback'):
        feedback = validation_result.summary_feedback.lower()
        if 'balance' in feedback or 'compromise' in feedback:
            analysis['conflict_resolution'] = True
    
    # Check component selection balance
    if final_spec and hasattr(final_spec, 'frame'):
        # Look at frame specifications for aero vs comfort balance
        frame_specs = final_spec.frame.specifications
        if frame_specs:
            aero_rating = frame_specs.get('aerodynamics', 0)
            comfort_rating = frame_specs.get('comfort', 0)
            
            # Good balance if both are reasonably high
            if aero_rating > 0.6 and comfort_rating > 0.4:
                analysis['component_balance'] = True
    
    # Generate summary
    strengths = []
    if analysis['category_recognition']:
        strengths.append("recognized aero-focused category")
    if analysis['aero_focus']:
        strengths.append("prioritized aerodynamics")
    if analysis['comfort_consideration']:
        strengths.append("considered comfort needs")
    if analysis['conflict_resolution']:
        strengths.append("balanced conflicting priorities")
    if analysis['component_balance']:
        strengths.append("selected balanced components")
    
    if strengths:
        analysis['summary'] = f"Successfully {', '.join(strengths)}"
    else:
        analysis['summary'] = "Limited handling of ultra triathlon requirements"
    
    return analysis


async def interactive_ultra_tri_test():
    """Interactive test for ultra triathlon scenarios."""
    print("🏊‍♂️🚴‍♂️🏃‍♂️ INTERACTIVE ULTRA TRIATHLON TEST")
    print("=" * 50)
    print("This will test how the bike builder handles your specific ultra triathlon needs.")
    
    print("\n🎯 Choose your test approach:")
    print("1. Run all predefined ultra triathlon scenarios")
    print("2. Enter your specific ultra triathlon requirements")
    print("3. Test the original conflict statement")
    
    try:
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == "1":
            await test_ultra_triathlon_scenarios()
        
        elif choice == "2":
            print("\n📝 Describe your ultra triathlon bike needs:")
            print("   (Include details about distance, terrain, comfort vs aero priorities)")
            user_input = input("Your requirements: ").strip()
            
            if user_input:
                result = await test_bike_builder_flow(user_input, verbose=True)
                if result:
                    analysis = analyze_ultra_tri_result(result, {'name': 'Custom'})
                    print(f"\n🔍 Ultra Triathlon Analysis: {analysis['summary']}")
            else:
                print("❌ No input provided.")
        
        elif choice == "3":
            original_input = "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist"
            print(f"\n🧪 Testing original statement: '{original_input}'")
            result = await test_bike_builder_flow(original_input, verbose=True)
            
            if result:
                analysis = analyze_ultra_tri_result(result, {'name': 'Original'})
                print(f"\n🔍 Analysis: {analysis['summary']}")
                
                # Provide specific insights for ultra triathlon
                print(f"\n💡 Ultra Triathlon Insights:")
                print(f"   🎯 Category Recognition: {'✅' if analysis['category_recognition'] else '❌'}")
                print(f"   🏃 Aero Focus: {'✅' if analysis['aero_focus'] else '❌'}")
                print(f"   🛋️  Comfort Consideration: {'✅' if analysis['comfort_consideration'] else '❌'}")
                print(f"   ⚖️  Conflict Resolution: {'✅' if analysis['conflict_resolution'] else '❌'}")
                print(f"   🔧 Component Balance: {'✅' if analysis['component_balance'] else '❌'}")
        
        else:
            print("❌ Invalid choice.")
            
    except KeyboardInterrupt:
        print("\n\n👋 Test cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")


def main():
    """Main entry point."""
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ OPENAI_API_KEY not found!")
        print("   Please set your OpenAI API key:")
        print("   export OPENAI_API_KEY='your-api-key-here'")
        sys.exit(1)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        # Run all scenarios
        asyncio.run(test_ultra_triathlon_scenarios())
    else:
        # Interactive mode
        asyncio.run(interactive_ultra_tri_test())


if __name__ == "__main__":
    main()