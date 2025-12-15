# Design Document: Bike Specification Builder

## Overview

The Bike Specification Builder is a LangGraph-based agent system that generates customized bicycle component specifications based on user requirements. The system combines natural language processing with specialized calculation tools to recommend optimal bike builds considering factors like peak gradients, user cadence preferences, power output, and component compatibility (including undocumented cross-manufacturer compatibility).

The agent follows a state machine workflow that progresses from requirement analysis through calculations to final specification synthesis. Each step uses specialized tools for gearing calculations, cadence analysis, power requirements, compatibility checking, and component optimization.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[User Input] --> Parser[Requirement Parser]
    Parser --> StateGraph[LangGraph State Machine]
    
    StateGraph --> GearCalc[Gearing Calculator]
    StateGraph --> CadenceCalc[Cadence Calculator] 
    StateGraph --> PowerCalc[Power Calculator]
    StateGraph --> CompatCheck[Compatibility Checker]
    StateGraph --> RiderCat[Rider Categorization]
    StateGraph --> ComponentOpt[Component Optimizer]
    StateGraph --> LLMJudge[LLM-as-a-Judge Validator]
    StateGraph --> GraphGen[Execution Graph Generator]
    
    GearCalc --> ComponentDB[(Component Database)]
    CadenceCalc --> ComponentDB
    PowerCalc --> ComponentDB
    CompatCheck --> ComponentDB
    CompatCheck --> UndocDB[(Undocumented Compatibility DB)]
    ComponentOpt --> ComponentDB
    
    StateGraph --> Synthesizer[Specification Synthesizer]
    Synthesizer --> Output[Final Bike Specification]
    
    StateGraph --> LangSmith[LangSmith Tracing]
```

### State Machine Flow

```mermaid
stateDiagram-v2
    [*] --> ParseRequirements
    ParseRequirements --> CategorizeRider
    CategorizeRider --> CalculateGearing
    CalculateGearing --> CalculateCadence
    CalculateCadence --> CalculatePower
    CalculatePower --> CheckCompatibility
    CheckCompatibility --> OptimizeComponents
    OptimizeComponents --> SynthesizeSpecification
    SynthesizeSpecification --> ValidateSpecification
    ValidateSpecification --> [*]
    
    ValidateSpecification --> OptimizeComponents : Validation Failed
    
    ParseRequirements --> Error : Invalid Input
    CalculateGearing --> Error : Calculation Failure
    CalculateCadence --> Error : Calculation Failure
    CalculatePower --> Error : Calculation Failure
    CheckCompatibility --> Error : No Compatible Components
    OptimizeComponents --> Error : Optimization Failure
    Error --> [*]
```

## Components and Interfaces

### Core Agent Components

#### 1. Bike Builder Agent
- **Purpose**: Main orchestrator that manages the state machine and coordinates tool usage
- **Responsibilities**: 
  - Parse natural language requirements
  - Coordinate tool execution sequence
  - Handle errors and recovery
  - Synthesize final specifications
- **Interface**: Accepts user input, returns complete bike specification

#### 2. LangGraph State Machine
- **Purpose**: Manages execution flow and state transitions
- **State Schema**:
```python
class BikeBuilderState(TypedDict):
    user_input: str
    rider_weight: Optional[float]
    peak_gradient: Optional[float]
    optimal_cadence: Optional[int]
    climbing_cadence: Optional[int]
    budget: Optional[float]
    rider_category: Optional[str]
    priorities: Dict[str, float]  # efficiency vs power weights
    target_speeds: List[float]
    calculated_gear_ratios: List[float]
    cadence_table: Dict[str, Any]
    power_requirements: float
    compatible_components: Dict[str, List[Dict]]
    final_specification: Dict[str, Any]
    validation_score: Optional[float]
    validation_feedback: Optional[str]
    errors: List[str]
