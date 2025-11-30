# Design Document: Discount Scraper System

## Overview

The Discount Scraper System is an automated service that collects discount offers from retail stores (Target, Walmart, HomeGoods), filters them by location proximity, and distributes them via daily email notifications to subscribers. The system operates on a scheduled basis, requiring minimal manual intervention while maintaining high reliability and deliverability standards.

The system consists of four main subsystems:
1. **Web Scraping Engine** - Collects discount data from retail websites
2. **Data Management Layer** - Stores and manages discount offers and subscriber information
3. **Email Distribution Service** - Sends formatted emails to subscribers
4. **Scheduling & Orchestration** - Coordinates automated daily operations

## Architecture

### High-Level Architecture

```mermaid
graph TB
    Scheduler[Scheduler/Orchestrator]
    Scraper[Web Scraping Engine]
    DB[(Database)]
    EmailService[Email Service]
    Config[Configuration Manager]
    Logger[Logging Service]
    
    Scheduler -->|Trigger Daily| Scraper
    Scraper -->|Store Offers| DB
    Scraper -->|Log Events| Logger
    Scheduler -->|Trigger Email| EmailService
    EmailService -->|Fetch Offers & Subscribers| DB
    EmailService -->|Send Emails| SMTP[SMTP Server]
    EmailService -->|Log Events| Logger
    Config -->|Provide Settings| Scraper
    Config -->|Provide Settings| EmailService
    Config -->|Provide Settings| Scheduler
    
    User[User] -->|Subscribe/Unsubscribe| API[Subscription API]
    API -->|Manage Subscribers| DB
    API -->|Log Events| Logger
```

### Technology Stack

- **Language**: Python 3.10+
- **Web Scraping**: BeautifulSoup4, Requests, Selenium (for dynamic content)
- **Database**: SQLite (for simplicity) or PostgreSQL (for production)
- **Email**: SMTP library with support for AWS SES, SendGrid, or standard SMTP
- **Scheduling**: APScheduler or system cron
- **Configuration**: YAML or JSON configuration files
- **Logging**: Python logging module with file and console handlers

### Design Principles

1. **Resilience**: Individual scraper failures should not prevent other scrapers from running
2. **Rate Limiting**: Respect website rate limits to avoid being blocked
3. **Idempotency**: Duplicate offers should update existing records, not create new ones
4. **Separation of Concerns**: Scraping, storage, and email delivery are independent modules
5. **Configurability**: All operational parameters should be externally configurable

## Components and Interfaces

### 1. Web Scraping Engine

**Responsibilities:**
- Fetch discount data from retail websites
- Parse HTML/JSON responses to extract offer details
- Handle rate limiting and retries
- Detect and handle duplicate offers

**Interface:**

```python
class ScraperInterface:
    def scrape(self) -> List[DiscountOffer]:
        """Scrape discount offers from the retail website"""
        pass
    
    def get_store_name(self) -> str:
        """Return the name of the retail store"""
        pass

class TargetScraper(ScraperInterface):
    pass

class WalmartScraper(ScraperInterface):
    pass

class HomeGoodsScraper(ScraperInterface):
    pass

class ScraperOrchestrator:
    def run_all_scrapers(self) -> Dict[str, List[DiscountOffer]]:
        """Execute all scrapers and return results"""
        pass
```

**Key Features:**
- User-agent rotation to avoid detection
- Exponential backoff for retries (3 attempts max)
- Request delays between 1-3 seconds to respect rate limits
- Error handling with detailed logging

### 2. Data Management Layer

**Responsibilities:**
- Store discount offers with deduplication
- Manage subscriber records
- Provide query interfaces for active offers and subscribers
- Handle location-based filtering

**Database Schema:**

```sql
-- Discount Offers Table
CREATE TABLE discount_offers (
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
CREATE TABLE subscribers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email VARCHAR(255) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending', -- pending, active, inactive
    confirmation_token VARCHAR(100),
    subscribed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    confirmed_at TIMESTAMP,
    unsubscribed_at TIMESTAMP
);

-- Email Delivery Log Table
CREATE TABLE email_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subscriber_id INTEGER,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20), -- success, failed, bounced
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    FOREIGN KEY (subscriber_id) REFERENCES subscribers(id)
);

-- Scraping Activity Log Table
CREATE TABLE scraping_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_name VARCHAR(100),
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    offers_count INTEGER,
    status VARCHAR(20), -- success, failed, partial
    error_message TEXT
);
```

**Interface:**

