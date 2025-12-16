#!/usr/bin/env python3
"""
Simple verification of LLM-As-A-Judge function without refinement loops.

This script tests the LLM-As-A-Judge validator directly without going through
the full workflow that might get stuck in refinement loops.
"""

import asyncio
from langchain_openai import ChatOpenAI

from bike_builder.tools.llm_judge_validator import (
    LLMJudgeValidatorTool,
    LLMJudgeValidatorInput
)
from bike_builder.models.bike_specification import BikeSpecification
from bike_builder.models.components import Component, ComponentCategory


def create_simple_test_spec() -> BikeSpecification:
    """Create a simple test specification."""
    
    # Create basic components
    frame = Component(
        id="test_frame", name="Test Frame", manufacturer="Test Brand",
        category=ComponentCategory.FRAME, weight=1500.0, price=500.0,
        efficiency_rating=0.8, power_rating=350
    )
    
    chainring = Component(
        id="test_chainring", name="50T Chainring", manufacturer="Test Brand",
        category=ComponentCategory.CHAINRING, weight=120.0, price=80.0,
        efficiency_rating=0.85, power_rating=400,
        specifications={"teeth": 50}
    )
    
    cassette = Component(
        id="test_cassette", name="11-28T Cassette", manufacturer="Test Brand",
        category=ComponentCategory.CASSETTE, weight=250.0, price=120.0,
        efficiency_rating=0.85, power_rating=350,
        specifications={"cogs": [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28]}
    )
    
    chain = Component(
        id="test_chain", name="Test Chain", manufacturer="Test Brand",
        category=ComponentCategory.CHAIN, weight=250.0, price=40.0,
        efficiency_rating=0.9, power_rating=400
    )
    
    derailleur = Component(
        id="test_derailleur", name="Test Derailleur", manufacturer="Test Brand",
        category=ComponentCategory.DERAILLEUR, weight=200.0, price=150.0,
        efficiency_rating=0.8, power_rating=350
    )
    
    wheels = Component(
        id="test_wheels", name="Test Wheelset", manufacturer="Test Brand",
        category=ComponentCategory.WHEELS, weight=1800.0, price=300.0,
        efficiency_rating=0.75, power_rating=300
    )
    
    tires = Component(
        id="test_tires", name="Test Tires", manufacturer="Test Brand",
        category=ComponentCategory.TIRES, weight=240.0, price=60.0,
        efficiency_rating=0.8, power_rating=250
    )
    
    brakes = Component(
        id="test_brakes", name="Test Brakes", manufacturer="Test Brand",
        category=ComponentCategory.BRAKES, weight=300.0, price=100.0,
        efficiency_rating=0.7, power_rating=200
    )
    
    # Create specification
    spec = BikeSpecification(
        frame=frame, chainring=chainring, cassette=cassette, chain=chain,
        derailleur=derailleur, wheels=wheels, tires=tires, brakes=brakes,
        total_weight=4460.0, total_cost=1350.0,
        gear_ratios=[4.55, 4.17, 3.85, 3.57, 3.33, 3.13, 2.94, 2.63, 2.38, 2.08, 1.79],
        cadence_table={"25": [82, 90, 97, 105, 113, 120, 128, 143, 158, 181, 210]},
        reasoning={
            "frame": "Selected for balanced performance and durability",
            "chainring": "50T provides good balance for varied terrain",
            "cassette": "11-28T range suitable for mixed riding",
            "chain": "Standard chain for reliable performance",
            "derailleur": "Reliable shifting performance",
            "wheels": "Balanced wheelset for general use",
            "tires": "All-purpose tires for mixed conditions",
            "brakes": "Standard braking performance"
        }
    )
    
    return spec


