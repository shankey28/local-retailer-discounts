# Discount Scraper System

An automated system that collects discount offers from retail stores (Target, Walmart, HomeGoods), filters them by location proximity, and distributes them via daily email notifications to subscribers.

## Project Structure

```
.
├── src/                 # Source code
├── tests/              # Test suite
├── config/             # Configuration files
├── logs/               # Application logs
├── data/               # Database and data files
├── venv/               # Python virtual environment
└── requirements.txt    # Python dependencies
```

## Setup

1. **Activate the virtual environment:**
   ```bash
   source venv/bin/activate
   ```

2. **Install dependencies (already done):**
   ```bash
   pip install -r requirements.txt
   ```

## Dependencies

- beautifulsoup4 - HTML parsing
- requests - HTTP client
- selenium - Browser automation for dynamic content
- pytest - Testing framework
- hypothesis - Property-based testing
- pyyaml - Configuration file parsing
- apscheduler - Task scheduling

## Development

The project follows a modular architecture with the following components:
- Web Scraping Engine
- Data Management Layer
- Email Distribution Service
- Scheduling & Orchestration

See `.kiro/specs/discount-scraper/design.md` for detailed design documentation.