```

### Calculation Tools

#### 1. Gearing Calculator Tool
- **Purpose**: Calculate optimal gear ratios based on peak gradient and rider characteristics
- **Inputs**: Peak gradient, rider weight, power output, optimal/climbing cadence
- **Outputs**: Required gear ratios, recommended cassette sizes
- **Algorithm**: 
  - Calculate required torque for peak gradient
  - Determine gear ratio needed to maintain target cadence
  - Account for wheel size and chainring options

#### 2. Cadence Calculator Tool  
- **Purpose**: Calculate cadence across speed ranges for different gear combinations
- **Inputs**: Wheel size, gear ratios, target speeds, user cadence preferences
- **Outputs**: Cadence table showing RPM for each gear at different speeds
- **Algorithm**:
  - RPM = (Speed × Gear Ratio × 60) / (Wheel Circumference × π)
  - Highlight gears within user's preferred cadence ranges

#### 3. Power Calculator Tool
- **Purpose**: Calculate power requirements based on riding conditions
- **Inputs**: Rider weight, gradient, wind resistance, target speed
- **Outputs**: Required power output in watts
- **Algorithm**: Power = (Rolling Resistance + Gradient Resistance + Air Resistance) × Speed

#### 4. Compatibility Checker Tool
- **Purpose**: Verify component compatibility using official and undocumented data
- **Inputs**: Component pairs to check
- **Outputs**: Compatibility status, confidence scores, alternative suggestions
- **Data Sources**: Official manufacturer specs + undocumented compatibility database

#### 5. Rider Categorization Tool
- **Purpose**: Classify riders into cycling disciplines to inform component selection
- **Inputs**: User requirements, riding preferences, terrain, performance goals
- **Outputs**: Rider category (Sprinter, Pursuiter, Time Triallist, Climber, Rouleur) with confidence score
- **Algorithm**: Rule-based classification with LLM assistance for ambiguous cases

#### 6. Component Optimizer Tool
- **Purpose**: Select optimal components based on calculated requirements, user priorities, and rider category
- **Inputs**: Requirements, available components, efficiency/power weights, budget, rider category
- **Outputs**: Ranked component recommendations with scores and reasoning
- **Algorithm**: Multi-criteria decision analysis with category-specific weighting

#### 7. LLM-as-a-Judge Validator Tool
- **Purpose**: Evaluate whether the final bike specification meets the user's original criteria and requirements
- **Inputs**: Original user requirements, generated bike specification, component reasoning
- **Outputs**: Validation score, specific criteria compliance assessment, improvement suggestions
- **Algorithm**: Structured LLM evaluation with criteria-specific prompts

#### 8. Execution Graph Generator Tool
- **Purpose**: Generate visual representation of the state machine execution path
- **Inputs**: State machine execution history, node visit timestamps, transition data
- **Outputs**: Visual graph (PNG/SVG/DOT format) showing execution flow
- **Algorithm**: Graph visualization using Graphviz or similar library with LangGraph integration

## Data Models

### Component Database Schema

```python
class Component(BaseModel):
    id: str
    name: str
    manufacturer: str
    category: ComponentCategory  # frame, drivetrain, wheels, etc.
    specifications: Dict[str, Any]
    weight: Optional[float]
    price: Optional[float]
    efficiency_rating: Optional[float]
    power_rating: Optional[float]
    compatibility_ids: List[str]

class ComponentCategory(Enum):
    FRAME = "frame"
    CHAINRING = "chainring" 
    CASSETTE = "cassette"
    CHAIN = "chain"
    DERAILLEUR = "derailleur"
    WHEELS = "wheels"
    TIRES = "tires"
    BRAKES = "brakes"

class UndocumentedCompatibility(BaseModel):
    component_a_id: str
    component_b_id: str
    is_compatible: bool
    confidence_score: float  # 0.0 to 1.0
    notes: str
    reported_by: List[str]  # sources of compatibility reports
    date_added: datetime
```

### User Requirements Schema

```python
class RiderCategory(Enum):
    SPRINTER = "sprinter"
    PURSUITER = "pursuiter" 
    TIME_TRIALLIST = "time_triallist"
    CLIMBER = "climber"
    ROULEUR = "rouleur"

