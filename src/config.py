"""Configuration management for the Discount Scraper System."""

import os
import yaml
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from pathlib import Path


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing required parameters."""
    pass


@dataclass
class ScrapingConfig:
    """Scraping configuration parameters."""
    schedule: str
    rate_limit_delay_seconds: float
    max_retries: int
    user_agents: List[str]


@dataclass
class LocationConfig:
    """Location configuration parameters."""
    latitude: float
    longitude: float
    max_distance_km: float


@dataclass
class EmailConfig:
    """Email configuration parameters."""
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    from_address: str
    from_name: str
    distribution_schedule: str


@dataclass
class DatabaseConfig:
    """Database configuration parameters."""
    type: str
    path: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    password: Optional[str] = None
    database: Optional[str] = None


@dataclass
class LoggingConfig:
    """Logging configuration parameters."""
    level: str
    file_path: str
    max_file_size_mb: int
    backup_count: int


@dataclass
class AppConfig:
    """Application configuration parameters."""
    base_url: str


@dataclass
class Configuration:
    """Complete system configuration."""
    scraping: ScrapingConfig
    location: LocationConfig
    email: EmailConfig
    database: DatabaseConfig
    logging: LoggingConfig
    app: AppConfig


class ConfigurationManager:
    """Manages loading and validation of system configuration."""
    
    REQUIRED_FIELDS = {
        'scraping': ['schedule', 'rate_limit_delay_seconds', 'max_retries', 'user_agents'],
        'location': ['latitude', 'longitude', 'max_distance_km'],
        'email': ['smtp_host', 'smtp_port', 'smtp_username', 'smtp_password', 
                  'from_address', 'from_name', 'distribution_schedule'],
        'database': ['type'],
        'logging': ['level', 'file_path', 'max_file_size_mb', 'backup_count'],
        'app': ['base_url']
    }
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """
        Initialize the configuration manager.
        
        Args:
            config_path: Path to the YAML configuration file
        """
        self.config_path = config_path
        self._config: Optional[Configuration] = None
    
    def load(self) -> Configuration:
        """
        Load and validate configuration from file.
        
        Returns:
            Configuration object with all settings
            
        Raises:
            ConfigurationError: If configuration is invalid or missing required parameters
        """
        if not os.path.exists(self.config_path):
            raise ConfigurationError(
                f"Configuration file not found: {self.config_path}\n"
                f"Please copy config/config.example.yaml to {self.config_path} and configure it."
            )
        
        try:
            with open(self.config_path, 'r') as f:
                config_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Failed to parse YAML configuration: {e}")
        except Exception as e:
            raise ConfigurationError(f"Failed to read configuration file: {e}")
        
        if not config_data:
            raise ConfigurationError("Configuration file is empty")
        
        # Validate required sections and fields
        self._validate_required_fields(config_data)
        
        # Validate specific field types and values
        self._validate_field_values(config_data)
        
        # Build configuration objects
        try:
            self._config = Configuration(
                scraping=ScrapingConfig(**config_data['scraping']),
                location=LocationConfig(**config_data['location']),
                email=EmailConfig(**config_data['email']),
                database=DatabaseConfig(**config_data['database']),
                logging=LoggingConfig(**config_data['logging']),
                app=AppConfig(**config_data['app'])
            )
        except TypeError as e:
            raise ConfigurationError(f"Configuration structure error: {e}")
        
        return self._config
    
    def _validate_required_fields(self, config_data: Dict[str, Any]) -> None:
        """
        Validate that all required configuration fields are present.
        
        Args:
            config_data: Parsed configuration dictionary
            
        Raises:
            ConfigurationError: If required fields are missing
        """
        missing_fields = []
        
        for section, fields in self.REQUIRED_FIELDS.items():
            if section not in config_data:
                missing_fields.append(f"Section '{section}' is missing")
                continue
            
            for field in fields:
                if field not in config_data[section]:
                    missing_fields.append(f"{section}.{field}")
        
        if missing_fields:
            raise ConfigurationError(
                f"Missing required configuration parameters:\n" +
                "\n".join(f"  - {field}" for field in missing_fields)
            )
    
    def _validate_field_values(self, config_data: Dict[str, Any]) -> None:
        """
        Validate specific field values and types.
        
        Args:
            config_data: Parsed configuration dictionary
            
        Raises:
            ConfigurationError: If field values are invalid
        """
        errors = []
        
        # Validate schedule format (HH:MM)
        schedule = config_data.get('scraping', {}).get('schedule', '')
        if not self._is_valid_time_format(schedule):
            errors.append(f"scraping.schedule must be in HH:MM format, got: {schedule}")
        
        email_schedule = config_data.get('email', {}).get('distribution_schedule', '')
        if not self._is_valid_time_format(email_schedule):
            errors.append(f"email.distribution_schedule must be in HH:MM format, got: {email_schedule}")
        
        # Validate location coordinates
        location = config_data.get('location', {})
        lat = location.get('latitude')
        lon = location.get('longitude')
        
        if lat is not None and not (-90 <= lat <= 90):
            errors.append(f"location.latitude must be between -90 and 90, got: {lat}")
        
        if lon is not None and not (-180 <= lon <= 180):
            errors.append(f"location.longitude must be between -180 and 180, got: {lon}")
        
        max_distance = location.get('max_distance_km')
        if max_distance is not None and max_distance <= 0:
            errors.append(f"location.max_distance_km must be positive, got: {max_distance}")
        
        # Validate email settings
        email = config_data.get('email', {})
        smtp_port = email.get('smtp_port')
        if smtp_port is not None and not (1 <= smtp_port <= 65535):
            errors.append(f"email.smtp_port must be between 1 and 65535, got: {smtp_port}")
        
        # Validate database type
        db_type = config_data.get('database', {}).get('type', '')
        if db_type not in ['sqlite', 'postgresql']:
            errors.append(f"database.type must be 'sqlite' or 'postgresql', got: {db_type}")
        
        # Validate database-specific required fields
        if db_type == 'sqlite':
            if 'path' not in config_data.get('database', {}):
                errors.append("database.path is required when database.type is 'sqlite'")
        elif db_type == 'postgresql':
            pg_required = ['host', 'port', 'username', 'password', 'database']
            for field in pg_required:
                if field not in config_data.get('database', {}):
                    errors.append(f"database.{field} is required when database.type is 'postgresql'")
        
        # Validate logging level
        log_level = config_data.get('logging', {}).get('level', '')
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if log_level not in valid_levels:
            errors.append(f"logging.level must be one of {valid_levels}, got: {log_level}")
        
        # Validate user agents list
        user_agents = config_data.get('scraping', {}).get('user_agents', [])
        if not isinstance(user_agents, list) or len(user_agents) == 0:
            errors.append("scraping.user_agents must be a non-empty list")
        
        if errors:
            raise ConfigurationError(
                "Invalid configuration values:\n" +
                "\n".join(f"  - {error}" for error in errors)
            )
    
    def _is_valid_time_format(self, time_str: str) -> bool:
        """
        Validate time string is in HH:MM format.
        
        Args:
            time_str: Time string to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not isinstance(time_str, str):
            return False
        
        parts = time_str.split(':')
        if len(parts) != 2:
            return False
        
        try:
            hour = int(parts[0])
            minute = int(parts[1])
            return 0 <= hour <= 23 and 0 <= minute <= 59
        except ValueError:
            return False
    
    def get_config(self) -> Configuration:
        """
        Get the loaded configuration.
        
        Returns:
            Configuration object
            
        Raises:
            ConfigurationError: If configuration hasn't been loaded yet
        """
        if self._config is None:
            raise ConfigurationError("Configuration not loaded. Call load() first.")
        return self._config
