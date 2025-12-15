#!/usr/bin/env python3
"""
Test script to verify database connection.
Usage: python scripts/test_db_connection.py
"""

import asyncio
import sys
import os

# Add the project root to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from bike_builder.config import BikeBuilderConfig
from bike_builder.database.base import ComponentRepository


async def test_connection():
    """Test database connection and basic operations."""
    
    print("🔧 Testing Database Connection")
    print("=" * 50)
    
    # Load configuration
    config = BikeBuilderConfig()
    
    print(f"PostgreSQL Host: {config.database.host}")
    print(f"PostgreSQL Database: {config.database.database}")
    print(f"PostgreSQL Port: {config.database.port}")
    print(f"SSL Mode: {config.database.ssl_mode}")
    
    if not config.database.connection_url:
        print("❌ PostgreSQL configuration incomplete!")
        print("Please set the following environment variables:")
        print("  - POSTGRES_HOST")
        print("  - POSTGRES_DATABASE") 
        print("  - POSTGRES_USERNAME")
        print("  - POSTGRES_PASSWORD")
        return False
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    print("✅ Configuration valid")
    
    # Test database connection
    try:
        print("\n🔌 Testing database connection...")
        
        repository = ComponentRepository(config.database)
        await repository.initialize()
        
        print("✅ Database connection successful!")
        
        # Test basic operations
        print("\n📊 Testing basic operations...")
        
        # Try to create tables (should be idempotent)
        await repository.create_tables()
        print("✅ Tables created/verified")
        
        # Test a simple query - PostgreSQL version check
        result = await repository.db.fetchone("SELECT version()")
        if result:
            print(f"✅ PostgreSQL Version: {result['version'][:50]}...")
        
        # Close connection
        await repository.db.close()
        print("✅ Connection closed cleanly")
        
        return True
        
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        if config.debug:
            import traceback
            traceback.print_exc()
        return False


async def main():
    """Main function."""
    success = await test_connection()
    
    if success:
        print("\n🎉 All database tests passed!")
        sys.exit(0)
    else:
        print("\n💥 Database tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())