class UserRequirements(BaseModel):
    rider_weight: Optional[float]
    peak_gradient: Optional[float]  # percentage
    optimal_cadence: Optional[int]  # RPM
    climbing_cadence: Optional[int]  # RPM
    budget: Optional[float]
    rider_category: Optional[RiderCategory]
    efficiency_priority: float = 0.5  # 0.0 to 1.0
    power_priority: float = 0.5  # 0.0 to 1.0
    target_speeds: List[float] = [15, 20, 25, 30]  # mph
    terrain_type: str = "mixed"
    riding_style: str = "recreational"
```

### Bike Specification Schema

```python
class BikeSpecification(BaseModel):
    frame: Component
    chainring: Component
    cassette: Component
    chain: Component
    derailleur: Component
    wheels: Component
    tires: Component
    brakes: Component
    total_weight: float
    total_cost: float
    gear_ratios: List[float]
    cadence_table: Dict[str, List[int]]
    reasoning: Dict[str, str]  # explanation for each component choice
    undocumented_compatibility_used: List[Tuple[str, str]]
    performance_scores: Dict[str, float]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Parameter Extraction Completeness
*For any* bike specification request containing rider weight, terrain type, budget, or performance goals, the agent should extract all present parameters correctly
**Validates: Requirements 1.1**

### Property 2: Gradient Detection Accuracy  
*For any* request mentioning peak gradient in various formats (percentage, ratio, descriptive terms), the agent should capture the gradient value correctly
**Validates: Requirements 1.2**

### Property 3: Input Validation
*For any* empty, whitespace-only, or null input, the agent should reject the request and provide appropriate error messaging
**Validates: Requirements 1.4**

### Property 4: Gearing Tool Invocation
*For any* request containing peak gradient, rider weight, and power output, the gearing calculator tool should be invoked with all three parameters
**Validates: Requirements 2.1**

### Property 5: Gear Ratio Calculation Consistency
*For any* given peak gradient, rider weight, and cadence, the calculated gear ratio should be mathematically consistent and sufficient to maintain the target cadence
**Validates: Requirements 2.2**

### Property 6: Cassette Selection Accuracy
*For any* calculated gear ratio, the selected cassette should provide gear combinations that include or exceed the required ratio
**Validates: Requirements 2.3**

### Property 7: Gear Spacing Optimization
*For any* set of cassette options that meet gear ratio requirements, the agent should select the option with the most even gear spacing
**Validates: Requirements 2.4**

### Property 8: Fallback Gear Ratio Selection
*For any* calculated gear ratio that has no exact match, the agent should select the closest available option and provide explanation of the difference
**Validates: Requirements 2.5**

### Property 9: Cadence Tool Parameter Completeness
*For any* cadence calculation, the cadence calculator should be invoked with wheel size, gear ratios, target speeds, and user-specified optimal cadence
**Validates: Requirements 3.1**

### Property 10: User Cadence Precedence
*For any* request where both user-specified optimal cadence and system defaults exist, the user-specified value should be used in all calculations
**Validates: Requirements 3.2**

### Property 11: Climbing Cadence Integration
*For any* request specifying climbing cadence and peak gradient, the lowest gear ratios should accommodate the climbing cadence on the specified gradient
**Validates: Requirements 3.3**

### Property 12: Cadence Default Behavior
*For any* request without climbing cadence specified, the optimal cadence should be used for all gearing calculations including climbing scenarios
**Validates: Requirements 3.4**

### Property 13: Cadence Table Completeness
*For any* completed cadence calculation, the output should include RPM values for each gear at each target speed, with preferred ranges highlighted
**Validates: Requirements 3.5**

### Property 14: Dual Compatibility Query
*For any* component compatibility check, both the official compatibility database and the undocumented compatibility database should be queried
**Validates: Requirements 4.1**

### Property 15: Undocumented Compatibility Fallback
*For any* component pair marked as incompatible in official data, the undocumented compatibility database should be checked for alternative evidence
**Validates: Requirements 4.2**

### Property 16: Undocumented Compatibility Presentation
*For any* undocumented compatibility match, it should be presented as an option with clear caveats about its unofficial nature
**Validates: Requirements 4.3**

