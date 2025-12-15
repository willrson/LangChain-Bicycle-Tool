#!/usr/bin/env python3
"""
Test script to verify Aurora Serverless v2 connection with wake-up handling.
Usage: python scripts/test_aurora_connection.py
"""

import asyncio
import sys
import os
import time

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from bike_builder.config import BikeBuilderConfig
from bike_builder.database.base import ComponentRepository


async def test_aurora_connection():
    """Test Aurora Serverless v2 connection with wake-up handling."""
    
    print("🔧 Testing Aurora Serverless v2 Connection")
    print("=" * 50)
    
    # Load configuration
    config = BikeBuilderConfig()
    
    print(f"Aurora Host: {config.database.host}")
    print(f"Database: {config.database.database}")
    print(f"Port: {config.database.port}")
    print(f"SSL Mode: {config.database.ssl_mode}")
    
    if not config.database.connection_url:
        print("❌ Aurora configuration incomplete!")
        return False
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    print("✅ Configuration valid")
    
    # Test Aurora connection with wake-up handling
    try:
        print("\n🔌 Testing Aurora connection...")
        print("⏰ Note: Aurora Serverless v2 may take 15-30 seconds to wake up from scale-to-zero")
        
        repository = ComponentRepository(config.database)
        
        # Try connection with retries for wake-up
        max_retries = 3
        retry_delay = 15  # seconds
        
        for attempt in range(max_retries):
            try:
                print(f"\n🔄 Connection attempt {attempt + 1}/{max_retries}...")
                
                # Set a longer timeout for Aurora wake-up
                start_time = time.time()
                await asyncio.wait_for(repository.initialize(), timeout=45.0)
                
                connection_time = time.time() - start_time
                print(f"✅ Aurora connection successful! (took {connection_time:.1f} seconds)")
                
                # Test basic operations
                print("\n📊 Testing basic operations...")
                
                # Try to create tables (should be idempotent)
                await repository.create_tables()
                print("✅ Tables created/verified")
                
                # Test a simple query - PostgreSQL version check
                result = await repository.db.fetchone("SELECT version()")
                if result:
                    version_info = result['version']
                    print(f"✅ PostgreSQL Version: {version_info[:80]}...")
                
                # Test Aurora-specific query
                result = await repository.db.fetchone("SELECT aurora_version()")
                if result:
                    aurora_version = result['aurora_version']
                    print(f"✅ Aurora Version: {aurora_version}")
                
                # Close connection
                await repository.db.close()
                print("✅ Connection closed cleanly")
                
                return True
                
            except asyncio.TimeoutError:
                print(f"⏰ Connection attempt {attempt + 1} timed out")
                if attempt < max_retries - 1:
                    print(f"🔄 Retrying in {retry_delay} seconds (Aurora may still be waking up)...")
                    await asyncio.sleep(retry_delay)
                else:
                    print("❌ All connection attempts timed out")
                    print("💡 This might indicate:")
                    print("   - Aurora is taking longer than expected to wake up")
                    print("   - Network connectivity issues")
                    print("   - Security group configuration problems")
                    return False
                    
            except Exception as e:
                print(f"❌ Connection attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    print(f"🔄 Retrying in {retry_delay} seconds...")
                    await asyncio.sleep(retry_delay)
                else:
                    print("❌ All connection attempts failed")
                    if config.debug:
                        import traceback
                        traceback.print_exc()
                    return False
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if config.debug:
            import traceback
            traceback.print_exc()
        return False


async def main():
    """Main function."""
    success = await test_aurora_connection()
    
    if success:
        print("\n🎉 Aurora Serverless v2 connection test passed!")
        print("\n💡 Aurora Serverless v2 Benefits:")
        print("   - Scales to zero when not in use (saves money)")
        print("   - Automatically scales up based on demand")
        print("   - Pay only for actual usage")
        print("   - Wake-up time: 15-30 seconds from zero")
        sys.exit(0)
    else:
        print("\n💥 Aurora connection test failed!")
        print("\n🔧 Troubleshooting:")
        print("1. Check if Aurora cluster is in 'available' state")
        print("2. Verify security group allows connections from your IP")
        print("3. Ensure Aurora Serverless v2 is properly configured")
        print("4. Wait a bit longer for Aurora to wake up from scale-to-zero")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())