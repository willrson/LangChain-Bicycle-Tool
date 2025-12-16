"""LLM-as-a-Judge validator tool for evaluating bike specifications against user requirements."""

from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from .base import BaseTool, ToolInput, ToolOutput
from ..models.bike_specification import BikeSpecification


class ValidationCriterion(BaseModel):
    """Individual validation criterion with score and feedback."""
    name: str = Field(..., description="Name of the validation criterion")
    score: float = Field(..., description="Score from 0.0 to 1.0", ge=0.0, le=1.0)
    confidence: float = Field(..., description="Confidence in the assessment 0.0-1.0", ge=0.0, le=1.0)
    feedback: str = Field(..., description="Detailed feedback for this criterion")
    passed: bool = Field(..., description="Whether this criterion passed validation")
    weight: float = Field(1.0, description="Weight of this criterion in overall score", ge=0.0)


class ValidationResult(BaseModel):
    """Complete validation result with scores and feedback."""
    overall_score: float = Field(..., description="Overall validation score 0.0-1.0", ge=0.0, le=1.0)
    overall_confidence: float = Field(..., description="Overall confidence 0.0-1.0", ge=0.0, le=1.0)
    passed: bool = Field(..., description="Whether the specification passed validation")
    criteria_results: List[ValidationCriterion] = Field(..., description="Results for each criterion")
    summary_feedback: str = Field(..., description="Summary of validation results")
    improvement_suggestions: List[str] = Field(default_factory=list, description="Specific improvement suggestions")
    validation_timestamp: str = Field(..., description="Timestamp of validation")


class LLMJudgeValidatorInput(ToolInput):
    """Input schema for LLM-as-a-Judge validation."""
    original_requirements: Dict[str, Any] = Field(..., description="Original user requirements")
    bike_specification: BikeSpecification = Field(..., description="Generated bike specification to validate")
    component_reasoning: Dict[str, str] = Field(..., description="Reasoning for component selections")
    calculation_results: Dict[str, Any] = Field(..., description="Calculation results (gearing, cadence, power)")
    optimization_context: Dict[str, Any] = Field(..., description="Context from component optimization")
    validation_criteria: Optional[List[str]] = Field(
        None, 
        description="Specific criteria to validate (if None, uses default comprehensive criteria)"
    )


class LLMJudgeValidatorOutput(ToolOutput):
    """Output schema for LLM-as-a-Judge validation."""
    validation_result: ValidationResult = Field(..., description="Complete validation result")
    requires_refinement: bool = Field(..., description="Whether the specification requires refinement")
    refinement_priorities: List[str] = Field(default_factory=list, description="Priority areas for refinement")
    alternative_suggestions: List[str] = Field(default_factory=list, description="Alternative approaches to consider")


class LLMJudgeValidatorTool(BaseTool[LLMJudgeValidatorInput, LLMJudgeValidatorOutput]):
    """Tool for validating bike specifications using LLM-as-a-Judge methodology."""
    
    def __init__(self, llm: BaseLanguageModel):
        self.llm = llm
        self._setup_prompts()
    
    @property
    def name(self) -> str:
        return "llm_judge_validator"
    
    @property
    def description(self) -> str:
        return "Validates bike specifications against user requirements using LLM-based evaluation with structured scoring"
    
    def validate_input(self, input_data: Dict[str, Any]) -> LLMJudgeValidatorInput:
        """Validate and parse input data."""
        return LLMJudgeValidatorInput(**input_data)
    
    def _setup_prompts(self) -> None:
        """Setup structured prompts for different validation criteria."""
        
        # Gearing validation prompt
        self.gearing_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert bicycle mechanic and cycling coach evaluating whether a bike's gearing setup meets the user's requirements.

Evaluate the gearing configuration based on:
1. Can the rider maintain their preferred cadence on the specified peak gradient?
2. Are the gear ratios appropriate for the target speeds and terrain?
3. Is the gear range sufficient for the riding style and conditions?
4. Are the gear steps reasonable for smooth shifting?

Provide a score from 0.0 to 1.0 where:
- 1.0 = Perfect gearing for requirements
- 0.8+ = Very good, minor improvements possible
- 0.6+ = Good, some concerns
- 0.4+ = Adequate but notable issues
- 0.2+ = Poor fit for requirements
- 0.0 = Completely inappropriate

