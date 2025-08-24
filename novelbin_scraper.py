#!/usr/bin/env python3
"""
NovelBin Scraper - A web scraper for novelbin.me popular novels
"""

import argparse
import time
import logging
import json
from typing import List, Dict, Optional, Any
from urllib.parse import urljoin
import pandas as pd
from tqdm import tqdm
import cloudscraper
from bs4 import BeautifulSoup


class NovelBinScraper:
    def __init__(self, delay: float = 1.0, debug: bool = False):
        """
        Initialize the NovelBin scraper
        
        Args:
            delay: Delay in seconds between book scraping requests
            debug: If True, only scrape first page for testing
        """
        self.delay = delay
        self.debug = debug
        self.base_url = "https://novelbin.me"
        self.popular_url = "https://novelbin.me/sort/novelbin-popular"
        
        # Setup cloudscraper session
        self.session = cloudscraper.create_scraper()
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)

    def get_novel_links_from_page(self, page: int) -> List[str]:
        """
        Get all novel links from a specific popular page
        
        Args:
            page: Page number to scrape
            
        Returns:
            List of novel URLs
        """
        url = f"{self.popular_url}?page={page}"
        
        try:
            response = self.session.get(url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            novel_elements = soup.find_all(class_="novel-title")
            
            links = []
            for element in novel_elements:
                link_tag = element.find('a')
                if link_tag and link_tag.get('href'):
                    full_url = urljoin(self.base_url, link_tag['href'])
                    links.append(full_url)
            
            return links
            
        except Exception as e:
            self.logger.error(f"Error scraping page {page}: {e}")
            return []

    def get_all_novel_links(self) -> List[str]:
        """
        Get all novel links from all popular pages
        
        Returns:
            List of all novel URLs
        """
        all_links = []
        page = 1
        
        self.logger.info("Starting to collect novel links from popular pages...")
        
        while True:
            self.logger.info(f"Scraping page {page}...")
            links = self.get_novel_links_from_page(page)
            
            if not links:
                self.logger.info(f"No more novels found at page {page}. Stopping.")
                break
                
            all_links.extend(links)
            self.logger.info(f"Found {len(links)} novels on page {page}. Total: {len(all_links)}")
            
            if self.debug:
                self.logger.info("Debug mode: stopping after first page")
                break
                
            page += 1
            
            # Small delay between popular pages to be respectful
            time.sleep(0.5)
            
        self.logger.info(f"Collected {len(all_links)} novel links total")
        return all_links

    def scrape_novel_details(self, novel_url: str) -> Dict[str, Any]:
        """
        Scrape detailed information from a novel page
        
        Args:
            novel_url: URL of the novel to scrape
            
        Returns:
            Dictionary containing novel information
        """
        try:
            response = self.session.get(novel_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Initialize result dictionary with None values
            result = {
                'url': novel_url,
                'title': None,
                'description': None,
                'cover_image_url': None,
                'rating_value': None,
                'rating_count': None,
                'alternative_names': None,
                'author': None,
                'genre': None,
                'status': None,
                'publishers': None,
                'tag': None,
                'year_of_publishing': None
            }
            
            # Extract title
            title_element = soup.find(class_="title")
            if title_element:
                result['title'] = title_element.get_text(strip=True)
            
            # Extract description
            desc_div = soup.find('div', class_='desc-text')
            if desc_div:
                # First try to find p elements
                p_elements = desc_div.find_all('p')
                if p_elements:
                    description_parts = [p.get_text(strip=True) for p in p_elements if p.get_text(strip=True)]
                    if description_parts:
                        result['description'] = ' '.join(description_parts)
                else:
                    # Fallback: get direct text content from the div
                    desc_text = desc_div.get_text(strip=True)
                    if desc_text:
                        result['description'] = desc_text
            
            # Extract cover image URL
            img_element = soup.find('img', class_="lazy")
            if img_element:
                # Try data-src first (for lazy loading), then fallback to src
                cover_url = img_element.get('data-src') or img_element.get('src')
                if cover_url:
                    result['cover_image_url'] = cover_url
            
            # Extract rating value
            rating_value_element = soup.find(attrs={"itemprop": "ratingValue"})
            if rating_value_element:
                try:
                    result['rating_value'] = float(rating_value_element.get_text(strip=True))
                except (ValueError, TypeError):
                    result['rating_value'] = None
            
            # Extract rating count
            rating_count_element = soup.find(attrs={"itemprop": "reviewCount"})
            if rating_count_element:
                try:
                    result['rating_count'] = int(rating_count_element.get_text(strip=True))
                except (ValueError, TypeError):
                    result['rating_count'] = None
            
            # Extract information from the info-meta list
            info_meta = soup.find('ul', class_="info info-meta")
            if info_meta:
                list_items = info_meta.find_all('li')
                
                for li in list_items:
                    h3 = li.find('h3')
                    if not h3:
                        continue
                        
                    field_name = h3.get_text(strip=True).lower().replace(':', '')
                    
                    if 'alternative names' in field_name:
                        # Get text after h3, split by comma
                        text = li.get_text(strip=True)
                        text = text.replace(h3.get_text(strip=True), '', 1).strip()
                        if text:
                            result['alternative_names'] = [name.strip() for name in text.split(',')]
                    
                    elif 'author' in field_name:
                        author_links = li.find_all('a')
                        if author_links:
                            result['author'] = [link.get_text(strip=True) for link in author_links]
                    
                    elif 'genre' in field_name:
                        genre_links = li.find_all('a')
                        if genre_links:
                            result['genre'] = [link.get_text(strip=True) for link in genre_links]
                    
                    elif 'status' in field_name:
                        status_link = li.find('a')
                        if status_link:
                            result['status'] = status_link.get_text(strip=True)
                    
                    elif 'publishers' in field_name:
                        text = li.get_text(strip=True)
                        text = text.replace(h3.get_text(strip=True), '', 1).strip()
                        if text:
                            result['publishers'] = [pub.strip() for pub in text.split(',')]
                    
                    elif 'tag' in field_name:
                        tag_container = li.find('div', class_="tag-container")
                        if tag_container:
                            tag_links = tag_container.find_all('a')
                            if tag_links:
                                result['tag'] = [link.get_text(strip=True) for link in tag_links]
                    
                    elif 'year of publishing' in field_name:
                        year_link = li.find('a')
                        if year_link:
                            try:
                                result['year_of_publishing'] = int(year_link.get_text(strip=True))
                            except (ValueError, TypeError):
                                result['year_of_publishing'] = None
            
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error scraping novel {novel_url}: {e}")
            # Return basic structure with error info
            return {
                'url': novel_url,
                'title': None,
                'description': None,
                'cover_image_url': None,
                'rating_value': None,
                'rating_count': None,
                'alternative_names': None,
                'author': None,
                'genre': None,
                'status': None,
                'publishers': None,
                'tag': None,
                'year_of_publishing': None,
                'error': str(e)
            }


    def scrape_all_novels(self, novel_urls: List[str]) -> List[Dict[str, Any]]:
        """
        Scrape details for all novels with progress tracking
        
        Args:
            novel_urls: List of novel URLs to scrape
            
        Returns:
            List of novel data dictionaries
        """
        novels_data = []
        
        self.logger.info(f"Starting to scrape {len(novel_urls)} novels...")
        
        with tqdm(total=len(novel_urls), desc="Scraping novels") as pbar:
            for i, url in enumerate(novel_urls, 1):
                pbar.set_description(f"Scraping novels ({i}/{len(novel_urls)})")
                
                novel_data = self.scrape_novel_details(url)
                novels_data.append(novel_data)
                
                pbar.update(1)
                
                # Add delay between requests (except for the last one)
                if i < len(novel_urls):
                    time.sleep(self.delay)
        
        self.logger.info(f"Completed scraping {len(novels_data)} novels")
        return novels_data

    def save_data(self, novels_data: List[Dict[str, Any]], filename_prefix: str):
        """
        Save scraped data to CSV and JSON files
        
        Args:
            novels_data: List of novel data dictionaries
            filename_prefix: Prefix for output filenames
        """
        # Create DataFrame
        df = pd.DataFrame(novels_data)
        
        # Save to CSV
        csv_filename = f"novelbin_{filename_prefix}.csv"
        df.to_csv(csv_filename, index=False)
        self.logger.info(f"Data saved to {csv_filename}")
        
        # Save to JSON
        json_filename = f"novelbin_{filename_prefix}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(novels_data, f, indent=2, ensure_ascii=False)
        self.logger.info(f"Data saved to {json_filename}")

    def run(self, filename_prefix: str = "popular_novels"):
        """
        Run the complete scraping process
        
        Args:
            filename_prefix: Prefix for output filenames
        """
        self.logger.info("Starting NovelBin scraper...")
        
        # Get all novel links
        novel_urls = self.get_all_novel_links()
        
        if not novel_urls:
            self.logger.error("No novel URLs found. Exiting.")
            return
        
        # Scrape all novels
        novels_data = self.scrape_all_novels(novel_urls)
        
        # Save data
        self.save_data(novels_data, filename_prefix)
        
        self.logger.info("Scraping completed successfully!")

    def run_single_book(self, book_url: str, filename_prefix: str = "single_book"):
        """
        Scrape a single book from a provided URL
        
        Args:
            book_url: URL of the book to scrape
            filename_prefix: Prefix for output filenames
        """
        self.logger.info(f"Starting single book scraping for: {book_url}")
        
        # Scrape the single book
        novel_data = self.scrape_novel_details(book_url)
        
        if not novel_data or novel_data.get('title') is None:
            self.logger.error(f"Failed to scrape book data from {book_url}")
            return
        
        # Save data (single book as a list)
        self.save_data([novel_data], filename_prefix)
        
        self.logger.info("Single book scraping completed successfully!")


def main():
    """Main function to run the scraper with command line arguments"""
    parser = argparse.ArgumentParser(description="Scrape novels from novelbin.me")
    parser.add_argument(
        '--delay', 
        type=float, 
        default=1.0,
        help='Delay in seconds between scraping each book (default: 1.0)'
    )
    parser.add_argument(
        '--debug', 
        action='store_true',
        help='Debug mode: only scrape first page'
    )
    parser.add_argument(
        '--filename', 
        type=str, 
        default='popular_novels',
        help='Filename prefix for output files (default: popular_novels)'
    )
    parser.add_argument(
        '--book-url',
        type=str,
        help='Scrape a single book from the provided URL (e.g., https://novelbin.me/novel-book/shadow-slave)'
    )
    
    args = parser.parse_args()
    
    # Create scraper
    scraper = NovelBinScraper(delay=args.delay, debug=args.debug)
    
    # Check if single book URL is provided
    if args.book_url:
        scraper.run_single_book(args.book_url, filename_prefix=args.filename)
    else:
        scraper.run(filename_prefix=args.filename)


if __name__ == "__main__":
    main()