```python
class OfferRepository:
    def save_offer(self, offer: DiscountOffer) -> None:
        """Save or update a discount offer"""
        pass
    
    def get_active_offers(self, location: Location, max_distance_km: float) -> List[DiscountOffer]:
        """Retrieve active offers within distance threshold"""
        pass
    
    def delete_expired_offers(self) -> int:
        """Remove expired offers and return count deleted"""
        pass

class SubscriberRepository:
    def create_subscriber(self, email: str) -> Subscriber:
        """Create a new subscriber with pending status"""
        pass
    
    def confirm_subscriber(self, token: str) -> bool:
        """Activate subscriber using confirmation token"""
        pass
    
    def get_active_subscribers(self) -> List[Subscriber]:
        """Retrieve all active subscribers"""
        pass
    
    def unsubscribe(self, email: str) -> bool:
        """Mark subscriber as inactive"""
        pass
    
    def email_exists(self, email: str) -> bool:
        """Check if email is already subscribed"""
        pass
```

### 3. Email Distribution Service

**Responsibilities:**
- Format discount offers into HTML emails
- Send emails to all active subscribers
- Handle delivery failures with retries
- Include unsubscribe links
- Track delivery status

**Interface:**

```python
class EmailService:
    def __init__(self, smtp_config: SMTPConfig):
        pass
    
    def send_daily_digest(self, offers: List[DiscountOffer], subscribers: List[Subscriber]) -> EmailReport:
        """Send daily digest to all subscribers"""
        pass
    
    def send_confirmation_email(self, subscriber: Subscriber) -> bool:
        """Send subscription confirmation email"""
        pass
    
    def format_offers_html(self, offers: List[DiscountOffer]) -> str:
        """Format offers into HTML email body"""
        pass
```

**Email Template Structure:**
- Header with branding and date
- Offers grouped by store name
- Each offer shows: product name, original price, discount price, percentage, expiration
- Footer with unsubscribe link
- Plain text alternative for accessibility

**Retry Logic:**
- Maximum 3 retry attempts per subscriber
- Exponential backoff: 5 minutes, 15 minutes, 30 minutes
- Log all failures for monitoring

### 4. Subscription API

**Responsibilities:**
- Handle subscription requests
- Validate email addresses
- Generate confirmation tokens
- Process unsubscribe requests

**Interface:**

```python
class SubscriptionAPI:
    def subscribe(self, email: str) -> SubscriptionResult:
        """Process new subscription request"""
        pass
    
    def confirm(self, token: str) -> bool:
        """Confirm subscription via token"""
        pass
    
    def unsubscribe(self, email: str) -> bool:
        """Process unsubscribe request"""
        pass
    
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pass
```

### 5. Scheduler & Orchestrator

**Responsibilities:**
- Execute scraping at configured times
- Trigger email distribution after scraping
- Coordinate cleanup tasks (expired offers)
- Ensure tasks run in correct sequence

**Interface:**

```python
class Scheduler:
    def schedule_daily_scraping(self, time: str) -> None:
        """Schedule scraping job at specified time"""
        pass
    
    def schedule_email_distribution(self, time: str) -> None:
        """Schedule email job at specified time"""
        pass
    
    def run_scraping_job(self) -> None:
        """Execute scraping workflow"""
        pass
    
    def run_email_job(self) -> None:
        """Execute email distribution workflow"""
        pass
```

### 6. Configuration Manager

**Responsibilities:**
- Load configuration from files
- Validate required parameters
- Provide configuration to all components

**Configuration Structure:**

```yaml
scraping:
  schedule: "06:00"  # Daily at 6 AM
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 ..."
  
location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.example.com"
  smtp_port: 587
  smtp_username: "user@example.com"
  smtp_password: "password"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"  # Daily at 8 AM
  
database:
  type: "sqlite"  # or "postgresql"
  path: "./data/discounts.db"  # for sqlite
  # host, port, username, password for postgresql

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"  # For unsubscribe links
```

## Data Models

### DiscountOffer

```python
@dataclass
class DiscountOffer:
    store_name: str
    product_name: str
    discount_price: Decimal
    original_price: Optional[Decimal]
    discount_percentage: Optional[Decimal]
    expiration_date: Optional[date]
    store_location: Optional[str]
    store_latitude: Optional[Decimal]
    store_longitude: Optional[Decimal]
    created_at: datetime
    updated_at: datetime
    
    def is_expired(self) -> bool:
        """Check if offer has expired"""
        if self.expiration_date is None:
            return False
        return date.today() > self.expiration_date
    
    def calculate_discount_percentage(self) -> Optional[Decimal]:
        """Calculate discount percentage if not provided"""
        if self.original_price and self.discount_price:
            return ((self.original_price - self.discount_price) / self.original_price) * 100
        return None
```

### Subscriber