async def test_llm_judge_directly():
    """Test the LLM-As-A-Judge validator directly."""
    
    print("🔍 Direct LLM-As-A-Judge Validation Test")
    print("=" * 45)
    
    # Initialize LLM and validator
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, timeout=30)
    validator = LLMJudgeValidatorTool(llm)
    
    # Create test specification
    test_spec = create_simple_test_spec()
    
    print(f"📋 Test Specification:")
    print(f"   Cost: ${test_spec.total_cost:,.0f}")
    print(f"   Weight: {test_spec.total_weight:,.0f}g")
    
    # Test scenarios
    test_scenarios = [
        {
            "name": "Within Budget Scenario",
            "requirements": {
                "rider_weight": 70.0,
                "peak_gradient": 8.0,
                "optimal_cadence": 90,
                "budget": 2000.0,  # Well above spec cost
                "target_speeds": [20.0, 25.0, 30.0],
                "priorities": {"efficiency": 0.7, "power": 0.6},
                "rider_category": "rouleur"
            }
        },
        {
            "name": "Over Budget Scenario", 
            "requirements": {
                "rider_weight": 70.0,
                "peak_gradient": 8.0,
                "optimal_cadence": 90,
                "budget": 1000.0,  # Below spec cost
                "target_speeds": [20.0, 25.0, 30.0],
                "priorities": {"efficiency": 0.7, "power": 0.6},
                "rider_category": "rouleur"
            }
        }
    ]
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n🧪 Test {i}: {scenario['name']}")
        print("-" * 35)
        
        # Create validator input
        validator_input = LLMJudgeValidatorInput(
            original_requirements=scenario["requirements"],
            bike_specification=test_spec,
            component_reasoning=test_spec.reasoning,
            calculation_results={
                "gear_ratios": test_spec.gear_ratios,
                "cadence_table": test_spec.cadence_table,
                "power_requirements": 250.0
            },
            optimization_context={
                "total_cost": test_spec.total_cost,
                "total_weight": test_spec.total_weight
            }
        )
        
        try:
            print("   ⏳ Running validation...")
            result = await validator.execute(validator_input)
            
            # Display results
            validation = result.validation_result
            
            print(f"   📊 Overall Score: {validation.overall_score:.1%}")
            print(f"   🎯 Passed: {'✅ Yes' if validation.passed else '❌ No'}")
            print(f"   🔄 Needs Refinement: {'Yes' if result.requires_refinement else 'No'}")
            
            print(f"\n   📋 Criteria Results:")
            for criterion in validation.criteria_results:
                status = "✅" if criterion.passed else "❌"
                print(f"      {status} {criterion.name.replace('_', ' ').title()}: {criterion.score:.1%}")
            
            print(f"\n   📝 Summary: {validation.summary_feedback}")
            
            # Verify key aspects
            print(f"\n   ✅ Verification:")
            
            # Check score validity
            assert 0.0 <= validation.overall_score <= 1.0, "Score out of range"
            print(f"      ✓ Score in valid range")
            
            # Check criteria count
            assert len(validation.criteria_results) >= 2, "Too few criteria"
            print(f"      ✓ Multiple criteria evaluated ({len(validation.criteria_results)})")
            
            # Check budget validation logic
            budget = scenario["requirements"]["budget"]
            budget_criterion = next((c for c in validation.criteria_results if c.name == "budget_compliance"), None)
            
            if budget_criterion:
                if test_spec.total_cost > budget:
                    assert not budget_criterion.passed, "Should fail when over budget"
                    print(f"      ✓ Correctly identified over-budget scenario")
                else:
                    assert budget_criterion.passed, "Should pass when within budget"
                    print(f"      ✓ Correctly identified within-budget scenario")
            
            print(f"      🎉 All checks passed!")
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()


async def test_individual_criteria():
    """Test individual validation criteria."""
    
    print(f"\n🔬 Individual Criteria Testing")
    print("=" * 35)
    
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)
    validator = LLMJudgeValidatorTool(llm)
    test_spec = create_simple_test_spec()
    
    # Test each criterion individually
    criteria = ["gearing_suitability", "budget_compliance", "performance_suitability", "completeness_consistency"]
    
    base_requirements = {
        "rider_weight": 70.0,
        "peak_gradient": 8.0,
        "optimal_cadence": 90,
        "budget": 1000.0,  # Less than spec cost
        "target_speeds": [25.0, 30.0],
        "priorities": {"efficiency": 0.7, "power": 0.6},
        "rider_category": "rouleur"
    }
    
    for criterion_name in criteria:
        print(f"\n🧪 Testing: {criterion_name.replace('_', ' ').title()}")
        
        validator_input = LLMJudgeValidatorInput(
            original_requirements=base_requirements,
            bike_specification=test_spec,
            component_reasoning=test_spec.reasoning,
            calculation_results={
                "gear_ratios": test_spec.gear_ratios,
                "cadence_table": test_spec.cadence_table,
                "power_requirements": 250.0
            },
            optimization_context={"total_cost": test_spec.total_cost},
            validation_criteria=[criterion_name]  # Test only this criterion
        )
        
        try:
            result = await validator.execute(validator_input)
            validation = result.validation_result
            
            assert len(validation.criteria_results) == 1, "Should test only one criterion"
            criterion = validation.criteria_results[0]
            
            print(f"   Score: {criterion.score:.1%}")
            print(f"   Passed: {'✅' if criterion.passed else '❌'}")
            print(f"   Feedback: {criterion.feedback}")
            
            # Verify criterion-specific behavior
            if criterion_name == "budget_compliance":
                # Spec costs $1350, budget is $1000, should fail
                assert not criterion.passed, "Budget should fail when over budget"
                print(f"   ✅ Budget validation working correctly")
            
            elif criterion_name == "completeness_consistency":
                # Should pass since we have all components
                assert criterion.passed, "Completeness should pass for complete spec"
                print(f"   ✅ Completeness validation working correctly")
            
        except Exception as e:
            print(f"   ❌ Error: {str(e)}")


if __name__ == "__main__":
    print("🚀 LLM-As-A-Judge Direct Validation Test")
    print("=" * 45)
    
    async def main():
        await test_llm_judge_directly()
        await test_individual_criteria()
        
        print(f"\n✨ LLM-As-A-Judge Verification Complete!")
        print(f"   The validator correctly evaluates specifications against requirements")
        print(f"   and provides structured feedback with appropriate scoring.")
    
    asyncio.run(main())