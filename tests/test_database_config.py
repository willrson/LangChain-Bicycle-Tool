"""Test database configuration for both SQLite and PostgreSQL."""

import pytest
from bike_builder.config import BikeBuilderConfig, DatabaseConfig
from bike_builder.database.base import DatabaseConnection, ComponentRepository


def test_incomplete_postgresql_config():
    """Test PostgreSQL configuration with missing parameters."""
    config = DatabaseConfig(host="localhost")
    # Missing database, username, password
    
    assert config.connection_url is None
    assert config.async_connection_url is None


def test_postgresql_config():
    """Test PostgreSQL database configuration."""
    config = DatabaseConfig(
        host="localhost",
        port=5432,
        database="test_db",
        username="test_user",
        password="test_pass",
        ssl_mode="require"
    )
    
    assert config.host == "localhost"
    assert config.database == "test_db"
    
    # Test URL generation
    expected_url = "postgresql://test_user:test_pass@localhost:5432/test_db?sslmode=require"
    assert config.connection_url == expected_url
    
    expected_async_url = "postgresql://test_user:test_pass@localhost:5432/test_db?sslmode=require"
    assert config.async_connection_url == expected_async_url


def test_config_validation():
    """Test configuration validation."""
    # Create config without loading from .env to test validation
    config = BikeBuilderConfig()
    # Clear any loaded values to test validation
    config.database.host = None
    config.database.database = None
    config.database.username = None
    config.database.password = None
    config.llm.api_key = "test_key"
    
    errors = config.validate_configuration()
    db_errors = [e for e in errors if "PostgreSQL" in e]
    assert len(db_errors) > 0
    assert any("host" in e for e in db_errors)
    assert any("database" in e for e in db_errors)
    assert any("username" in e for e in db_errors)
    assert any("password" in e for e in db_errors)
    
    # Valid PostgreSQL config
    valid_config = BikeBuilderConfig()
    valid_config.llm.api_key = "test_key"
    valid_config.database.host = "localhost"
    valid_config.database.database = "test_db"
    valid_config.database.username = "test_user"
    valid_config.database.password = "test_pass"
    
    errors = valid_config.validate_configuration()
    db_errors = [e for e in errors if "PostgreSQL" in e]
    assert len(db_errors) == 0


def test_database_connection_initialization():
    """Test database connection initialization."""
    # PostgreSQL connection (without actually connecting)
    config = DatabaseConfig(
        host="localhost",
        database="test",
        username="user",
        password="pass"
    )
    conn = DatabaseConnection(config)
    assert conn.db_config.host == "localhost"
    assert conn.db_config.database == "test"


def test_query_placeholder_conversion():
    """Test query placeholder conversion to PostgreSQL format."""
    config = DatabaseConfig()
    conn = DatabaseConnection(config)
    
    # Test simple query
    query = "SELECT * FROM users WHERE id = ?"
    pg_query = conn._convert_query_placeholders(query)
    assert pg_query == "SELECT * FROM users WHERE id = $1"
    
    # Test multiple placeholders
    query = "INSERT INTO users (name, email, age) VALUES (?, ?, ?)"
    pg_query = conn._convert_query_placeholders(query)
    assert pg_query == "INSERT INTO users (name, email, age) VALUES ($1, $2, $3)"
    
    # Test query without placeholders
    query = "SELECT * FROM users"
    pg_query = conn._convert_query_placeholders(query)
    assert pg_query == "SELECT * FROM users"


def test_create_table_sql_generation():
    """Test PostgreSQL CREATE TABLE SQL generation."""
    config = DatabaseConfig()
    repo = ComponentRepository(config)
    
    sql = repo._get_create_table_sql("test_table", "id INTEGER PRIMARY KEY AUTOINCREMENT")
    assert "CREATE TABLE IF NOT EXISTS test_table" in sql
    assert "SERIAL PRIMARY KEY" in sql
    assert "INTEGER PRIMARY KEY AUTOINCREMENT" not in sql
    
    # Test REAL to DECIMAL conversion
    sql = repo._get_create_table_sql("test_table", "price REAL")
    assert "DECIMAL" in sql
    assert "REAL" not in sql
    
    # Test timestamp conversion
    sql = repo._get_create_table_sql("test_table", "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
    assert "TIMESTAMP DEFAULT NOW()" in sql
    assert "CURRENT_TIMESTAMP" not in sql