```python
@dataclass
class Subscriber:
    id: Optional[int]
    email: str
    status: str  # pending, active, inactive
    confirmation_token: Optional[str]
    subscribed_at: datetime
    confirmed_at: Optional[datetime]
    unsubscribed_at: Optional[datetime]
    
    def is_active(self) -> bool:
        """Check if subscriber is active"""
        return self.status == 'active'
    
    def generate_unsubscribe_link(self, base_url: str) -> str:
        """Generate unsubscribe URL"""
        return f"{base_url}/unsubscribe?email={self.email}"
```

### Location

```python
@dataclass
class Location:
    latitude: Decimal
    longitude: Decimal
    
    def distance_to(self, other_lat: Decimal, other_lon: Decimal) -> float:
        """Calculate distance in kilometers using Haversine formula"""
        pass
```

### EmailReport

```python
@dataclass
class EmailReport:
    total_sent: int
    successful: int
    failed: int
    failed_emails: List[str]
    timestamp: datetime
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Multi-store scraping completeness
*For any* scraping operation, the system should attempt to retrieve offers from all configured retail stores (Target, Walmart, HomeGoods), regardless of individual store failures.
**Validates: Requirements 1.1, 1.4**

### Property 2: Scraped data completeness
*For any* discount offer retrieved during scraping, the offer should contain all required fields: product name, discount price, and store name at minimum.
**Validates: Requirements 1.2**

### Property 3: Scraping persistence
*For any* set of offers successfully scraped, all offers should be persisted to the database after the scraping operation completes.
**Validates: Requirements 1.3**

### Property 4: Offer deduplication (idempotency)
*For any* discount offer, if the same offer (same store, product, and location) is scraped multiple times, only one record should exist in the database with updated timestamp.
**Validates: Requirements 1.5**

### Property 5: Distance-based filtering
*For any* set of offers and any configured location with distance threshold, only offers from stores within the threshold distance should be included in the filtered results.
**Validates: Requirements 2.1, 2.2, 2.3**

### Property 6: Email compilation completeness
*For any* set of active (non-expired) discount offers at email generation time, all offers should be included in the compiled email content.
**Validates: Requirements 3.1**

### Property 7: Email structure requirements
*For any* generated email, the email should contain offers grouped by store name, include all product details (name, prices, discount percentage), and contain a valid unsubscribe link.
**Validates: Requirements 3.2, 3.4**

### Property 8: Email distribution to active subscribers
*For any* email distribution operation, the email should be sent to all subscribers with "active" status and should not be sent to subscribers with "inactive" or "pending" status.
**Validates: Requirements 3.3, 5.2**

### Property 9: Email delivery retry logic
*For any* failed email delivery, the system should retry up to 3 times before marking the delivery as permanently failed.
**Validates: Requirements 3.5**

### Property 10: Email format validation
*For any* email address string, the validation function should correctly identify valid email formats (containing @ and domain) and reject invalid formats.
**Validates: Requirements 4.1**

### Property 11: Subscriber creation with pending status
*For any* valid email address provided for subscription, a new subscriber record should be created with "pending" status and a unique confirmation token.
**Validates: Requirements 4.2, 4.4**

### Property 12: Duplicate subscription prevention
*For any* email address that already exists in the subscriber database, attempting to subscribe again should return an error without creating a duplicate record.
**Validates: Requirements 4.3**

### Property 13: Subscription confirmation activation
*For any* pending subscriber with a valid confirmation token, processing the confirmation should change the subscriber status from "pending" to "active".
**Validates: Requirements 4.5**

### Property 14: Unsubscribe status change
*For any* active subscriber, processing an unsubscribe request should change the subscriber status to "inactive" and record the unsubscribe timestamp.
**Validates: Requirements 5.1**

### Property 15: Unsubscribe confirmation display
*For any* unsubscribe request, the system should return a confirmation message indicating the unsubscribe was successful.
**Validates: Requirements 5.3**

### Property 16: Workflow orchestration sequence
*For any* completed scraping operation, the email distribution process should be triggered after scraping completes.
**Validates: Requirements 6.2**

### Property 17: Error logging completeness
*For any* error or failure in the system (scraping, email, scheduling), a log entry should be created containing timestamp, error type, and error details.
**Validates: Requirements 6.3, 8.3**

### Property 18: Configuration application
*For any* valid configuration values (schedule, location, email settings), the system should use those values in the corresponding operations.
**Validates: Requirements 7.2, 7.3, 7.4**

### Property 19: Configuration validation on startup
*For any* missing required configuration parameter, the system should fail to start and log the specific missing parameter name.
**Validates: Requirements 7.5**

### Property 20: Operation logging completeness
*For any* scraping operation, the log should contain start time, end time, store name, and count of offers retrieved. For any email distribution, the log should contain timestamp, count of emails sent, and count of failures.
**Validates: Requirements 8.1, 8.2**

### Property 21: Subscriber audit trail
*For any* subscriber addition, confirmation, or removal, an audit log entry should be created with timestamp and action type.
**Validates: Requirements 8.4**

## Error Handling

### Scraping Errors

**Network Failures:**
- Implement exponential backoff with 3 retry attempts
- Delays: 2 seconds, 4 seconds, 8 seconds
- Log each failure attempt with error details
- Continue with remaining stores if one fails

**Parsing Errors:**
- Log the HTML/JSON content that failed to parse
- Skip the problematic offer and continue with others
- Track parsing failure rate per store

**Rate Limiting (429 responses):**
- Implement request delays (1-3 seconds between requests)
- If rate limited, wait 60 seconds before retrying
- Rotate user agents to reduce detection

### Email Delivery Errors

**SMTP Connection Failures:**
- Retry with exponential backoff: 5 min, 15 min, 30 min
- Log connection errors with SMTP server details
- Alert administrator after 3 failed attempts

**Invalid Email Addresses:**
- Mark subscriber as "bounced" after hard bounce
- Remove from active list automatically
- Log bounce reason for analysis

**Temporary Failures (Soft Bounces):**
- Retry on next daily distribution
- Track soft bounce count per subscriber
- Mark as inactive after 5 consecutive soft bounces

### Database Errors

**Connection Failures:**
- Implement connection pooling with retry logic
- Fail fast on startup if database unavailable
- Log all connection errors with stack traces

**Constraint Violations:**
- Handle unique constraint violations gracefully (for deduplication)
- Log constraint violations for debugging
- Return appropriate error messages to callers

### Configuration Errors

**Missing Required Parameters:**
- Validate all required config on startup
- Fail with clear error message listing missing params
- Provide example configuration in error message

**Invalid Parameter Values:**
- Validate parameter types and ranges
- Fail with specific error about which parameter is invalid
- Suggest valid values or ranges in error message

## Testing Strategy

### Unit Testing

The system will use **pytest** as the testing framework for Python. Unit tests will cover:

**Component-Level Tests:**
- Individual scraper implementations (TargetScraper, WalmartScraper, HomeGoodsScraper)
- Email formatting functions
- Distance calculation (Haversine formula)
- Email validation logic
- Configuration loading and validation
- Database repository methods

**Integration Tests:**
- Scraper orchestrator with multiple scrapers
- Email service with SMTP server (using test SMTP server)
- Subscription API with database
- Scheduler with job execution

**Edge Cases:**
- Empty scraping results
- Missing location data for offers
- Duplicate unsubscribe attempts
- Invalid confirmation tokens
- Expired offers in database

### Property-Based Testing

The system will use **Hypothesis** for property-based testing in Python. Each correctness property will be implemented as a property-based test with a minimum of 100 iterations.

**Test Configuration:**
- Minimum 100 test iterations per property
- Use Hypothesis strategies to generate random test data
- Each property test must reference its corresponding design property using the format: `# Feature: discount-scraper, Property {number}: {property_text}`

