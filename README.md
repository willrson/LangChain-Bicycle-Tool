# Bike Specification Builder

A LangGraph-based agent system that generates customized bicycle component specifications based on user requirements.

## Project Structure

```
bike_builder/
├── __init__.py                 # Package initialization
├── config.py                   # Configuration management
├── main.py                     # Main application entry point
├── agents/                     # Agent components
│   ├── __init__.py
│   ├── base.py                 # Base agent interfaces
│   └── state.py                # State management
├── tools/                      # Calculation tools
│   ├── __init__.py
│   └── base.py                 # Base tool interfaces
├── models/                     # Data models
│   └── __init__.py
└── database/                   # Database components
    ├── __init__.py
    └── base.py                 # Database interfaces

tests/                          # Test suite
├── __init__.py
└── test_setup.py              # Basic setup tests
```

## Setup

1. **Install Dependencies**
   ```bash
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

3. **Run Tests**
   ```bash
   pytest tests/ -v
   ```

4. **Run Application**
   ```bash
   python -m bike_builder.main
   ```

## Configuration

The system uses environment variables for configuration:

- `LANGSMITH_API_KEY`: LangSmith API key for tracing
- `OPENAI_API_KEY`: OpenAI API key for LLM
- `VERBOSE`: Enable verbose logging
- `DEBUG`: Enable debug mode

## Core Components

### State Management
- `BikeBuilderState`: TypedDict defining the state schema
- `StateManager`: Utility class for state transitions and validation
- `RiderCategory`: Enum for rider categorization

### Tool System
- `BaseTool`: Abstract base class for calculation tools
- `ToolRegistry`: Registry for managing available tools
- Generic input/output validation with Pydantic

### Configuration
- `BikeBuilderConfig`: Main configuration class
- Automatic environment variable loading
- LangSmith and LLM provider setup

### Database
- `ComponentRepository`: Repository for bike component data
- Async SQLite operations
- Official and undocumented compatibility tracking

## Next Steps

This is the foundation setup. Subsequent tasks will implement:
1. Data models and validation
2. Calculation tools (gearing, cadence, power, compatibility)
3. LangGraph state machine
4. LLM-powered requirement parsing
5. Component optimization and specification synthesis
6. Evaluation and testing framework