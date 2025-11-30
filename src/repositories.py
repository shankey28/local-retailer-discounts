"""Repository layer for data access operations."""

import logging
from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional
import sqlite3

from src.database import DatabaseConnectionPool, DatabaseError
from src.models import DiscountOffer, Subscriber, Location

logger = logging.getLogger(__name__)


class OfferRepository:
    """Repository for managing discount offers in the database."""
    
    def __init__(self, pool: DatabaseConnectionPool):
        """
        Initialize the offer repository.
        
        Args:
            pool: Database connection pool
        """
        self.pool = pool
    
    def save_offer(self, offer: DiscountOffer) -> None:
        """
        Save or update a discount offer using UPSERT logic.
        
        If an offer with the same store_name, product_name, and store_location
        already exists, it will be updated. Otherwise, a new offer is created.
        
        Args:
            offer: DiscountOffer to save
            
        Raises:
            DatabaseError: If the save operation fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                # Use INSERT OR REPLACE for UPSERT behavior
                cursor.execute("""
                    INSERT INTO discount_offers 
                    (store_name, product_name, discount_price, original_price,
                     discount_percentage, expiration_date, store_location,
                     store_latitude, store_longitude, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(store_name, product_name, store_location)
                    DO UPDATE SET
                        discount_price = excluded.discount_price,
                        original_price = excluded.original_price,
                        discount_percentage = excluded.discount_percentage,
                        expiration_date = excluded.expiration_date,
                        store_latitude = excluded.store_latitude,
                        store_longitude = excluded.store_longitude,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    offer.store_name,
                    offer.product_name,
                    float(offer.discount_price) if offer.discount_price else None,
                    float(offer.original_price) if offer.original_price else None,
                    float(offer.discount_percentage) if offer.discount_percentage else None,
                    offer.expiration_date,
                    offer.store_location,
                    float(offer.store_latitude) if offer.store_latitude else None,
                    float(offer.store_longitude) if offer.store_longitude else None
                ))
                
                logger.debug(f"Saved offer: {offer.store_name} - {offer.product_name}")
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to save offer: {e}")
    
    def get_active_offers(
        self, 
        location: Optional[Location] = None, 
        max_distance_km: Optional[float] = None
    ) -> List[DiscountOffer]:
        """
        Retrieve active (non-expired) offers, optionally filtered by location.
        
        Args:
            location: User's location for distance filtering (optional)
            max_distance_km: Maximum distance in kilometers (optional)
            
        Returns:
            List of active DiscountOffer objects
            
        Raises:
            DatabaseError: If the query fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                # Get all non-expired offers
                cursor.execute("""
                    SELECT * FROM discount_offers
                    WHERE expiration_date IS NULL OR expiration_date >= ?
                    ORDER BY store_name, product_name
                """, (date.today(),))
                
                rows = cursor.fetchall()
            
            offers = []
            for row in rows:
                # Convert row to DiscountOffer
                offer = self._row_to_offer(row)
                
                # Apply location filtering if specified
                if location and max_distance_km and offer.store_latitude and offer.store_longitude:
                    distance = location.distance_to(offer.store_latitude, offer.store_longitude)
                    if distance <= max_distance_km:
                        offers.append(offer)
                elif not location or not max_distance_km:
                    # No location filtering, include all offers
                    offers.append(offer)
                # If location filtering is requested but offer has no coordinates, skip it
            
            logger.info(f"Retrieved {len(offers)} active offers")
            return offers
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to retrieve active offers: {e}")
    
    def delete_expired_offers(self) -> int:
        """
        Delete all expired offers from the database.
        
        Returns:
            Number of offers deleted
            
        Raises:
            DatabaseError: If the delete operation fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                cursor.execute("""
                    DELETE FROM discount_offers
                    WHERE expiration_date IS NOT NULL AND expiration_date < ?
                """, (date.today(),))
                
                deleted_count = cursor.rowcount
                
            logger.info(f"Deleted {deleted_count} expired offers")
            return deleted_count
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to delete expired offers: {e}")
    
    def _row_to_offer(self, row: sqlite3.Row) -> DiscountOffer:
        """
        Convert a database row to a DiscountOffer object.
        
        Args:
            row: Database row
            
        Returns:
            DiscountOffer object
        """
        # Handle date conversion
        exp_date = row['expiration_date']
        if isinstance(exp_date, str):
            exp_date = date.fromisoformat(exp_date)
        
        # Handle datetime conversion
        created_at = row['created_at']
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        
        updated_at = row['updated_at']
        if isinstance(updated_at, str):
            updated_at = datetime.fromisoformat(updated_at)
        
        return DiscountOffer(
            id=row['id'],
            store_name=row['store_name'],
            product_name=row['product_name'],
            discount_price=Decimal(str(row['discount_price'])) if row['discount_price'] else None,
            original_price=Decimal(str(row['original_price'])) if row['original_price'] else None,
            discount_percentage=Decimal(str(row['discount_percentage'])) if row['discount_percentage'] else None,
            expiration_date=exp_date,
            store_location=row['store_location'],
            store_latitude=Decimal(str(row['store_latitude'])) if row['store_latitude'] else None,
            store_longitude=Decimal(str(row['store_longitude'])) if row['store_longitude'] else None,
            created_at=created_at,
            updated_at=updated_at
        )


