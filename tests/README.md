# Bike Builder Test Suite

This directory contains all tests for the bike-builder project, organized by test type.

## 📁 Test Organization

### **Unit Tests** (`tests/`)
Fast, isolated tests that don't require external dependencies:
- `test_database_config.py` - Database configuration validation
- `test_llm_factory.py` - LLM factory and configuration
- `test_setup.py` - Basic setup and imports
- `test_tracing_config.py` - LangSmith tracing configuration

### **Integration Tests** (`tests/integration/`)
Tests that require external services (database, APIs):
- `test_aurora_connection.py` - Aurora Serverless v2 database connectivity
- `test_db_connection.py` - General database connection testing
- `test_tracing.py` - LangSmith tracing with actual API calls
- `test_network_connectivity.py` - Network connectivity diagnostics

## 🧪 Running Tests

### **All Tests**
```bash
# Run all system tests
python scripts/test_system.py

# Run unit tests only
pytest tests/ -v

# Run integration tests only
pytest tests/integration/ -v
```

### **Specific Components**
```bash
# Test database connectivity
python scripts/test_system.py --component database

# Test LLM and tracing
python scripts/test_system.py --component llm

# Run specific test file
python tests/integration/test_aurora_connection.py
```

## 📊 Test Types Explained

### **Unit Tests**
- ✅ **Fast execution** (< 1 second each)
- ✅ **No external dependencies** (mocked/stubbed)
- ✅ **Run in CI/CD** automatically
- ✅ **Test business logic** and configuration

### **Integration Tests**
- ⏰ **Slower execution** (5-30 seconds each)
- 🌐 **Require external services** (Aurora, OpenAI, LangSmith)
- 🔧 **Manual execution** for verification
- 🧪 **Test real connectivity** and end-to-end flows

## 🎯 When to Use Each

### **During Development**
```bash
# Quick feedback loop
pytest tests/ -v

# Full system verification
python scripts/test_system.py
```

### **Before Deployment**
```bash
# Verify all systems working
python scripts/test_system.py
```

### **Debugging Issues**
```bash
# Test specific component
python scripts/test_system.py --component database
python tests/integration/test_aurora_connection.py
```

## 🔧 Test Configuration

Tests use the same configuration as the main application:
- Environment variables from `.env` file
- Configuration from `bike_builder.config`
- Same database and API credentials

## 📝 Adding New Tests

### **Unit Test**
```python
# tests/test_new_feature.py
import pytest
from bike_builder.new_feature import NewFeature

def test_new_feature_logic():
    feature = NewFeature()
    assert feature.process("input") == "expected_output"
```

### **Integration Test**
```python
# tests/integration/test_new_integration.py
import asyncio
import pytest
from bike_builder.config import BikeBuilderConfig

async def test_new_integration():
    config = BikeBuilderConfig()
    # Test with real external services
    assert await some_external_call(config) == expected_result
```