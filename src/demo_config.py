"""Demo script to test configuration loading."""

from config import ConfigurationManager, ConfigurationError


def main():
    """Demonstrate configuration loading."""
    print("=" * 60)
    print("Configuration Manager Demo")
    print("=" * 60)
    
    # Try loading from example config
    config_path = "../config/config.example.yaml"
    
    try:
        manager = ConfigurationManager(config_path)
        config = manager.load()
        
        print(f"\n✓ Successfully loaded configuration from: {config_path}\n")
        
        print("Scraping Configuration:")
        print(f"  - Schedule: {config.scraping.schedule}")
        print(f"  - Rate limit delay: {config.scraping.rate_limit_delay_seconds}s")
        print(f"  - Max retries: {config.scraping.max_retries}")
        print(f"  - User agents: {len(config.scraping.user_agents)} configured")
        
        print("\nLocation Configuration:")
        print(f"  - Latitude: {config.location.latitude}")
        print(f"  - Longitude: {config.location.longitude}")
        print(f"  - Max distance: {config.location.max_distance_km} km")
        
        print("\nEmail Configuration:")
        print(f"  - SMTP Host: {config.email.smtp_host}")
        print(f"  - SMTP Port: {config.email.smtp_port}")
        print(f"  - From: {config.email.from_name} <{config.email.from_address}>")
        print(f"  - Distribution schedule: {config.email.distribution_schedule}")
        
        print("\nDatabase Configuration:")
        print(f"  - Type: {config.database.type}")
        if config.database.type == "sqlite":
            print(f"  - Path: {config.database.path}")
        
        print("\nLogging Configuration:")
        print(f"  - Level: {config.logging.level}")
        print(f"  - File: {config.logging.file_path}")
        print(f"  - Max size: {config.logging.max_file_size_mb} MB")
        print(f"  - Backup count: {config.logging.backup_count}")
        
        print("\nApp Configuration:")
        print(f"  - Base URL: {config.app.base_url}")
        
        print("\n" + "=" * 60)
        print("Configuration loaded successfully!")
        print("=" * 60)
        
    except ConfigurationError as e:
        print(f"\n✗ Configuration Error:\n{e}\n")
        print("=" * 60)
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
