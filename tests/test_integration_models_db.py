"""Integration tests for models and database working together."""

import pytest
import tempfile
import os
from datetime import datetime, date
from decimal import Decimal
from src.models import DiscountOffer, Subscriber, Location
from src.database import initialize_database


@pytest.fixture
def db_pool():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_integration.db")
        pool = initialize_database(db_path)
        yield pool
        pool.close_all()


class TestModelsWithDatabase:
    """Integration tests for models with database operations."""
    
    def test_store_and_retrieve_discount_offer(self, db_pool):
        """Test storing a DiscountOffer model in the database and retrieving it."""
        # Create a discount offer
        offer = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("299.99"),
            original_price=Decimal("399.99"),
            discount_percentage=Decimal("25.00"),
            expiration_date=date(2024, 12, 31),
            store_location="123 Main St",
            store_latitude=Decimal("37.7749"),
            store_longitude=Decimal("-122.4194")
        )
        
        # Store in database
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, discount_price, original_price, 
                 discount_percentage, expiration_date, store_location, 
                 store_latitude, store_longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                offer.store_name, offer.product_name, float(offer.discount_price),
                float(offer.original_price), float(offer.discount_percentage), offer.expiration_date,
                offer.store_location, float(offer.store_latitude), float(offer.store_longitude)
            ))
            
            # Retrieve from database
            cursor.execute("SELECT * FROM discount_offers WHERE store_name = ?", ("Target",))
            row = cursor.fetchone()
        
        # Verify data matches
        assert row['store_name'] == offer.store_name
        assert row['product_name'] == offer.product_name
        assert Decimal(str(row['discount_price'])) == offer.discount_price
        assert Decimal(str(row['original_price'])) == offer.original_price
    
    def test_store_and_retrieve_subscriber(self, db_pool):
        """Test storing a Subscriber model in the database and retrieving it."""
        # Create a subscriber
        subscriber = Subscriber(
            email="test@example.com",
            status="active",
            confirmation_token="abc123"
        )
        
        # Store in database
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO subscribers (email, status, confirmation_token)
                VALUES (?, ?, ?)
            """, (subscriber.email, subscriber.status, subscriber.confirmation_token))
            
            # Retrieve from database
            cursor.execute("SELECT * FROM subscribers WHERE email = ?", (subscriber.email,))
            row = cursor.fetchone()
        
        # Verify data matches
        assert row['email'] == subscriber.email
        assert row['status'] == subscriber.status
        assert row['confirmation_token'] == subscriber.confirmation_token
        
        # Verify model method works
        retrieved_subscriber = Subscriber(
            email=row['email'],
            status=row['status'],
            confirmation_token=row['confirmation_token']
        )
        assert retrieved_subscriber.is_active() is True
    
    def test_location_based_filtering(self, db_pool):
        """Test filtering offers by location distance."""
        # San Francisco location
        user_location = Location(
            latitude=Decimal("37.7749"),
            longitude=Decimal("-122.4194")
        )
        
        # Insert offers at different locations
        offers = [
            ("Target", "Product A", Decimal("37.7749"), Decimal("-122.4194")),  # Same location
            ("Walmart", "Product B", Decimal("37.8044"), Decimal("-122.2712")),  # ~20km away
            ("HomeGoods", "Product C", Decimal("34.0522"), Decimal("-118.2437")),  # ~559km away (LA)
        ]
        
        with db_pool.get_cursor() as cursor:
            for store, product, lat, lon in offers:
                cursor.execute("""
                    INSERT INTO discount_offers 
                    (store_name, product_name, discount_price, store_latitude, store_longitude)
                    VALUES (?, ?, ?, ?, ?)
                """, (store, product, 10.00, float(lat), float(lon)))
            
            # Retrieve all offers
            cursor.execute("SELECT * FROM discount_offers")
            rows = cursor.fetchall()
        
        # Filter by distance (within 50km)
        nearby_offers = []
        for row in rows:
            if row['store_latitude'] and row['store_longitude']:
                distance = user_location.distance_to(
                    Decimal(str(row['store_latitude'])),
                    Decimal(str(row['store_longitude']))
                )
                if distance <= 50:
                    nearby_offers.append(row['store_name'])
        
        # Should include Target and Walmart, but not HomeGoods
        assert "Target" in nearby_offers
        assert "Walmart" in nearby_offers
        assert "HomeGoods" not in nearby_offers
    
    def test_offer_expiration_check(self, db_pool):
        """Test checking if offers are expired."""
        # Insert offers with different expiration dates
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, discount_price, expiration_date)
                VALUES (?, ?, ?, ?)
            """, ("Target", "Expired Product", 10.00, date(2020, 1, 1)))
            
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, discount_price, expiration_date)
                VALUES (?, ?, ?, ?)
            """, ("Walmart", "Valid Product", 15.00, date(2030, 12, 31)))
            
            # Retrieve offers
            cursor.execute("SELECT * FROM discount_offers")
            rows = cursor.fetchall()
        
        # Check expiration using model method
        for row in rows:
            # Handle date conversion - SQLite returns date objects directly
            exp_date = row['expiration_date']
            if isinstance(exp_date, str):
                exp_date = date.fromisoformat(exp_date)
            
            offer = DiscountOffer(
                store_name=row['store_name'],
                product_name=row['product_name'],
                discount_price=Decimal(str(row['discount_price'])),
                expiration_date=exp_date
            )
            
            if offer.product_name == "Expired Product":
                assert offer.is_expired() is True
            elif offer.product_name == "Valid Product":
                assert offer.is_expired() is False
    
    def test_discount_percentage_calculation(self, db_pool):
        """Test calculating discount percentage from stored offers."""
        with db_pool.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO discount_offers 
                (store_name, product_name, discount_price, original_price)
                VALUES (?, ?, ?, ?)
            """, ("Target", "Test Product", 75.00, 100.00))
            
            cursor.execute("SELECT * FROM discount_offers WHERE store_name = ?", ("Target",))
            row = cursor.fetchone()
        
        # Create model from database row
        offer = DiscountOffer(
            store_name=row['store_name'],
            product_name=row['product_name'],
            discount_price=Decimal(str(row['discount_price'])),
            original_price=Decimal(str(row['original_price']))
        )
        
        # Calculate discount percentage
        percentage = offer.calculate_discount_percentage()
        assert percentage == Decimal("25.00")
