# Implementation Plan

- [x] 1. Set up project structure and dependencies
  - Create directory structure: src/, tests/, config/, logs/, data/
  - Create requirements.txt with dependencies: beautifulsoup4, requests, selenium, pytest, hypothesis, pyyaml, apscheduler
  - Set up Python virtual environment
  - Create basic package structure with __init__.py files
  - _Requirements: 7.1_

- [x] 2. Implement configuration management
  - Create configuration schema and YAML template
  - Implement ConfigurationManager class to load and validate config
  - Add validation for required parameters (email, location, schedule)
  - _Requirements: 7.1, 7.5_

- [ ]* 2.1 Write property test for configuration validation
  - **Property 19: Configuration validation on startup**
  - **Validates: Requirements 7.5**

- [ ]* 2.2 Write property test for configuration application
  - **Property 18: Configuration application**
  - **Validates: Requirements 7.2, 7.3, 7.4**

- [x] 3. Implement data models and database schema
  - Create DiscountOffer, Subscriber, Location dataclasses
  - Implement database schema creation scripts (SQLite)
  - Add database connection utilities with connection pooling
  - _Requirements: 1.3, 4.2_

- [ ]* 3.1 Write unit tests for data models
  - Test DiscountOffer.is_expired() method
  - Test DiscountOffer.calculate_discount_percentage() method
  - Test Subscriber.is_active() method
  - Test Location.distance_to() using Haversine formula
  - _Requirements: 2.2_

- [x] 4. Implement repository layer
  - Create OfferRepository with save_offer, get_active_offers, delete_expired_offers methods
  - Create SubscriberRepository with create, confirm, get_active, unsubscribe, email_exists methods
  - Implement deduplication logic in save_offer (UPSERT)
  - Add location-based filtering in get_active_offers
  - _Requirements: 1.5, 2.1, 4.2, 4.3, 5.1_

- [ ]* 4.1 Write property test for offer deduplication
  - **Property 4: Offer deduplication (idempotency)**
  - **Validates: Requirements 1.5**

- [ ]* 4.2 Write property test for distance-based filtering
  - **Property 5: Distance-based filtering**
  - **Validates: Requirements 2.1, 2.2, 2.3**

- [ ]* 4.3 Write property test for duplicate subscription prevention
  - **Property 12: Duplicate subscription prevention**
  - **Validates: Requirements 4.3**

- [x] 5. Implement logging service
  - Create Logger wrapper with file and console handlers
  - Implement structured logging for scraping operations
  - Implement structured logging for email operations
  - Add audit logging for subscriber changes
  - _Requirements: 6.3, 8.1, 8.2, 8.3, 8.4_

- [ ]* 5.1 Write property test for error logging completeness
  - **Property 17: Error logging completeness**
  - **Validates: Requirements 6.3, 8.3**

- [ ]* 5.2 Write property test for operation logging completeness
  - **Property 20: Operation logging completeness**
  - **Validates: Requirements 8.1, 8.2**

- [ ]* 5.3 Write property test for subscriber audit trail
  - **Property 21: Subscriber audit trail**
  - **Validates: Requirements 8.4**

- [ ] 6. Implement web scraping engine
  - Create base ScraperInterface abstract class
  - Implement TargetScraper with HTML parsing logic
  - Implement WalmartScraper with HTML parsing logic
  - Implement HomeGoodsScraper with HTML parsing logic
  - Add rate limiting with configurable delays between requests
  - Add retry logic with exponential backoff (3 attempts)
  - Add user-agent rotation
  - _Requirements: 1.1, 1.2, 1.4_

- [ ]* 6.1 Write property test for multi-store scraping completeness
  - **Property 1: Multi-store scraping completeness**
  - **Validates: Requirements 1.1, 1.4**

- [ ]* 6.2 Write property test for scraped data completeness
  - **Property 2: Scraped data completeness**
  - **Validates: Requirements 1.2**

- [ ] 7. Implement scraper orchestrator
  - Create ScraperOrchestrator to coordinate all scrapers
  - Implement run_all_scrapers with error isolation (continue on individual failures)
  - Integrate with OfferRepository to persist scraped offers
  - Add logging for each scraper execution
  - _Requirements: 1.3, 1.4_

- [ ]* 7.1 Write property test for scraping persistence
  - **Property 3: Scraping persistence**
  - **Validates: Requirements 1.3**

