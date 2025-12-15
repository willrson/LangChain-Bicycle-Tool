# Implementation Plan

- [x] 1. Set up project structure and core interfaces
  - Create directory structure for models, tools, agents, and database components
  - Set up Python virtual environment and install dependencies (LangChain, LangGraph, LangSmith, Hypothesis)
  - Define base interfaces for tools and state management
  - Configure LangSmith tracing and API keys
  - _Requirements: 9.1, 10.1, 17.1_

- [x] 2. Implement core data models and validation
  - [x] 2.1 Create Pydantic models for bike components and specifications
    - Write Component, ComponentCategory, and BikeSpecification models
    - Implement UserRequirements model with rider categories and target speeds
    - Add validation for required fields and data types
    - _Requirements: 1.1, 1A.1, 3.1_

  - [ ]* 2.2 Write property test for data model validation
    - **Property 3: Input Validation**
    - **Validates: Requirements 1.4**

  - [x] 2.3 Implement rider categorization enum and logic
    - Create RiderCategory enum (Sprinter, Pursuiter, Time Triallist, Climber, Rouleur)
    - Add category-specific priority mappings
    - _Requirements: 1A.1, 1A.5_

- [x] 3. Create component database and compatibility system
  - [x] 3.1 Set up PostgreSQL database schema
    - Create tables for components, official compatibility, and undocumented compatibility
    - Implement database connection and query utilities
    - Add sample component data for testing
    - _Requirements: 8.1, 8.2, 8.5_

  - [x] 3.2 Implement compatibility checker tool
    - Write tool to query both official and undocumented compatibility databases
    - Add confidence scoring for undocumented compatibility
    - Implement fallback logic when official compatibility fails
    - _Requirements: 4.1, 4.2, 4.3_

  - [ ]* 3.3 Write property tests for compatibility checking
    - **Property 14: Dual Compatibility Query**
    - **Validates: Requirements 4.1**
    - **Property 15: Undocumented Compatibility Fallback**
    - **Validates: Requirements 4.2**

- [x] 4. Implement calculation tools
  - [x] 4.1 Create gearing calculator tool
    - Implement gear ratio calculations based on gradient, weight, and cadence
    - Add cassette selection logic with gear spacing optimization
    - Handle fallback when exact ratios are unavailable
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5_

  - [x] 4.2 Write property tests for gearing calculations
    - **Property 5: Gear Ratio Calculation Consistency**
    - **Validates: Requirements 2.2**
    - **Property 6: Cassette Selection Accuracy**
    - **Validates: Requirements 2.3**

  - [x] 4.3 Create cadence calculator tool
    - Implement cadence calculations using user-specified target speeds (kph)
    - Generate cadence tables showing RPM for each gear at each speed
    - Highlight gears within user's preferred cadence ranges
    - _Requirements: 3.1, 3.2, 3.5_

  - [x] 4.4 Write property tests for cadence calculations
    - **Property 10: User Cadence Precedence**
    - **Validates: Requirements 3.2**
    - **Property 13: Cadence Table Completeness**
    - **Validates: Requirements 3.5**

  - [x] 4.5 Create power calculator tool
    - Implement power calculations accounting for weight, gradient, wind resistance, and speed
    - Add validation for extreme power requirements
    - Handle user-provided power values with precedence over calculations
    - _Requirements: 5.1, 5.2, 5.4, 5.5_

  - [x] 4.6 Write property tests for power calculations
    - **Property 20: Power Calculation Completeness**
    - **Validates: Requirements 5.2**
    - **Property 22: User Power Precedence**
    - **Validates: Requirements 5.4**

- [x] 5. Checkpoint - Ensure all calculation tools are working
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Implement rider categorization and component optimization
  - [x] 6.1 Create rider categorization tool
    - Implement rule-based classification logic for each rider category
    - Add LLM assistance for ambiguous cases
    - Define category-specific component priorities
    - _Requirements: 1A.1, 1A.2, 1A.3, 1A.4_

  - [x] 6.2 Write property tests for rider categorization
    - **Property 29: Rider Category Classification**
    - **Validates: Requirements 1A.1**
    - **Property 30: User Category Precedence**
    - **Validates: Requirements 1A.2**

  - [x] 6.3 Create component optimizer tool
    - Implement multi-criteria decision analysis with category-specific weighting
    - Add budget constraint handling and highest-impact component prioritization
    - Generate component scores and ranking explanations
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

  - [x] 6.4 Write property tests for component optimization
    - **Property 24: Efficiency Priority Component Selection**
    - **Validates: Requirements 6.1**
    - **Property 26: Weighted Scoring Consistency**
    - **Validates: Requirements 6.3**
    - **Property 28: Budget-Constrained Optimization**
    - **Validates: Requirements 6.5**

