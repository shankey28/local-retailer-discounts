"""Tests for the logging service."""

import pytest
import json
import tempfile
import os
from pathlib import Path
from datetime import datetime
from src.logger import Logger, LogEventType, create_logger_from_config
from src.config import Configuration, LoggingConfig, ScrapingConfig, LocationConfig, EmailConfig, DatabaseConfig, AppConfig


class TestLogger:
    """Test cases for the Logger class."""
    
    @pytest.fixture
    def temp_log_file(self):
        """Create a temporary log file for testing."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            log_path = f.name
        yield log_path
        # Cleanup
        if os.path.exists(log_path):
            os.unlink(log_path)
        # Clean up rotation files
        for i in range(1, 6):
            rotation_file = f"{log_path}.{i}"
            if os.path.exists(rotation_file):
                os.unlink(rotation_file)
    
    def test_logger_initialization(self, temp_log_file):
        """Test that logger initializes with file and console handlers."""
        logger = Logger(
            name="test_logger",
            level="INFO",
            file_path=temp_log_file,
            max_file_size_mb=1,
            backup_count=3
        )
        
        assert logger.logger is not None
        assert len(logger.logger.handlers) == 2  # File and console handlers
        assert os.path.exists(temp_log_file)
    
    def test_log_scraping_start(self, temp_log_file):
        """Test logging scraping start event."""
        logger = Logger(file_path=temp_log_file)
        logger.log_scraping_start("Target")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "Target" in log_content
        assert "scraping_start" in log_content
    
    def test_log_scraping_complete(self, temp_log_file):
        """Test logging scraping completion with structured data."""
        logger = Logger(file_path=temp_log_file)
        
        start_time = datetime.now()
        end_time = datetime.now()
        logger.log_scraping_complete("Walmart", start_time, end_time, 25)
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "Walmart" in log_content
        assert "scraping_complete" in log_content
        assert "25" in log_content
    
    def test_log_scraping_error(self, temp_log_file):
        """Test logging scraping errors."""
        logger = Logger(file_path=temp_log_file)
        logger.log_scraping_error("HomeGoods", "Connection timeout", "NetworkError")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "HomeGoods" in log_content
        assert "Connection timeout" in log_content
        assert "scraping_error" in log_content
    
    def test_log_email_distribution_start(self, temp_log_file):
        """Test logging email distribution start."""
        logger = Logger(file_path=temp_log_file)
        logger.log_email_distribution_start(50)
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "email_distribution_start" in log_content
        assert "50" in log_content
    
    def test_log_email_distribution_complete(self, temp_log_file):
        """Test logging email distribution completion."""
        logger = Logger(file_path=temp_log_file)
        logger.log_email_distribution_complete(total_sent=50, successful=48, failed=2)
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "email_distribution_complete" in log_content
        assert "50" in log_content
        assert "48" in log_content
        assert "2" in log_content
    
    def test_log_email_sent(self, temp_log_file):
        """Test logging successful email send."""
        logger = Logger(file_path=temp_log_file)
        logger.log_email_sent("user@example.com", "daily_digest")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "email_sent" in log_content
        assert "user@example.com" in log_content
        assert "daily_digest" in log_content
    
    def test_log_email_failed(self, temp_log_file):
        """Test logging failed email delivery."""
        logger = Logger(file_path=temp_log_file)
        logger.log_email_failed("user@example.com", "SMTP connection failed", retry_count=2)
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "email_failed" in log_content
        assert "user@example.com" in log_content
        assert "SMTP connection failed" in log_content
        assert "2" in log_content
    
    def test_log_subscriber_added(self, temp_log_file):
        """Test logging subscriber addition."""
        logger = Logger(file_path=temp_log_file)
        logger.log_subscriber_added("newuser@example.com", "pending")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "subscriber_added" in log_content
        assert "newuser@example.com" in log_content
        assert "pending" in log_content
        assert "added" in log_content
    
    def test_log_subscriber_confirmed(self, temp_log_file):
        """Test logging subscriber confirmation."""
        logger = Logger(file_path=temp_log_file)
        logger.log_subscriber_confirmed("user@example.com")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "subscriber_confirmed" in log_content
        assert "user@example.com" in log_content
        assert "confirmed" in log_content
    
    def test_log_subscriber_unsubscribed(self, temp_log_file):
        """Test logging subscriber unsubscribe."""
        logger = Logger(file_path=temp_log_file)
        logger.log_subscriber_unsubscribed("user@example.com")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "subscriber_unsubscribed" in log_content
        assert "user@example.com" in log_content
        assert "unsubscribed" in log_content
    
    def test_general_info_logging(self, temp_log_file):
        """Test general info logging."""
        logger = Logger(file_path=temp_log_file)
        logger.info("System started", version="1.0.0")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "System started" in log_content
        assert "1.0.0" in log_content
    
    def test_general_error_logging(self, temp_log_file):
        """Test general error logging with exception."""
        logger = Logger(file_path=temp_log_file)
        
        try:
            raise ValueError("Test error")
        except ValueError as e:
            logger.error("An error occurred", error=e)
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "An error occurred" in log_content
        assert "ValueError" in log_content
        assert "Test error" in log_content
    
    def test_structured_log_format(self, temp_log_file):
        """Test that structured logs contain proper JSON format."""
        logger = Logger(file_path=temp_log_file)
        logger.log_scraping_start("Target")
        
        # Read log file
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        # Extract JSON part from log line
        json_start = log_content.find('{')
        json_end = log_content.rfind('}') + 1
        json_str = log_content[json_start:json_end]
        
        # Parse JSON to verify it's valid
        log_data = json.loads(json_str)
        assert log_data["event_type"] == "scraping_start"
        assert log_data["store_name"] == "Target"
        assert "timestamp" in log_data
    
    def test_create_logger_from_config(self, temp_log_file):
        """Test creating logger from configuration object."""
        config = Configuration(
            scraping=ScrapingConfig(
                schedule="06:00",
                rate_limit_delay_seconds=2.0,
                max_retries=3,
                user_agents=["Mozilla/5.0"]
            ),
            location=LocationConfig(
                latitude=37.7749,
                longitude=-122.4194,
                max_distance_km=25.0
            ),
            email=EmailConfig(
                smtp_host="smtp.example.com",
                smtp_port=587,
                smtp_username="user",
                smtp_password="pass",
                from_address="from@example.com",
                from_name="Test",
                distribution_schedule="08:00"
            ),
            database=DatabaseConfig(
                type="sqlite",
                path="./test.db"
            ),
            logging=LoggingConfig(
                level="DEBUG",
                file_path=temp_log_file,
                max_file_size_mb=5,
                backup_count=3
            ),
            app=AppConfig(
                base_url="http://localhost:5000"
            )
        )
        
        logger = create_logger_from_config(config)
        assert logger is not None
        logger.info("Test message")
        
        # Verify log was written
        with open(temp_log_file, 'r') as f:
            log_content = f.read()
        
        assert "Test message" in log_content
    
    def test_log_directory_creation(self):
        """Test that logger creates log directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_path = os.path.join(temp_dir, "nested", "logs", "test.log")
            
            logger = Logger(file_path=log_path)
            logger.info("Test message")
            
            assert os.path.exists(log_path)
            assert os.path.exists(os.path.dirname(log_path))
