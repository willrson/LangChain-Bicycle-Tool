"""Base database interface for component and compatibility data."""

import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from contextlib import asynccontextmanager
import aiofiles
import json

try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False

from ..config import DatabaseConfig


class DatabaseConnection:
    """PostgreSQL database connection manager."""
    
    def __init__(self, db_config: DatabaseConfig):
        self.db_config = db_config
        self._pool: Optional[asyncpg.Pool] = None
    
    async def connect(self):
        """Establish PostgreSQL database connection."""
        if not ASYNCPG_AVAILABLE:
            raise ImportError("asyncpg is required for PostgreSQL connections")
        
        if not self.db_config.connection_url:
            raise ValueError("PostgreSQL connection parameters are incomplete")
        
        # Create connection pool for PostgreSQL
        self._pool = await asyncpg.create_pool(
            self.db_config.async_connection_url,
            min_size=self.db_config.min_pool_size,
            max_size=self.db_config.max_pool_size
        )
    
    async def close(self):
        """Close database connection."""
        if self._pool:
            await self._pool.close()
            self._pool = None
    
    async def execute(self, query: str, params: Tuple = ()) -> str:
        """Execute a PostgreSQL query."""
        if not self._pool:
            await self.connect()
        
        async with self._pool.acquire() as connection:
            # Convert ? placeholders to PostgreSQL $1, $2, etc.
            pg_query = self._convert_query_placeholders(query)
            return await connection.execute(pg_query, *params)
    
    def _convert_query_placeholders(self, query: str) -> str:
        """Convert ? placeholders to PostgreSQL $1, $2, etc."""
        parts = query.split('?')
        if len(parts) == 1:
            return query
        
        result = parts[0]
        for i, part in enumerate(parts[1:], 1):
            result += f"${i}" + part
        
        return result
    
    async def fetchall(self, query: str, params: Tuple = ()) -> List[Dict[str, Any]]:
        """Execute query and fetch all results."""
        if not self._pool:
            await self.connect()
        
        async with self._pool.acquire() as connection:
            pg_query = self._convert_query_placeholders(query)
            rows = await connection.fetch(pg_query, *params)
            return [dict(row) for row in rows]
    
    async def fetchone(self, query: str, params: Tuple = ()) -> Optional[Dict[str, Any]]:
        """Execute query and fetch one result."""
        if not self._pool:
            await self.connect()
        
        async with self._pool.acquire() as connection:
            pg_query = self._convert_query_placeholders(query)
            row = await connection.fetchrow(pg_query, *params)
            return dict(row) if row else None
    
    async def commit(self):
        """Commit current transaction (PostgreSQL auto-commits by default)."""
        # PostgreSQL with asyncpg auto-commits by default
        pass


class BaseRepository(ABC):
    """Base repository class for database operations."""
    
    def __init__(self, db_config: DatabaseConfig):
        self.db_config = db_config
        self.db = DatabaseConnection(db_config)
    
    @abstractmethod
    async def create_tables(self):
        """Create necessary database tables."""
        pass
    
    async def initialize(self):
        """Initialize the repository."""
        if self.db_config.create_tables:
            await self.create_tables()
    
    def _get_create_table_sql(self, table_name: str, columns: str) -> str:
        """Get PostgreSQL CREATE TABLE SQL."""
        sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns})"
        # Replace generic types with PostgreSQL equivalents
        sql = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        sql = sql.replace("REAL", "DECIMAL")
        sql = sql.replace("TIMESTAMP DEFAULT CURRENT_TIMESTAMP", "TIMESTAMP DEFAULT NOW()")
        return sql


