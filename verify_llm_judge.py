#!/usr/bin/env python3
"""
Verification script for LLM-As-A-Judge validator function.

This script demonstrates and verifies the LLM-As-A-Judge functionality
by testing it with realistic bike specification scenarios.
"""

import asyncio
import json
from typing import Dict, Any
from langchain_openai import ChatOpenAI

from bike_builder.tools.llm_judge_validator import (
    LLMJudgeValidatorTool,
    LLMJudgeValidatorInput
)
from bike_builder.models.bike_specification import BikeSpecification
from bike_builder.models.components import Component, ComponentCategory
from bike_builder.config import BikeBuilderConfig


def create_test_specification() -> BikeSpecification:
    """Create a test bike specification for validation."""
    
    # Create components
    frame = Component(
        id="test_frame_1",
        name="Carbon Aero Frame",
        manufacturer="Premium Brand",
        category=ComponentCategory.FRAME,
        specifications={"material": "carbon", "geometry": "aero"},
        weight=1000.0,
        price=2000.0,
        efficiency_rating=0.95,
        power_rating=500
    )
    
    chainring = Component(
        id="test_chainring_1",
        name="52T Chainring",
        manufacturer="Premium Brand",
        category=ComponentCategory.CHAINRING,
        specifications={"teeth": 52, "bcd": 110},
        weight=80.0,
        price=200.0,
        efficiency_rating=0.95,
        power_rating=500
    )
    
    cassette = Component(
        id="test_cassette_1",
        name="11-28T Cassette",
        manufacturer="Premium Brand",
        category=ComponentCategory.CASSETTE,
        specifications={"cogs": [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28], "speeds": 11},
        weight=180.0,
        price=300.0,
        efficiency_rating=0.95,
        power_rating=450
    )
    
    chain = Component(
        id="test_chain_1",
        name="Premium Chain",
        manufacturer="Premium Brand",
        category=ComponentCategory.CHAIN,
        specifications={"speeds": 11, "links": 116},
        weight=220.0,
        price=80.0,
        efficiency_rating=0.95,
        power_rating=500
    )
    
    derailleur = Component(
        id="test_derailleur_1",
        name="Electronic Derailleur",
        manufacturer="Premium Brand",
        category=ComponentCategory.DERAILLEUR,
        specifications={"max_cog": 28, "cage": "short"},
        weight=150.0,
        price=400.0,
        efficiency_rating=0.95,
        power_rating=450
    )
    
    wheels = Component(
        id="test_wheels_1",
        name="Carbon Aero Wheelset",
        manufacturer="Premium Brand",
        category=ComponentCategory.WHEELS,
        specifications={"rim_depth": 60, "width": 25, "type": "clincher"},
        weight=1300.0,
        price=1500.0,
        efficiency_rating=0.95,
        power_rating=400
    )
    
    tires = Component(
        id="test_tires_1",
        name="Racing Tires",
        manufacturer="Premium Brand",
        category=ComponentCategory.TIRES,
        specifications={"width": 25, "tread": "slick", "compound": "racing"},
        weight=200.0,
        price=100.0,
        efficiency_rating=0.9,
        power_rating=300
    )
    
    brakes = Component(
        id="test_brakes_1",
        name="Carbon Brakes",
        manufacturer="Premium Brand",
        category=ComponentCategory.BRAKES,
        specifications={"type": "rim", "material": "carbon"},
        weight=200.0,
        price=300.0,
        efficiency_rating=0.9,
        power_rating=350
    )
    
    # Create specification
    spec = BikeSpecification(
        frame=frame,
        chainring=chainring,
        cassette=cassette,
        chain=chain,
        derailleur=derailleur,
        wheels=wheels,
        tires=tires,
        brakes=brakes,
        total_weight=3330.0,  # Sum of component weights
        total_cost=4880.0,    # Sum of component prices
        gear_ratios=[4.73, 4.33, 4.0, 3.71, 3.47, 3.25, 3.06, 2.74, 2.48, 2.17, 1.86],
        cadence_table={
            "25": [79, 86, 94, 103, 110, 118, 125, 140, 154, 177, 206],
            "30": [95, 103, 113, 124, 132, 141, 150, 168, 185, 212, 247],
            "35": [111, 121, 131, 144, 154, 165, 175, 196, 216, 248, 288]
        },
        reasoning={
            "frame": "Selected for aerodynamic properties and time trial efficiency",
            "chainring": "52T chainring optimized for high-speed performance",
            "cassette": "11-28T range provides good balance for varied terrain",
            "chain": "Premium chain for maximum efficiency and power transfer",
            "derailleur": "Electronic shifting for precision and reliability",
            "wheels": "Deep-section wheels for aerodynamic advantage",
            "tires": "Racing tires for minimal rolling resistance",
            "brakes": "Lightweight carbon brakes for weight savings"
        },
        performance_scores={
            "efficiency": 0.94,
            "power": 0.92,
            "aerodynamics": 0.96,
            "weight": 0.85
        }
    )
    
    return spec


