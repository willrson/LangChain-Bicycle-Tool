"""Test script for database functionality."""

import asyncio
import sys
import os

# Add the project root to the path so we can import bike_builder modules
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from bike_builder.config import BikeBuilderConfig
from bike_builder.database.init_db import DatabaseInitializer
from bike_builder.database.base import ComponentRepository


async def test_database_operations():
    """Test basic database operations."""
    
    print("🧪 Testing database operations...")
    
    config = BikeBuilderConfig()
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    try:
        repository = ComponentRepository(config.database)
        
        # Test basic connection
        print("🔌 Testing database connection...")
        await repository.initialize()
        print("✅ Database connection successful")
        
        # Test component queries
        print("📦 Testing component queries...")
        
        # Get components by category
        frames = await repository.get_components_by_category("frame")
        print(f"  Found {len(frames)} frames")
        
        if frames:
            frame = frames[0]
            print(f"  Sample frame: {frame['name']} by {frame['manufacturer']}")
            
            # Test component search
            search_results = await repository.search_components(
                manufacturer=frame['manufacturer'],
                max_price=3000.0
            )
            print(f"  Found {len(search_results)} components from {frame['manufacturer']} under $3000")
        
        # Test compatibility checking
        print("🔗 Testing compatibility checking...")
        
        # Get some components to test compatibility
        chainrings = await repository.get_components_by_category("chainring")
        cassettes = await repository.get_components_by_category("cassette")
        
        if chainrings and cassettes:
            chainring = chainrings[0]
            cassette = cassettes[0]
            
            is_compatible, confidence, source = await repository.check_compatibility(
                chainring['id'], cassette['id']
            )
            
            print(f"  Compatibility between {chainring['name']} and {cassette['name']}:")
            print(f"    Compatible: {is_compatible}")
            print(f"    Confidence: {confidence}")
            print(f"    Source: {source}")
        
        # Test getting compatible components
        if chainrings:
            chainring = chainrings[0]
            compatible = await repository.get_compatible_components(
                chainring['id'], 
                target_category="cassette"
            )
            print(f"  Found {len(compatible)} cassettes compatible with {chainring['name']}")
        
        # Test utility functions
        print("🔧 Testing utility functions...")
        manufacturers = await repository.get_manufacturers()
        categories = await repository.get_categories()
        
        print(f"  Manufacturers: {', '.join(manufacturers)}")
        print(f"  Categories: {', '.join(categories)}")
        
        print("✅ All database operations completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if 'repository' in locals():
            await repository.db.close()


async def main():
    """Main test function."""
    
    print("🚀 Starting database tests...\n")
    
    # Test database operations
    success = await test_database_operations()
    
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n💥 Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())