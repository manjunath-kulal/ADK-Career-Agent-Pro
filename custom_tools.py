"""
custom_tools.py
Enhanced Scraper using Jina Reader (r.jina.ai) to handle JavaScript-heavy sites.
This module provides a robust tool for fetching and cleaning web content.
"""

import logging
from typing import Optional

import requests
from google.adk.tools.base_tool import BaseTool

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ScraperTool(BaseTool):
    """
    A tool for scraping web content, designed to handle JavaScript-heavy sites
    by leveraging the Jina Reader API.
    """
    
    def __init__(
        self, 
        name: str = "ScraperTool", 
        description: str = "Fetches and cleans job description text from a URL."
    ):
        """
        Initializes the ScraperTool.

        Args:
            name: The name of the tool.
            description: A brief description of the tool's functionality.
        """
        super().__init__(name=name, description=description)

    def run(self, url: str) -> str:
        """
        Fetches and cleans text content from a given URL.

        It first attempts to use the Jina Reader API to handle dynamic content.
        If that fails or returns insufficient content, it falls back to a direct
        HTTP request.

        Args:
            url: The URL of the webpage to scrape.

        Returns:
            The cleaned text content of the webpage, or an error message.
        """
        # MAGIC FIX: Use Jina Reader to handle JS/Anti-bot sites
        jina_url = f"https://r.jina.ai/{url}"
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "X-Return-Format": "text"
        }
        
        try:
            # 1. Try fetching via Jina
            logger.info(f"Attempting to scrape via Jina: {url}")
            response = requests.get(jina_url, headers=headers, timeout=20)
            
            if response.status_code == 200 and len(response.text) > 100:
                return response.text
            
            logger.warning(f"Jina scraping failed or returned short content. Status: {response.status_code}")
            
            # 2. Fallback: Try direct request
            logger.info(f"Attempting direct fallback scrape: {url}")
            direct_response = requests.get(url, headers=headers, timeout=10)
            if direct_response.status_code == 200:
                 # Basic cleanup could be added here if needed, but Jina is preferred
                return direct_response.text
            
            return "Error: Content too short or blocked. Please use 'Paste Text' mode."

        except requests.RequestException as e:
            logger.error(f"Scraping error for {url}: {e}")
            return f"Error scraping URL: {str(e)}. Please use 'Paste Text' mode."
        except Exception as e:
            logger.error(f"Unexpected error scraping {url}: {e}")
            return f"Unexpected error: {str(e)}. Please use 'Paste Text' mode."