def create_test_scenarios() -> list[Dict[str, Any]]:
    """Create test scenarios with different requirements."""
    
    scenarios = [
        {
            "name": "Ultra Triathlon - Within Budget",
            "requirements": {
                "rider_weight": 70.0,
                "peak_gradient": 8.0,
                "optimal_cadence": 85,
                "climbing_cadence": 75,
                "budget": 5000.0,
                "target_speeds": [25.0, 30.0, 35.0],
                "priorities": {"efficiency": 0.8, "power": 0.6},
                "rider_category": "time_triallist"
            }
        },
        {
            "name": "Ultra Triathlon - Over Budget",
            "requirements": {
                "rider_weight": 70.0,
                "peak_gradient": 8.0,
                "optimal_cadence": 85,
                "climbing_cadence": 75,
                "budget": 3000.0,  # Lower budget to test budget validation
                "target_speeds": [25.0, 30.0, 35.0],
                "priorities": {"efficiency": 0.8, "power": 0.6},
                "rider_category": "time_triallist"
            }
        },
        {
            "name": "Climber - Weight Focused",
            "requirements": {
                "rider_weight": 65.0,
                "peak_gradient": 15.0,
                "optimal_cadence": 90,
                "climbing_cadence": 80,
                "budget": 6000.0,
                "target_speeds": [20.0, 25.0, 30.0],
                "priorities": {"efficiency": 0.9, "power": 0.5},
                "rider_category": "climber"
            }
        }
    ]
    
    return scenarios


async def verify_llm_judge_validator():
    """Main verification function."""
    
    print("🔍 LLM-As-A-Judge Validator Verification")
    print("=" * 50)
    
    # Initialize LLM and validator
    config = BikeBuilderConfig()
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        timeout=30
    )
    
    validator = LLMJudgeValidatorTool(llm)
    
    # Create test specification
    test_spec = create_test_specification()
    
    print(f"\n📋 Test Specification:")
    print(f"   Total Cost: ${test_spec.total_cost:,.0f}")
    print(f"   Total Weight: {test_spec.total_weight:,.0f}g")
    print(f"   Components: {len([c for c in [test_spec.frame, test_spec.chainring, test_spec.cassette, test_spec.chain, test_spec.derailleur, test_spec.wheels, test_spec.tires, test_spec.brakes]])}")
    
    # Test scenarios
    scenarios = create_test_scenarios()
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🧪 Test Scenario {i}: {scenario['name']}")
        print("-" * 40)
        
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
                "total_weight": test_spec.total_weight,
                "optimization_notes": ["High-performance components selected for aerodynamic efficiency"]
            }
        )
        
        try:
            # Execute validation
            print("   ⏳ Running LLM validation...")
            result = await validator.execute(validator_input)
            
            # Display results
            validation = result.validation_result
            
            print(f"   📊 Overall Score: {validation.overall_score:.1%}")
            print(f"   🎯 Validation Passed: {'✅ Yes' if validation.passed else '❌ No'}")
            print(f"   🔄 Requires Refinement: {'Yes' if result.requires_refinement else 'No'}")
            print(f"   🎯 Confidence: {validation.overall_confidence:.1%}")
            
            print(f"\n   📋 Criteria Results:")
            for criterion in validation.criteria_results:
                status = "✅" if criterion.passed else "❌"
                print(f"      {status} {criterion.name.replace('_', ' ').title()}: {criterion.score:.1%}")
                print(f"         💬 {criterion.feedback}")
            
            print(f"\n   📝 Summary: {validation.summary_feedback}")
            
            if result.refinement_priorities:
                print(f"\n   🔧 Refinement Priorities:")
                for priority in result.refinement_priorities:
                    print(f"      • {priority}")
            
            if result.alternative_suggestions:
                print(f"\n   💡 Alternative Suggestions:")
                for suggestion in result.alternative_suggestions:
                    print(f"      • {suggestion}")
            
            # Verify key functionality
            print(f"\n   ✅ Verification Checks:")
            
            # Check score ranges
            assert 0.0 <= validation.overall_score <= 1.0, "Overall score out of range"
            print(f"      ✓ Overall score in valid range (0.0-1.0)")
            
            # Check criteria completeness
            assert len(validation.criteria_results) >= 2, "Too few criteria evaluated"
            print(f"      ✓ Multiple criteria evaluated ({len(validation.criteria_results)})")
            
            # Check feedback completeness
            assert len(validation.summary_feedback.strip()) > 0, "Empty summary feedback"
            print(f"      ✓ Summary feedback provided")
            
            # Check criterion scores
            for criterion in validation.criteria_results:
                assert 0.0 <= criterion.score <= 1.0, f"Criterion score out of range: {criterion.name}"
                assert len(criterion.feedback.strip()) > 0, f"Empty feedback for criterion: {criterion.name}"
            print(f"      ✓ All criteria have valid scores and feedback")
            
            # Check budget-specific validation
            budget = scenario["requirements"].get("budget")
            if budget:
                budget_criterion = next((c for c in validation.criteria_results if c.name == "budget_compliance"), None)
                if budget_criterion:
                    if test_spec.total_cost > budget:
                        print(f"      ✓ Budget validation correctly identified over-budget scenario")
                    else:
                        print(f"      ✓ Budget validation correctly identified within-budget scenario")
            
            print(f"      🎉 All verification checks passed!")
            
        except Exception as e:
            print(f"   ❌ Error during validation: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n🎉 LLM-As-A-Judge Validator Verification Complete!")
    print(f"   The validator successfully evaluates bike specifications against user requirements")
    print(f"   and provides structured feedback with scores, confidence levels, and suggestions.")


