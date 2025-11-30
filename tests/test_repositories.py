"""Tests for repository layer."""

import pytest
import tempfile
import os
from datetime import date, datetime
from decimal import Decimal

from src.database import initialize_database, DatabaseError
from src.repositories import OfferRepository, SubscriberRepository
from src.models import DiscountOffer, Subscriber, Location


@pytest.fixture
def db_pool():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_repos.db")
        pool = initialize_database(db_path)
        yield pool
        pool.close_all()


@pytest.fixture
def offer_repo(db_pool):
    """Create an OfferRepository instance."""
    return OfferRepository(db_pool)


@pytest.fixture
def subscriber_repo(db_pool):
    """Create a SubscriberRepository instance."""
    return SubscriberRepository(db_pool)


class TestOfferRepository:
    """Tests for OfferRepository."""
    
    def test_save_new_offer(self, offer_repo):
        """Test saving a new offer."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("299.99"),
            original_price=Decimal("399.99"),
            discount_percentage=Decimal("25.00"),
            expiration_date=date(2030, 12, 31),
            store_location="123 Main St",
            store_latitude=Decimal("37.7749"),
            store_longitude=Decimal("-122.4194")
        )
        
        # Should not raise an error
        offer_repo.save_offer(offer)
        
        # Verify it was saved
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1
        assert offers[0].product_name == "Gaming Console"
    
    def test_save_offer_upsert_updates_existing(self, offer_repo):
        """Test that saving a duplicate offer updates the existing one."""
        # Save initial offer
        offer1 = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("299.99"),
            store_location="123 Main St"
        )
        offer_repo.save_offer(offer1)
        
        # Save duplicate with different price
        offer2 = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("249.99"),
            store_location="123 Main St"
        )
        offer_repo.save_offer(offer2)
        
        # Should only have one offer with updated price
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1
        assert offers[0].discount_price == Decimal("249.99")
    
    def test_save_offer_different_locations_creates_separate_records(self, offer_repo):
        """Test that same product at different locations creates separate records."""
        offer1 = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("299.99"),
            store_location="Location A"
        )
        offer_repo.save_offer(offer1)
        
        offer2 = DiscountOffer(
            store_name="Target",
            product_name="Gaming Console",
            discount_price=Decimal("299.99"),
            store_location="Location B"
        )
        offer_repo.save_offer(offer2)
        
        # Should have two separate offers
        offers = offer_repo.get_active_offers()
        assert len(offers) == 2
    
    def test_get_active_offers_excludes_expired(self, offer_repo):
        """Test that get_active_offers excludes expired offers."""
        # Save expired offer
        expired_offer = DiscountOffer(
            store_name="Target",
            product_name="Expired Product",
            discount_price=Decimal("10.00"),
            expiration_date=date(2020, 1, 1)
        )
        offer_repo.save_offer(expired_offer)
        
        # Save active offer
        active_offer = DiscountOffer(
            store_name="Walmart",
            product_name="Active Product",
            discount_price=Decimal("15.00"),
            expiration_date=date(2030, 12, 31)
        )
        offer_repo.save_offer(active_offer)
        
        # Should only return active offer
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1
        assert offers[0].product_name == "Active Product"
    
    def test_get_active_offers_includes_no_expiration(self, offer_repo):
        """Test that offers without expiration dates are included."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="No Expiration Product",
            discount_price=Decimal("10.00")
        )
        offer_repo.save_offer(offer)
        
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1
        assert offers[0].product_name == "No Expiration Product"
    
    def test_get_active_offers_with_location_filter(self, offer_repo):
        """Test filtering offers by location distance."""
        # San Francisco location
        user_location = Location(
            latitude=Decimal("37.7749"),
            longitude=Decimal("-122.4194")
        )
        
        # Nearby offer (same location)
        nearby_offer = DiscountOffer(
            store_name="Target",
            product_name="Nearby Product",
            discount_price=Decimal("10.00"),
            store_latitude=Decimal("37.7749"),
            store_longitude=Decimal("-122.4194")
        )
        offer_repo.save_offer(nearby_offer)
        
        # Far offer (Los Angeles, ~559km away)
        far_offer = DiscountOffer(
            store_name="Walmart",
            product_name="Far Product",
            discount_price=Decimal("15.00"),
            store_latitude=Decimal("34.0522"),
            store_longitude=Decimal("-118.2437")
        )
        offer_repo.save_offer(far_offer)
        
        # Filter within 50km
        offers = offer_repo.get_active_offers(location=user_location, max_distance_km=50)
        assert len(offers) == 1
        assert offers[0].product_name == "Nearby Product"
    
    def test_get_active_offers_without_location_returns_all(self, offer_repo):
        """Test that not providing location returns all offers."""
        offer1 = DiscountOffer(
            store_name="Target",
            product_name="Product 1",
            discount_price=Decimal("10.00"),
            store_latitude=Decimal("37.7749"),
            store_longitude=Decimal("-122.4194")
        )
        offer_repo.save_offer(offer1)
        
        offer2 = DiscountOffer(
            store_name="Walmart",
            product_name="Product 2",
            discount_price=Decimal("15.00"),
            store_latitude=Decimal("34.0522"),
            store_longitude=Decimal("-118.2437")
        )
        offer_repo.save_offer(offer2)
        
        # No location filter
        offers = offer_repo.get_active_offers()
        assert len(offers) == 2
    
    def test_get_active_offers_excludes_offers_without_coordinates_when_filtering(self, offer_repo):
        """Test that offers without coordinates are excluded when location filtering is active."""
        user_location = Location(
            latitude=Decimal("37.7749"),
            longitude=Decimal("-122.4194")
        )
        
        # Offer with coordinates
        offer_with_coords = DiscountOffer(
            store_name="Target",
            product_name="Product With Coords",
            discount_price=Decimal("10.00"),
            store_latitude=Decimal("37.7749"),
            store_longitude=Decimal("-122.4194")
        )
        offer_repo.save_offer(offer_with_coords)
        
        # Offer without coordinates
        offer_without_coords = DiscountOffer(
            store_name="Walmart",
            product_name="Product Without Coords",
            discount_price=Decimal("15.00")
        )
        offer_repo.save_offer(offer_without_coords)
        
        # With location filter, should only get offer with coordinates
        offers = offer_repo.get_active_offers(location=user_location, max_distance_km=50)
        assert len(offers) == 1
        assert offers[0].product_name == "Product With Coords"
    
    def test_delete_expired_offers(self, offer_repo):
        """Test deleting expired offers."""
        # Save expired offer
        expired_offer = DiscountOffer(
            store_name="Target",
            product_name="Expired Product",
            discount_price=Decimal("10.00"),
            expiration_date=date(2020, 1, 1)
        )
        offer_repo.save_offer(expired_offer)
        
        # Save active offer
        active_offer = DiscountOffer(
            store_name="Walmart",
            product_name="Active Product",
            discount_price=Decimal("15.00"),
            expiration_date=date(2030, 12, 31)
        )
        offer_repo.save_offer(active_offer)
        
        # Delete expired offers
        deleted_count = offer_repo.delete_expired_offers()
        assert deleted_count == 1
        
        # Verify only active offer remains
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1
        assert offers[0].product_name == "Active Product"
    
    def test_delete_expired_offers_preserves_no_expiration(self, offer_repo):
        """Test that offers without expiration dates are not deleted."""
        # Save offer without expiration
        no_exp_offer = DiscountOffer(
            store_name="Target",
            product_name="No Expiration Product",
            discount_price=Decimal("10.00")
        )
        offer_repo.save_offer(no_exp_offer)
        
        # Delete expired offers
        deleted_count = offer_repo.delete_expired_offers()
        assert deleted_count == 0
        
        # Verify offer still exists
        offers = offer_repo.get_active_offers()
        assert len(offers) == 1


