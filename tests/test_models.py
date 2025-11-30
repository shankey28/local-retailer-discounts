"""Tests for data models."""

import pytest
from datetime import date, datetime
from decimal import Decimal
from src.models import DiscountOffer, Subscriber, Location, EmailReport


class TestDiscountOffer:
    """Tests for DiscountOffer model."""
    
    def test_is_expired_with_past_date(self):
        """Test that offers with past expiration dates are marked as expired."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Test Product",
            discount_price=Decimal("10.00"),
            expiration_date=date(2020, 1, 1)
        )
        assert offer.is_expired() is True
    
    def test_is_expired_with_future_date(self):
        """Test that offers with future expiration dates are not expired."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Test Product",
            discount_price=Decimal("10.00"),
            expiration_date=date(2030, 12, 31)
        )
        assert offer.is_expired() is False
    
    def test_is_expired_with_no_date(self):
        """Test that offers without expiration dates are not expired."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Test Product",
            discount_price=Decimal("10.00")
        )
        assert offer.is_expired() is False
    
    def test_calculate_discount_percentage(self):
        """Test discount percentage calculation."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Test Product",
            discount_price=Decimal("75.00"),
            original_price=Decimal("100.00")
        )
        percentage = offer.calculate_discount_percentage()
        assert percentage == Decimal("25.00")
    
    def test_calculate_discount_percentage_no_original(self):
        """Test that discount percentage returns None when original price is missing."""
        offer = DiscountOffer(
            store_name="Target",
            product_name="Test Product",
            discount_price=Decimal("75.00")
        )
        assert offer.calculate_discount_percentage() is None


class TestSubscriber:
    """Tests for Subscriber model."""
    
    def test_is_active_when_active(self):
        """Test that active subscribers return True for is_active."""
        subscriber = Subscriber(email="test@example.com", status="active")
        assert subscriber.is_active() is True
    
    def test_is_active_when_pending(self):
        """Test that pending subscribers return False for is_active."""
        subscriber = Subscriber(email="test@example.com", status="pending")
        assert subscriber.is_active() is False
    
    def test_is_active_when_inactive(self):
        """Test that inactive subscribers return False for is_active."""
        subscriber = Subscriber(email="test@example.com", status="inactive")
        assert subscriber.is_active() is False
    
    def test_generate_unsubscribe_link(self):
        """Test unsubscribe link generation."""
        subscriber = Subscriber(email="test@example.com")
        link = subscriber.generate_unsubscribe_link("http://localhost:5000")
        assert link == "http://localhost:5000/unsubscribe?email=test@example.com"


class TestLocation:
    """Tests for Location model."""
    
    def test_distance_to_same_location(self):
        """Test that distance to the same location is zero."""
        loc = Location(latitude=Decimal("37.7749"), longitude=Decimal("-122.4194"))
        distance = loc.distance_to(Decimal("37.7749"), Decimal("-122.4194"))
        assert distance < 0.01  # Should be very close to 0
    
    def test_distance_to_different_location(self):
        """Test distance calculation between two different locations."""
        # San Francisco
        loc1 = Location(latitude=Decimal("37.7749"), longitude=Decimal("-122.4194"))
        # Los Angeles (approximately 559 km away)
        distance = loc1.distance_to(Decimal("34.0522"), Decimal("-118.2437"))
        # Should be approximately 559 km
        assert 550 < distance < 570
    
    def test_distance_calculation_symmetry(self):
        """Test that distance calculation is symmetric."""
        loc1 = Location(latitude=Decimal("37.7749"), longitude=Decimal("-122.4194"))
        loc2 = Location(latitude=Decimal("34.0522"), longitude=Decimal("-118.2437"))
        
        distance1 = loc1.distance_to(Decimal("34.0522"), Decimal("-118.2437"))
        distance2 = loc2.distance_to(Decimal("37.7749"), Decimal("-122.4194"))
        
        assert abs(distance1 - distance2) < 0.01


class TestEmailReport:
    """Tests for EmailReport model."""
    
    def test_email_report_creation(self):
        """Test that EmailReport can be created with all fields."""
        report = EmailReport(
            total_sent=100,
            successful=95,
            failed=5,
            failed_emails=["fail1@example.com", "fail2@example.com"],
            timestamp=datetime.now()
        )
        assert report.total_sent == 100
        assert report.successful == 95
        assert report.failed == 5
        assert len(report.failed_emails) == 2