- [ ] 8. Implement email service
  - Create EmailService class with SMTP configuration
  - Implement HTML email template with offer formatting
  - Add format_offers_html method to group offers by store
  - Implement send_daily_digest with retry logic (3 attempts, exponential backoff)
  - Implement send_confirmation_email for new subscribers
  - Add unsubscribe link generation in email footer
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.4_

- [ ]* 8.1 Write property test for email compilation completeness
  - **Property 6: Email compilation completeness**
  - **Validates: Requirements 3.1**

- [ ]* 8.2 Write property test for email structure requirements
  - **Property 7: Email structure requirements**
  - **Validates: Requirements 3.2, 3.4**

- [ ]* 8.3 Write property test for email distribution to active subscribers
  - **Property 8: Email distribution to active subscribers**
  - **Validates: Requirements 3.3, 5.2**

- [ ]* 8.4 Write property test for email delivery retry logic
  - **Property 9: Email delivery retry logic**
  - **Validates: Requirements 3.5**

- [ ] 9. Implement subscription API
  - Create SubscriptionAPI class
  - Implement email validation using regex
  - Implement subscribe method with validation and confirmation token generation
  - Implement confirm method to activate subscriptions
  - Implement unsubscribe method with status update
  - Add confirmation message responses
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 5.1, 5.3_

- [ ]* 9.1 Write property test for email format validation
  - **Property 10: Email format validation**
  - **Validates: Requirements 4.1**

- [ ]* 9.2 Write property test for subscriber creation with pending status
  - **Property 11: Subscriber creation with pending status**
  - **Validates: Requirements 4.2, 4.4**

- [ ]* 9.3 Write property test for subscription confirmation activation
  - **Property 13: Subscription confirmation activation**
  - **Validates: Requirements 4.5**

- [ ]* 9.4 Write property test for unsubscribe status change
  - **Property 14: Unsubscribe status change**
  - **Validates: Requirements 5.1**

- [ ]* 9.5 Write property test for unsubscribe confirmation display
  - **Property 15: Unsubscribe confirmation display**
  - **Validates: Requirements 5.3**

- [ ] 10. Implement scheduler and orchestrator
  - Create Scheduler class using APScheduler
  - Implement schedule_daily_scraping with configurable time
  - Implement schedule_email_distribution with configurable time
  - Create run_scraping_job workflow (scrape → persist → log)
  - Create run_email_job workflow (fetch offers → fetch subscribers → send emails → log)
  - Add startup configuration verification
  - _Requirements: 6.1, 6.2, 6.4_

- [ ]* 10.1 Write property test for workflow orchestration sequence
  - **Property 16: Workflow orchestration sequence**
  - **Validates: Requirements 6.2**

- [ ] 11. Create web interface for subscription management
  - Create simple Flask/FastAPI web server
  - Add POST /subscribe endpoint
  - Add GET /confirm endpoint with token parameter
  - Add GET /unsubscribe endpoint with email parameter
  - Add HTML templates for confirmation pages
  - _Requirements: 4.1, 4.5, 5.1, 5.3_

- [ ]* 11.1 Write integration tests for subscription endpoints
  - Test subscribe endpoint with valid and invalid emails
  - Test confirm endpoint with valid and invalid tokens
  - Test unsubscribe endpoint
  - _Requirements: 4.1, 4.5, 5.1_

- [ ] 12. Create main application entry point
  - Create main.py with argument parsing (start, test-scrape, test-email)
  - Initialize all components (config, database, logger, scheduler)
  - Add graceful shutdown handling
  - Start web server and scheduler
  - _Requirements: 6.1, 6.4, 7.1_

- [ ] 13. Create example configuration file
  - Create config.example.yaml with all required parameters
  - Add comments explaining each configuration option
  - Include example values for SMTP, location, schedule
  - _Requirements: 7.1_

- [ ] 14. Add error handling and resilience
  - Add try-catch blocks around all scraper calls
  - Implement connection retry logic for database
  - Add SMTP connection error handling
  - Implement soft bounce and hard bounce handling
  - _Requirements: 1.4, 3.5_

- [ ] 15. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 16. Create documentation
  - Write README.md with setup instructions
  - Document configuration options
  - Add usage examples (subscribe, unsubscribe, manual scrape)
  - Document deployment considerations
  - _Requirements: All_

- [ ]* 16.1 Create deployment guide
  - Document system requirements
  - Provide Docker deployment option
  - Document environment variables
  - Add troubleshooting section
  - _Requirements: All_
