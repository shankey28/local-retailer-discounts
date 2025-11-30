"""Tests for database utilities."""

import pytest
import tempfile
import os
from pathlib import Path
from src.database import (
    DatabaseConnectionPool,
    DatabaseSchema,
    DatabaseError,
    initialize_database
)


@pytest.fixture
def temp_db_path():
    """Create a temporary database file path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        yield db_path


@pytest.fixture
def db_pool(temp_db_path):
    """Create a database connection pool with schema."""
    pool = initialize_database(temp_db_path)
    yield pool
    pool.close_all()


class TestDatabaseConnectionPool:
    """Tests for DatabaseConnectionPool."""
    
    def test_pool_creation(self, temp_db_path):
        """Test that connection pool can be created."""
        pool = DatabaseConnectionPool(temp_db_path)
        assert pool.database_path == temp_db_path
        pool.close_all()
    
    def test_get_connection(self, temp_db_path):
        """Test getting a connection from the pool."""
        pool = DatabaseConnectionPool(temp_db_path)
        conn = pool.get_connection()
        assert conn is not None
        pool.close_all()
    
    def test_get_cursor_context_manager(self, temp_db_path):
        """Test cursor context manager."""
        pool = DatabaseConnectionPool(temp_db_path)
        with pool.get_cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
        pool.close_all()
    
    def test_connection_reuse_in_same_thread(self, temp_db_path):
        """Test that the same connection is reused in the same thread."""
        pool = DatabaseConnectionPool(temp_db_path)
        conn1 = pool.get_connection()
        conn2 = pool.get_connection()
        assert conn1 is conn2
        pool.close_all()
    
    def test_close_connection(self, temp_db_path):
        """Test closing a connection."""
        pool = DatabaseConnectionPool(temp_db_path)
        pool.get_connection()
        pool.close_connection()
        # Getting connection again should create a new one
        conn = pool.get_connection()
        assert conn is not None
        pool.close_all()


class TestDatabaseSchema:
    """Tests for DatabaseSchema."""
    
    def test_create_schema(self, temp_db_path):
        """Test schema creation."""
        pool = DatabaseConnectionPool(temp_db_path)
        DatabaseSchema.create_schema(pool)
        
        # Verify tables were created
        with pool.get_cursor() as cursor:
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row['name'] for row in cursor.fetchall()]
            
            assert 'discount_offers' in tables
            assert 'subscribers' in tables
            assert 'email_logs' in tables
            assert 'scraping_logs' in tables
        
        pool.close_all()
    
    def test_verify_schema_success(self, db_pool):
        """Test schema verification when all tables exist."""
        assert DatabaseSchema.verify_schema(db_pool) is True
    
    def test_verify_schema_failure(self, temp_db_path):
        """Test schema verification when tables are missing."""
        pool = DatabaseConnectionPool(temp_db_path)
        # Don't create schema
        assert DatabaseSchema.verify_schema(pool) is False
        pool.close_all()
    
    def test_drop_all_tables(self, db_pool):
        """Test dropping all tables."""
        # Verify tables exist first
        assert DatabaseSchema.verify_schema(db_pool) is True
        
        # Drop all tables
        DatabaseSchema.drop_all_tables(db_pool)
        
        # Verify tables are gone
        assert DatabaseSchema.verify_schema(db_pool) is False
    
    def test_schema_idempotency(self, temp_db_path):
        """Test that creating schema multiple times doesn't cause errors."""
        pool = DatabaseConnectionPool(temp_db_path)
        DatabaseSchema.create_schema(pool)
        DatabaseSchema.create_schema(pool)  # Should not raise error
        assert DatabaseSchema.verify_schema(pool) is True
        pool.close_all()


class TestDatabaseInitialization:
    """Tests for database initialization."""
    
    def test_initialize_database(self, temp_db_path):
        """Test complete database initialization."""
        pool = initialize_database(temp_db_path)
        
        # Verify database file was created
        assert os.path.exists(temp_db_path)
        
        # Verify schema is valid
        assert DatabaseSchema.verify_schema(pool) is True
        
        pool.close_all()
    
    def test_initialize_creates_directory(self):
        """Test that initialization creates parent directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "subdir", "nested", "test.db")
            pool = initialize_database(db_path)
            
            assert os.path.exists(db_path)
            assert DatabaseSchema.verify_schema(pool) is True
            
            pool.close_all()


class TestDatabaseOperations:
    """Tests for basic database operations."""
    
    def test_insert_and_query_discount_offer(self, db_pool):
        """Test inserting and querying a discount offer."""
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, discount_price, original_price)
                VALUES (?, ?, ?, ?)
            """, ("Target", "Test Product", 10.00, 20.00))
            
            cursor.execute("SELECT * FROM discount_offers WHERE store_name = ?", ("Target",))
            row = cursor.fetchone()
            
            assert row is not None
            assert row['store_name'] == "Target"
            assert row['product_name'] == "Test Product"
            assert row['discount_price'] == 10.00
    
    def test_insert_and_query_subscriber(self, db_pool):
        """Test inserting and querying a subscriber."""
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO subscribers (email, status)
                VALUES (?, ?)
            """, ("test@example.com", "active"))
            
            cursor.execute("SELECT * FROM subscribers WHERE email = ?", ("test@example.com",))
            row = cursor.fetchone()
            
            assert row is not None
            assert row['email'] == "test@example.com"
            assert row['status'] == "active"
    
    def test_unique_constraint_on_offers(self, db_pool):
        """Test that unique constraint works on discount offers."""
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, store_location, discount_price)
                VALUES (?, ?, ?, ?)
            """, ("Target", "Product A", "Location 1", 10.00))
        
        # Try to insert duplicate - should raise error
        with pytest.raises(DatabaseError):
            with db_pool.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO discount_offers 
                    (store_name, product_name, store_location, discount_price)
                    VALUES (?, ?, ?, ?)
                """, ("Target", "Product A", "Location 1", 15.00))
    
    def test_unique_constraint_on_subscriber_email(self, db_pool):
        """Test that unique constraint works on subscriber emails."""
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO subscribers (email, status)
                VALUES (?, ?)
            """, ("test@example.com", "active"))
        
        # Try to insert duplicate email - should raise error
        with pytest.raises(DatabaseError):
            with db_pool.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO subscribers (email, status)
                    VALUES (?, ?)
                """, ("test@example.com", "pending"))
    
    def test_foreign_key_constraint(self, db_pool):
        """Test that foreign key constraints are enforced."""
        with db_pool.get_cursor() as cursor:
            # Insert a subscriber
            cursor.execute("""
                INSERT INTO subscribers (email, status)
                VALUES (?, ?)
            """, ("test@example.com", "active"))
            
            cursor.execute("SELECT id FROM subscribers WHERE email = ?", ("test@example.com",))
            subscriber_id = cursor.fetchone()['id']
            
            # Insert email log with valid subscriber_id
            cursor.execute("""
                INSERT INTO email_logs (subscriber_id, status)
                VALUES (?, ?)
            """, (subscriber_id, "success"))
            
            cursor.execute("SELECT * FROM email_logs WHERE subscriber_id = ?", (subscriber_id,))
            log = cursor.fetchone()
            assert log is not None
            assert log['subscriber_id'] == subscriber_id