class TestSubscriberRepository:
    """Tests for SubscriberRepository."""
    
    def test_create_subscriber(self, subscriber_repo):
        """Test creating a new subscriber."""
        subscriber = subscriber_repo.create("test@example.com", "token123")
        
        assert subscriber.email == "test@example.com"
        assert subscriber.status == "pending"
        assert subscriber.confirmation_token == "token123"
        assert subscriber.id is not None
    
    def test_create_duplicate_subscriber_raises_error(self, subscriber_repo):
        """Test that creating a duplicate subscriber raises an error."""
        subscriber_repo.create("test@example.com", "token123")
        
        with pytest.raises(DatabaseError, match="already exists"):
            subscriber_repo.create("test@example.com", "token456")
    
    def test_confirm_subscriber(self, subscriber_repo):
        """Test confirming a subscriber."""
        subscriber = subscriber_repo.create("test@example.com", "token123")
        
        # Confirm the subscriber
        result = subscriber_repo.confirm("token123")
        assert result is True
        
        # Verify status changed to active
        active_subscribers = subscriber_repo.get_active()
        assert len(active_subscribers) == 1
        assert active_subscribers[0].email == "test@example.com"
        assert active_subscribers[0].status == "active"
    
    def test_confirm_with_invalid_token(self, subscriber_repo):
        """Test confirming with an invalid token."""
        subscriber_repo.create("test@example.com", "token123")
        
        result = subscriber_repo.confirm("invalid_token")
        assert result is False
    
    def test_confirm_already_confirmed_subscriber(self, subscriber_repo):
        """Test that confirming an already active subscriber returns False."""
        subscriber_repo.create("test@example.com", "token123")
        subscriber_repo.confirm("token123")
        
        # Try to confirm again
        result = subscriber_repo.confirm("token123")
        assert result is False
    
    def test_get_active_subscribers(self, subscriber_repo):
        """Test retrieving active subscribers."""
        # Create and confirm one subscriber
        subscriber_repo.create("active@example.com", "token1")
        subscriber_repo.confirm("token1")
        
        # Create pending subscriber
        subscriber_repo.create("pending@example.com", "token2")
        
        # Get active subscribers
        active = subscriber_repo.get_active()
        assert len(active) == 1
        assert active[0].email == "active@example.com"
    
    def test_get_active_subscribers_empty(self, subscriber_repo):
        """Test getting active subscribers when none exist."""
        active = subscriber_repo.get_active()
        assert len(active) == 0
    
    def test_unsubscribe_subscriber(self, subscriber_repo):
        """Test unsubscribing a subscriber."""
        # Create and confirm subscriber
        subscriber_repo.create("test@example.com", "token123")
        subscriber_repo.confirm("token123")
        
        # Unsubscribe
        result = subscriber_repo.unsubscribe("test@example.com")
        assert result is True
        
        # Verify no longer active
        active = subscriber_repo.get_active()
        assert len(active) == 0
    
    def test_unsubscribe_nonexistent_email(self, subscriber_repo):
        """Test unsubscribing with a non-existent email."""
        result = subscriber_repo.unsubscribe("nonexistent@example.com")
        assert result is False
    
    def test_unsubscribe_already_inactive(self, subscriber_repo):
        """Test unsubscribing an already inactive subscriber."""
        subscriber_repo.create("test@example.com", "token123")
        subscriber_repo.confirm("token123")
        subscriber_repo.unsubscribe("test@example.com")
        
        # Try to unsubscribe again
        result = subscriber_repo.unsubscribe("test@example.com")
        assert result is False
    
    def test_email_exists_true(self, subscriber_repo):
        """Test checking if an email exists."""
        subscriber_repo.create("test@example.com", "token123")
        
        assert subscriber_repo.email_exists("test@example.com") is True
    
    def test_email_exists_false(self, subscriber_repo):
        """Test checking if a non-existent email exists."""
        assert subscriber_repo.email_exists("nonexistent@example.com") is False
    
    def test_email_exists_after_unsubscribe(self, subscriber_repo):
        """Test that email_exists returns True even after unsubscribe."""
        subscriber_repo.create("test@example.com", "token123")
        subscriber_repo.confirm("token123")
        subscriber_repo.unsubscribe("test@example.com")
        
        # Email still exists in database, just inactive
        assert subscriber_repo.email_exists("test@example.com") is True