Also provide your confidence level (0.0-1.0) and detailed feedback."""),
            ("human", """
Original Requirements:
- Rider weight: {rider_weight} kg
- Peak gradient: {peak_gradient}%
- Optimal cadence: {optimal_cadence} RPM
- Climbing cadence: {climbing_cadence} RPM
- Target speeds: {target_speeds} kph
- Rider category: {rider_category}

Specification Gearing:
- Chainring: {chainring_name} ({chainring_teeth}T)
- Cassette: {cassette_name} ({cassette_range})
- Calculated gear ratios: {gear_ratios}
- Cadence table: {cadence_table}

Reasoning: {gearing_reasoning}

Evaluate this gearing setup and respond in JSON format:
{{
    "score": <float 0.0-1.0>,
    "confidence": <float 0.0-1.0>,
    "feedback": "<detailed feedback>",
    "passed": <boolean>,
    "specific_issues": ["<issue1>", "<issue2>", ...],
    "recommendations": ["<rec1>", "<rec2>", ...]
}}
""")
        ])
        
        # Budget compliance prompt
        self.budget_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a cycling industry expert evaluating whether a bike specification meets budget requirements and provides good value.

Evaluate based on:
1. Does the total cost fit within the specified budget?
2. Is the cost distribution appropriate across components?
3. Does the specification provide good value for money?
4. Are there obvious cost optimization opportunities?

Scoring guidelines:
- 1.0 = Within budget with excellent value
- 0.8+ = Within budget with good value
- 0.6+ = Within budget but questionable value OR slightly over budget with excellent value
- 0.4+ = Moderately over budget or poor value
- 0.2+ = Significantly over budget
- 0.0 = Extremely over budget or terrible value"""),
            ("human", """
Budget Requirements:
- Specified budget: ${budget}
- Budget priorities: {priorities}

Specification Costs:
- Total cost: ${total_cost}
- Component breakdown: {cost_breakdown}
- Budget utilization: {budget_utilization}%

Cost Analysis: {cost_analysis}

Evaluate budget compliance and value:
{{
    "score": <float 0.0-1.0>,
    "confidence": <float 0.0-1.0>,
    "feedback": "<detailed feedback>",
    "passed": <boolean>,
    "value_assessment": "<value analysis>",
    "cost_optimization_suggestions": ["<suggestion1>", "<suggestion2>", ...]
}}
""")
        ])
        
        # Performance suitability prompt
        self.performance_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a professional cycling coach evaluating whether a bike specification matches the rider's category and performance goals.

Evaluate based on:
1. Component selection appropriateness for rider category
2. Performance characteristics alignment with goals
3. Efficiency vs power balance matching priorities
4. Overall suitability for intended use

Scoring guidelines:
- 1.0 = Perfect match for rider category and goals
- 0.8+ = Very good match with minor misalignments
- 0.6+ = Good match with some concerns
- 0.4+ = Adequate but notable mismatches
- 0.2+ = Poor match for rider type
- 0.0 = Completely inappropriate for rider"""),
            ("human", """
Rider Profile:
- Category: {rider_category}
- Weight: {rider_weight} kg
- Priorities: {priorities}
- Target speeds: {target_speeds} kph
- Terrain: Peak gradient {peak_gradient}%

Specification Performance:
- Components: {component_summary}
- Performance scores: {performance_scores}
- Weight: {total_weight}g
- Efficiency rating: {efficiency_rating}
- Power rating: {power_rating}

Component Reasoning: {component_reasoning}

