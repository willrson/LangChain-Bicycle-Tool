#!/usr/bin/env python3
"""
LangGraph Studio Entry Point for Bike Builder
This file provides the main graph for import into LangGraph Studio.
"""

import os
from typing import Dict, Any, Optional
from langgraph.graph import StateGraph, END, START
from langchain_openai import ChatOpenAI

# Import our bike builder components
from bike_builder.agents.state import BikeBuilderState, StateManager
from bike_builder.config import BikeBuilderConfig
from bike_builder.agents.graph import BikeBuilderGraph


def create_bike_builder_graph() -> StateGraph:
    """
    Create and return the bike builder graph for LangGraph Studio.
    
    This function initializes the complete bike specification generation workflow
    including interactive clarification, calculations, optimization, and validation.
    """
    
    # Initialize configuration
    config = BikeBuilderConfig(
        verbose=True,
        interactive=True,  # Enable interactive clarification
        debug=False
    )
    
    # Setup LangSmith tracing if available
    config.setup_langsmith()
    
    # Create LLM - will use environment variables for API key
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        max_tokens=2000
    )
    
    # Create the bike builder graph
    bike_builder = BikeBuilderGraph(llm=llm, config=config)
    
    # Return the compiled graph
    return bike_builder.graph


def create_studio_config() -> Dict[str, Any]:
    """
    Create configuration for LangGraph Studio.
    
    Returns:
        Dict containing studio configuration including input schema,
        environment variables, and other studio-specific settings.
    """
    
    return {
        "graph_id": "bike-builder",
        "title": "Bike Builder with Interactive Clarification",
        "description": "AI-powered bike specification generator with interactive clarification questions",
        "input_schema": {
            "type": "object",
            "properties": {
                "user_input": {
                    "type": "string",
                    "description": "Your bike requirements (can be vague - the system will ask clarifying questions)",
                    "examples": [
                        "I need a bike for racing",
                        "I want something for steep hills",
                        "I had a conflict between aerodynamic and racing priorities for comfort as I am an ultra trialist",
                        "Need a bike for commuting in the city",
                        "Looking for a mountain bike under $2000"
                    ]
                }
            },
            "required": ["user_input"]
        },
        "output_schema": {
            "type": "object",
            "properties": {
                "final_specification": {
                    "type": "object",
                    "description": "Complete bike specification with components, costs, and analysis"
                },
                "rider_profile": {
                    "type": "object",
                    "description": "Analyzed rider profile including category, weight, preferences"
                },
                "clarification_questions": {
                    "type": "array",
                    "description": "Questions asked to clarify missing requirements"
                },
                "validation_result": {
                    "type": "object",
                    "description": "Validation results and quality scores"
                }
            }
        },
        "environment_variables": [
            {
                "name": "OPENAI_API_KEY",
                "description": "OpenAI API key for LLM operations",
                "required": True
            },
            {
                "name": "LANGSMITH_API_KEY",
                "description": "LangSmith API key for tracing (optional)",
                "required": False
            },
            {
                "name": "LANGSMITH_PROJECT",
                "description": "LangSmith project name (default: bike-builder)",
                "required": False,
                "default": "bike-builder"
            }
        ],
        "tags": ["bike", "specification", "interactive", "clarification", "optimization"],
        "categories": ["recommendation", "interactive", "multi-step"]
    }


# Main graph for LangGraph Studio
graph = create_bike_builder_graph()

# Studio configuration
studio_config = create_studio_config()


# Entry point function for LangGraph Studio
async def run_bike_builder(state: BikeBuilderState) -> BikeBuilderState:
    """
    Main entry point for the bike builder graph.
    
    This function is called by LangGraph Studio with the initial state
    and returns the final state after processing.
    
    Args:
        state: Initial state containing user input
        
    Returns:
        Final state with bike specification and analysis
    """
    
    # The graph handles the complete workflow
    return await graph.ainvoke(state)


if __name__ == "__main__":
    """
    Test the graph locally before importing to LangGraph Studio.
    """
    import asyncio
    
    async def test_local():
        # Test input
        test_input = "I need a bike for ultra triathlon with aerodynamic priorities"
        
        # Initialize state
        initial_state = StateManager.initialize_state(test_input)
        
        print(f"🚀 Testing Bike Builder Graph Locally")
        print(f"Input: {test_input}")
        print(f"Running workflow...")
        
        try:
            result = await run_bike_builder(initial_state)
            print(f"✅ Success! Generated bike specification.")
            print(f"Final specification available: {result.get('final_specification') is not None}")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
    
    # Run local test
    asyncio.run(test_local())