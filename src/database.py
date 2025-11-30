"""Database utilities and schema management for the Discount Scraper System."""

import sqlite3
import threading
from contextlib import contextmanager
from typing import Optional, Generator
from pathlib import Path
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


# Register adapters and converters for Decimal type
def adapt_decimal(value):
    """Adapt Decimal to string for SQLite storage."""
    return str(value)


def convert_decimal(value):
    """Convert string from SQLite to Decimal."""
    return Decimal(value.decode('utf-8'))


# Register the adapter and converter
sqlite3.register_adapter(Decimal, adapt_decimal)
sqlite3.register_converter("DECIMAL", convert_decimal)


class DatabaseError(Exception):
    """Raised when database operations fail."""
    pass


class DatabaseConnectionPool:
    """
    Simple connection pool for SQLite database.
    
    SQLite has limited concurrency support, so we use a thread-local
    connection pattern to ensure each thread has its own connection.
    """
    
    def __init__(self, database_path: str, max_connections: int = 5):
        """
        Initialize the connection pool.
        
        Args:
            database_path: Path to the SQLite database file
            max_connections: Maximum number of connections (for future use)
        """
        self.database_path = database_path
        self.max_connections = max_connections
        self._local = threading.local()
        self._lock = threading.Lock()
        
        # Ensure the database directory exists
        db_path = Path(database_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
    
    def get_connection(self) -> sqlite3.Connection:
        """
        Get a database connection for the current thread.
        
        Returns:
            SQLite connection object
            
        Raises:
            DatabaseError: If connection cannot be established
        """
        if not hasattr(self._local, 'connection') or self._local.connection is None:
            try:
                self._local.connection = sqlite3.connect(
                    self.database_path,
                    check_same_thread=False,
                    timeout=30.0,
                    detect_types=sqlite3.PARSE_DECLTYPES
                )
                # Enable foreign key constraints
                self._local.connection.execute("PRAGMA foreign_keys = ON")
                # Use WAL mode for better concurrency
                self._local.connection.execute("PRAGMA journal_mode = WAL")
                # Return rows as sqlite3.Row objects for dict-like access
                self._local.connection.row_factory = sqlite3.Row
                
                logger.debug(f"Created new database connection for thread {threading.current_thread().name}")
            except sqlite3.Error as e:
                raise DatabaseError(f"Failed to connect to database: {e}")
        
        return self._local.connection
    
    @contextmanager
    def get_cursor(self) -> Generator[sqlite3.Cursor, None, None]:
        """
        Context manager for getting a database cursor.
        
        Yields:
            SQLite cursor object
            
        Raises:
            DatabaseError: If cursor cannot be created
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            raise DatabaseError(f"Database operation failed: {e}")
        finally:
            cursor.close()
    
    def close_connection(self) -> None:
        """Close the connection for the current thread."""
        if hasattr(self._local, 'connection') and self._local.connection is not None:
            self._local.connection.close()
            self._local.connection = None
            logger.debug(f"Closed database connection for thread {threading.current_thread().name}")
    
    def close_all(self) -> None:
        """Close all connections in the pool."""
        self.close_connection()


class DatabaseSchema:
    """Manages database schema creation and migrations."""
    
    # SQL schema definitions
    SCHEMA_SQL = """
    -- Discount Offers Table
    CREATE TABLE IF NOT EXISTS discount_offers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_name VARCHAR(100) NOT NULL,
        product_name VARCHAR(500) NOT NULL,
        original_price DECIMAL(10, 2),
        discount_price DECIMAL(10, 2) NOT NULL,
        discount_percentage DECIMAL(5, 2),
        expiration_date DATE,
        store_location VARCHAR(500),
        store_latitude DECIMAL(10, 8),
        store_longitude DECIMAL(11, 8),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(store_name, product_name, store_location)
    );
    
    -- Subscribers Table
    CREATE TABLE IF NOT EXISTS subscribers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email VARCHAR(255) UNIQUE NOT NULL,
        status VARCHAR(20) DEFAULT 'pending',
        confirmation_token VARCHAR(100),
        subscribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        confirmed_at TIMESTAMP,
        unsubscribed_at TIMESTAMP
    );
    
    -- Email Delivery Log Table
    CREATE TABLE IF NOT EXISTS email_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subscriber_id INTEGER,
        sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(20),
        error_message TEXT,
        retry_count INTEGER DEFAULT 0,
        FOREIGN KEY (subscriber_id) REFERENCES subscribers(id)
    );
    
    -- Scraping Activity Log Table
    CREATE TABLE IF NOT EXISTS scraping_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        store_name VARCHAR(100),
        started_at TIMESTAMP,
        completed_at TIMESTAMP,
        offers_count INTEGER,
        status VARCHAR(20),
        error_message TEXT
    );
    
    -- Indexes for performance
    CREATE INDEX IF NOT EXISTS idx_offers_store ON discount_offers(store_name);
    CREATE INDEX IF NOT EXISTS idx_offers_expiration ON discount_offers(expiration_date);
    CREATE INDEX IF NOT EXISTS idx_offers_location ON discount_offers(store_latitude, store_longitude);
    CREATE INDEX IF NOT EXISTS idx_subscribers_email ON subscribers(email);
    CREATE INDEX IF NOT EXISTS idx_subscribers_status ON subscribers(status);
    CREATE INDEX IF NOT EXISTS idx_email_logs_subscriber ON email_logs(subscriber_id);
    CREATE INDEX IF NOT EXISTS idx_scraping_logs_store ON scraping_logs(store_name);
    """
    
    @staticmethod
    def create_schema(pool: DatabaseConnectionPool) -> None:
        """
        Create the database schema if it doesn't exist.
        
        Args:
            pool: Database connection pool
            
        Raises:
            DatabaseError: If schema creation fails
        """
        try:
            with pool.get_cursor() as cursor:
                # Execute each statement separately
                statements = DatabaseSchema.SCHEMA_SQL.split(';')
                for statement in statements:
                    statement = statement.strip()
                    if statement:
                        cursor.execute(statement)
                
                logger.info("Database schema created successfully")
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to create database schema: {e}")
    
    @staticmethod
    def verify_schema(pool: DatabaseConnectionPool) -> bool:
        """
        Verify that all required tables exist.
        
        Args:
            pool: Database connection pool
            
        Returns:
            True if all tables exist, False otherwise
        """
        required_tables = [
            'discount_offers',
            'subscribers',
            'email_logs',
            'scraping_logs'
        ]
        
        try:
            with pool.get_cursor() as cursor:
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
                existing_tables = {row['name'] for row in cursor.fetchall()}
                
                missing_tables = set(required_tables) - existing_tables
                if missing_tables:
                    logger.warning(f"Missing tables: {missing_tables}")
                    return False
                
                logger.info("Database schema verification passed")
                return True
        except sqlite3.Error as e:
            logger.error(f"Schema verification failed: {e}")
            return False
    
    @staticmethod
    def drop_all_tables(pool: DatabaseConnectionPool) -> None:
        """
        Drop all tables (useful for testing).
        
        Args:
            pool: Database connection pool
            
        Raises:
            DatabaseError: If dropping tables fails
        """
        tables = ['email_logs', 'scraping_logs', 'discount_offers', 'subscribers']
        
        try:
            with pool.get_cursor() as cursor:
                for table in tables:
                    cursor.execute(f"DROP TABLE IF EXISTS {table}")
                
                logger.info("All tables dropped successfully")
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to drop tables: {e}")


def initialize_database(database_path: str) -> DatabaseConnectionPool:
    """
    Initialize the database with schema and return a connection pool.
    
    Args:
        database_path: Path to the SQLite database file
        
    Returns:
        Initialized database connection pool
        
    Raises:
        DatabaseError: If initialization fails
    """
    pool = DatabaseConnectionPool(database_path)
    
    # Create schema if it doesn't exist
    DatabaseSchema.create_schema(pool)
    
    # Verify schema was created correctly
    if not DatabaseSchema.verify_schema(pool):
        raise DatabaseError("Database schema verification failed after creation")
    
    logger.info(f"Database initialized successfully at {database_path}")
    return pool
