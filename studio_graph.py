"""
Simplified LangGraph Studio Entry Point
This is the main file that LangGraph Studio should import.
"""

import os
from typing import Dict, Any
from langgraph.graph import StateGraph
from langchain_openai import ChatOpenAI

from bike_builder.agents.state import BikeBuilderState, StateManager
from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph


# Initialize configuration for LangGraph Studio
config = BikeBuilderConfig(
    verbose=True,
    interactive=False,  # Disable interactive mode for studio (studio handles UI)
    debug=False
)

# Setup tracing
config.setup_langsmith()

# Create LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.1,
    max_tokens=2000
)

# Create the bike builder instance
bike_builder = BikeBuilderGraph(llm=llm, config=config)

# Export the compiled graph for LangGraph Studio
graph = bike_builder.graph


# Define the input/output schema for LangGraph Studio
def get_input_schema() -> Dict[str, Any]:
    """Return the input schema for LangGraph Studio."""
    return {
        "type": "object",
        "properties": {
            "user_input": {
                "type": "string",
                "title": "Bike Requirements",
                "description": "Describe what kind of bike you need. Examples: 'I need a racing bike', 'Something for steep hills', 'Ultra triathlon bike with aerodynamic priorities'",
                "examples": [
                    "I need a bike for racing",
                    "I want something for steep hills",
                    "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist",
                    "Need a bike for commuting, budget around $1500",
                    "Looking for a mountain bike under $2000",
                    "I'm 70kg and need something fast for time trials"
                ]
            }
        },
        "required": ["user_input"]
    }


def get_output_schema() -> Dict[str, Any]:
    """Return the output schema for LangGraph Studio."""
    return {
        "type": "object",
        "properties": {
            "final_specification": {
                "type": "object",
                "description": "Complete bike specification with components and costs"
            },
            "rider_weight": {
                "type": "number",
                "description": "Rider weight in kg"
            },
            "rider_category": {
                "type": "string", 
                "description": "Rider category (Sprinter, Climber, Time Triallist, etc.)"
            },
            "peak_gradient": {
                "type": "number",
                "description": "Peak gradient in percentage"
            },
            "budget": {
                "type": "number",
                "description": "Budget in USD"
            },
            "calculated_gear_ratios": {
                "type": "array",
                "description": "Calculated gear ratios for the bike"
            },
            "power_requirements": {
                "type": "number",
                "description": "Power requirements in watts"
            },
            "validation_result": {
                "type": "object",
                "description": "Validation results and quality scores"
            },
            "errors": {
                "type": "array",
                "description": "Any errors encountered during processing"
            },
            "warnings": {
                "type": "array", 
                "description": "Any warnings generated during processing"
            }
        }
    }


# Metadata for LangGraph Studio
GRAPH_METADATA = {
    "title": "Bike Builder with AI Clarification",
    "description": "Intelligent bike specification generator that analyzes requirements, resolves conflicts, and creates optimized bike builds. Handles ultra triathlon, racing, commuting, and mountain biking scenarios.",
    "version": "1.0.0",
    "tags": ["bike", "specification", "AI", "optimization", "interactive"],
    "input_schema": get_input_schema(),
    "output_schema": get_output_schema()
}