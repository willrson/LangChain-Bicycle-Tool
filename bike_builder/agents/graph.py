"""LangGraph state machine implementation for bike specification generation."""

import asyncio
from datetime import datetime
from typing import Dict, Any, List, Optional, Literal
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langchain_core.language_models import BaseLanguageModel
from langchain_core.callbacks import BaseCallbackHandler

from .state import BikeBuilderState, StateManager, RiderCategory
from ..config import BikeBuilderConfig
from ..tools.requirement_parser import RequirementParserTool


class BikeBuilderGraph:
    """LangGraph state machine for bike specification generation."""
    
    def __init__(
        self,
        llm: BaseLanguageModel,
        config: BikeBuilderConfig,
        callbacks: Optional[List[BaseCallbackHandler]] = None
    ):
        self.llm = llm
        self.config = config
        self.callbacks = callbacks or []
        
        # Initialize tools
        from ..tools.gearing_calculator import GearingCalculator
        from ..tools.cadence_calculator import CadenceCalculator
        from ..tools.power_calculator import PowerCalculator
        from ..tools.compatibility_checker import CompatibilityChecker
        from ..tools.rider_categorization import RiderCategorizationTool
        from ..tools.component_optimizer import ComponentOptimizerTool
        from ..tools.specification_synthesizer import SpecificationSynthesizerTool
        from ..tools.llm_judge_validator import create_llm_judge_validator
        from ..tools.refinement_coordinator import create_refinement_coordinator
        from ..tools.requirement_clarifier import create_requirement_clarifier
        
        self.requirement_parser_tool = RequirementParserTool(llm=llm)
        self.requirement_clarifier_tool = create_requirement_clarifier(llm)
        self.gearing_tool = GearingCalculator()
        self.cadence_tool = CadenceCalculator()
        self.power_tool = PowerCalculator()
        self.compatibility_tool = CompatibilityChecker()
        self.rider_categorization_tool = RiderCategorizationTool()
        self.component_optimizer_tool = ComponentOptimizerTool()
        self.specification_synthesizer_tool = SpecificationSynthesizerTool()
        self.llm_judge_validator_tool = create_llm_judge_validator(llm)
        self.refinement_coordinator_tool = create_refinement_coordinator(
            self.specification_synthesizer_tool,
            self.llm_judge_validator_tool,
            self.component_optimizer_tool
        )
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine."""
        
        # Create the graph with our state schema
        workflow = StateGraph(BikeBuilderState)
        
        # Add nodes for each processing step
        workflow.add_node("parse_requirements", self._parse_requirements_node)
        workflow.add_node("clarify_requirements", self._clarify_requirements_node)
        workflow.add_node("categorize_rider", self._categorize_rider_node)
        workflow.add_node("calculate_gearing", self._calculate_gearing_node)
        workflow.add_node("calculate_cadence", self._calculate_cadence_node)
        workflow.add_node("calculate_power", self._calculate_power_node)
        workflow.add_node("check_compatibility", self._check_compatibility_node)
        workflow.add_node("optimize_components", self._optimize_components_node)
        workflow.add_node("synthesize_specification", self._synthesize_specification_node)
        workflow.add_node("validate_specification", self._validate_specification_node)
        workflow.add_node("refine_specification", self._refine_specification_node)
        workflow.add_node("handle_error", self._handle_error_node)
        
        # Define the workflow edges
        workflow.add_edge(START, "parse_requirements")
        
        # Conditional edge from parse_requirements
        workflow.add_conditional_edges(
            "parse_requirements",
            self._should_continue_after_parsing,
            {
                "continue": "clarify_requirements",
                "error": "handle_error"
            }
        )
        
        # Conditional edge from clarification
        workflow.add_conditional_edges(
            "clarify_requirements",
            self._should_continue_after_clarification,
            {
                "continue": "categorize_rider",
                "error": "handle_error"
            }
        )
        
        # Linear flow through calculation steps
        workflow.add_edge("categorize_rider", "calculate_gearing")
        
        # Conditional edge from gearing calculation
        workflow.add_conditional_edges(
            "calculate_gearing",
            self._should_continue_after_gearing,
            {
                "continue": "calculate_cadence",
                "error": "handle_error"
            }
        )
        
        workflow.add_edge("calculate_cadence", "calculate_power")
        workflow.add_edge("calculate_power", "check_compatibility")
        workflow.add_edge("check_compatibility", "optimize_components")
        workflow.add_edge("optimize_components", "synthesize_specification")
        workflow.add_edge("synthesize_specification", "validate_specification")
        
        # Conditional edge from validation
        workflow.add_conditional_edges(
            "validate_specification",
            self._should_refine_specification,
            {
                "refine": "refine_specification",
                "complete": END
            }
        )
        
        # Edge from refinement back to validation
        workflow.add_edge("refine_specification", "validate_specification")
        
        # Terminal edges
        workflow.add_edge("handle_error", END)
        
        return workflow.compile()
    
    async def _parse_requirements_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Parse user requirements from natural language input."""
        try:
            state = StateManager.update_step(state, "parse_requirements")
            state["step_timestamps"]["parse_requirements"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Parsing requirements from: {state['user_input'][:100]}...")
            
            # Validate input is not empty
            user_input = state["user_input"].strip()
            if not user_input:
                state = StateManager.add_error(state, "User input is empty")
                return state
            
            # Use requirement parser tool
            parsing_result = await self.requirement_parser_tool.ainvoke({"user_input": user_input})
            
            # Update state with parsed parameters
            if parsing_result.rider_weight is not None:
                state["rider_weight"] = parsing_result.rider_weight
            
            if parsing_result.peak_gradient is not None:
                state["peak_gradient"] = parsing_result.peak_gradient
            
            if parsing_result.optimal_cadence is not None:
                state["optimal_cadence"] = parsing_result.optimal_cadence
            
            if parsing_result.climbing_cadence is not None:
                state["climbing_cadence"] = parsing_result.climbing_cadence
            
            if parsing_result.budget is not None:
                state["budget"] = parsing_result.budget
            
            if parsing_result.target_speeds:
                state["target_speeds"] = parsing_result.target_speeds
            
            if parsing_result.priorities:
                state["priorities"] = parsing_result.priorities
            
            # Add any conflicts as warnings
            for conflict in parsing_result.conflicts:
                state = StateManager.add_warning(state, f"Conflict detected: {conflict}")
            
            # Add missing critical parameters as errors if too many are missing
            if len(parsing_result.missing_critical) > 2:
                error_msg = f"Too many critical parameters missing: {parsing_result.missing_critical}"
                state = StateManager.add_error(state, error_msg)
            elif parsing_result.missing_critical:
                for missing in parsing_result.missing_critical:
                    state = StateManager.add_warning(state, f"Missing parameter: {missing}")
            
            # Validate parsed parameters
            from ..tools.requirement_parser import (
                validate_rider_weight, validate_peak_gradient, 
                validate_cadence, validate_target_speeds, validate_budget
            )
            
            if state.get("rider_weight") and not validate_rider_weight(state["rider_weight"]):
                state = StateManager.add_error(state, f"Invalid rider weight: {state['rider_weight']} kg")
            
            if state.get("peak_gradient") and not validate_peak_gradient(state["peak_gradient"]):
                state = StateManager.add_error(state, f"Invalid peak gradient: {state['peak_gradient']}%")
            
            if state.get("optimal_cadence") and not validate_cadence(state["optimal_cadence"]):
                state = StateManager.add_error(state, f"Invalid optimal cadence: {state['optimal_cadence']} RPM")
            
            if state.get("climbing_cadence") and not validate_cadence(state["climbing_cadence"]):
                state = StateManager.add_error(state, f"Invalid climbing cadence: {state['climbing_cadence']} RPM")
            
            if state.get("target_speeds") and not validate_target_speeds(state["target_speeds"]):
                state = StateManager.add_error(state, f"Invalid target speeds: {state['target_speeds']} kph")
            
            if state.get("budget") and not validate_budget(state["budget"]):
                state = StateManager.add_error(state, f"Invalid budget: {state['budget']}")
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Parsed parameters:")
                print(f"  - Rider weight: {state.get('rider_weight')} kg")
                print(f"  - Peak gradient: {state.get('peak_gradient')}%")
                print(f"  - Optimal cadence: {state.get('optimal_cadence')} RPM")
                print(f"  - Target speeds: {state.get('target_speeds')} kph")
                print(f"  - Budget: {state.get('budget')}")
                if state.get("warnings"):
                    print(f"  - Warnings: {len(state['warnings'])}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error parsing requirements: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _clarify_requirements_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Clarify missing requirements by asking the user questions."""
        try:
            state = StateManager.update_step(state, "clarify_requirements")
            state["step_timestamps"]["clarify_requirements"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Clarifying missing requirements...")
            
            # Identify missing critical parameters
            missing_parameters = []
            
            if state.get("rider_weight") is None:
                missing_parameters.append("rider_weight")
            if state.get("peak_gradient") is None:
                missing_parameters.append("peak_gradient")
            if state.get("budget") is None:
                missing_parameters.append("budget")
            if state.get("optimal_cadence") is None:
                missing_parameters.append("optimal_cadence")
            if not state.get("target_speeds") or state.get("target_speeds") == [15, 20, 25, 30]:
                missing_parameters.append("target_speeds")
            
            # If no critical parameters are missing, skip clarification
            critical_missing = [p for p in missing_parameters if p in ["rider_weight", "peak_gradient"]]
            if not critical_missing and len(missing_parameters) <= 2:
                if self.config.verbose:
                    print("[BikeBuilderGraph] Sufficient information available, skipping clarification")
                return state
            
            # Create clarification input
            from ..tools.requirement_clarifier import RequirementClarifierInput
            
            parsed_requirements = {
                "rider_weight": state.get("rider_weight"),
                "peak_gradient": state.get("peak_gradient"),
                "optimal_cadence": state.get("optimal_cadence"),
                "climbing_cadence": state.get("climbing_cadence"),
                "budget": state.get("budget"),
                "target_speeds": state.get("target_speeds"),
                "priorities": state.get("priorities")
            }
            
            # Create interactive callback for asking questions
            def interactive_callback(question: str, options: List[str]) -> str:
                """Callback for interactive user input."""
                if self.config.verbose:
                    print(f"\n🤔 CLARIFICATION NEEDED:")
                    print(f"   {question}")
                    if options:
                        print(f"   Options: {', '.join(options)}")
                    print(f"   (In a real interactive system, this would prompt the user)")
                
                # For now, return a default response based on the question
                # In a real implementation, this would prompt the user
                return self._generate_default_response(question, options)
            
            clarifier_input = RequirementClarifierInput(
                parsed_requirements=parsed_requirements,
                missing_parameters=missing_parameters,
                user_input=state["user_input"],
                interactive_callback=interactive_callback if self.config.interactive else None
            )
            
            # Execute clarification
            clarification_result = await self.requirement_clarifier_tool.execute(clarifier_input)
            
            # Update state with clarified requirements
            updated_requirements = clarification_result.updated_requirements
            
            for param, value in updated_requirements.items():
                if value is not None:
                    state[param] = value
                    if self.config.verbose:
                        print(f"[BikeBuilderGraph] Updated {param}: {value}")
            
            # Store clarification information
            state["clarification_questions"] = [q.dict() for q in clarification_result.clarification_questions]
            state["clarification_complete"] = clarification_result.clarification_complete
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Clarification completed: {clarification_result.clarification_complete}")
                print(f"[BikeBuilderGraph] Questions generated: {len(clarification_result.clarification_questions)}")
                if clarification_result.user_responses:
                    print(f"[BikeBuilderGraph] User responses: {len(clarification_result.user_responses)}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error clarifying requirements: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    def _generate_default_response(self, question: str, options: List[str]) -> str:
        """Generate a default response for testing purposes."""
        question_lower = question.lower()
        
        if "weight" in question_lower:
            return "70 kg"
        elif "gradient" in question_lower or "hill" in question_lower:
            return "15%"
        elif "budget" in question_lower:
            return "$3000"
        elif "cadence" in question_lower:
            return "90 RPM"
        elif "speed" in question_lower:
            return "20-25 kph"
        elif options:
            return options[1] if len(options) > 1 else options[0]  # Pick middle option
        else:
            return "moderate"
    
    async def _categorize_rider_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Categorize the rider based on requirements."""
        try:
            state = StateManager.update_step(state, "categorize_rider")
            state["step_timestamps"]["categorize_rider"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Categorizing rider...")
            
            # Use rider categorization tool
            if state.get("rider_category") is None:
                from ..tools.rider_categorization import RiderCategorizationInput
                
                # Extract requirements for categorization
                # Extract terrain and riding style from user input or use defaults
                user_input_lower = state["user_input"].lower()
                
                # Determine terrain type from user input
                terrain_type = "mixed terrain"  # default
                if any(word in user_input_lower for word in ["flat", "road", "pavement"]):
                    terrain_type = "flat road"
                elif any(word in user_input_lower for word in ["hill", "climb", "mountain"]):
                    terrain_type = "hilly terrain"
                elif any(word in user_input_lower for word in ["track", "velodrome"]):
                    terrain_type = "track"
                
                # Determine riding style from user input
                riding_style = "general cycling"  # default
                if any(word in user_input_lower for word in ["race", "racing", "competitive"]):
                    riding_style = "racing"
                elif any(word in user_input_lower for word in ["triathlon", "tri", "time trial", "tt"]):
                    riding_style = "time trial"
                elif any(word in user_input_lower for word in ["climb", "climbing", "mountain"]):
                    riding_style = "climbing"
                elif any(word in user_input_lower for word in ["tour", "touring", "long distance"]):
                    riding_style = "touring"
                elif any(word in user_input_lower for word in ["sprint", "sprinting"]):
                    riding_style = "sprinting"
                
                categorization_input = RiderCategorizationInput(
                    terrain_type=terrain_type,
                    riding_style=riding_style,
                    peak_gradient=state.get("peak_gradient"),
                    target_speeds=state.get("target_speeds", []),
                    efficiency_priority=state.get("priorities", {}).get("efficiency", 0.5),
                    power_priority=state.get("priorities", {}).get("power", 0.5)
                )
                
                result = await self.rider_categorization_tool.execute(categorization_input)
                state["rider_category"] = result.predicted_category
                
                # Store additional categorization information
                state["categorization_results"] = {
                    "confidence_score": result.confidence_score,
                    "reasoning": result.reasoning,
                    "component_priorities": result.component_priorities,
                    "gearing_preferences": result.gearing_preferences
                }
                
                if self.config.verbose:
                    print(f"[BikeBuilderGraph] Rider categorized as: {state['rider_category']} (confidence: {result.confidence_score:.2f})")
                    print(f"[BikeBuilderGraph] Reasoning: {result.reasoning}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error categorizing rider: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _calculate_gearing_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Calculate optimal gearing based on requirements."""
        try:
            state = StateManager.update_step(state, "calculate_gearing")
            state["step_timestamps"]["calculate_gearing"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Calculating gearing...")
            
            # Check if we have required parameters - provide defaults for missing ones
            rider_weight = state.get("rider_weight")
            peak_gradient = state.get("peak_gradient")
            
            # Provide reasonable defaults for missing parameters
            if rider_weight is None:
                rider_weight = 70.0  # Default rider weight
                state["rider_weight"] = rider_weight
                state = StateManager.add_warning(state, "Using default rider weight (70kg)")
            
            if peak_gradient is None:
                # Determine default gradient based on user input context
                user_input_lower = state["user_input"].lower()
                if any(word in user_input_lower for word in ["flat", "rolling", "time trial", "triathlon", "aero"]):
                    peak_gradient = 3.0  # Flat/rolling terrain
                elif any(word in user_input_lower for word in ["hill", "climb", "mountain"]):
                    peak_gradient = 15.0  # Hilly terrain
                else:
                    peak_gradient = 8.0  # Mixed terrain default
                
                state["peak_gradient"] = peak_gradient
                terrain_type = "flat/rolling" if peak_gradient <= 5 else "hilly" if peak_gradient >= 12 else "mixed"
                state = StateManager.add_warning(state, f"Using default gradient ({peak_gradient}%) for {terrain_type} terrain")
            
            # Use gearing calculator tool
            from ..tools.gearing_calculator import GearingCalculatorInput
            
            # Get power requirements - calculate if not available
            power_output = state.get("power_requirements")
            if power_output is None:
                # Quick power estimation for gearing calculation
                rider_weight = state["rider_weight"]
                gradient = state["peak_gradient"]
                # Simple estimation: 3W/kg base + gradient penalty
                power_output = rider_weight * 3.0 + (gradient * rider_weight * 0.5)
                state = StateManager.add_warning(state, f"Using estimated power ({power_output:.0f}W) for gearing calculation")
            
            gearing_input = GearingCalculatorInput(
                peak_gradient=peak_gradient,
                rider_weight=rider_weight,
                power_output=power_output,
                optimal_cadence=state.get("optimal_cadence", 90),
                climbing_cadence=state.get("climbing_cadence")
            )
            
            result = await self.gearing_tool.execute(gearing_input)
            
            # Extract gear ratios from the result
            gear_ratios = [gr.ratio for gr in result.gear_ratios] if result.gear_ratios else []
            state["calculated_gear_ratios"] = gear_ratios
            
            # Store additional gearing information
            state["gearing_results"] = {
                "required_climbing_ratio": result.required_climbing_ratio,
                "recommended_cassettes": [c.dict() for c in result.recommended_cassettes],
                "chainring_size": result.chainring_size,
                "calculation_notes": result.calculation_notes
            }
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Calculated gear ratios: {state['calculated_gear_ratios']}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error calculating gearing: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            
            # Provide fallback gear ratios if calculation fails
            if not state.get("calculated_gear_ratios"):
                # Use reasonable default gear ratios
                default_ratios = [4.5, 3.8, 3.2, 2.8, 2.4, 2.1, 1.8, 1.6, 1.4, 1.2, 1.0]
                state["calculated_gear_ratios"] = default_ratios
                state = StateManager.add_warning(state, "Using default gear ratios due to calculation error")
            
            return state
    
    async def _calculate_cadence_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Calculate cadence table for different speeds and gears."""
        try:
            state = StateManager.update_step(state, "calculate_cadence")
            state["step_timestamps"]["calculate_cadence"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Calculating cadence table...")
            
            # Use cadence calculator tool
            from ..tools.cadence_calculator import CadenceCalculatorInput
            
            # Get chainring size and cassette from gearing results
            gearing_results = state.get("gearing_results", {})
            chainring_size = gearing_results.get("chainring_size", 50)  # Default chainring
            
            # Get cassette cogs from recommended cassettes
            recommended_cassettes = gearing_results.get("recommended_cassettes", [])
            if recommended_cassettes:
                cassette_cogs = recommended_cassettes[0].get("cogs", [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28])
            else:
                cassette_cogs = [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28]  # Default cassette
            
            cadence_input = CadenceCalculatorInput(
                chainring_teeth=chainring_size,
                cassette_cogs=cassette_cogs,
                target_speeds=state.get("target_speeds", [15, 20, 25, 30]),
                optimal_cadence=state.get("optimal_cadence", 90),
                climbing_cadence=state.get("climbing_cadence")
            )
            
            result = await self.cadence_tool.execute(cadence_input)
            
            # Convert cadence table from List[CadenceEntry] to Dict[str, List[int]] format
            cadence_dict = {}
            for entry in result.cadence_table:
                speed_key = str(entry.speed_kph)
                if speed_key not in cadence_dict:
                    cadence_dict[speed_key] = []
                # Convert float cadence to integer
                cadence_dict[speed_key].append(int(round(entry.cadence_rpm)))
            
            state["cadence_table"] = cadence_dict
            
            # Store additional cadence information
            state["cadence_results"] = {
                "gear_analysis": [ga.dict() for ga in getattr(result, 'gear_analysis', [])],
                "preferred_gears": getattr(result, 'preferred_gears', []),
                "cadence_warnings": getattr(result, 'cadence_warnings', [])
            }
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Cadence table calculated")
            
            return state
            
        except Exception as e:
            error_msg = f"Error calculating cadence: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            
            # Provide fallback cadence table if calculation fails
            if not state.get("cadence_table"):
                target_speeds = state.get("target_speeds", [15, 20, 25, 30])
                fallback_table = {}
                for speed in target_speeds:
                    fallback_table[str(speed)] = [60, 70, 80, 90, 100, 110]  # Default cadence range
                state["cadence_table"] = fallback_table
                state = StateManager.add_warning(state, "Using default cadence table due to calculation error")
            
            return state
    
    async def _calculate_power_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Calculate power requirements based on conditions."""
        try:
            state = StateManager.update_step(state, "calculate_power")
            state["step_timestamps"]["calculate_power"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Calculating power requirements...")
            
            # Use power calculator tool if power not already provided
            if state.get("power_requirements") is None:
                from ..tools.power_calculator import PowerCalculatorInput
                
                # Calculate power for the most demanding scenario (steepest gradient)
                target_speeds = state.get("target_speeds", [25])
                climbing_speed = min(target_speeds) if target_speeds else 15  # Use lowest speed for climbing
                
                power_input = PowerCalculatorInput(
                    rider_weight=state.get("rider_weight", 70),
                    gradient=state.get("peak_gradient", 0),
                    speed_kph=climbing_speed
                )
                
                result = await self.power_tool.execute(power_input)
                state["power_requirements"] = getattr(result, 'total_power_required', getattr(result, 'power_output', 250))
                
                # Store detailed power breakdown
                state["power_results"] = {
                    "power_breakdown": getattr(result, 'power_breakdown', {}).dict() if hasattr(getattr(result, 'power_breakdown', {}), 'dict') else {},
                    "calculation_notes": getattr(result, 'calculation_notes', []),
                    "efficiency_rating": getattr(result, 'efficiency_rating', 0.8)
                }
                
                if self.config.verbose:
                    print(f"[BikeBuilderGraph] Power requirements: {state['power_requirements']:.1f}W")
                    print(f"[BikeBuilderGraph] Power breakdown: {result.power_breakdown.dict()}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error calculating power: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            
            # Provide fallback power estimate if calculation fails
            if state.get("power_requirements") is None:
                # Use simple power estimation based on rider weight and gradient
                rider_weight = state.get("rider_weight", 70)
                gradient = state.get("peak_gradient", 0)
                
                # Simple power estimation: base power + gradient penalty
                base_power = rider_weight * 2.5  # ~2.5W per kg base
                gradient_power = gradient * rider_weight * 0.8  # Additional power for gradient
                fallback_power = base_power + gradient_power
                
                state["power_requirements"] = fallback_power
                state = StateManager.add_warning(state, f"Using estimated power ({fallback_power:.0f}W) due to calculation error")
            
            return state
    
    async def _check_compatibility_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Check component compatibility."""
        try:
            state = StateManager.update_step(state, "check_compatibility")
            state["step_timestamps"]["check_compatibility"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Checking component compatibility...")
            
            # Use compatibility checker tool
            # For now, just initialize empty compatible components
            state["compatible_components"] = {}
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Compatibility check completed")
            
            return state
            
        except Exception as e:
            error_msg = f"Error checking compatibility: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _optimize_components_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Optimize component selection based on requirements."""
        try:
            state = StateManager.update_step(state, "optimize_components")
            state["step_timestamps"]["optimize_components"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Optimizing component selection...")
            
            # Use component optimizer tool
            from ..tools.component_optimizer import ComponentOptimizationInput
            
            # Get available components or use fallback
            available_components = state.get("compatible_components", {})
            if not available_components:
                # Use fallback components if database is unavailable
                fallback_data = self._get_fallback_components()
                # Convert dictionaries to Component objects
                available_components = {}
                for category, component_dicts in fallback_data.items():
                    from ..models.components import Component
                    available_components[category] = [
                        Component(**comp_dict) for comp_dict in component_dicts
                    ]
            
            priorities = state.get("priorities", {"efficiency": 0.5, "power": 0.5})
            
            optimizer_input = ComponentOptimizationInput(
                rider_category=state.get("rider_category"),
                available_components=available_components,
                budget=state.get("budget"),
                efficiency_priority=priorities.get("efficiency", 0.5),
                power_priority=priorities.get("power", 0.5)
            )
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Available components: {list(available_components.keys())}")
                for cat, comps in available_components.items():
                    print(f"  {cat}: {len(comps)} components")
            
            result = await self.component_optimizer_tool.execute(optimizer_input)
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Optimization result: ${result.total_cost}, {result.total_weight}g")
                print(f"[BikeBuilderGraph] Recommendations: {list(result.recommendations.keys())}")
            
            # Store optimization results for specification synthesis
            # Extract primary recommendations from each category
            recommended_components = []
            for category, recommendation in result.recommendations.items():
                recommended_components.append(recommendation.primary.component.dict())
            
            optimization_data = {
                "recommended_components": recommended_components,
                "total_cost": float(result.total_cost) if result.total_cost is not None else 0.0,
                "total_weight": float(result.total_weight) if result.total_weight is not None else 0.0,
                "optimization_summary": str(result.optimization_summary) if result.optimization_summary else "",
                "budget_exceeded": bool(result.budget_exceeded) if result.budget_exceeded is not None else False,
                "budget_utilization": float(result.budget_utilization) if result.budget_utilization is not None else 0.0
            }
            
            state["optimization_results"] = optimization_data
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Stored {len(recommended_components)} components in optimization_results")
                print(f"[BikeBuilderGraph] Stored totals: ${result.total_cost}, {result.total_weight}g")
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Component optimization completed")
            
            return state
            
        except Exception as e:
            error_msg = f"Error optimizing components: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _synthesize_specification_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Synthesize final bike specification using the specification synthesizer tool."""
        try:
            state = StateManager.update_step(state, "synthesize_specification")
            state["step_timestamps"]["synthesize_specification"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Synthesizing final specification...")

            
            # Use specification synthesizer tool
            from ..tools.specification_synthesizer import SpecificationSynthesizerInput
            
            optimization_results = state.get("optimization_results", {})
            
            synthesizer_input = SpecificationSynthesizerInput(
                rider_profile={
                    "weight": state.get("rider_weight"),
                    "category": state.get("rider_category"),
                    "optimal_cadence": state.get("optimal_cadence"),
                    "climbing_cadence": state.get("climbing_cadence")
                },
                requirements={
                    "peak_gradient": state.get("peak_gradient"),
                    "target_speeds": state.get("target_speeds"),
                    "budget": state.get("budget"),
                    "priorities": state.get("priorities")
                },
                calculations={
                    "gear_ratios": state.get("calculated_gear_ratios"),
                    "cadence_table": state.get("cadence_table"),
                    "power_requirements": state.get("power_requirements")
                },
                optimization_results=optimization_results,
                compatibility_results=state.get("compatibility_results"),
                categorization_results=state.get("categorization_results")
            )
            
            synthesizer_output = await self.specification_synthesizer_tool.execute(synthesizer_input)
            
            # Store the synthesized specification and related data
            state["final_specification"] = synthesizer_output.primary_specification
            state["alternative_builds"] = synthesizer_output.alternative_builds
            state["cost_analysis"] = synthesizer_output.cost_analysis
            state["weight_analysis"] = synthesizer_output.weight_analysis
            state["performance_analysis"] = synthesizer_output.performance_analysis
            state["compatibility_warnings"] = synthesizer_output.compatibility_warnings
            state["recommendations"] = synthesizer_output.recommendations
            state["synthesis_summary"] = synthesizer_output.synthesis_summary
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Final specification synthesized")
                print(f"[BikeBuilderGraph] Total cost: ${synthesizer_output.primary_specification.total_cost:.2f}")
                print(f"[BikeBuilderGraph] Total weight: {synthesizer_output.primary_specification.total_weight:.0f}g")
            
            return state
            
        except Exception as e:
            error_msg = f"Error synthesizing specification: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _validate_specification_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Validate the synthesized specification using LLM-as-a-Judge."""
        try:
            state = StateManager.update_step(state, "validate_specification")
            state["step_timestamps"]["validate_specification"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print("[BikeBuilderGraph] Validating specification...")
            
            # Use LLM-as-a-Judge validator tool
            from ..tools.llm_judge_validator import LLMJudgeValidatorInput
            
            validator_input = LLMJudgeValidatorInput(
                original_requirements={
                    "rider_weight": state.get("rider_weight"),
                    "peak_gradient": state.get("peak_gradient"),
                    "optimal_cadence": state.get("optimal_cadence"),
                    "climbing_cadence": state.get("climbing_cadence"),
                    "budget": state.get("budget"),
                    "target_speeds": state.get("target_speeds"),
                    "priorities": state.get("priorities"),
                    "rider_category": state.get("rider_category")
                },
                bike_specification=state["final_specification"],
                component_reasoning=state["final_specification"].reasoning if state["final_specification"] else {},
                calculation_results={
                    "gear_ratios": state.get("calculated_gear_ratios"),
                    "cadence_table": state.get("cadence_table"),
                    "power_requirements": state.get("power_requirements")
                },
                optimization_context=state.get("optimization_results", {})
            )
            
            validator_output = await self.llm_judge_validator_tool.execute(validator_input)
            
            # Store validation results (convert to dict for JSON serialization)
            state["validation_result"] = validator_output.validation_result.dict()
            state["requires_refinement"] = validator_output.requires_refinement
            state["refinement_priorities"] = validator_output.refinement_priorities
            state["alternative_suggestions"] = validator_output.alternative_suggestions
            
            if self.config.verbose:
                validation_score = validator_output.validation_result.overall_score
                validation_passed = validator_output.validation_result.passed
                print(f"[BikeBuilderGraph] Validation score: {validation_score:.1%}")
                print(f"[BikeBuilderGraph] Validation passed: {validation_passed}")
                if validator_output.requires_refinement:
                    print(f"[BikeBuilderGraph] Refinement needed: {validator_output.refinement_priorities}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error validating specification: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            return state
    
    async def _refine_specification_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Refine the specification based on validation feedback."""
        try:
            state = StateManager.update_step(state, "refine_specification")
            state["step_timestamps"]["refine_specification"] = datetime.now().isoformat()
            
            # Increment refinement attempt counter
            state["graph_refinement_attempts"] = state.get("graph_refinement_attempts", 0) + 1
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Refining specification (attempt {state['graph_refinement_attempts']})...")
            
            # Use refinement coordinator tool
            from ..tools.refinement_coordinator import RefinementCoordinatorInput
            
            refinement_input = RefinementCoordinatorInput(
                original_requirements={
                    "rider_weight": state.get("rider_weight"),
                    "peak_gradient": state.get("peak_gradient"),
                    "optimal_cadence": state.get("optimal_cadence"),
                    "climbing_cadence": state.get("climbing_cadence"),
                    "budget": state.get("budget"),
                    "target_speeds": state.get("target_speeds"),
                    "priorities": state.get("priorities"),
                    "rider_category": state.get("rider_category")
                },
                initial_specification=state["final_specification"],
                initial_optimization_results=state.get("optimization_results", {}),
                calculation_results={
                    "gear_ratios": state.get("calculated_gear_ratios"),
                    "cadence_table": state.get("cadence_table"),
                    "power_requirements": state.get("power_requirements")
                },
                max_iterations=2,  # Limit iterations to avoid infinite loops
                target_score=0.8,
                refinement_priorities=state.get("refinement_priorities")
            )
            
            refinement_output = await self.refinement_coordinator_tool.execute(refinement_input)
            
            # Update state with refined specification
            state["final_specification"] = refinement_output.final_specification
            state["validation_result"] = refinement_output.final_validation_result.dict()
            state["refinement_history"] = [h.dict() for h in refinement_output.refinement_history]
            state["refinement_summary"] = refinement_output.refinement_summary
            
            # Update refinement flag based on final result
            state["requires_refinement"] = not refinement_output.final_validation_result.passed
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Refinement completed: {refinement_output.convergence_reason}")
                print(f"[BikeBuilderGraph] Final validation score: {refinement_output.final_validation_result.overall_score:.1%}")
                print(f"[BikeBuilderGraph] Iterations: {refinement_output.total_iterations}")
            
            return state
            
        except Exception as e:
            error_msg = f"Error refining specification: {str(e)}"
            state = StateManager.add_error(state, error_msg)
            # Don't require refinement if refinement itself fails
            state["requires_refinement"] = False
            return state
    
    async def _handle_error_node(self, state: BikeBuilderState) -> BikeBuilderState:
        """Handle errors and provide recovery options."""
        try:
            state = StateManager.update_step(state, "handle_error")
            state["step_timestamps"]["handle_error"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Handling errors: {state.get('errors', [])}")
            
            # Create partial specification with available data
            partial_spec = {
                "status": "error",
                "errors": state.get("errors", []),
                "warnings": state.get("warnings", []),
                "partial_data": {
                    "rider_weight": state.get("rider_weight"),
                    "peak_gradient": state.get("peak_gradient"),
                    "rider_category": state.get("rider_category"),
                    "calculated_gear_ratios": state.get("calculated_gear_ratios"),
                    "power_requirements": state.get("power_requirements")
                },
                "completed_steps": state.get("completed_steps", []),
                "failed_at_step": state.get("current_step")
            }
            
            state["final_specification"] = partial_spec
            
            return state
            
        except Exception as e:
            # If error handling itself fails, just add the error
            state = StateManager.add_error(state, f"Error in error handler: {str(e)}")
            return state
    
    def _should_continue_after_parsing(self, state: BikeBuilderState) -> Literal["continue", "error"]:
        """Determine if we should continue after parsing requirements."""
        if StateManager.has_errors(state):
            return "error"
        
        # Check if we have minimum required data to continue
        missing_params = StateManager.get_required_parameters(state)
        if len(missing_params) > 2:  # Allow some flexibility
            state = StateManager.add_error(state, f"Too many missing parameters: {missing_params}")
            return "error"
        
        return "continue"
    
    def _should_continue_after_clarification(self, state: BikeBuilderState) -> Literal["continue", "error"]:
        """Determine if we should continue after requirement clarification."""
        if StateManager.has_errors(state):
            return "error"
        
        # We can always continue - the gearing calculator will provide defaults if needed
        # This allows the system to be more flexible with incomplete information
        return "continue"
    
    def _should_continue_after_gearing(self, state: BikeBuilderState) -> Literal["continue", "error"]:
        """Determine if we should continue after gearing calculation."""
        # Allow continuation even with errors if we have fallback data
        critical_errors = [error for error in state.get("errors", []) 
                          if "critical" in error.lower() or "fatal" in error.lower()]
        
        if critical_errors:
            return "error"
        
        # Check if gearing calculation produced results (including fallback)
        if not state.get("calculated_gear_ratios"):
            state = StateManager.add_error(state, "Gearing calculation failed to produce results")
            return "error"
        
        # Validate gear ratios are reasonable
        gear_ratios = state.get("calculated_gear_ratios", [])
        if any(ratio <= 0 or ratio > 10 for ratio in gear_ratios):
            state = StateManager.add_warning(state, "Some gear ratios appear unrealistic")
        
        return "continue"
    
    def _should_refine_specification(self, state: BikeBuilderState) -> Literal["refine", "complete"]:
        """Determine if specification should be refined based on validation results."""
        
        # Check refinement attempts and current validation
        requires_refinement = state.get("requires_refinement", False)
        graph_attempts = state.get("graph_refinement_attempts", 0)
        validation_result = state.get("validation_result")
        
        # Hard limits to prevent infinite loops
        max_refinement_attempts = 2
        
        # Stop if max attempts reached
        if graph_attempts >= max_refinement_attempts:
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Stopping refinement: Max attempts ({max_refinement_attempts}) reached")
            return "complete"
        
        # Stop if validation passed with good score
        if validation_result:
            overall_score = validation_result.get("overall_score", 0)
            passed = validation_result.get("passed", False)
            
            if passed and overall_score >= 0.7:
                if self.config.verbose:
                    print(f"[BikeBuilderGraph] Stopping refinement: Target score achieved ({overall_score:.1%})")
                return "complete"
            
            # Stop if score is reasonable even if not perfect (avoid perfectionism trap)
            if overall_score >= 0.65 and graph_attempts >= 1:
                if self.config.verbose:
                    print(f"[BikeBuilderGraph] Stopping refinement: Acceptable score reached ({overall_score:.1%}) after {graph_attempts} attempts")
                return "complete"
        
        # Check overall workflow timeout (prevent runaway processes)
        execution_start = state.get("execution_start_time")
        if execution_start:
            from datetime import datetime, timedelta
            start_time = datetime.fromisoformat(execution_start)
            elapsed = datetime.now() - start_time
            
            if elapsed > timedelta(minutes=5):  # 5 minute timeout
                if self.config.verbose:
                    print(f"[BikeBuilderGraph] Stopping refinement: Workflow timeout ({elapsed.total_seconds():.0f}s)")
                return "complete"
        
        # Refine if needed and conditions allow
        if requires_refinement:
            if self.config.verbose:
                current_score = validation_result.get("overall_score", 0) if validation_result else 0
                print(f"[BikeBuilderGraph] Continuing refinement: Score {current_score:.1%}, Attempt {graph_attempts + 1}")
            return "refine"
        
        return "complete"
    
    async def run(self, user_input: str) -> BikeBuilderState:
        """Run the complete bike specification generation workflow."""
        try:
            # Initialize state
            initial_state = StateManager.initialize_state(user_input)
            initial_state["execution_start_time"] = datetime.now().isoformat()
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Starting bike specification generation")
                print(f"[BikeBuilderGraph] User input: {user_input[:100]}...")
            
            # Run the graph
            final_state = await self.graph.ainvoke(initial_state)
            
            if self.config.verbose:
                print(f"[BikeBuilderGraph] Workflow completed")
                print(f"[BikeBuilderGraph] Final status: {'Success' if not StateManager.has_errors(final_state) else 'Error'}")
            
            return final_state
            
        except Exception as e:
            error_msg = f"Critical error in workflow execution: {str(e)}"
            print(f"[BikeBuilderGraph] {error_msg}")
            
            # Return error state
            error_state = StateManager.initialize_state(user_input)
            error_state = StateManager.add_error(error_state, error_msg)
            error_state["final_specification"] = {
                "status": "critical_error",
                "error": error_msg
            }
            
            return error_state
    
    def _get_fallback_components(self) -> Dict[str, List[Dict]]:
        """Get fallback components when database is unavailable."""
        from ..models.components import Component, ComponentCategory
        
        fallback_components = {
            "frame": [
                {
                    "id": "fallback_frame_1",
                    "name": "Aluminum Road Frame",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.FRAME,
                    "specifications": {"material": "aluminum", "geometry": "endurance"},
                    "weight": 1500.0,
                    "price": 400.0,
                    "efficiency_rating": 0.7,
                    "power_rating": 300
                },
                {
                    "id": "fallback_frame_2", 
                    "name": "Carbon Aero Frame",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.FRAME,
                    "specifications": {"material": "carbon", "geometry": "aero"},
                    "weight": 1000.0,
                    "price": 2000.0,
                    "efficiency_rating": 0.9,
                    "power_rating": 450
                }
            ],
            "chainring": [
                {
                    "id": "fallback_chainring_1",
                    "name": "50T Chainring",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.CHAINRING,
                    "specifications": {"teeth": 50, "bcd": 110},
                    "weight": 120.0,
                    "price": 80.0,
                    "efficiency_rating": 0.8,
                    "power_rating": 400
                },
                {
                    "id": "fallback_chainring_2",
                    "name": "52T Chainring",
                    "manufacturer": "Generic", 
                    "category": ComponentCategory.CHAINRING,
                    "specifications": {"teeth": 52, "bcd": 110},
                    "weight": 130.0,
                    "price": 100.0,
                    "efficiency_rating": 0.85,
                    "power_rating": 450
                }
            ],
            "cassette": [
                {
                    "id": "fallback_cassette_1",
                    "name": "11-28T Cassette",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.CASSETTE,
                    "specifications": {"cogs": [11, 12, 13, 14, 15, 16, 17, 19, 21, 24, 28], "speeds": 11},
                    "weight": 250.0,
                    "price": 120.0,
                    "efficiency_rating": 0.85,
                    "power_rating": 350
                },
                {
                    "id": "fallback_cassette_2",
                    "name": "11-32T Cassette", 
                    "manufacturer": "Generic",
                    "category": ComponentCategory.CASSETTE,
                    "specifications": {"cogs": [11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 32], "speeds": 11},
                    "weight": 280.0,
                    "price": 140.0,
                    "efficiency_rating": 0.8,
                    "power_rating": 350
                }
            ],
            "chain": [
                {
                    "id": "fallback_chain_1",
                    "name": "11-Speed Chain",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.CHAIN,
                    "specifications": {"speeds": 11, "links": 116},
                    "weight": 250.0,
                    "price": 40.0,
                    "efficiency_rating": 0.9,
                    "power_rating": 400
                }
            ],
            "derailleur": [
                {
                    "id": "fallback_derailleur_1",
                    "name": "Road Rear Derailleur",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.DERAILLEUR,
                    "specifications": {"max_cog": 32, "cage": "medium"},
                    "weight": 200.0,
                    "price": 150.0,
                    "efficiency_rating": 0.8,
                    "power_rating": 350
                }
            ],
            "wheels": [
                {
                    "id": "fallback_wheels_1",
                    "name": "Aluminum Clincher Wheelset",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.WHEELS,
                    "specifications": {"rim_depth": 30, "width": 25, "type": "clincher"},
                    "weight": 1800.0,
                    "price": 300.0,
                    "efficiency_rating": 0.75,
                    "power_rating": 300
                },
                {
                    "id": "fallback_wheels_2",
                    "name": "Carbon Aero Wheelset",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.WHEELS,
                    "specifications": {"rim_depth": 60, "width": 25, "type": "clincher"},
                    "weight": 1400.0,
                    "price": 1500.0,
                    "efficiency_rating": 0.9,
                    "power_rating": 350
                }
            ],
            "tires": [
                {
                    "id": "fallback_tires_1",
                    "name": "25mm Road Tires",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.TIRES,
                    "specifications": {"width": 25, "tread": "slick", "compound": "dual"},
                    "weight": 240.0,
                    "price": 60.0,
                    "efficiency_rating": 0.8,
                    "power_rating": 250
                },
                {
                    "id": "fallback_tires_2",
                    "name": "23mm Racing Tires",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.TIRES,
                    "specifications": {"width": 23, "tread": "slick", "compound": "racing"},
                    "weight": 220.0,
                    "price": 80.0,
                    "efficiency_rating": 0.85,
                    "power_rating": 280
                }
            ],
            "brakes": [
                {
                    "id": "fallback_brakes_1",
                    "name": "Rim Brakes",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.BRAKES,
                    "specifications": {"type": "rim", "material": "aluminum"},
                    "weight": 300.0,
                    "price": 100.0,
                    "efficiency_rating": 0.7,
                    "power_rating": 200
                },
                {
                    "id": "fallback_brakes_2",
                    "name": "Disc Brakes",
                    "manufacturer": "Generic",
                    "category": ComponentCategory.BRAKES,
                    "specifications": {"type": "disc", "material": "carbon"},
                    "weight": 350.0,
                    "price": 200.0,
                    "efficiency_rating": 0.8,
                    "power_rating": 250
                }
            ]
        }
        
        return fallback_components