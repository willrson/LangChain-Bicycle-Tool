"""Base database interface for component and compatibility data."""

import sqlite3
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from contextlib import asynccontextmanager
import aiofiles
import json

from ..config import DatabaseConfig


class DatabaseConnection:
    """Async SQLite database connection manager."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._connection: Optional[sqlite3.Connection] = None
    
    async def connect(self):
        """Establish database connection."""
        # SQLite doesn't have native async support, so we'll use thread pool
        loop = asyncio.get_event_loop()
        self._connection = await loop.run_in_executor(
            None, sqlite3.connect, self.db_path
        )
        self._connection.row_factory = sqlite3.Row
    
    async def close(self):
        """Close database connection."""
        if self._connection:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._connection.close)
            self._connection = None
    
    async def execute(self, query: str, params: Tuple = ()) -> sqlite3.Cursor:
        """Execute a query."""
        if not self._connection:
            await self.connect()
        
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._connection.execute, query, params
        )
    
    async def fetchall(self, query: str, params: Tuple = ()) -> List[sqlite3.Row]:
        """Execute query and fetch all results."""
        cursor = await self.execute(query, params)
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, cursor.fetchall)
    
    async def fetchone(self, query: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
        """Execute query and fetch one result."""
        cursor = await self.execute(query, params)
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, cursor.fetchone)
    
    async def commit(self):
        """Commit current transaction."""
        if self._connection:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._connection.commit)


class BaseRepository(ABC):
    """Base repository class for database operations."""
    
    def __init__(self, db_config: DatabaseConfig):
        self.db_config = db_config
        self.db = DatabaseConnection(db_config.sqlite_path)
    
    @abstractmethod
    async def create_tables(self):
        """Create necessary database tables."""
        pass
    
    async def initialize(self):
        """Initialize the repository."""
        if self.db_config.create_tables:
            await self.create_tables()


class ComponentRepository(BaseRepository):
    """Repository for bike component data."""
    
    async def create_tables(self):
        """Create component-related tables."""
        
        # Components table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS components (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                manufacturer TEXT NOT NULL,
                category TEXT NOT NULL,
                specifications TEXT,  -- JSON
                weight REAL,
                price REAL,
                efficiency_rating REAL,
                power_rating REAL,
                compatibility_ids TEXT,  -- JSON array
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Official compatibility table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS official_compatibility (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component_a_id TEXT NOT NULL,
                component_b_id TEXT NOT NULL,
                is_compatible BOOLEAN NOT NULL,
                notes TEXT,
                source TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (component_a_id) REFERENCES components (id),
                FOREIGN KEY (component_b_id) REFERENCES components (id),
                UNIQUE(component_a_id, component_b_id)
            )
        """)
        
        # Undocumented compatibility table
        await self.db.execute("""
            CREATE TABLE IF NOT EXISTS undocumented_compatibility (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component_a_id TEXT NOT NULL,
                component_b_id TEXT NOT NULL,
                is_compatible BOOLEAN NOT NULL,
                confidence_score REAL NOT NULL,
                notes TEXT,
                reported_by TEXT,  -- JSON array of sources
                date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (component_a_id) REFERENCES components (id),
                FOREIGN KEY (component_b_id) REFERENCES components (id),
                UNIQUE(component_a_id, component_b_id)
            )
        """)
        
        await self.db.commit()
    
    async def add_component(self, component_data: Dict[str, Any]) -> str:
        """Add a new component to the database."""
        query = """
            INSERT INTO components 
            (id, name, manufacturer, category, specifications, weight, price, 
             efficiency_rating, power_rating, compatibility_ids)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        params = (
            component_data["id"],
            component_data["name"],
            component_data["manufacturer"],
            component_data["category"],
            json.dumps(component_data.get("specifications", {})),
            component_data.get("weight"),
            component_data.get("price"),
            component_data.get("efficiency_rating"),
            component_data.get("power_rating"),
            json.dumps(component_data.get("compatibility_ids", []))
        )
        
        await self.db.execute(query, params)
        await self.db.commit()
        return component_data["id"]
    
    async def get_components_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all components in a specific category."""
        query = "SELECT * FROM components WHERE category = ?"
        rows = await self.db.fetchall(query, (category,))
        
        components = []
        for row in rows:
            component = dict(row)
            component["specifications"] = json.loads(component["specifications"] or "{}")
            component["compatibility_ids"] = json.loads(component["compatibility_ids"] or "[]")
            components.append(component)
        
        return components
    
    async def check_compatibility(
        self, 
        component_a_id: str, 
        component_b_id: str
    ) -> Tuple[Optional[bool], Optional[float], str]:
        """
        Check compatibility between two components.
        Returns: (is_compatible, confidence_score, source)
        """
        
        # Check official compatibility first
        official_query = """
            SELECT is_compatible, notes, source 
            FROM official_compatibility 
            WHERE (component_a_id = ? AND component_b_id = ?) 
               OR (component_a_id = ? AND component_b_id = ?)
        """
        
        official_result = await self.db.fetchone(
            official_query, 
            (component_a_id, component_b_id, component_b_id, component_a_id)
        )
        
        if official_result:
            return official_result["is_compatible"], 1.0, "official"
        
        # Check undocumented compatibility
        undoc_query = """
            SELECT is_compatible, confidence_score, notes 
            FROM undocumented_compatibility 
            WHERE (component_a_id = ? AND component_b_id = ?) 
               OR (component_a_id = ? AND component_b_id = ?)
        """
        
        undoc_result = await self.db.fetchone(
            undoc_query,
            (component_a_id, component_b_id, component_b_id, component_a_id)
        )
        
        if undoc_result:
            return (
                undoc_result["is_compatible"], 
                undoc_result["confidence_score"], 
                "undocumented"
            )
        
        # No compatibility data found
        return None, None, "unknown"