- [ ] 7. Implement LangGraph state machine
  - [ ] 7.1 Create state schema and graph structure
    - Define BikeBuilderState with all required fields
    - Create LangGraph nodes for each calculation step
    - Implement conditional edges and error handling paths
    - _Requirements: 9.1, 9.2, 9.4, 9.5_

  - [ ] 7.2 Implement requirement parsing node
    - Create LLM-powered parser to extract parameters from natural language
    - Add validation for required fields and conflict detection
    - Handle target speed extraction in kph
    - _Requirements: 1.1, 1.2, 1.4, 1.5_

  - [ ] 7.3 Write property tests for requirement parsing
    - **Property 1: Parameter Extraction Completeness**
    - **Validates: Requirements 1.1**
    - **Property 2: Gradient Detection Accuracy**
    - **Validates: Requirements 1.2**

  - [ ] 7.4 Wire calculation tools into state machine nodes
    - Connect gearing, cadence, power, and compatibility tools to graph nodes
    - Implement data flow between dependent calculation steps
    - Add error handling and recovery logic
    - _Requirements: 9.2, 9.3, 11.1, 11.3_

- [ ] 8. Implement LLM-as-a-Judge validation and specification synthesis
  - [ ] 8.1 Create specification synthesizer
    - Generate complete parts list with reasoning explanations
    - Include cost and weight calculations
    - Handle multiple build options and ranking
    - _Requirements: 7.1, 7.2, 7.4, 7.5_

  - [ ] 8.2 Implement LLM-as-a-Judge validator tool
    - Create structured prompts for criteria-specific evaluation
    - Implement scoring rubric and confidence assessment
    - Add feedback generation for failed validations
    - _Requirements: 7.2, 7.4_

  - [ ]* 8.3 Write property tests for validation
    - **Property 32: Specification Validation Completeness**
    - **Validates: Requirements 7.2, 7.4**

  - [ ] 8.4 Add iterative refinement loop
    - Implement feedback loop from validator to component optimizer
    - Handle validation failures with component re-optimization
    - _Requirements: 7.2, 11.2_

- [ ] 9. Implement execution graph generation
  - [ ] 9.1 Create execution graph generator tool
    - Implement graph visualization using Graphviz
    - Capture state transitions, timestamps, and execution data
    - Generate graphs in PNG/SVG/DOT formats
    - _Requirements: 18.1, 18.2, 18.3, 18.5_

  - [ ]* 9.2 Write property tests for graph generation
    - **Property 33: Execution Graph Generation**
    - **Validates: Requirements 18.1, 18.2**
    - **Property 34: Error State Visualization**
    - **Validates: Requirements 18.4**

- [ ] 10. Checkpoint - Ensure complete workflow is functional
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 11. Create evaluation dataset and testing framework
  - [ ] 11.1 Generate synthetic test dataset
    - Create diverse rider scenarios with different weights, gradients, budgets
    - Include various rider categories and target speed combinations
    - Store dataset in LangSmith-compatible format
    - _Requirements: 13.1, 13.2, 13.3, 13.5_

  - [ ] 11.2 Implement LangSmith SDK evaluation
    - Create evaluation script using LangSmith SDK
    - Define custom metrics for gearing accuracy, compatibility correctness, budget adherence
    - Implement automated evaluation execution and result upload
    - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5_

  - [ ]* 11.3 Write integration tests for end-to-end workflow
    - Test complete bike specification generation from natural language input
    - Verify LangSmith tracing captures all execution steps
    - Test error handling and recovery scenarios
    - _Requirements: 10.1, 10.2, 10.5, 11.1, 11.4_

- [ ] 12. Implement LangSmith UI evaluation setup
  - [ ] 12.1 Configure LangSmith UI evaluation
    - Upload test dataset to LangSmith platform
    - Configure evaluation experiments in LangSmith UI
    - Set up comparison views for different runs
    - _Requirements: 15.1, 15.2, 15.5_

  - [ ] 12.2 Create custom evaluation metrics
    - Implement LLM-based scoring for specification quality
    - Define metrics for completeness, reasoning quality, and appropriateness
    - Configure metric aggregation and comparison
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5_

- [ ] 13. Final integration and testing
  - [ ] 13.1 Create main application entry point
    - Implement CLI interface for bike specification requests
    - Add configuration options for LLM providers and verbosity
    - Include execution graph generation in output
    - _Requirements: 12.4, 12.5, 17.1, 17.2, 18.1_

  - [ ] 13.2 Add comprehensive error handling
    - Implement graceful degradation for tool failures
    - Add meaningful error messages and recovery suggestions
    - Test network failures and timeout scenarios
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.5_

  - [ ]* 13.3 Write final integration tests
    - Test complete system with various input scenarios
    - Verify all correctness properties hold across random inputs
    - Test LangSmith integration and tracing completeness
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5_

- [ ] 14. Final Checkpoint - Complete system validation
  - Ensure all tests pass, ask the user if questions arise.