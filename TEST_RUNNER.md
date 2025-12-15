# 🧪 Bike Builder Test Runner

A comprehensive test runner that provides easy access to all testing capabilities in the bike-builder project.

## 🚀 Quick Start

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests (recommended)
python test.py

# Quick unit tests only (fast feedback)
python test.py --unit

# Test specific components
python test.py --database
python test.py --llm
```

## 📋 Available Commands

### **Complete Testing**
```bash
python test.py                    # Run all tests (unit + integration)
```

### **Fast Development Testing**
```bash
python test.py --unit             # Unit tests only (< 3 seconds)
python test.py --quick            # Alias for --unit
```

### **Integration Testing**
```bash
python test.py --integration      # All integration tests
python test.py --system           # Alias for --integration
```

### **Component-Specific Testing**
```bash
python test.py --database         # Aurora Serverless v2 connectivity
python test.py --llm              # OpenAI + LangSmith integration
```

### **Utility Options**
```bash
python test.py --help             # Show help message
python test.py --no-env-check     # Skip environment validation
```

## 🎯 Test Types Explained

### **Unit Tests** (`--unit`)
- ✅ **Fast**: Complete in < 3 seconds
- ✅ **No Dependencies**: No external services required
- ✅ **Development**: Perfect for rapid feedback during coding
- ✅ **Coverage**: 22 tests covering configuration, setup, and core logic

**Example Output:**
```
Environment Check: ✅ All good
Unit Tests: ✅ 22 passed in 1.84s
```

### **Integration Tests** (`--integration`)
- 🌐 **Real Services**: Tests actual Aurora, OpenAI, LangSmith connectivity
- ⏰ **Slower**: 15-30 seconds depending on service wake-up times
- 🔧 **Verification**: Confirms end-to-end system functionality
- 💰 **Cost Aware**: Uses gpt-4o-mini for minimal API costs

**Example Output:**
```
Environment Check: ✅ All good
Database Tests: ✅ Aurora connection successful (2.0s)
LLM Tests: ✅ OpenAI + LangSmith working
```

### **Component Tests** (`--database`, `--llm`)
- 🎯 **Focused**: Test specific system components
- 🐛 **Debugging**: Isolate issues to specific services
- ⚡ **Efficient**: Only test what you need

## 🔧 Environment Requirements

The test runner automatically checks for:

1. **Virtual Environment**: Must be activated
2. **Dependencies**: All packages from `requirements.txt`
3. **Configuration**: Valid `.env` file with credentials
4. **Services**: Aurora cluster and API keys configured

## 📊 Typical Workflows

### **During Development**
```bash
# Quick feedback loop
python test.py --unit

# Test changes to database code
python test.py --database

# Test changes to LLM integration
python test.py --llm
```

### **Before Committing**
```bash
# Comprehensive verification
python test.py
```

### **Debugging Issues**
```bash
# Isolate database problems
python test.py --database

# Check API connectivity
python test.py --llm

# Skip env check if needed
python test.py --database --no-env-check
```

### **CI/CD Pipeline**
```bash
# Unit tests for fast feedback
python test.py --unit

# Full integration tests for deployment verification
python test.py --integration
```

## 🎨 Output Features

- **🌈 Colored Output**: Easy to scan results
- **📊 Progress Indicators**: Clear status for each test phase
- **⏱️ Timing Information**: See how long tests take
- **🔍 Detailed Errors**: Helpful error messages and suggestions
- **📋 Summary Reports**: Clear pass/fail status for all tests

## 🚨 Troubleshooting

### **Environment Issues**
```bash
# Virtual environment not activated
source venv/bin/activate

# Missing dependencies
pip install -r requirements.txt

# Missing .env file
cp .env.example .env  # Then edit with your credentials
```

### **Test Failures**
```bash
# Database connection issues
python test.py --database  # Check Aurora connectivity

# API issues
python test.py --llm       # Check OpenAI/LangSmith

# Skip environment validation
python test.py --no-env-check
```

## 💡 Pro Tips

1. **Use `--unit` during development** for fast feedback
2. **Run full tests before committing** to catch integration issues
3. **Use component tests** to isolate and debug specific problems
4. **Check the colored output** - green = good, red = needs attention
5. **Aurora may take 15-30 seconds** to wake up from scale-to-zero

The test runner makes it easy to maintain confidence in your bike-builder system! 🚴‍♂️