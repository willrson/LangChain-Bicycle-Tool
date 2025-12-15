#!/usr/bin/env python3
"""
Test script to demonstrate LangSmith tracing with different LLM providers.
Usage: python scripts/test_tracing.py
"""

import asyncio
import sys
import os
from datetime import datetime

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from bike_builder.config import BikeBuilderConfig
from bike_builder.llm_factory import create_llm


async def test_tracing():
    """Test LangSmith tracing with the configured LLM provider."""
    
    print("🔍 LangSmith Tracing Test")
    print("=" * 50)
    
    # Load configuration
    config = BikeBuilderConfig()
    
    # Setup LangSmith tracing
    config.setup_langsmith()
    config.setup_llm_provider()
    
    print(f"OpenAI Model: {config.llm.model_name}")
    print(f"LangSmith Project: {config.langsmith.project_name}")
    print(f"Tracing Enabled: {config.langsmith.tracing_enabled}")
    
    if not config.langsmith.api_key:
        print("⚠️  LangSmith API key not found. Tracing will be disabled.")
        print("   Set LANGSMITH_API_KEY in your .env file to enable tracing.")
    else:
        print("✅ LangSmith API key configured")
    
    if not config.llm.api_key:
        print("❌ OpenAI API key not found. Cannot test LLM calls.")
        print("   Set OPENAI_API_KEY in your .env file.")
        return False
    
    print("\n🤖 Testing LLM with Tracing...")
    
    try:
        # Create LLM instance
        llm = create_llm(config.llm)
        
        # Test simple LLM call that will be traced
        test_prompt = "What is the capital of France? Answer in one word."
        
        print(f"Prompt: {test_prompt}")
        print("Calling LLM...")
        
        # This call will be automatically traced by LangSmith
        response = await llm.ainvoke(test_prompt)
        
        print(f"Response: {response.content}")
        
        if config.langsmith.api_key:
            print(f"\n🎯 Check your LangSmith dashboard:")
            print(f"   Project: {config.langsmith.project_name}")
            print(f"   URL: https://smith.langchain.com/")
            print(f"   This call should appear in your traces!")
        
        return True
        
    except Exception as e:
        print(f"❌ LLM call failed: {e}")
        
        if "api key" in str(e).lower():
            print("   This looks like an API key issue.")
            print("   Make sure your OPENAI_API_KEY is correct.")
        elif "quota" in str(e).lower() or "billing" in str(e).lower():
            print("   This looks like a billing/quota issue.")
            print("   Check your account status with the LLM provider.")
        
        return False


async def test_multiple_calls():
    """Test multiple LLM calls to demonstrate tracing."""
    
    config = BikeBuilderConfig()
    config.setup_langsmith()
    config.setup_llm_provider()
    
    if not config.llm.api_key:
        print("Skipping multiple calls test - no LLM API key")
        return
    
    print("\n🔄 Testing Multiple Calls for Rich Tracing...")
    
    try:
        llm = create_llm(config.llm)
        
        # Multiple calls that will create a rich trace
        prompts = [
            "What are the main components of a bicycle?",
            "What is gear ratio in cycling?",
            "How does rider weight affect bike performance?"
        ]
        
        for i, prompt in enumerate(prompts, 1):
            print(f"\nCall {i}: {prompt[:50]}...")
            response = await llm.ainvoke(prompt)
            print(f"Response: {response.content[:100]}...")
        
        print(f"\n✅ Completed {len(prompts)} traced calls!")
        
        if config.langsmith.api_key:
            print("\n🎯 All calls are now visible in LangSmith:")
            print(f"   - Project: {config.langsmith.project_name}")
            print(f"   - Time: {datetime.now().strftime('%H:%M:%S')}")
            print(f"   - Model: {config.llm.model_name}")
        
    except Exception as e:
        print(f"❌ Multiple calls test failed: {e}")


async def main():
    """Main function."""
    
    success = await test_tracing()
    
    if success:
        await test_multiple_calls()
        
        print("\n🎉 Tracing test completed!")
        print("\nNext steps:")
        print("1. Check your LangSmith dashboard for the traced calls")
        print("2. Explore the trace details, timing, and token usage")
        print("3. Set up custom tags and metadata for better organization")
    else:
        print("\n💥 Tracing test failed!")
        print("\nTroubleshooting:")
        print("1. Verify your LLM provider API key is correct")
        print("2. Check your account has sufficient credits/quota")
        print("3. Ensure your LangSmith API key is set (optional but recommended)")


if __name__ == "__main__":
    asyncio.run(main())