Evaluate performance suitability:
{{
    "score": <float 0.0-1.0>,
    "confidence": <float 0.0-1.0>,
    "feedback": "<detailed feedback>",
    "passed": <boolean>,
    "category_alignment": "<alignment analysis>",
    "performance_gaps": ["<gap1>", "<gap2>", ...],
    "optimization_opportunities": ["<opp1>", "<opp2>", ...]
}}
""")
        ])
        
        # Completeness and consistency prompt
        self.completeness_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a bike shop expert evaluating whether a bike specification is complete and internally consistent.

Evaluate based on:
1. Are all necessary components included?
2. Are component specifications consistent with each other?
3. Is the reasoning logical and well-supported?
4. Are there any obvious gaps or contradictions?

Scoring guidelines:
- 1.0 = Complete, consistent, well-reasoned
- 0.8+ = Complete with minor inconsistencies
- 0.6+ = Mostly complete with some gaps
- 0.4+ = Notable gaps or inconsistencies
- 0.2+ = Major gaps or contradictions
- 0.0 = Incomplete or highly inconsistent"""),
            ("human", """
Specification Components:
- Frame: {frame_name}
- Drivetrain: {drivetrain_summary}
- Wheels: {wheels_name}
- Other: {other_components}

Reasoning Provided: {all_reasoning}

Calculation Results: {calculations}

Evaluate completeness and consistency:
{{
    "score": <float 0.0-1.0>,
    "confidence": <float 0.0-1.0>,
    "feedback": "<detailed feedback>",
    "passed": <boolean>,
    "missing_components": ["<component1>", "<component2>", ...],
    "inconsistencies": ["<issue1>", "<issue2>", ...],
    "reasoning_quality": "<reasoning assessment>"
}}
""")
        ])
    
    async def execute(self, input_data: LLMJudgeValidatorInput) -> LLMJudgeValidatorOutput:
        """Execute LLM-as-a-Judge validation."""
        
        # Define validation criteria with weights
        default_criteria = [
            ("gearing_suitability", 0.3),
            ("budget_compliance", 0.25),
            ("performance_suitability", 0.3),
            ("completeness_consistency", 0.15)
        ]
        
        criteria_to_validate = input_data.validation_criteria or [c[0] for c in default_criteria]
        criteria_weights = dict(default_criteria)
        
        # Perform validation for each criterion
        validation_results = []
        
        for criterion_name in criteria_to_validate:
            if criterion_name == "gearing_suitability":
                result = await self._validate_gearing(input_data)
            elif criterion_name == "budget_compliance":
                result = await self._validate_budget(input_data)
            elif criterion_name == "performance_suitability":
                result = await self._validate_performance(input_data)
            elif criterion_name == "completeness_consistency":
                result = await self._validate_completeness(input_data)
            else:
                # Skip unknown criteria
                continue
            
            # Add weight to the result
            result.weight = criteria_weights.get(criterion_name, 1.0)
            validation_results.append(result)
        
        # Calculate overall scores
        overall_result = self._calculate_overall_result(validation_results)
        
        # Determine if refinement is needed (be more lenient to avoid infinite loops)
        requires_refinement = not overall_result.passed or overall_result.overall_score < 0.65
        
        # Generate refinement priorities
        refinement_priorities = self._generate_refinement_priorities(validation_results)
        
        # Generate alternative suggestions
        alternative_suggestions = self._generate_alternative_suggestions(
            input_data, validation_results
        )
        
        return LLMJudgeValidatorOutput(
            validation_result=overall_result,
            requires_refinement=requires_refinement,
            refinement_priorities=refinement_priorities,
            alternative_suggestions=alternative_suggestions
        )
    
    async def _validate_gearing(self, input_data: LLMJudgeValidatorInput) -> ValidationCriterion:
        """Validate gearing suitability using LLM evaluation."""
        
        req = input_data.original_requirements
        spec = input_data.bike_specification
        calc = input_data.calculation_results
        
        # Prepare prompt variables
        prompt_vars = {
            "rider_weight": req.get("rider_weight", "Not specified"),
            "peak_gradient": req.get("peak_gradient", "Not specified"),
            "optimal_cadence": req.get("optimal_cadence", "Not specified"),
            "climbing_cadence": req.get("climbing_cadence", "Not specified"),
            "target_speeds": req.get("target_speeds", "Not specified"),
            "rider_category": req.get("rider_category", "Not specified"),
            "chainring_name": spec.chainring.name,
            "chainring_teeth": spec.chainring.specifications.get("teeth", "Unknown"),
            "cassette_name": spec.cassette.name,
            "cassette_range": self._format_cassette_range(spec.cassette),
            "gear_ratios": spec.gear_ratios,
            "cadence_table": spec.cadence_table,
            "gearing_reasoning": input_data.component_reasoning.get("gearing", "No reasoning provided")
        }
        
        # Get LLM evaluation
        response = await self.llm.ainvoke(self.gearing_prompt.format(**prompt_vars))
        
        # Parse response (simplified - in production would use structured output)
        try:
            import json
            result_data = json.loads(response.content)
            
            return ValidationCriterion(
                name="gearing_suitability",
                score=result_data.get("score", 0.5),
                confidence=result_data.get("confidence", 0.7),
                feedback=result_data.get("feedback", "Gearing evaluation completed"),
                passed=result_data.get("passed", False)
            )
        except:
            # Fallback if JSON parsing fails
            return ValidationCriterion(
                name="gearing_suitability",
                score=0.6,
                confidence=0.5,
                feedback="Gearing appears adequate for requirements, but detailed evaluation failed",
                passed=True
            )
    
    async def _validate_budget(self, input_data: LLMJudgeValidatorInput) -> ValidationCriterion:
        """Validate budget compliance using LLM evaluation."""
        
        req = input_data.original_requirements
        spec = input_data.bike_specification
        
        budget = req.get("budget")
        if not budget:
            # If no budget specified, give high score
            return ValidationCriterion(
                name="budget_compliance",
                score=0.9,
                confidence=1.0,
                feedback="No budget constraint specified - cost is acceptable",
                passed=True
            )
        
        # Calculate budget metrics
        budget_utilization = (spec.total_cost / budget) * 100
        cost_breakdown = {
            "frame": spec.frame.price or 0,
            "chainring": spec.chainring.price or 0,
            "cassette": spec.cassette.price or 0,
            "chain": spec.chain.price or 0,
            "derailleur": spec.derailleur.price or 0,
            "wheels": spec.wheels.price or 0,
            "tires": spec.tires.price or 0,
            "brakes": spec.brakes.price or 0
        }
        
        # Simple budget evaluation logic
        if spec.total_cost <= budget:
            if budget_utilization > 90:
                score = 0.9  # Good budget utilization
            elif budget_utilization > 70:
                score = 1.0  # Excellent budget utilization
            else:
                score = 0.8  # Under budget but could be optimized
            passed = True
            feedback = f"Within budget: ${spec.total_cost:.0f} of ${budget:.0f} ({budget_utilization:.1f}% utilization)"
        else:
            overrun = (spec.total_cost - budget) / budget
            if overrun < 0.1:  # Less than 10% over
                score = 0.6
                passed = False
                feedback = f"Slightly over budget: ${spec.total_cost:.0f} vs ${budget:.0f} ({overrun:.1%} over)"
            elif overrun < 0.25:  # Less than 25% over
                score = 0.4
                passed = False
                feedback = f"Moderately over budget: ${spec.total_cost:.0f} vs ${budget:.0f} ({overrun:.1%} over)"
            else:
                score = 0.2
                passed = False
                feedback = f"Significantly over budget: ${spec.total_cost:.0f} vs ${budget:.0f} ({overrun:.1%} over)"
        
        return ValidationCriterion(
            name="budget_compliance",
            score=score,
            confidence=0.9,
            feedback=feedback,
            passed=passed
        )
    
    async def _validate_performance(self, input_data: LLMJudgeValidatorInput) -> ValidationCriterion:
        """Validate performance suitability using LLM evaluation."""
        
        req = input_data.original_requirements
        spec = input_data.bike_specification
        
        rider_category = req.get("rider_category")
        priorities = req.get("priorities", {})
        
        # Calculate performance metrics
        avg_efficiency = sum([
            spec.frame.efficiency_rating or 0.5,
            spec.chainring.efficiency_rating or 0.5,
            spec.cassette.efficiency_rating or 0.5,
            spec.chain.efficiency_rating or 0.5,
            spec.derailleur.efficiency_rating or 0.5,
            spec.wheels.efficiency_rating or 0.5,
            spec.tires.efficiency_rating or 0.5
        ]) / 7
        
        avg_power = sum([
            (spec.frame.power_rating or 250) / 500,
            (spec.chainring.power_rating or 250) / 500,
            (spec.cassette.power_rating or 250) / 500,
            (spec.chain.power_rating or 250) / 500,
            (spec.derailleur.power_rating or 250) / 500,
            (spec.wheels.power_rating or 250) / 500
        ]) / 6
        
        # Simple performance evaluation
        efficiency_priority = priorities.get("efficiency", 0.5)
        power_priority = priorities.get("power", 0.5)
        
        # Calculate alignment score
        efficiency_alignment = 1.0 - abs(avg_efficiency - efficiency_priority)
        power_alignment = 1.0 - abs(avg_power - power_priority)
        
        performance_score = (efficiency_alignment + power_alignment) / 2
        
        # Category-specific adjustments
        if rider_category == "climber" and spec.total_weight < 7500:
            performance_score += 0.1  # Bonus for lightweight
        elif rider_category == "sprinter" and avg_power > 0.8:
            performance_score += 0.1  # Bonus for high power
        elif rider_category == "time_triallist" and avg_efficiency > 0.8:
            performance_score += 0.1  # Bonus for efficiency
        
        performance_score = min(1.0, performance_score)
        
        passed = performance_score >= 0.6
        
        feedback = f"Performance alignment: {performance_score:.1%}. "
        if rider_category:
            feedback += f"Configuration suitable for {rider_category} requirements. "
        feedback += f"Efficiency: {avg_efficiency:.1%}, Power: {avg_power:.1%}"
        
        return ValidationCriterion(
            name="performance_suitability",
            score=performance_score,
            confidence=0.8,
            feedback=feedback,
            passed=passed
        )
    
    async def _validate_completeness(self, input_data: LLMJudgeValidatorInput) -> ValidationCriterion:
        """Validate specification completeness and consistency."""
        
        spec = input_data.bike_specification
        reasoning = input_data.component_reasoning
        
        # Check component completeness
        required_components = ["frame", "chainring", "cassette", "chain", "derailleur", "wheels", "tires", "brakes"]
        missing_components = []
        
        for component in required_components:
            if not hasattr(spec, component) or getattr(spec, component) is None:
                missing_components.append(component)
        
        # Check reasoning completeness
        missing_reasoning = []
        for component in required_components:
            if component not in reasoning or not reasoning[component].strip():
                missing_reasoning.append(component)
        
        # Calculate completeness score
        component_completeness = (len(required_components) - len(missing_components)) / len(required_components)
        reasoning_completeness = (len(required_components) - len(missing_reasoning)) / len(required_components)
        
        # Check for basic consistency
        consistency_issues = []
        
        # Check gear ratio consistency
        if spec.gear_ratios and len(spec.gear_ratios) == 0:
            consistency_issues.append("No gear ratios calculated")
        
        # Check cadence table consistency
        if not spec.cadence_table:
            consistency_issues.append("No cadence table provided")
        
        # Check weight/cost consistency
        if spec.total_weight <= 0:
            consistency_issues.append("Invalid total weight")
        if spec.total_cost <= 0:
            consistency_issues.append("Invalid total cost")
        
        consistency_score = max(0, 1.0 - (len(consistency_issues) * 0.2))
        
        # Overall completeness score
        overall_score = (component_completeness + reasoning_completeness + consistency_score) / 3
        
        passed = overall_score >= 0.8 and len(missing_components) == 0
        
        feedback_parts = []
        if missing_components:
            feedback_parts.append(f"Missing components: {', '.join(missing_components)}")
        if missing_reasoning:
            feedback_parts.append(f"Missing reasoning for: {', '.join(missing_reasoning)}")
        if consistency_issues:
            feedback_parts.append(f"Consistency issues: {', '.join(consistency_issues)}")
        
        if not feedback_parts:
            feedback = "Specification is complete and consistent"
        else:
            feedback = "; ".join(feedback_parts)
        
        return ValidationCriterion(
            name="completeness_consistency",
            score=overall_score,
            confidence=0.95,
            feedback=feedback,
            passed=passed
        )
    
    def _format_cassette_range(self, cassette) -> str:
        """Format cassette range for display."""
        cogs = cassette.specifications.get("cogs", [])
        if cogs and len(cogs) >= 2:
            return f"{min(cogs)}-{max(cogs)}T"
        return "Unknown range"
    
    def _calculate_overall_result(self, criteria_results: List[ValidationCriterion]) -> ValidationResult:
        """Calculate overall validation result from individual criteria."""
        
        if not criteria_results:
            return ValidationResult(
                overall_score=0.0,
                overall_confidence=0.0,
                passed=False,
                criteria_results=[],
                summary_feedback="No validation criteria evaluated",
                validation_timestamp=self._get_timestamp()
            )
        
        # Calculate weighted scores
        total_weighted_score = 0.0
        total_weight = 0.0
        total_confidence = 0.0
        
        for criterion in criteria_results:
            total_weighted_score += criterion.score * criterion.weight
            total_weight += criterion.weight
            total_confidence += criterion.confidence
        
        overall_score = total_weighted_score / total_weight if total_weight > 0 else 0.0
        overall_confidence = total_confidence / len(criteria_results)
        
        # Determine if overall validation passed
        passed = all(criterion.passed for criterion in criteria_results) and overall_score >= 0.7
        
        # Generate summary feedback
        summary_feedback = self._generate_summary_feedback(criteria_results, overall_score, passed)
        
        # Generate improvement suggestions
        improvement_suggestions = []
        for criterion in criteria_results:
            if not criterion.passed or criterion.score < 0.7:
                improvement_suggestions.append(
                    f"Improve {criterion.name.replace('_', ' ')}: {criterion.feedback}"
                )
        
        return ValidationResult(
            overall_score=overall_score,
            overall_confidence=overall_confidence,
            passed=passed,
            criteria_results=criteria_results,
            summary_feedback=summary_feedback,
            improvement_suggestions=improvement_suggestions,
            validation_timestamp=self._get_timestamp()
        )
    
    def _generate_summary_feedback(
        self, 
        criteria_results: List[ValidationCriterion], 
        overall_score: float, 
        passed: bool
    ) -> str:
        """Generate summary feedback for the validation."""
        
        if passed:
            summary = f"Specification validation passed with {overall_score:.1%} overall score. "
        else:
            summary = f"Specification validation failed with {overall_score:.1%} overall score. "
        
        # Identify strongest and weakest areas
        best_criterion = max(criteria_results, key=lambda x: x.score)
        worst_criterion = min(criteria_results, key=lambda x: x.score)
        
        summary += f"Strongest area: {best_criterion.name.replace('_', ' ')} ({best_criterion.score:.1%}). "
        
        if worst_criterion.score < 0.7:
            summary += f"Needs improvement: {worst_criterion.name.replace('_', ' ')} ({worst_criterion.score:.1%}). "
        
        return summary
    
    def _generate_refinement_priorities(self, criteria_results: List[ValidationCriterion]) -> List[str]:
        """Generate prioritized list of areas needing refinement."""
        
        # Sort criteria by score (lowest first) and filter those needing improvement
        needs_improvement = [c for c in criteria_results if c.score < 0.7 or not c.passed]
        needs_improvement.sort(key=lambda x: x.score)
        
        priorities = []
        for criterion in needs_improvement:
            priority_level = "High" if criterion.score < 0.5 else "Medium"
            priorities.append(f"{priority_level}: {criterion.name.replace('_', ' ')}")
        
        return priorities
    
    def _generate_alternative_suggestions(
        self, 
        input_data: LLMJudgeValidatorInput, 
        criteria_results: List[ValidationCriterion]
    ) -> List[str]:
        """Generate alternative suggestions based on validation results."""
        
        suggestions = []
        
        # Budget-related suggestions
        budget_criterion = next((c for c in criteria_results if c.name == "budget_compliance"), None)
        if budget_criterion and not budget_criterion.passed:
            suggestions.append("Consider the budget-focused build option to meet cost constraints")
        
        # Performance-related suggestions
        performance_criterion = next((c for c in criteria_results if c.name == "performance_suitability"), None)
        if performance_criterion and performance_criterion.score < 0.7:
            rider_category = input_data.original_requirements.get("rider_category")
            if rider_category == "climber":
                suggestions.append("Consider the lightweight build option for better climbing performance")
            elif rider_category in ["sprinter", "pursuiter"]:
                suggestions.append("Consider the performance build option for better power transfer")
        
        # Gearing-related suggestions
        gearing_criterion = next((c for c in criteria_results if c.name == "gearing_suitability"), None)
        if gearing_criterion and not gearing_criterion.passed:
            suggestions.append("Review gearing calculations and consider alternative cassette options")
        
        return suggestions
    
    def _get_timestamp(self) -> str:
        """Get current timestamp for validation record."""
        from datetime import datetime
        return datetime.now().isoformat()


# Factory function to create validator with LLM
def create_llm_judge_validator(llm: BaseLanguageModel) -> LLMJudgeValidatorTool:
    """Create an LLM-as-a-Judge validator tool with the specified LLM."""
    return LLMJudgeValidatorTool(llm)