### Property 17: Alternative Component Provision
*For any* component pair confirmed as incompatible, the agent should suggest at least one alternative component that is compatible
**Validates: Requirements 4.4**

### Property 18: Compatibility Ranking Consistency
*For any* set of multiple compatible component options, they should be ranked by reliability score and performance metrics
**Validates: Requirements 4.5**

### Property 19: Power Calculator Invocation
*For any* request containing rider weight and terrain information, the power calculator tool should be invoked
**Validates: Requirements 5.1**

### Property 20: Power Calculation Completeness
*For any* power calculation, the result should account for rider weight, gradient, wind resistance, and target speed
**Validates: Requirements 5.2**

### Property 21: Power-Based Component Selection
*For any* calculated power output, drivetrain and wheel selections should be influenced by the power requirements
**Validates: Requirements 5.3**

### Property 22: User Power Precedence
*For any* request where both user-provided power output and calculated power exist, the user-provided value should be used
**Validates: Requirements 5.4**

### Property 23: Power Range Validation
*For any* power requirement that exceeds typical cycling ranges (>500W sustained), the agent should flag this and suggest component adjustments
**Validates: Requirements 5.5**

### Property 24: Efficiency Priority Component Selection
*For any* request prioritizing efficiency, recommended components should have lower weight and better aerodynamic properties than alternatives
**Validates: Requirements 6.1**

### Property 25: Power Priority Component Selection
*For any* request prioritizing power output, recommended components should have higher stiffness and responsiveness ratings than alternatives
**Validates: Requirements 6.2**

### Property 26: Weighted Scoring Consistency
*For any* component evaluation with specified efficiency and power weights, the calculated scores should reflect the weighted priorities
**Validates: Requirements 6.3**

### Property 27: Similar Score Option Presentation
*For any* set of components with scores within 5% of each other, multiple options should be presented with tradeoff explanations
**Validates: Requirements 6.4**

### Property 28: Budget-Constrained Optimization
*For any* specification where budget constraints prevent optimal component selection, the highest-impact components should be prioritized within budget
**Validates: Requirements 6.5**

### Property 29: Rider Category Classification
*For any* user requirements containing riding preferences, terrain, and performance goals, the agent should classify the rider into one of the five categories (Sprinter, Pursuiter, Time Triallist, Climber, Rouleur)
**Validates: Requirements 1A.1**

### Property 30: User Category Precedence
*For any* request where the user explicitly specifies their riding category, that classification should be used instead of inferred categorization
**Validates: Requirements 1A.2**

### Property 31: Category-Based Component Selection
*For any* rider category, component recommendations should reflect the category-specific priorities (e.g., aerodynamics for Time Triallists, weight for Climbers)
**Validates: Requirements 1A.5**

### Property 32: Specification Validation Completeness
*For any* generated bike specification, the LLM-as-a-Judge validator should evaluate compliance with all original user criteria and provide specific feedback
**Validates: Requirements 7.2, 7.4**

## Error Handling

### Error Recovery Strategies

1. **Tool Invocation Failures**
   - Retry with exponential backoff (max 3 attempts)
   - Fall back to alternative calculation methods
   - Continue with partial results when possible

2. **Data Availability Issues**
   - Use cached component data when database is unavailable
   - Provide warnings about data freshness
   - Suggest manual verification for critical components

3. **Calculation Errors**
   - Validate inputs before tool invocation
   - Provide meaningful error messages for invalid parameters
   - Offer suggestions for correcting invalid inputs

4. **Compatibility Conflicts**
   - Present multiple build options when conflicts arise
   - Explain tradeoffs between different compatibility choices
   - Suggest component substitutions to resolve conflicts

### Error State Management

The LangGraph state machine includes error handling nodes that:
- Capture error context and attempted recovery actions
- Maintain partial results for user review
- Provide clear explanations of what succeeded and what failed
- Offer options for manual intervention or requirement adjustment

## Testing Strategy

### Unit Testing Approach

Unit tests will focus on individual tool functionality and specific scenarios:

