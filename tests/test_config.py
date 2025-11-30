"""Tests for configuration management."""

import pytest
import tempfile
import os
from pathlib import Path
from src.config import ConfigurationManager, ConfigurationError


class TestConfigurationManager:
    """Test suite for ConfigurationManager."""
    
    def test_load_valid_configuration(self, tmp_path):
        """Test loading a valid configuration file."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"

location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "test@example.com"
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "sqlite"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        config = manager.load()
        
        assert config.scraping.schedule == "06:00"
        assert config.location.latitude == 37.7749
        assert config.email.smtp_host == "smtp.gmail.com"
        assert config.database.type == "sqlite"
        assert config.logging.level == "INFO"
        assert config.app.base_url == "http://localhost:5000"
    
    def test_missing_config_file(self):
        """Test error when configuration file doesn't exist."""
        manager = ConfigurationManager("nonexistent.yaml")
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "Configuration file not found" in str(exc_info.value)
    
    def test_missing_required_section(self, tmp_path):
        """Test error when required section is missing."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "Missing required configuration parameters" in str(exc_info.value)
    
    def test_missing_required_field(self, tmp_path):
        """Test error when required field is missing."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"

location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  # Missing smtp_username
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "sqlite"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "email.smtp_username" in str(exc_info.value)
    
    def test_invalid_schedule_format(self, tmp_path):
        """Test error when schedule format is invalid."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "25:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"

location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "test@example.com"
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "sqlite"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "schedule must be in HH:MM format" in str(exc_info.value)
    
    def test_invalid_latitude(self, tmp_path):
        """Test error when latitude is out of range."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"

location:
  latitude: 95.0
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "test@example.com"
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "sqlite"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "latitude must be between -90 and 90" in str(exc_info.value)
    
    def test_invalid_database_type(self, tmp_path):
        """Test error when database type is invalid."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents:
    - "Mozilla/5.0 Test Agent"

location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "test@example.com"
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "mysql"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "database.type must be 'sqlite' or 'postgresql'" in str(exc_info.value)
    
    def test_empty_user_agents_list(self, tmp_path):
        """Test error when user_agents list is empty."""
        config_file = tmp_path / "config.yaml"
        config_content = """
scraping:
  schedule: "06:00"
  rate_limit_delay_seconds: 2
  max_retries: 3
  user_agents: []

location:
  latitude: 37.7749
  longitude: -122.4194
  max_distance_km: 25

email:
  smtp_host: "smtp.gmail.com"
  smtp_port: 587
  smtp_username: "test@example.com"
  smtp_password: "password123"
  from_address: "deals@example.com"
  from_name: "Daily Deals"
  distribution_schedule: "08:00"

database:
  type: "sqlite"
  path: "./data/discounts.db"

logging:
  level: "INFO"
  file_path: "./logs/scraper.log"
  max_file_size_mb: 10
  backup_count: 5

app:
  base_url: "http://localhost:5000"
"""
        config_file.write_text(config_content)
        
        manager = ConfigurationManager(str(config_file))
        
        with pytest.raises(ConfigurationError) as exc_info:
            manager.load()
        
        assert "user_agents must be a non-empty list" in str(exc_info.value)
