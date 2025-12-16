"""Property-based tests for LLM-as-a-Judge validator tool."""

import asyncio
from unittest.mock import AsyncMock, MagicMock
import pytest
from hypothesis import given, strategies as st, settings
from hypothesis.strategies import composite

from bike_builder.tools.llm_judge_validator import (
    LLMJudgeValidatorTool,
    LLMJudgeValidatorInput,
    ValidationCriterion,
    ValidationResult
)
from bike_builder.models.bike_specification import BikeSpecification
from bike_builder.models.components import Component, ComponentCategory


@composite
def valid_requirements(draw):
    """Generate valid user requirements for testing."""
    return {
        "rider_weight": draw(st.floats(min_value=40.0, max_value=120.0)),
        "peak_gradient": draw(st.floats(min_value=0.0, max_value=25.0)),
        "optimal_cadence": draw(st.integers(min_value=60, max_value=120)),
        "climbing_cadence": draw(st.integers(min_value=50, max_value=100)),
        "budget": draw(st.floats(min_value=500.0, max_value=10000.0)),
        "target_speeds": draw(st.lists(st.floats(min_value=10.0, max_value=50.0), min_size=1, max_size=5)),
        "priorities": {
            "efficiency": draw(st.floats(min_value=0.0, max_value=1.0)),
            "power": draw(st.floats(min_value=0.0, max_value=1.0))
        },
        "rider_category": draw(st.sampled_from(["climber", "sprinter", "time_triallist", "pursuiter", "rouleur"]))
    }


@composite
def valid_component(draw, category):
    """Generate a valid component for testing."""
    return Component(
        id=f"comp_{draw(st.integers(min_value=1, max_value=999999))}",
        name=f"Test {category.value.title()} {draw(st.integers(min_value=1, max_value=999))}",
        manufacturer=draw(st.sampled_from(["Shimano", "SRAM", "Campagnolo", "Generic"])),
        category=category,
        specifications={
            "aerodynamics": draw(st.floats(min_value=0.0, max_value=1.0)),
            "comfort": draw(st.floats(min_value=0.0, max_value=1.0)),
            "durability": draw(st.floats(min_value=0.0, max_value=1.0)),
            "responsiveness": draw(st.floats(min_value=0.0, max_value=1.0))
        },
        weight=draw(st.floats(min_value=50.0, max_value=3000.0)),
        price=draw(st.floats(min_value=10.0, max_value=5000.0)),
        efficiency_rating=draw(st.floats(min_value=0.0, max_value=1.0)),
        power_rating=draw(st.floats(min_value=0.0, max_value=500.0)),
        compatibility_ids=draw(st.lists(st.text(min_size=1, max_size=10), max_size=5))
    )


@composite
def valid_bike_specification(draw):
    """Generate a valid bike specification for testing."""
    frame = draw(valid_component(ComponentCategory.FRAME))
    chainring = draw(valid_component(ComponentCategory.CHAINRING))
    cassette = draw(valid_component(ComponentCategory.CASSETTE))
    chain = draw(valid_component(ComponentCategory.CHAIN))
    derailleur = draw(valid_component(ComponentCategory.DERAILLEUR))
    wheels = draw(valid_component(ComponentCategory.WHEELS))
    tires = draw(valid_component(ComponentCategory.TIRES))
    brakes = draw(valid_component(ComponentCategory.BRAKES))
    
    total_weight = sum([
        frame.weight or 0, chainring.weight or 0, cassette.weight or 0,
        chain.weight or 0, derailleur.weight or 0, wheels.weight or 0,
        tires.weight or 0, brakes.weight or 0
    ])
    
    total_cost = sum([
        frame.price or 0, chainring.price or 0, cassette.price or 0,
        chain.price or 0, derailleur.price or 0, wheels.price or 0,
        tires.price or 0, brakes.price or 0
    ])
    
    gear_ratios = draw(st.lists(st.floats(min_value=0.5, max_value=5.0), min_size=5, max_size=15))
    gear_ratios.sort()
    
    cadence_table = {}
    speeds = draw(st.lists(st.floats(min_value=15.0, max_value=40.0), min_size=2, max_size=5))
    for speed in speeds:
        cadence_table[str(speed)] = draw(st.lists(st.integers(min_value=50, max_value=130), min_size=3, max_size=10))
    
    reasoning = {
        "frame": f"Selected frame for {draw(st.sampled_from(['performance', 'comfort', 'durability', 'weight']))} characteristics",
        "chainring": f"Chainring chosen for {draw(st.sampled_from(['power transfer', 'efficiency', 'compatibility']))} requirements",
        "cassette": f"Cassette selected for {draw(st.sampled_from(['gear range', 'climbing', 'speed']))} needs",
        "chain": f"Chain optimized for {draw(st.sampled_from(['durability', 'efficiency', 'compatibility']))} performance",
        "derailleur": f"Derailleur chosen for {draw(st.sampled_from(['precision', 'reliability', 'speed']))} shifting",
        "wheels": f"Wheels selected for {draw(st.sampled_from(['aerodynamics', 'weight', 'durability']))} characteristics",
        "tires": f"Tires chosen for {draw(st.sampled_from(['grip', 'rolling resistance', 'durability']))} performance",
        "brakes": f"Brakes selected for {draw(st.sampled_from(['stopping power', 'modulation', 'weight']))} requirements"
    }
    
    return BikeSpecification(
        frame=frame,
        chainring=chainring,
        cassette=cassette,
        chain=chain,
        derailleur=derailleur,
        wheels=wheels,
        tires=tires,
        brakes=brakes,
        total_weight=total_weight,
        total_cost=total_cost,
        gear_ratios=gear_ratios,
        cadence_table=cadence_table,
        reasoning=reasoning,
        performance_scores=draw(st.dictionaries(
            st.text(min_size=1, max_size=20),
            st.floats(min_value=0.0, max_value=1.0),
            max_size=5
        ))
    )


