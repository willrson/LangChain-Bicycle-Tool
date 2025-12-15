#!/usr/bin/env python3
"""Database management CLI tool."""

import asyncio
import argparse
import sys
import os

# Add the project root to the path so we can import bike_builder modules
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from bike_builder.config import BikeBuilderConfig
from bike_builder.database.init_db import DatabaseInitializer
from bike_builder.database.base import ComponentRepository


async def init_database(load_sample_data: bool = True):
    """Initialize the database."""
    config = BikeBuilderConfig()
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    initializer = DatabaseInitializer(config)
    await initializer.initialize_database(load_sample_data=load_sample_data)
    return True


async def reset_database():
    """Reset the database."""
    config = BikeBuilderConfig()
    initializer = DatabaseInitializer(config)
    await initializer.reset_database()
    print("✅ Database reset complete")


async def verify_database():
    """Verify database setup."""
    config = BikeBuilderConfig()
    initializer = DatabaseInitializer(config)
    counts = await initializer.verify_database_setup()
    
    if counts:
        print("📊 Database status:")
        print(f"  Components: {counts['components']}")
        print(f"  Official compatibility records: {counts['official_compatibility']}")
        print(f"  Undocumented compatibility records: {counts['undocumented_compatibility']}")
        return True
    else:
        print("❌ Database verification failed")
        return False


async def list_components(category: str = None, manufacturer: str = None):
    """List components with optional filters."""
    config = BikeBuilderConfig()
    repository = ComponentRepository(config.database)
    
    try:
        if category or manufacturer:
            components = await repository.search_components(
                category=category,
                manufacturer=manufacturer
            )
        else:
            # Get all components
            components = await repository.search_components()
        
        if not components:
            print("No components found")
            return
        
        print(f"Found {len(components)} components:")
        print()
        
        for component in components:
            print(f"🔧 {component['name']}")
            print(f"   ID: {component['id']}")
            print(f"   Manufacturer: {component['manufacturer']}")
            print(f"   Category: {component['category']}")
            if component['weight']:
                print(f"   Weight: {component['weight']}g")
            if component['price']:
                print(f"   Price: ${component['price']}")
            print()
    
    finally:
        await repository.db.close()


async def check_compatibility(component_a: str, component_b: str):
    """Check compatibility between two components."""
    config = BikeBuilderConfig()
    repository = ComponentRepository(config.database)
    
    try:
        # Verify components exist
        comp_a = await repository.get_component_by_id(component_a)
        comp_b = await repository.get_component_by_id(component_b)
        
        if not comp_a:
            print(f"❌ Component '{component_a}' not found")
            return
        
        if not comp_b:
            print(f"❌ Component '{component_b}' not found")
            return
        
        # Check compatibility
        is_compatible, confidence, source = await repository.check_compatibility(
            component_a, component_b
        )
        
        print(f"🔗 Compatibility check:")
        print(f"   Component A: {comp_a['name']}")
        print(f"   Component B: {comp_b['name']}")
        print(f"   Compatible: {is_compatible}")
        print(f"   Confidence: {confidence}")
        print(f"   Source: {source}")
    
    finally:
        await repository.db.close()


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(description="Bike Builder Database Management")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Init command
    init_parser = subparsers.add_parser("init", help="Initialize database")
    init_parser.add_argument(
        "--no-sample-data", 
        action="store_true", 
        help="Skip loading sample data"
    )
    
    # Reset command
    subparsers.add_parser("reset", help="Reset database (drop all tables)")
    
    # Verify command
    subparsers.add_parser("verify", help="Verify database setup")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List components")
    list_parser.add_argument("--category", help="Filter by category")
    list_parser.add_argument("--manufacturer", help="Filter by manufacturer")
    
    # Compatibility command
    compat_parser = subparsers.add_parser("compatibility", help="Check component compatibility")
    compat_parser.add_argument("component_a", help="First component ID")
    compat_parser.add_argument("component_b", help="Second component ID")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Run the appropriate command
    if args.command == "init":
        load_sample_data = not args.no_sample_data
        success = asyncio.run(init_database(load_sample_data))
        if not success:
            sys.exit(1)
    
    elif args.command == "reset":
        asyncio.run(reset_database())
    
    elif args.command == "verify":
        success = asyncio.run(verify_database())
        if not success:
            sys.exit(1)
    
    elif args.command == "list":
        asyncio.run(list_components(args.category, args.manufacturer))
    
    elif args.command == "compatibility":
        asyncio.run(check_compatibility(args.component_a, args.component_b))


if __name__ == "__main__":
    main()