class SubscriberRepository:
    """Repository for managing subscribers in the database."""
    
    def __init__(self, pool: DatabaseConnectionPool):
        """
        Initialize the subscriber repository.
        
        Args:
            pool: Database connection pool
        """
        self.pool = pool
    
    def create(self, email: str, confirmation_token: str) -> Subscriber:
        """
        Create a new subscriber with pending status.
        
        Args:
            email: Subscriber's email address
            confirmation_token: Token for email confirmation
            
        Returns:
            Created Subscriber object
            
        Raises:
            DatabaseError: If the subscriber already exists or creation fails
        """
        try:
            conn = self.pool.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO subscribers (email, status, confirmation_token)
                VALUES (?, ?, ?)
            """, (email, 'pending', confirmation_token))
            
            subscriber_id = cursor.lastrowid
            
            # Retrieve the created subscriber
            cursor.execute("SELECT * FROM subscribers WHERE id = ?", (subscriber_id,))
            row = cursor.fetchone()
            
            conn.commit()
            cursor.close()
            
            subscriber = self._row_to_subscriber(row)
            logger.info(f"Created subscriber: {email}")
            return subscriber
            
        except sqlite3.IntegrityError as e:
            if conn:
                conn.rollback()
            raise DatabaseError(f"Subscriber with email {email} already exists")
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            raise DatabaseError(f"Failed to create subscriber: {e}")
    
    def confirm(self, token: str) -> bool:
        """
        Activate a subscriber using their confirmation token.
        
        Args:
            token: Confirmation token
            
        Returns:
            True if confirmation was successful, False if token not found
            
        Raises:
            DatabaseError: If the update operation fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE subscribers
                    SET status = 'active', confirmed_at = CURRENT_TIMESTAMP
                    WHERE confirmation_token = ? AND status = 'pending'
                """, (token,))
                
                rows_updated = cursor.rowcount
            
            if rows_updated > 0:
                logger.info(f"Confirmed subscriber with token: {token}")
                return True
            else:
                logger.warning(f"No pending subscriber found with token: {token}")
                return False
                
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to confirm subscriber: {e}")
    
    def get_active(self) -> List[Subscriber]:
        """
        Retrieve all active subscribers.
        
        Returns:
            List of active Subscriber objects
            
        Raises:
            DatabaseError: If the query fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM subscribers
                    WHERE status = 'active'
                    ORDER BY email
                """)
                
                rows = cursor.fetchall()
            
            subscribers = [self._row_to_subscriber(row) for row in rows]
            logger.info(f"Retrieved {len(subscribers)} active subscribers")
            return subscribers
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to retrieve active subscribers: {e}")
    
    def unsubscribe(self, email: str) -> bool:
        """
        Mark a subscriber as inactive (unsubscribed).
        
        Args:
            email: Subscriber's email address
            
        Returns:
            True if unsubscribe was successful, False if email not found
            
        Raises:
            DatabaseError: If the update operation fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                cursor.execute("""
                    UPDATE subscribers
                    SET status = 'inactive', unsubscribed_at = CURRENT_TIMESTAMP
                    WHERE email = ? AND status != 'inactive'
                """, (email,))
                
                rows_updated = cursor.rowcount
            
            if rows_updated > 0:
                logger.info(f"Unsubscribed: {email}")
                return True
            else:
                logger.warning(f"No active subscriber found with email: {email}")
                return False
                
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to unsubscribe: {e}")
    
    def email_exists(self, email: str) -> bool:
        """
        Check if an email address is already subscribed.
        
        Args:
            email: Email address to check
            
        Returns:
            True if email exists in the database, False otherwise
            
        Raises:
            DatabaseError: If the query fails
        """
        try:
            with self.pool.get_cursor() as cursor:
                cursor.execute("""
                    SELECT COUNT(*) as count FROM subscribers
                    WHERE email = ?
                """, (email,))
                
                row = cursor.fetchone()
                count = row['count']
            
            return count > 0
            
        except sqlite3.Error as e:
            raise DatabaseError(f"Failed to check if email exists: {e}")
    
    def _row_to_subscriber(self, row: sqlite3.Row) -> Subscriber:
        """
        Convert a database row to a Subscriber object.
        
        Args:
            row: Database row
            
        Returns:
            Subscriber object
        """
        # Handle datetime conversions
        subscribed_at = row['subscribed_at']
        if isinstance(subscribed_at, str):
            subscribed_at = datetime.fromisoformat(subscribed_at)
        
        confirmed_at = row['confirmed_at']
        if confirmed_at and isinstance(confirmed_at, str):
            confirmed_at = datetime.fromisoformat(confirmed_at)
        
        unsubscribed_at = row['unsubscribed_at']
        if unsubscribed_at and isinstance(unsubscribed_at, str):
            unsubscribed_at = datetime.fromisoformat(unsubscribed_at)
        
        return Subscriber(
            id=row['id'],
            email=row['email'],
            status=row['status'],
            confirmation_token=row['confirmation_token'],
            subscribed_at=subscribed_at,
            confirmed_at=confirmed_at,
            unsubscribed_at=unsubscribed_at
        )
