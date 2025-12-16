"""Tool for parsing bike specification requirements from natural language."""

import re
from typing import Dict, Any, List, Optional, Union
from langchain_core.tools import BaseTool
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field

# UserRequirements model will be defined here if needed
from .base import BaseTool, ToolInput, ToolOutput


class RequirementParsingInput(ToolInput):
    """Input schema for requirement parsing."""
    user_input: str = Field(description="Natural language description of bike requirements")


class RequirementParsingOutput(ToolOutput):
    """Output schema for requirement parsing."""
    rider_weight: Optional[float] = Field(default=None, description="Rider weight in kg")
    peak_gradient: Optional[float] = Field(default=None, description="Peak gradient as percentage")
    optimal_cadence: Optional[int] = Field(default=None, description="Optimal cadence in RPM")
    climbing_cadence: Optional[int] = Field(default=None, description="Climbing cadence in RPM")
    budget: Optional[float] = Field(default=None, description="Budget in currency units")
    target_speeds: List[float] = Field(default_factory=lambda: [15, 20, 25, 30], description="Target speeds in kph")
    priorities: Dict[str, float] = Field(default_factory=lambda: {"efficiency": 0.5, "power": 0.5}, description="Efficiency vs power priorities")
    terrain_type: Optional[str] = Field(default=None, description="Type of terrain")
    riding_style: Optional[str] = Field(default=None, description="Riding style description")
    conflicts: List[str] = Field(default_factory=list, description="Detected conflicts in requirements")
    missing_critical: List[str] = Field(default_factory=list, description="Missing critical parameters")


