"""Data models for the Discount Scraper System."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
import math


@dataclass
class DiscountOffer:
    """Represents a discount offer from a retail store."""
    store_name: str
    product_name: str
    discount_price: Decimal
    original_price: Optional[Decimal] = None
    discount_percentage: Optional[Decimal] = None
    expiration_date: Optional[date] = None
    store_location: Optional[str] = None
    store_latitude: Optional[Decimal] = None
    store_longitude: Optional[Decimal] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    id: Optional[int] = None
    
    def is_expired(self) -> bool:
        """
        Check if the offer has expired.
        
        Returns:
            True if the offer has expired, False otherwise
        """
        if self.expiration_date is None:
            return False
        return date.today() > self.expiration_date
    
    def calculate_discount_percentage(self) -> Optional[Decimal]:
        """
        Calculate discount percentage if not provided.
        
        Returns:
            Discount percentage as a Decimal, or None if cannot be calculated
        """
        if self.original_price and self.discount_price:
            if self.original_price > 0:
                return ((self.original_price - self.discount_price) / self.original_price) * 100
        return None


@dataclass
class Subscriber:
    """Represents a subscriber to the discount email service."""
    email: str
    status: str = 'pending'  # pending, active, inactive
    confirmation_token: Optional[str] = None
    subscribed_at: Optional[datetime] = None
    confirmed_at: Optional[datetime] = None
    unsubscribed_at: Optional[datetime] = None
    id: Optional[int] = None
    
    def is_active(self) -> bool:
        """
        Check if the subscriber is active.
        
        Returns:
            True if subscriber status is 'active', False otherwise
        """
        return self.status == 'active'
    
    def generate_unsubscribe_link(self, base_url: str) -> str:
        """
        Generate an unsubscribe URL for this subscriber.
        
        Args:
            base_url: Base URL of the application
            
        Returns:
            Complete unsubscribe URL
        """
        return f"{base_url}/unsubscribe?email={self.email}"


@dataclass
class Location:
    """Represents a geographic location with latitude and longitude."""
    latitude: Decimal
    longitude: Decimal
    
    def distance_to(self, other_lat: Decimal, other_lon: Decimal) -> float:
        """
        Calculate distance to another location using the Haversine formula.
        
        Args:
            other_lat: Latitude of the other location
            other_lon: Longitude of the other location
            
        Returns:
            Distance in kilometers
        """
        # Convert to float for math operations
        lat1 = float(self.latitude)
        lon1 = float(self.longitude)
        lat2 = float(other_lat)
        lon2 = float(other_lon)
        
        # Earth's radius in kilometers
        R = 6371.0
        
        # Convert degrees to radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Haversine formula
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        return distance


@dataclass
class EmailReport:
    """Report of email distribution results."""
    total_sent: int
    successful: int
    failed: int
    failed_emails: list[str]
    timestamp: datetime
