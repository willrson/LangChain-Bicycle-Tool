"""Database initialization script for setting up schema and sample data."""

import asyncio
import json
import sys
import os
from typing import List, Dict, Any

# Add the project root to the path so we can import bike_builder modules
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from bike_builder.database.base import ComponentRepository
from bike_builder.database.sample_data import (
    get_sample_components,
    get_sample_official_compatibility,
    get_sample_undocumented_compatibility
)
from bike_builder.config import BikeBuilderConfig


class DatabaseInitializer:
    """Handles database schema creation and sample data loading."""
    
    def __init__(self, config: BikeBuilderConfig):
        self.config = config
        self.repository = ComponentRepository(config.database)
    
    async def initialize_database(self, load_sample_data: bool = True) -> None:
        """
        Initialize the database with schema and optionally load sample data.
        
        Args:
            load_sample_data: Whether to load sample component and compatibility data
        """
        try:
            print("🔧 Initializing database schema...")
            await self.repository.initialize()
            print("✅ Database schema created successfully")
            
            if load_sample_data:
                await self.load_sample_data()
                print("✅ Sample data loaded successfully")
            
            print("🎉 Database initialization complete!")
            
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            raise
        finally:
            await self.repository.db.close()
    
    async def load_sample_data(self) -> None:
        """Load sample components and compatibility data."""
        
        # Load sample components
        print("📦 Loading sample components...")
        components = get_sample_components()
        
        for component in components:
            try:
                await self.repository.add_component(component)
                print(f"  ✓ Added {component['name']}")
            except Exception as e:
                print(f"  ⚠️  Failed to add {component['name']}: {e}")
        
        print(f"📦 Loaded {len(components)} components")
        
        # Load official compatibility data
        print("🔗 Loading official compatibility data...")
        official_compat = get_sample_official_compatibility()
        
        for compat in official_compat:
            try:
                await self._add_official_compatibility(compat)
            except Exception as e:
                print(f"  ⚠️  Failed to add official compatibility: {e}")
        
        print(f"🔗 Loaded {len(official_compat)} official compatibility records")
        
        # Load undocumented compatibility data
        print("🔍 Loading undocumented compatibility data...")
        undoc_compat = get_sample_undocumented_compatibility()
        
        for compat in undoc_compat:
            try:
                await self._add_undocumented_compatibility(compat)
            except Exception as e:
                print(f"  ⚠️  Failed to add undocumented compatibility: {e}")
        
        print(f"🔍 Loaded {len(undoc_compat)} undocumented compatibility records")
    
    async def _add_official_compatibility(self, compat_data: Dict[str, Any]) -> None:
        """Add official compatibility record to database."""
        query = """
            INSERT INTO official_compatibility 
            (component_a_id, component_b_id, is_compatible, notes, source)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (component_a_id, component_b_id) DO NOTHING
        """
        
        params = (
            compat_data["component_a_id"],
            compat_data["component_b_id"],
            compat_data["is_compatible"],
            compat_data.get("notes", ""),
            compat_data.get("source", "")
        )
        
        await self.repository.db.execute(query, params)
    
    async def _add_undocumented_compatibility(self, compat_data: Dict[str, Any]) -> None:
        """Add undocumented compatibility record to database."""
        query = """
            INSERT INTO undocumented_compatibility 
            (component_a_id, component_b_id, is_compatible, confidence_score, notes, reported_by)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT (component_a_id, component_b_id) DO NOTHING
        """
        
        reported_by_json = json.dumps(compat_data.get("reported_by", []))
        
        params = (
            compat_data["component_a_id"],
            compat_data["component_b_id"],
            compat_data["is_compatible"],
            compat_data["confidence_score"],
            compat_data.get("notes", ""),
            reported_by_json
        )
        
        await self.repository.db.execute(query, params)
    
    async def verify_database_setup(self) -> Dict[str, int]:
        """
        Verify that the database is properly set up by counting records.
        
        Returns:
            Dictionary with counts of each table
        """
        try:
            # Count components
            component_count_query = "SELECT COUNT(*) as count FROM components"
            component_result = await self.repository.db.fetchone(component_count_query)
            component_count = component_result["count"] if component_result else 0
            
            # Count official compatibility records
            official_compat_query = "SELECT COUNT(*) as count FROM official_compatibility"
            official_result = await self.repository.db.fetchone(official_compat_query)
            official_count = official_result["count"] if official_result else 0
            
            # Count undocumented compatibility records
            undoc_compat_query = "SELECT COUNT(*) as count FROM undocumented_compatibility"
            undoc_result = await self.repository.db.fetchone(undoc_compat_query)
            undoc_count = undoc_result["count"] if undoc_result else 0
            
            return {
                "components": component_count,
                "official_compatibility": official_count,
                "undocumented_compatibility": undoc_count
            }
            
        except Exception as e:
            print(f"❌ Database verification failed: {e}")
            return {}
        finally:
            await self.repository.db.close()
    
    async def reset_database(self) -> None:
        """Reset the database by dropping and recreating all tables."""
        try:
            print("🗑️  Resetting database...")
            
            # Drop tables in reverse order due to foreign key constraints
            drop_queries = [
                "DROP TABLE IF EXISTS undocumented_compatibility",
                "DROP TABLE IF EXISTS official_compatibility", 
                "DROP TABLE IF EXISTS components"
            ]
            
            for query in drop_queries:
                await self.repository.db.execute(query)
            
            print("✅ Database reset complete")
            
        except Exception as e:
            print(f"❌ Database reset failed: {e}")
            raise
        finally:
            await self.repository.db.close()


async def main():
    """Main function for running database initialization."""
    config = BikeBuilderConfig()
    
    # Validate configuration
    errors = config.validate_configuration()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return
    
    initializer = DatabaseInitializer(config)
    
    # Initialize database with sample data
    await initializer.initialize_database(load_sample_data=True)
    
    # Verify setup
    counts = await initializer.verify_database_setup()
    if counts:
        print("\n📊 Database verification:")
        print(f"  Components: {counts['components']}")
        print(f"  Official compatibility records: {counts['official_compatibility']}")
        print(f"  Undocumented compatibility records: {counts['undocumented_compatibility']}")


if __name__ == "__main__":
    asyncio.run(main())