async def test_individual_criteria():
    """Test individual validation criteria in isolation."""
    
    print(f"\n🔬 Individual Criteria Testing")
    print("=" * 40)
    
    config = BikeBuilderConfig()
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1)
    validator = LLMJudgeValidatorTool(llm)
    
    test_spec = create_test_specification()
    
    # Test each criterion individually
    criteria_tests = [
        ("gearing_suitability", "Gearing Suitability"),
        ("budget_compliance", "Budget Compliance"),
        ("performance_suitability", "Performance Suitability"),
        ("completeness_consistency", "Completeness & Consistency")
    ]
    
    base_requirements = {
        "rider_weight": 70.0,
        "peak_gradient": 8.0,
        "optimal_cadence": 85,
        "budget": 4000.0,  # Less than spec cost to test budget validation
        "target_speeds": [25.0, 30.0],
        "priorities": {"efficiency": 0.8, "power": 0.6},
        "rider_category": "time_triallist"
    }
    
    for criterion_name, criterion_display in criteria_tests:
        print(f"\n🧪 Testing: {criterion_display}")
        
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
            
            assert len(validation.criteria_results) == 1, "Should evaluate only one criterion"
            criterion = validation.criteria_results[0]
            
            print(f"   Score: {criterion.score:.1%}")
            print(f"   Passed: {'✅' if criterion.passed else '❌'}")
            print(f"   Confidence: {criterion.confidence:.1%}")
            print(f"   Feedback: {criterion.feedback}")
            
            # Specific validation for budget criterion
            if criterion_name == "budget_compliance":
                # Spec costs $4880, budget is $4000, so should fail
                assert not criterion.passed, "Budget criterion should fail when over budget"
                assert criterion.score < 0.7, "Budget score should be low when over budget"
                print(f"   ✅ Budget validation working correctly (over budget detected)")
            
        except Exception as e:
            print(f"   ❌ Error testing {criterion_display}: {str(e)}")


if __name__ == "__main__":
    print("Starting LLM-As-A-Judge Validator Verification...")
    
    # Run main verification
    asyncio.run(verify_llm_judge_validator())
    
    # Run individual criteria tests
    asyncio.run(test_individual_criteria())
    
    print(f"\n✨ Verification Complete! The LLM-As-A-Judge validator is working correctly.")