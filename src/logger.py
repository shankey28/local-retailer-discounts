"""Logging service for the Discount Scraper System."""

import logging
import logging.handlers
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class LogEventType(Enum):
    """Types of log events for structured logging."""
    SCRAPING_START = "scraping_start"
    SCRAPING_COMPLETE = "scraping_complete"
    SCRAPING_ERROR = "scraping_error"
    EMAIL_SENT = "email_sent"
    EMAIL_FAILED = "email_failed"
    EMAIL_DISTRIBUTION_START = "email_distribution_start"
    EMAIL_DISTRIBUTION_COMPLETE = "email_distribution_complete"
    SUBSCRIBER_ADDED = "subscriber_added"
    SUBSCRIBER_CONFIRMED = "subscriber_confirmed"
    SUBSCRIBER_UNSUBSCRIBED = "subscriber_unsubscribed"
    CONFIGURATION_LOADED = "configuration_loaded"
    CONFIGURATION_ERROR = "configuration_error"
    DATABASE_ERROR = "database_error"
    GENERAL_ERROR = "general_error"


class Logger:
    """
    Wrapper for Python logging with structured logging capabilities.
    Provides both file and console handlers with configurable formatting.
    """
    
    def __init__(
        self,
        name: str = "discount_scraper",
        level: str = "INFO",
        file_path: str = "./logs/scraper.log",
        max_file_size_mb: int = 10,
        backup_count: int = 5
    ):
        """
        Initialize the logger with file and console handlers.
        
        Args:
            name: Logger name
            level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            file_path: Path to log file
            max_file_size_mb: Maximum log file size before rotation (MB)
            backup_count: Number of backup log files to keep
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        
        # Remove existing handlers to avoid duplicates
        self.logger.handlers.clear()
        
        # Create logs directory if it doesn't exist
        log_dir = Path(file_path).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # File handler with rotation
        max_bytes = max_file_size_mb * 1024 * 1024
        file_handler = logging.handlers.RotatingFileHandler(
            file_path,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setLevel(getattr(logging, level.upper()))
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, level.upper()))
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def _format_structured_log(self, event_type: LogEventType, data: Dict[str, Any]) -> str:
        """
        Format structured log data as JSON string.
        
        Args:
            event_type: Type of log event
            data: Dictionary of log data
            
        Returns:
            JSON formatted string
        """
        log_entry = {
            "event_type": event_type.value,
            "timestamp": datetime.now().isoformat(),
            **data
        }
        return json.dumps(log_entry)
    
    # Scraping operation logging
    
    def log_scraping_start(self, store_name: str) -> None:
        """
        Log the start of a scraping operation.
        
        Args:
            store_name: Name of the store being scraped
        """
        message = self._format_structured_log(
            LogEventType.SCRAPING_START,
            {"store_name": store_name}
        )
        self.logger.info(message)
    
    def log_scraping_complete(
        self,
        store_name: str,
        started_at: datetime,
        completed_at: datetime,
        offers_count: int
    ) -> None:
        """
        Log the completion of a scraping operation.
        
        Args:
            store_name: Name of the store scraped
            started_at: Start timestamp
            completed_at: Completion timestamp
            offers_count: Number of offers retrieved
        """
        duration = (completed_at - started_at).total_seconds()
        message = self._format_structured_log(
            LogEventType.SCRAPING_COMPLETE,
            {
                "store_name": store_name,
                "started_at": started_at.isoformat(),
                "completed_at": completed_at.isoformat(),
                "duration_seconds": duration,
                "offers_count": offers_count
            }
        )
        self.logger.info(message)
    
    def log_scraping_error(
        self,
        store_name: str,
        error_message: str,
        error_type: Optional[str] = None
    ) -> None:
        """
        Log a scraping operation error.
        
        Args:
            store_name: Name of the store where error occurred
            error_message: Error message
            error_type: Type of error (optional)
        """
        data = {
            "store_name": store_name,
            "error_message": error_message
        }
        if error_type:
            data["error_type"] = error_type
        
        message = self._format_structured_log(LogEventType.SCRAPING_ERROR, data)
        self.logger.error(message)
    
    # Email operation logging
    
    def log_email_distribution_start(self, subscriber_count: int) -> None:
        """
        Log the start of email distribution.
        
        Args:
            subscriber_count: Number of subscribers to receive emails
        """
        message = self._format_structured_log(
            LogEventType.EMAIL_DISTRIBUTION_START,
            {"subscriber_count": subscriber_count}
        )
        self.logger.info(message)
    
    def log_email_distribution_complete(
        self,
        total_sent: int,
        successful: int,
        failed: int
    ) -> None:
        """
        Log the completion of email distribution.
        
        Args:
            total_sent: Total number of emails attempted
            successful: Number of successful deliveries
            failed: Number of failed deliveries
        """
        message = self._format_structured_log(
            LogEventType.EMAIL_DISTRIBUTION_COMPLETE,
            {
                "total_sent": total_sent,
                "successful": successful,
                "failed": failed
            }
        )
        self.logger.info(message)
    
    def log_email_sent(self, recipient: str, email_type: str = "daily_digest") -> None:
        """
        Log a successful email send.
        
        Args:
            recipient: Email recipient address
            email_type: Type of email (daily_digest, confirmation, etc.)
        """
        message = self._format_structured_log(
            LogEventType.EMAIL_SENT,
            {
                "recipient": recipient,
                "email_type": email_type
            }
        )
        self.logger.info(message)
    
    def log_email_failed(
        self,
        recipient: str,
        error_message: str,
        retry_count: int = 0,
        email_type: str = "daily_digest"
    ) -> None:
        """
        Log a failed email delivery.
        
        Args:
            recipient: Email recipient address
            error_message: Error message
            retry_count: Number of retry attempts
            email_type: Type of email
        """
        message = self._format_structured_log(
            LogEventType.EMAIL_FAILED,
            {
                "recipient": recipient,
                "error_message": error_message,
                "retry_count": retry_count,
                "email_type": email_type
            }
        )
        self.logger.error(message)
    
    # Subscriber audit logging
    
    def log_subscriber_added(self, email: str, status: str = "pending") -> None:
        """
        Log a new subscriber addition.
        
        Args:
            email: Subscriber email address
            status: Initial subscriber status
        """
        message = self._format_structured_log(
            LogEventType.SUBSCRIBER_ADDED,
            {
                "email": email,
                "status": status,
                "action": "added"
            }
        )
        self.logger.info(message)
    
    def log_subscriber_confirmed(self, email: str) -> None:
        """
        Log a subscriber confirmation.
        
        Args:
            email: Subscriber email address
        """
        message = self._format_structured_log(
            LogEventType.SUBSCRIBER_CONFIRMED,
            {
                "email": email,
                "action": "confirmed"
            }
        )
        self.logger.info(message)
    
    def log_subscriber_unsubscribed(self, email: str) -> None:
        """
        Log a subscriber unsubscribe action.
        
        Args:
            email: Subscriber email address
        """
        message = self._format_structured_log(
            LogEventType.SUBSCRIBER_UNSUBSCRIBED,
            {
                "email": email,
                "action": "unsubscribed"
            }
        )
        self.logger.info(message)
    
    # General logging methods
    
    def info(self, message: str, **kwargs) -> None:
        """
        Log an info message.
        
        Args:
            message: Log message
            **kwargs: Additional structured data
        """
        if kwargs:
            message = f"{message} | {json.dumps(kwargs)}"
        self.logger.info(message)
    
    def warning(self, message: str, **kwargs) -> None:
        """
        Log a warning message.
        
        Args:
            message: Log message
            **kwargs: Additional structured data
        """
        if kwargs:
            message = f"{message} | {json.dumps(kwargs)}"
        self.logger.warning(message)
    
    def error(self, message: str, error: Optional[Exception] = None, **kwargs) -> None:
        """
        Log an error message.
        
        Args:
            message: Log message
            error: Exception object (optional)
            **kwargs: Additional structured data
        """
        data = kwargs.copy()
        if error:
            data["error_type"] = type(error).__name__
            data["error_message"] = str(error)
        
        if data:
            message = f"{message} | {json.dumps(data)}"
        
        self.logger.error(message, exc_info=error is not None)
    
    def debug(self, message: str, **kwargs) -> None:
        """
        Log a debug message.
        
        Args:
            message: Log message
            **kwargs: Additional structured data
        """
        if kwargs:
            message = f"{message} | {json.dumps(kwargs)}"
        self.logger.debug(message)
    
    def critical(self, message: str, error: Optional[Exception] = None, **kwargs) -> None:
        """
        Log a critical message.
        
        Args:
            message: Log message
            error: Exception object (optional)
            **kwargs: Additional structured data
        """
        data = kwargs.copy()
        if error:
            data["error_type"] = type(error).__name__
            data["error_message"] = str(error)
        
        if data:
            message = f"{message} | {json.dumps(data)}"
        
        self.logger.critical(message, exc_info=error is not None)


def create_logger_from_config(config) -> Logger:
    """
    Create a Logger instance from configuration.
    
    Args:
        config: Configuration object with logging settings
        
    Returns:
        Configured Logger instance
    """
    return Logger(
        name="discount_scraper",
        level=config.logging.level,
        file_path=config.logging.file_path,
        max_file_size_mb=config.logging.max_file_size_mb,
        backup_count=config.logging.backup_count
    )
