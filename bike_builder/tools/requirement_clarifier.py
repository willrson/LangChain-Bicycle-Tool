"""Tool for interactively clarifying missing bike specification requirements."""

from typing import Dict, Any, List, Optional, Callable
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field

from .base import BaseTool, ToolInput, ToolOutput


class ClarificationQuestion(BaseModel):
    """A single clarification question."""
    parameter: str = Field(..., description="Parameter being clarified")
    question: str = Field(..., description="Question to ask the user")
    options: Optional[List[str]] = Field(None, description="Multiple choice options if applicable")
    priority: str = Field(..., description="Priority level: critical, important, optional")
    reasoning: str = Field(..., description="Why this parameter is needed")


class RequirementClarifierInput(ToolInput):
    """Input schema for requirement clarification."""
    parsed_requirements: Dict[str, Any] = Field(..., description="Initially parsed requirements")
    missing_parameters: List[str] = Field(..., description="List of missing parameters")
    user_input: str = Field(..., description="Original user input for context")
    interactive_callback: Optional[Callable[[str, List[str]], str]] = Field(
        None, description="Callback function for interactive user input"
    )


class RequirementClarifierOutput(ToolOutput):
    """Output schema for requirement clarification."""
    clarification_questions: List[ClarificationQuestion] = Field(..., description="Generated clarification questions")
    updated_requirements: Dict[str, Any] = Field(..., description="Requirements updated with clarifications")
    clarification_complete: bool = Field(..., description="Whether all critical clarifications are complete")
    user_responses: Dict[str, str] = Field(default_factory=dict, description="User responses to questions")