class RequirementParserTool(BaseTool[RequirementParsingInput, RequirementParsingOutput]):
    """Tool for parsing natural language bike requirements."""
    
    @property
    def name(self) -> str:
        return "requirement_parser"
    
    @property 
    def description(self) -> str:
        return "Parse natural language bike specification requirements"
    
    def __init__(self, llm: BaseLanguageModel):
        super().__init__()
        self.llm = llm
        
        # Create parsing prompt
        self.parsing_prompt = PromptTemplate(
            input_variables=["user_input"],
            template="""
You are an expert bike specification analyst. Parse the following user input to extract bike requirements.

User Input: {user_input}

Extract the following information if present:

1. RIDER WEIGHT: Look for weight in kg, lbs, or other units. Convert to kg.
2. PEAK GRADIENT: Look for steepest hill, gradient, incline as percentage or ratio.
3. CADENCE: Look for preferred pedaling rate (RPM). Distinguish between normal and climbing cadence.
4. BUDGET: Look for price range, budget, cost constraints.
5. TARGET SPEEDS: Look for desired speeds in kph, mph, or other units. Convert to kph.
6. PRIORITIES: Determine if user prioritizes efficiency, power, comfort, aerodynamics, weight, etc.
7. TERRAIN: Identify terrain type (flat, hilly, mountainous, mixed).
8. RIDING STYLE: Identify riding discipline (road racing, time trial, climbing, touring, etc.).

IMPORTANT PARSING RULES:
- Convert all weights to kg (1 lb = 0.453592 kg)
- Convert all speeds to kph (1 mph = 1.60934 kph)
- Express gradients as percentages (e.g., 10% not 0.1)
- Default target speeds if not specified: [15, 20, 25, 30] kph
- Look for conflicting requirements (e.g., "lightweight but powerful")
- Identify missing critical parameters

Return your analysis in this exact JSON format:
{{
    "rider_weight": <float or null>,
    "peak_gradient": <float or null>,
    "optimal_cadence": <int or null>,
    "climbing_cadence": <int or null>,
    "budget": <float or null>,
    "target_speeds": [<list of floats in kph>],
    "priorities": {{"efficiency": <0.0-1.0>, "power": <0.0-1.0>}},
    "terrain_type": "<string or null>",
    "riding_style": "<string or null>",
    "conflicts": [<list of detected conflicts>],
    "missing_critical": [<list of missing critical parameters>]
}}

Examples of conflicts:
- "Want lightweight but maximum power" (weight vs power tradeoff)
- "Budget $500 but want top-end components" (budget vs quality)
- "Beginner rider but want aggressive racing geometry" (experience vs equipment)

Critical parameters that should be identified if missing:
- rider_weight (needed for power and gearing calculations)
- peak_gradient (needed for gearing calculations)
- target_speeds (needed for cadence calculations)
"""
        )
    
    def _extract_numeric_patterns(self, text: str) -> Dict[str, List[float]]:
        """Extract numeric patterns from text using regex."""
        patterns = {
            "weights": [],
            "gradients": [],
            "speeds": [],
            "cadences": [],
            "budgets": []
        }
        
        # Weight patterns (kg, lbs, pounds)
        weight_matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:kg|kilos?|lbs?|pounds?)', text.lower())
        for match in weight_matches:
            patterns["weights"].append(float(match))
        
        # Gradient patterns (%, percent, grade)
        gradient_matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:%|percent|grade)', text.lower())
        for match in gradient_matches:
            patterns["gradients"].append(float(match))
        
        # Check for flat terrain indicators
        if any(word in text.lower() for word in ["flat", "rolling", "mostly flat", "no hills", "level"]):
            patterns["gradients"].append(3.0)  # Default 3% for flat/rolling terrain
        
        # Speed patterns (kph, mph, km/h)
        speed_matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:kph|mph|km/h|kmh)', text.lower())
        for match in speed_matches:
            patterns["speeds"].append(float(match))
        
        # Cadence patterns (rpm, revolutions)
        cadence_matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:rpm|revolutions?)', text.lower())
        for match in cadence_matches:
            patterns["cadences"].append(float(match))
        
        # Budget patterns ($, €, £, dollars, euros) - be more specific to avoid false matches
        budget_matches = re.findall(r'(?:budget|cost|price|spend).*?[\$€£]?(\d+(?:,\d{3})*(?:\.\d{2})?)|[\$€£](\d+(?:,\d{3})*(?:\.\d{2})?)', text.lower())
        for match in budget_matches:
            # match is a tuple, get the non-empty group
            amount = match[0] or match[1]
            if amount:
                # Remove commas and convert to float
                clean_match = amount.replace(',', '')
                value = float(clean_match)
                # Only consider reasonable budget amounts (> $100)
                if value >= 100:
                    patterns["budgets"].append(value)
        
        return patterns
    
    def _detect_conflicts(self, user_input: str, parsed_data: Dict[str, Any]) -> List[str]:
        """Detect conflicting requirements in user input."""
        conflicts = []
        text_lower = user_input.lower()
        
        # Weight vs power conflicts
        if ("lightweight" in text_lower or "light" in text_lower) and \
           ("powerful" in text_lower or "power" in text_lower or "fast" in text_lower):
            conflicts.append("Conflicting priorities: lightweight vs powerful components")
        
        # Budget vs quality conflicts
        budget = parsed_data.get("budget")
        if budget and budget < 1000 and any(word in text_lower for word in ["high-end", "premium", "top", "best"]):
            conflicts.append("Budget constraint conflicts with premium component requirements")
        
        # Beginner vs advanced conflicts
        if ("beginner" in text_lower or "new" in text_lower) and \
           ("racing" in text_lower or "aggressive" in text_lower or "competitive" in text_lower):
            conflicts.append("Beginner experience level conflicts with advanced/racing requirements")
        
        # Comfort vs performance conflicts
        if ("comfort" in text_lower or "relaxed" in text_lower) and \
           ("aero" in text_lower or "aerodynamic" in text_lower or "racing" in text_lower):
            conflicts.append("Comfort requirements conflict with aerodynamic/racing priorities")
        
        return conflicts
    
    def _identify_missing_critical(self, parsed_data: Dict[str, Any]) -> List[str]:
        """Identify missing critical parameters."""
        missing = []
        
        if parsed_data.get("rider_weight") is None:
            missing.append("rider_weight")
        
        if parsed_data.get("peak_gradient") is None:
            missing.append("peak_gradient")
        
        if not parsed_data.get("target_speeds"):
            missing.append("target_speeds")
        
        return missing
    
    async def execute(self, input_data: RequirementParsingInput) -> RequirementParsingOutput:
        """Execute the requirement parsing."""
        return await self._arun(input_data.user_input)
    
    async def ainvoke(self, input_dict: Dict[str, Any]) -> RequirementParsingOutput:
        """LangChain-style async invoke method."""
        input_data = RequirementParsingInput(**input_dict)
        return await self.execute(input_data)
    
    async def _arun(self, user_input: str) -> RequirementParsingOutput:
        """Parse requirements from natural language input."""
        try:
            # First, try regex extraction for quick wins
            numeric_patterns = self._extract_numeric_patterns(user_input)
            
            # Use LLM for comprehensive parsing
            prompt = self.parsing_prompt.format(user_input=user_input)
            response = await self.llm.ainvoke(prompt)
            
            # Parse LLM response (assuming it returns JSON)
            import json
            try:
                # Extract JSON from response
                response_text = response.content if hasattr(response, 'content') else str(response)
                
                # Find JSON in the response
                json_start = response_text.find('{')
                json_end = response_text.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    parsed_llm = json.loads(json_str)
                else:
                    # Fallback to regex-only parsing
                    parsed_llm = {}
                
            except (json.JSONDecodeError, ValueError):
                # Fallback to regex-only parsing
                parsed_llm = {}
            
            # Combine regex and LLM results, preferring LLM when available
            result = {
                "rider_weight": parsed_llm.get("rider_weight") or (numeric_patterns["weights"][0] if numeric_patterns["weights"] else None),
                "peak_gradient": parsed_llm.get("peak_gradient") or (numeric_patterns["gradients"][0] if numeric_patterns["gradients"] else None),
                "optimal_cadence": parsed_llm.get("optimal_cadence") or (int(numeric_patterns["cadences"][0]) if numeric_patterns["cadences"] else None),
                "climbing_cadence": parsed_llm.get("climbing_cadence"),
                "budget": parsed_llm.get("budget") or (numeric_patterns["budgets"][0] if numeric_patterns["budgets"] else None),
                "target_speeds": parsed_llm.get("target_speeds") or numeric_patterns["speeds"] or [15, 20, 25, 30],
                "priorities": parsed_llm.get("priorities") or {"efficiency": 0.5, "power": 0.5},
                "terrain_type": parsed_llm.get("terrain_type"),
                "riding_style": parsed_llm.get("riding_style")
            }
            
            # Convert units if needed
            if result["rider_weight"] and result["rider_weight"] > 200:  # Likely in lbs
                result["rider_weight"] = result["rider_weight"] * 0.453592
            
            # Convert mph to kph if needed
            if result["target_speeds"]:
                converted_speeds = []
                for speed in result["target_speeds"]:
                    if speed < 10:  # Likely in mph if very low
                        converted_speeds.append(speed * 1.60934)
                    else:
                        converted_speeds.append(speed)
                result["target_speeds"] = converted_speeds
            
            # Detect conflicts and missing parameters
            result["conflicts"] = self._detect_conflicts(user_input, result)
            result["missing_critical"] = self._identify_missing_critical(result)
            
            return RequirementParsingOutput(**result)
            
        except Exception as e:
            # Return minimal result with error info
            return RequirementParsingOutput(
                target_speeds=[15, 20, 25, 30],
                priorities={"efficiency": 0.5, "power": 0.5},
                conflicts=[f"Parsing error: {str(e)}"],
                missing_critical=["rider_weight", "peak_gradient"]
            )
    
    def _run(self, user_input: str) -> RequirementParsingOutput:
        """Synchronous version - not implemented."""
        raise NotImplementedError("Use async version ainvoke() instead")


# Validation functions for parsed requirements
def validate_rider_weight(weight: Optional[float]) -> bool:
    """Validate rider weight is reasonable."""
    if weight is None:
        return False
    return 30 <= weight <= 200  # kg


def validate_peak_gradient(gradient: Optional[float]) -> bool:
    """Validate peak gradient is reasonable."""
    if gradient is None:
        return False
    return 0 <= gradient <= 50  # percentage


def validate_cadence(cadence: Optional[int]) -> bool:
    """Validate cadence is reasonable."""
    if cadence is None:
        return True  # Optional parameter
    return 60 <= cadence <= 120  # RPM


def validate_target_speeds(speeds: List[float]) -> bool:
    """Validate target speeds are reasonable."""
    if not speeds:
        return False
    return all(5 <= speed <= 80 for speed in speeds)  # kph


def validate_budget(budget: Optional[float]) -> bool:
    """Validate budget is reasonable."""
    if budget is None:
        return True  # Optional parameter
    return budget >= 100  # Minimum reasonable bike budget