# NovelBin Scraper 
A Python web scraper for collecting novel metadata from novelbin.me's popular novels section

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Basic usage:
```bash
python novelbin_scraper.py
```

With custom options:
```bash
python novelbin_scraper.py --delay 2.0 --filename my_novels --debug
```

Scrape a single book:
```bash
python novelbin_scraper.py --book-url https://novelbin.me/novel-book/shadow-slave --filename shadow_slave
```

### Command Line Arguments

- `--delay`: Delay in seconds between scraping each book (default: 1.0)
- `--debug`: Debug mode - only scrape first page for testing
- `--filename`: Filename prefix for output files (default: popular_novels)
- `--book-url`: Scrape a single book from the provided URL

### Output Files

The scraper generates two output files:
- `novelbin_{filename}.csv` - CSV format with pandas DataFrame
- `novelbin_{filename}.json` - JSON format with raw data

### Data Fields

For each novel, the scraper extracts:
- **Basic info**: title, cover image URL, rating, author, description
- **Metadata**: genres, tags, status, publishers, year

### Example Commands

```bash
# Standard scraping with 1 second delay
python novelbin_scraper.py

# Test with debug mode (first page only)
python novelbin_scraper.py --debug

# Custom delay and filename
python novelbin_scraper.py --delay 0.5 --filename fantasy_novels

# Respectful scraping with longer delay
python novelbin_scraper.py --delay 3.0

# Scrape a single specific book
python novelbin_scraper.py --book-url https://novelbin.me/novel-book/shadow-slave --filename shadow_slave
```

## Features

- ✅ Cloudflare bypass using cloudscraper
- ✅ Progress tracking with tqdm
- ✅ Error handling and logging
- ✅ Pandas DataFrame support for arrays
- ✅ CSV and JSON export
- ✅ Configurable delays between requests
- ✅ Debug mode for testing
- ✅ Single book scraping support