class ComponentRepository(BaseRepository):
    """Repository for bike component data."""
    
    async def create_tables(self):
        """Create component-related tables."""
        
        # Components table
        components_sql = self._get_create_table_sql("components", """
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            manufacturer TEXT NOT NULL,
            category TEXT NOT NULL,
            specifications TEXT,
            weight REAL,
            price REAL,
            efficiency_rating REAL,
            power_rating REAL,
            compatibility_ids TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        """)
        await self.db.execute(components_sql)
        
        # Official compatibility table
        official_compat_sql = self._get_create_table_sql("official_compatibility", """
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
        """)
        await self.db.execute(official_compat_sql)
        
        # Undocumented compatibility table
        undoc_compat_sql = self._get_create_table_sql("undocumented_compatibility", """
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component_a_id TEXT NOT NULL,
            component_b_id TEXT NOT NULL,
            is_compatible BOOLEAN NOT NULL,
            confidence_score REAL NOT NULL,
            notes TEXT,
            reported_by TEXT,
            date_added TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (component_a_id) REFERENCES components (id),
            FOREIGN KEY (component_b_id) REFERENCES components (id),
            UNIQUE(component_a_id, component_b_id)
        """)
        await self.db.execute(undoc_compat_sql)
        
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
    
    async def get_component_by_id(self, component_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific component by ID."""
        query = "SELECT * FROM components WHERE id = ?"
        row = await self.db.fetchone(query, (component_id,))
        
        if row:
            component = dict(row)
            component["specifications"] = json.loads(component["specifications"] or "{}")
            component["compatibility_ids"] = json.loads(component["compatibility_ids"] or "[]")
            return component
        
        return None
    
    async def search_components(
        self, 
        category: Optional[str] = None,
        manufacturer: Optional[str] = None,
        max_price: Optional[float] = None,
        max_weight: Optional[float] = None,
        min_efficiency: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Search components with various filters.
        
        Args:
            category: Component category to filter by
            manufacturer: Manufacturer to filter by
            max_price: Maximum price filter
            max_weight: Maximum weight filter (in grams)
            min_efficiency: Minimum efficiency rating filter
        
        Returns:
            List of matching components
        """
        query_parts = ["SELECT * FROM components WHERE 1=1"]
        params = []
        
        if category:
            query_parts.append("AND category = ?")
            params.append(category)
        
        if manufacturer:
            query_parts.append("AND manufacturer = ?")
            params.append(manufacturer)
        
        if max_price is not None:
            query_parts.append("AND (price IS NULL OR price <= ?)")
            params.append(max_price)
        
        if max_weight is not None:
            query_parts.append("AND (weight IS NULL OR weight <= ?)")
            params.append(max_weight)
        
        if min_efficiency is not None:
            query_parts.append("AND (efficiency_rating IS NULL OR efficiency_rating >= ?)")
            params.append(min_efficiency)
        
        query_parts.append("ORDER BY name")
        query = " ".join(query_parts)
        
        rows = await self.db.fetchall(query, tuple(params))
        
        components = []
        for row in rows:
            component = dict(row)
            component["specifications"] = json.loads(component["specifications"] or "{}")
            component["compatibility_ids"] = json.loads(component["compatibility_ids"] or "[]")
            components.append(component)
        
        return components
    
    async def get_compatible_components(
        self, 
        component_id: str,
        target_category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get all components compatible with the given component.
        
        Args:
            component_id: ID of the component to find compatibility for
            target_category: Optional category filter for compatible components
        
        Returns:
            List of compatible components with compatibility info
        """
        # Query for officially compatible components
        official_query = """
            SELECT c.*, oc.is_compatible, 1.0 as confidence_score, 'official' as source
            FROM components c
            JOIN official_compatibility oc ON 
                (oc.component_a_id = ? AND oc.component_b_id = c.id) OR
                (oc.component_b_id = ? AND oc.component_a_id = c.id)
            WHERE oc.is_compatible = true
        """
        
        if target_category:
            official_query += " AND c.category = ?"
            params = (component_id, component_id, target_category)
        else:
            params = (component_id, component_id)
        
        official_results = await self.db.fetchall(official_query, params)
        
        # Query for undocumented compatible components
        undoc_query = """
            SELECT c.*, uc.is_compatible, uc.confidence_score, 'undocumented' as source
            FROM components c
            JOIN undocumented_compatibility uc ON 
                (uc.component_a_id = ? AND uc.component_b_id = c.id) OR
                (uc.component_b_id = ? AND uc.component_a_id = c.id)
            WHERE uc.is_compatible = true
        """
        
        if target_category:
            undoc_query += " AND c.category = ?"
            params = (component_id, component_id, target_category)
        else:
            params = (component_id, component_id)
        
        undoc_results = await self.db.fetchall(undoc_query, params)
        
        # Combine and process results
        all_results = []
        
        for row in official_results + undoc_results:
            component = dict(row)
            component["specifications"] = json.loads(component["specifications"] or "{}")
            component["compatibility_ids"] = json.loads(component["compatibility_ids"] or "[]")
            all_results.append(component)
        
        return all_results
    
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
    
    async def get_manufacturers(self) -> List[str]:
        """Get list of all manufacturers in the database."""
        query = "SELECT DISTINCT manufacturer FROM components ORDER BY manufacturer"
        rows = await self.db.fetchall(query)
        return [row["manufacturer"] for row in rows]
    
    async def get_categories(self) -> List[str]:
        """Get list of all component categories in the database."""
        query = "SELECT DISTINCT category FROM components ORDER BY category"
        rows = await self.db.fetchall(query)
        return [row["category"] for row in rows]
    
    async def validate_component_exists(self, component_id: str) -> bool:
        """Check if a component exists in the database."""
        query = "SELECT 1 FROM components WHERE id = ? LIMIT 1"
        result = await self.db.fetchone(query, (component_id,))
        return result is not None