- **Tool Input/Output Validation**: Verify each calculation tool produces expected outputs for known inputs
- **Component Database Queries**: Test database operations and compatibility lookups
- **State Transitions**: Verify LangGraph state machine follows expected paths
- **Error Conditions**: Test error handling for invalid inputs and failure scenarios

### Property-Based Testing Approach

Property-based tests will use **Hypothesis** (Python) to verify universal properties across random inputs:

- **Minimum 100 iterations** per property test to ensure statistical coverage
- **Custom generators** for bike components, rider characteristics, and terrain conditions
- **Invariant checking** to ensure mathematical relationships hold across all inputs
- **Round-trip properties** for serialization and data persistence

Each property-based test will be tagged with comments referencing the specific correctness property:
```python
# **Feature: tool-using-planner, Property 5: Gear Ratio Calculation Consistency**
```

### Integration Testing

- **End-to-end workflow testing** with complete bike specification scenarios
- **LangSmith evaluation** using both SDK and UI approaches
- **Cross-tool integration** to verify data flows correctly between calculation tools
- **Database integration** testing with both official and undocumented compatibility data

### Evaluation Metrics

1. **Correctness Metrics**
   - Gearing accuracy: Percentage of specifications that can handle specified gradients
   - Cadence compliance: Percentage of specifications within user's preferred cadence ranges
   - Compatibility accuracy: Percentage of recommended component combinations that are actually compatible

2. **Quality Metrics**
   - Specification completeness: Percentage of specifications including all required components
   - Reasoning quality: LLM-based evaluation of component choice explanations
   - Budget adherence: Percentage of specifications within specified budget constraints

3. **Performance Metrics**
   - Execution time: Average time to generate complete specifications
   - Tool usage efficiency: Number of tool calls per successful specification
   - Error recovery rate: Percentage of errors successfully recovered from

## Implementation Notes

### LangGraph Configuration

The state machine will use conditional edges to handle different user input scenarios:
- Branch to different calculation sequences based on available parameters
- Skip optional calculations when data is unavailable
- Route to error handling nodes when calculations fail

### Tool Integration

Tools will be implemented as LangChain tools with structured input/output schemas:
- Pydantic models for type safety and validation
- Async execution support for parallel calculations where possible
- Comprehensive logging for LangSmith tracing

### Rider Categorization Implementation

The categorization tool will use rule-based logic with LLM assistance:
- **Sprinter**: High power output, flat terrain, short distances, aerodynamic focus
- **Pursuiter**: Sustained high power, track/flat roads, aerodynamics + power transfer
- **Time Triallist**: Maximum aerodynamics, solo riding, sustained power, aero positioning
- **Climber**: Low weight priority, steep gradients, high power-to-weight ratio
- **Rouleur**: Balanced requirements, varied terrain, endurance focus, versatility

**Category-Specific Component Priorities:**
- **Sprinter/Pursuiter**: Stiff frames, aerodynamic wheels, aggressive gearing
- **Time Triallist**: Maximum aerodynamics, deep-section wheels, aero bars
- **Climber**: Lightweight components, wide-range gearing, climbing-optimized geometry
- **Rouleur**: Balanced components, comfort features, versatile gearing

### LLM-as-a-Judge Implementation

The validation tool will use structured prompts to evaluate specifications:
- **Criteria-specific evaluation**: Separate prompts for gearing, cadence, budget, and performance compliance
- **Scoring rubric**: 0-100 scale with specific benchmarks for each criterion
- **Feedback generation**: Specific suggestions for improvements when validation fails
- **Iterative refinement**: Failed validations trigger component re-optimization with feedback
- **Confidence scoring**: Judge provides confidence levels for its assessments

### Database Design

Component and compatibility databases will use:
- SQLite for development and testing
- PostgreSQL for production deployment
- Indexed queries for fast component lookups
- Versioning support for compatibility data updates

### LangSmith Integration

Tracing will capture:
- Complete execution graphs with timing information
- Tool input/output pairs for debugging
- Component selection reasoning and scores
- Error contexts and recovery attempts