class RequirementClarifierTool(BaseTool[RequirementClarifierInput, RequirementClarifierOutput]):
    """Tool for generating and handling requirement clarification questions."""
    
    def __init__(self, llm: BaseLanguageModel):
        super().__init__()
        self.llm = llm
        self._setup_prompts()
    
    @property
    def name(self) -> str:
        return "requirement_clarifier"
    
    @property
    def description(self) -> str:
        return "Generate clarification questions for missing bike specification requirements"
    
    def validate_input(self, input_data: Dict[str, Any]) -> RequirementClarifierInput:
        """Validate and parse input data."""
        return RequirementClarifierInput(**input_data)
    
    def _setup_prompts(self):
        """Setup prompts for generating clarification questions."""
        
        self.question_generation_prompt = PromptTemplate(
            input_variables=["user_input", "parsed_requirements", "missing_parameters"],
            template="""
You are an expert bike fitting consultant. A user has provided bike requirements, but some critical information is missing.

Original User Input: {user_input}

Parsed Requirements: {parsed_requirements}

Missing Parameters: {missing_parameters}

Generate clarification questions to gather the missing information. For each missing parameter, create a question that:
1. Is clear and easy to understand
2. Provides context for why the information is needed
3. Offers reasonable options when appropriate
4. Prioritizes the most critical information first

PARAMETER IMPORTANCE LEVELS:
- CRITICAL: Essential for basic calculations (rider weight, terrain type)
- IMPORTANT: Significantly improves recommendations (budget, cadence preferences)
- OPTIONAL: Nice to have for optimization (specific speed targets, detailed priorities)

For each missing parameter, generate a question following this format:

{{
    "parameter": "<parameter_name>",
    "question": "<clear, contextual question>",
    "options": [<list of reasonable options if applicable, null otherwise>],
    "priority": "<critical|important|optional>",
    "reasoning": "<why this information helps create a better bike specification>"
}}

QUESTION GUIDELINES:
- For rider_weight: Ask for weight and explain it's needed for power and gearing calculations
- For peak_gradient: Ask about steepest hills they'll encounter, provide percentage examples
- For budget: Ask for budget range with realistic bike price ranges
- For cadence: Explain cadence and ask for preferred pedaling rate
- For target_speeds: Ask about typical riding speeds with examples
- For priorities: Ask about what's most important (speed, comfort, climbing, etc.)

Return a JSON array of clarification questions, ordered by priority (critical first).
"""
        )
        
        self.response_parsing_prompt = PromptTemplate(
            input_variables=["question", "user_response", "parameter"],
            template="""
Parse the user's response to extract the requested parameter value.

Question Asked: {question}
Parameter: {parameter}
User Response: {user_response}

Extract and convert the user's response to the appropriate format:

- rider_weight: Convert to kg (float)
- peak_gradient: Convert to percentage (float)
- optimal_cadence: Convert to RPM (int)
- climbing_cadence: Convert to RPM (int)
- budget: Convert to USD (float)
- target_speeds: Convert to list of speeds in kph (list of floats)
- priorities: Convert to efficiency/power weights (dict with floats 0.0-1.0)

Return the parsed value in JSON format:
{{
    "parameter": "{parameter}",
    "value": <parsed_value>,
    "confidence": <0.0-1.0 confidence in parsing>,
    "notes": "<any parsing notes or assumptions>"
}}

If the response is unclear or invalid, set confidence to 0.0 and explain in notes.
"""
        )
    
    async def execute(self, input_data: RequirementClarifierInput) -> RequirementClarifierOutput:
        """Execute requirement clarification."""
        
        # Generate clarification questions
        questions = await self._generate_clarification_questions(
            input_data.user_input,
            input_data.parsed_requirements,
            input_data.missing_parameters
        )
        
        # If interactive callback is provided, ask questions
        user_responses = {}
        updated_requirements = input_data.parsed_requirements.copy()
        
        if input_data.interactive_callback:
            user_responses, updated_requirements = await self._ask_questions_interactively(
                questions, input_data.interactive_callback, updated_requirements
            )
        
        # Determine if clarification is complete
        critical_questions = [q for q in questions if q.priority == "critical"]
        critical_answered = sum(1 for q in critical_questions if q.parameter in user_responses)
        clarification_complete = critical_answered >= len(critical_questions) * 0.8  # 80% of critical questions
        
        return RequirementClarifierOutput(
            clarification_questions=questions,
            updated_requirements=updated_requirements,
            clarification_complete=clarification_complete,
            user_responses=user_responses
        )
    
    async def _generate_clarification_questions(
        self,
        user_input: str,
        parsed_requirements: Dict[str, Any],
        missing_parameters: List[str]
    ) -> List[ClarificationQuestion]:
        """Generate clarification questions using LLM."""
        
        # Format the prompt
        prompt = self.question_generation_prompt.format(
            user_input=user_input,
            parsed_requirements=parsed_requirements,
            missing_parameters=missing_parameters
        )
        
        # Get LLM response
        response = await self.llm.ainvoke(prompt)
        
        # Parse the response
        try:
            import json
            questions_data = json.loads(response.content)
            
            questions = []
            for q_data in questions_data:
                question = ClarificationQuestion(**q_data)
                questions.append(question)
            
            # Sort by priority (critical first)
            priority_order = {"critical": 0, "important": 1, "optional": 2}
            questions.sort(key=lambda q: priority_order.get(q.priority, 3))
            
            return questions
            
        except Exception as e:
            # Fallback to predefined questions if LLM parsing fails
            return self._generate_fallback_questions(missing_parameters)
    
    def _generate_fallback_questions(self, missing_parameters: List[str]) -> List[ClarificationQuestion]:
        """Generate fallback questions if LLM generation fails."""
        
        fallback_questions = {
            "rider_weight": ClarificationQuestion(
                parameter="rider_weight",
                question="What is your weight? (This is needed for power and gearing calculations)",
                options=["50-60 kg", "60-70 kg", "70-80 kg", "80-90 kg", "90+ kg"],
                priority="critical",
                reasoning="Rider weight is essential for calculating power requirements and optimal gearing ratios"
            ),
            "peak_gradient": ClarificationQuestion(
                parameter="peak_gradient",
                question="What's the steepest hill you'll encounter? (e.g., 5% = gentle, 10% = moderate, 15%+ = steep)",
                options=["0-5% (flat/rolling)", "5-10% (moderate hills)", "10-15% (steep hills)", "15%+ (very steep)"],
                priority="critical",
                reasoning="Peak gradient determines the lowest gear ratio needed for climbing"
            ),
            "budget": ClarificationQuestion(
                parameter="budget",
                question="What's your budget for this bike?",
                options=["Under $1,500", "$1,500-$3,000", "$3,000-$5,000", "$5,000+"],
                priority="important",
                reasoning="Budget helps prioritize component selection and quality levels"
            ),
            "optimal_cadence": ClarificationQuestion(
                parameter="optimal_cadence",
                question="What's your preferred pedaling rate? (Cadence in RPM - typical range is 80-100 RPM)",
                options=["70-80 RPM (slower)", "80-90 RPM (moderate)", "90-100 RPM (faster)", "100+ RPM (very fast)"],
                priority="important",
                reasoning="Cadence preference affects gearing selection and gear ratio spacing"
            ),
            "target_speeds": ClarificationQuestion(
                parameter="target_speeds",
                question="What speeds do you typically ride at?",
                options=["15-20 kph (casual)", "20-25 kph (moderate)", "25-30 kph (fast)", "30+ kph (racing)"],
                priority="optional",
                reasoning="Target speeds help optimize gear ratios for your typical riding pace"
            )
        }
        
        questions = []
        for param in missing_parameters:
            if param in fallback_questions:
                questions.append(fallback_questions[param])
        
        return questions
    
    async def _ask_questions_interactively(
        self,
        questions: List[ClarificationQuestion],
        callback: Callable[[str, List[str]], str],
        current_requirements: Dict[str, Any]
    ) -> tuple[Dict[str, str], Dict[str, Any]]:
        """Ask questions interactively using the callback function."""
        
        user_responses = {}
        updated_requirements = current_requirements.copy()
        
        # Ask critical questions first, then important ones
        critical_questions = [q for q in questions if q.priority == "critical"]
        important_questions = [q for q in questions if q.priority == "important"]
        
        for question_list in [critical_questions, important_questions]:
            for question in question_list:
                try:
                    # Format the question
                    formatted_question = f"{question.question}\n\nWhy we need this: {question.reasoning}"
                    
                    # Get user response
                    user_response = callback(formatted_question, question.options or [])
                    
                    if user_response and user_response.strip():
                        user_responses[question.parameter] = user_response
                        
                        # Parse the response and update requirements
                        parsed_value = await self._parse_user_response(
                            question, user_response, question.parameter
                        )
                        
                        if parsed_value and parsed_value.get("confidence", 0) > 0.5:
                            updated_requirements[question.parameter] = parsed_value["value"]
                
                except Exception as e:
                    # Continue with other questions if one fails
                    continue
        
        return user_responses, updated_requirements
    
    async def _parse_user_response(
        self,
        question: ClarificationQuestion,
        user_response: str,
        parameter: str
    ) -> Optional[Dict[str, Any]]:
        """Parse user response using LLM."""
        
        try:
            prompt = self.response_parsing_prompt.format(
                question=question.question,
                user_response=user_response,
                parameter=parameter
            )
            
            response = await self.llm.ainvoke(prompt)
            
            import json
            parsed_result = json.loads(response.content)
            return parsed_result
            
        except Exception as e:
            # Fallback to simple parsing
            return self._simple_parse_response(parameter, user_response)
    
    def _simple_parse_response(self, parameter: str, response: str) -> Optional[Dict[str, Any]]:
        """Simple fallback parsing for user responses."""
        
        response = response.strip().lower()
        
        try:
            if parameter == "rider_weight":
                # Extract numbers and assume kg
                import re
                numbers = re.findall(r'\d+(?:\.\d+)?', response)
                if numbers:
                    weight = float(numbers[0])
                    # Convert if likely in lbs
                    if weight > 120:  # Likely lbs
                        weight = weight * 0.453592
                    return {"parameter": parameter, "value": weight, "confidence": 0.8, "notes": "Parsed from response"}
                
                # Handle range responses like "80-90 kg"
                if "80-90" in response or "80" in response:
                    return {"parameter": parameter, "value": 85.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "70-80" in response or "75" in response:
                    return {"parameter": parameter, "value": 75.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "60-70" in response or "65" in response:
                    return {"parameter": parameter, "value": 65.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "50-60" in response or "55" in response:
                    return {"parameter": parameter, "value": 55.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "90+" in response:
                    return {"parameter": parameter, "value": 95.0, "confidence": 0.8, "notes": "Parsed from range"}
            
            elif parameter == "peak_gradient":
                import re
                numbers = re.findall(r'\d+(?:\.\d+)?', response)
                if numbers:
                    gradient = float(numbers[0])
                    return {"parameter": parameter, "value": gradient, "confidence": 0.8, "notes": "Parsed from response"}
                
                # Handle range responses
                if "0-5" in response or "flat" in response or "rolling" in response:
                    return {"parameter": parameter, "value": 3.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "5-10" in response or "moderate" in response:
                    return {"parameter": parameter, "value": 7.5, "confidence": 0.8, "notes": "Parsed from range"}
                elif "10-15" in response or "steep" in response:
                    return {"parameter": parameter, "value": 12.5, "confidence": 0.8, "notes": "Parsed from range"}
                elif "15+" in response or "very steep" in response:
                    return {"parameter": parameter, "value": 18.0, "confidence": 0.8, "notes": "Parsed from range"}
            
            elif parameter == "budget":
                import re
                numbers = re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', response.replace(',', ''))
                if numbers:
                    budget = float(numbers[0])
                    return {"parameter": parameter, "value": budget, "confidence": 0.8, "notes": "Parsed from response"}
                
                # Handle range responses
                if "under" in response and "1500" in response:
                    return {"parameter": parameter, "value": 1200.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "1500-3000" in response or "1,500-3,000" in response:
                    return {"parameter": parameter, "value": 2250.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "3000-5000" in response or "3,000-5,000" in response:
                    return {"parameter": parameter, "value": 4000.0, "confidence": 0.8, "notes": "Parsed from range"}
                elif "5000+" in response or "5,000+" in response:
                    return {"parameter": parameter, "value": 6000.0, "confidence": 0.8, "notes": "Parsed from range"}
            
            elif parameter == "optimal_cadence":
                import re
                numbers = re.findall(r'\d+(?:\.\d+)?', response)
                if numbers:
                    cadence = int(float(numbers[0]))
                    return {"parameter": parameter, "value": cadence, "confidence": 0.8, "notes": "Parsed from response"}
                
                # Handle range responses
                if "70-80" in response or "slower" in response:
                    return {"parameter": parameter, "value": 75, "confidence": 0.8, "notes": "Parsed from range"}
                elif "80-90" in response or "moderate" in response:
                    return {"parameter": parameter, "value": 85, "confidence": 0.8, "notes": "Parsed from range"}
                elif "90-100" in response or "faster" in response:
                    return {"parameter": parameter, "value": 95, "confidence": 0.8, "notes": "Parsed from range"}
                elif "100+" in response or "very fast" in response:
                    return {"parameter": parameter, "value": 105, "confidence": 0.8, "notes": "Parsed from range"}
            
            elif parameter == "target_speeds":
                import re
                numbers = re.findall(r'\d+(?:\.\d+)?', response)
                if numbers:
                    speeds = [float(n) for n in numbers]
                    return {"parameter": parameter, "value": speeds, "confidence": 0.8, "notes": "Parsed from response"}
                
                # Handle range responses
                if "15-20" in response or "casual" in response:
                    return {"parameter": parameter, "value": [15.0, 17.5, 20.0], "confidence": 0.8, "notes": "Parsed from range"}
                elif "20-25" in response or "moderate" in response:
                    return {"parameter": parameter, "value": [20.0, 22.5, 25.0], "confidence": 0.8, "notes": "Parsed from range"}
                elif "25-30" in response or "fast" in response:
                    return {"parameter": parameter, "value": [25.0, 27.5, 30.0], "confidence": 0.8, "notes": "Parsed from range"}
                elif "30+" in response or "racing" in response:
                    return {"parameter": parameter, "value": [30.0, 35.0, 40.0], "confidence": 0.8, "notes": "Parsed from range"}
            
        except Exception:
            pass
        
        return {"parameter": parameter, "value": None, "confidence": 0.0, "notes": "Could not parse response"}


# Factory function to create clarifier with LLM
def create_requirement_clarifier(llm: BaseLanguageModel) -> RequirementClarifierTool:
    """Create a requirement clarifier tool with the specified LLM."""
    return RequirementClarifierTool(llm)