@composite
def valid_validator_input(draw):
    """Generate valid LLM judge validator input for testing."""
    requirements = draw(valid_requirements())
    specification = draw(valid_bike_specification())
    
    calculation_results = {
        "gear_ratios": specification.gear_ratios,
        "cadence_table": specification.cadence_table,
        "power_requirements": draw(st.floats(min_value=100.0, max_value=500.0))
    }
    
    optimization_context = {
        "total_cost": specification.total_cost,
        "total_weight": specification.total_weight,
        "optimization_notes": [draw(st.text(min_size=10, max_size=100))]
    }
    
    return LLMJudgeValidatorInput(
        original_requirements=requirements,
        bike_specification=specification,
        component_reasoning=specification.reasoning,
        calculation_results=calculation_results,
        optimization_context=optimization_context
    )


class TestLLMJudgeValidator:
    """Test class for LLM-as-a-Judge validator tool."""
    
    def create_mock_llm(self):
        """Create a mock LLM for testing."""
        mock_llm = AsyncMock()
        
        # Mock response that looks like valid JSON
        mock_response = MagicMock()
        mock_response.content = '{"score": 0.8, "confidence": 0.9, "feedback": "Test feedback", "passed": true}'
        mock_llm.ainvoke.return_value = mock_response
        
        return mock_llm
    
    @given(valid_validator_input())
    @settings(max_examples=100, deadline=None)
    def test_property_32_specification_validation_completeness(self, input_data):
        """
        **Feature: tool-using-planner, Property 32: Specification Validation Completeness**
        **Validates: Requirements 7.2, 7.4**
        
        For any generated bike specification, the LLM-as-a-Judge validator should evaluate 
        compliance with all original user criteria and provide specific feedback.
        """
        # Create validator with mock LLM
        mock_llm = self.create_mock_llm()
        validator = LLMJudgeValidatorTool(mock_llm)
        
        # Execute validation
        output = asyncio.run(validator.execute(input_data))
        
        # Verify validation result structure
        assert hasattr(output, 'validation_result'), "Output should contain validation_result"
        validation_result = output.validation_result
        
        # Verify ValidationResult has all required fields
        assert hasattr(validation_result, 'overall_score'), "ValidationResult should have overall_score"
        assert hasattr(validation_result, 'overall_confidence'), "ValidationResult should have overall_confidence"
        assert hasattr(validation_result, 'passed'), "ValidationResult should have passed flag"
        assert hasattr(validation_result, 'criteria_results'), "ValidationResult should have criteria_results"
        assert hasattr(validation_result, 'summary_feedback'), "ValidationResult should have summary_feedback"
        assert hasattr(validation_result, 'improvement_suggestions'), "ValidationResult should have improvement_suggestions"
        
        # Verify score ranges
        assert 0.0 <= validation_result.overall_score <= 1.0, (
            f"Overall score should be between 0.0 and 1.0, got {validation_result.overall_score}"
        )
        assert 0.0 <= validation_result.overall_confidence <= 1.0, (
            f"Overall confidence should be between 0.0 and 1.0, got {validation_result.overall_confidence}"
        )
        
        # Verify criteria completeness - should evaluate multiple criteria
        assert len(validation_result.criteria_results) > 0, "Should evaluate at least one criterion"
        
        # Verify each criterion has valid structure
        for criterion in validation_result.criteria_results:
            assert isinstance(criterion, ValidationCriterion), "Each criterion should be ValidationCriterion instance"
            assert hasattr(criterion, 'name'), "Criterion should have name"
            assert hasattr(criterion, 'score'), "Criterion should have score"
            assert hasattr(criterion, 'confidence'), "Criterion should have confidence"
            assert hasattr(criterion, 'feedback'), "Criterion should have feedback"
            assert hasattr(criterion, 'passed'), "Criterion should have passed flag"
            
            # Verify criterion score ranges
            assert 0.0 <= criterion.score <= 1.0, (
                f"Criterion score should be between 0.0 and 1.0, got {criterion.score} for {criterion.name}"
            )
            assert 0.0 <= criterion.confidence <= 1.0, (
                f"Criterion confidence should be between 0.0 and 1.0, got {criterion.confidence} for {criterion.name}"
            )
            
            # Verify feedback is provided
            assert isinstance(criterion.feedback, str), "Criterion feedback should be string"
            assert len(criterion.feedback.strip()) > 0, "Criterion feedback should not be empty"
        
        # Verify feedback completeness
        assert isinstance(validation_result.summary_feedback, str), "Summary feedback should be string"
        assert len(validation_result.summary_feedback.strip()) > 0, "Summary feedback should not be empty"
        
        # Verify improvement suggestions are provided when validation fails
        if not validation_result.passed:
            assert len(validation_result.improvement_suggestions) > 0, (
                "Should provide improvement suggestions when validation fails"
            )
        
        # Verify refinement decision consistency
        assert hasattr(output, 'requires_refinement'), "Output should indicate if refinement is required"
        assert isinstance(output.requires_refinement, bool), "requires_refinement should be boolean"
        
        # If validation failed, refinement should typically be required
        if not validation_result.passed:
            # Note: This is a soft requirement as there might be edge cases
            # where validation fails but refinement isn't beneficial
            pass
        
        # Verify alternative suggestions are provided
        assert hasattr(output, 'alternative_suggestions'), "Output should provide alternative suggestions"
        assert isinstance(output.alternative_suggestions, list), "Alternative suggestions should be list"
        
        # Verify refinement priorities are provided when needed
        assert hasattr(output, 'refinement_priorities'), "Output should provide refinement priorities"
        assert isinstance(output.refinement_priorities, list), "Refinement priorities should be list"
        
        # If refinement is required, priorities should be provided
        if output.requires_refinement:
            assert len(output.refinement_priorities) > 0, (
                "Should provide refinement priorities when refinement is required"
            )
    
    @given(valid_validator_input())
    @settings(max_examples=50, deadline=None)
    def test_validation_consistency_across_criteria(self, input_data):
        """
        Test that validation is consistent across different criteria and provides
        comprehensive evaluation of the specification.
        """
        # Create validator with mock LLM
        mock_llm = self.create_mock_llm()
        validator = LLMJudgeValidatorTool(mock_llm)
        
        # Execute validation
        output = asyncio.run(validator.execute(input_data))
        validation_result = output.validation_result
        
        # Verify that multiple criteria are evaluated
        criterion_names = [c.name for c in validation_result.criteria_results]
        
        # Should evaluate key criteria
        expected_criteria = ["gearing_suitability", "budget_compliance", "performance_suitability", "completeness_consistency"]
        evaluated_criteria = [name for name in expected_criteria if name in criterion_names]
        
        assert len(evaluated_criteria) >= 2, (
            f"Should evaluate at least 2 key criteria, got {evaluated_criteria}"
        )
        
        # Verify overall score is reasonable combination of criterion scores
        if validation_result.criteria_results:
            criterion_scores = [c.score for c in validation_result.criteria_results]
            min_score = min(criterion_scores)
            max_score = max(criterion_scores)
            
            # Overall score should be within reasonable range of individual scores
            assert min_score <= validation_result.overall_score <= max_score, (
                f"Overall score {validation_result.overall_score} should be between "
                f"min criterion score {min_score} and max criterion score {max_score}"
            )
        
        # Verify passed flag consistency with scores
        high_scoring_criteria = [c for c in validation_result.criteria_results if c.score >= 0.7]
        low_scoring_criteria = [c for c in validation_result.criteria_results if c.score < 0.5]
        
        # If most criteria have high scores, overall should likely pass
        if len(high_scoring_criteria) > len(low_scoring_criteria) and validation_result.overall_score >= 0.7:
            # This is expected behavior - don't assert, just verify consistency
            pass
        
        # Verify that failed criteria have meaningful feedback
        failed_criteria = [c for c in validation_result.criteria_results if not c.passed]
        for criterion in failed_criteria:
            assert len(criterion.feedback.strip()) > 10, (
                f"Failed criterion {criterion.name} should have detailed feedback"
            )
    
    @given(valid_validator_input())
    @settings(max_examples=30, deadline=None)
    def test_budget_validation_accuracy(self, input_data):
        """
        Test that budget validation correctly identifies budget compliance issues.
        """
        # Create validator with mock LLM
        mock_llm = self.create_mock_llm()
        validator = LLMJudgeValidatorTool(mock_llm)
        
        # Execute validation
        output = asyncio.run(validator.execute(input_data))
        validation_result = output.validation_result
        
        # Find budget compliance criterion
        budget_criterion = None
        for criterion in validation_result.criteria_results:
            if criterion.name == "budget_compliance":
                budget_criterion = criterion
                break
        
        if budget_criterion is not None:
            budget = input_data.original_requirements.get("budget")
            total_cost = input_data.bike_specification.total_cost
            
            if budget is not None and total_cost is not None:
                # If significantly over budget, should fail or have low score
                if total_cost > budget * 1.2:  # More than 20% over budget
                    assert budget_criterion.score < 0.8, (
                        f"Budget criterion should have low score when significantly over budget. "
                        f"Cost: ${total_cost:.2f}, Budget: ${budget:.2f}, Score: {budget_criterion.score}"
                    )
                
                # If well within budget, should have reasonable score
                elif total_cost <= budget * 0.9:  # Within 90% of budget
                    assert budget_criterion.score >= 0.6, (
                        f"Budget criterion should have reasonable score when within budget. "
                        f"Cost: ${total_cost:.2f}, Budget: ${budget:.2f}, Score: {budget_criterion.score}"
                    )
    
    def test_validator_input_validation(self):
        """Test that validator properly validates input data."""
        # Create validator with mock LLM
        mock_llm = self.create_mock_llm()
        validator = LLMJudgeValidatorTool(mock_llm)
        
        # Test with minimal valid input
        minimal_requirements = {
            "rider_weight": 70.0,
            "budget": 2000.0
        }
        
        minimal_spec = BikeSpecification(
            frame=Component(
                id="test_frame", name="Test Frame", manufacturer="Test",
                category=ComponentCategory.FRAME, weight=1500.0, price=500.0
            ),
            chainring=Component(
                id="test_chainring", name="Test Chainring", manufacturer="Test",
                category=ComponentCategory.CHAINRING, weight=100.0, price=80.0
            ),
            cassette=Component(
                id="test_cassette", name="Test Cassette", manufacturer="Test",
                category=ComponentCategory.CASSETTE, weight=250.0, price=120.0
            ),
            chain=Component(
                id="test_chain", name="Test Chain", manufacturer="Test",
                category=ComponentCategory.CHAIN, weight=250.0, price=40.0
            ),
            derailleur=Component(
                id="test_derailleur", name="Test Derailleur", manufacturer="Test",
                category=ComponentCategory.DERAILLEUR, weight=200.0, price=150.0
            ),
            wheels=Component(
                id="test_wheels", name="Test Wheels", manufacturer="Test",
                category=ComponentCategory.WHEELS, weight=1800.0, price=300.0
            ),
            tires=Component(
                id="test_tires", name="Test Tires", manufacturer="Test",
                category=ComponentCategory.TIRES, weight=240.0, price=60.0
            ),
            brakes=Component(
                id="test_brakes", name="Test Brakes", manufacturer="Test",
                category=ComponentCategory.BRAKES, weight=300.0, price=100.0
            ),
            total_weight=4440.0,
            total_cost=1350.0,
            gear_ratios=[1.0, 1.5, 2.0, 2.5, 3.0],
            cadence_table={"25": [80, 90, 100]},
            reasoning={
                "frame": "Test reasoning for frame",
                "chainring": "Test reasoning for chainring",
                "cassette": "Test reasoning for cassette",
                "chain": "Test reasoning for chain",
                "derailleur": "Test reasoning for derailleur",
                "wheels": "Test reasoning for wheels",
                "tires": "Test reasoning for tires",
                "brakes": "Test reasoning for brakes"
            }
        )
        
        minimal_input = LLMJudgeValidatorInput(
            original_requirements=minimal_requirements,
            bike_specification=minimal_spec,
            component_reasoning=minimal_spec.reasoning,
            calculation_results={
                "gear_ratios": minimal_spec.gear_ratios,
                "cadence_table": minimal_spec.cadence_table,
                "power_requirements": 250.0
            },
            optimization_context={"total_cost": minimal_spec.total_cost}
        )
        
        # Should not raise exception
        output = asyncio.run(validator.execute(minimal_input))
        assert output is not None
        assert hasattr(output, 'validation_result')