**Property Test Coverage:**
- All 21 correctness properties will have corresponding property-based tests
- Tests will generate random offers, subscribers, configurations, and locations
- Tests will verify invariants hold across all generated inputs

**Example Property Test Structure:**

```python
from hypothesis import given, strategies as st

# Feature: discount-scraper, Property 4: Offer deduplication (idempotency)
@given(st.lists(st.builds(DiscountOffer, ...)))
def test_offer_deduplication(offers):
    """For any discount offer, scraping it multiple times should result in one database record"""
    # Test implementation
    pass
```

### Test Data Generation

**Hypothesis Strategies:**
- `valid_email_strategy`: Generates valid email addresses
- `invalid_email_strategy`: Generates invalid email formats
- `discount_offer_strategy`: Generates random discount offers with all fields
- `location_strategy`: Generates random lat/long coordinates
- `subscriber_strategy`: Generates random subscriber records
- `configuration_strategy`: Generates valid configuration dictionaries

### Testing Best Practices

1. **Isolation**: Each test should be independent and not rely on external state
2. **Mocking**: Use mocks for external services (SMTP, HTTP requests) in unit tests
3. **Test Database**: Use in-memory SQLite for fast test execution
4. **Fixtures**: Create reusable fixtures for common test data
5. **Coverage**: Aim for >80% code coverage, 100% for critical paths
6. **CI/CD**: Run all tests on every commit, block merges if tests fail

