import os
import json
import asyncio
from typing import Dict, Any, List
from apify_client import ApifyClient
from app.interface import BaseEnricher
from dotenv import load_dotenv

load_dotenv()

class ApifyEnricher(BaseEnricher):
    def __init__(self):
        self.api_key = os.getenv("APIFY_API_KEY") 
        self.scraper_actor_id = "anchor/linkedin-profile-enrichment"
        self.search_actor_id = "apify/google-search-scraper"
        
        if not self.api_key:
            print("Warning: APIFY_API_KEY is missing in .env file.")
        
        self.client = ApifyClient(self.api_key)

    async def find_profile_url(self, name: str, company: str) -> str:
        """
        Searches Google for 'site:linkedin.com/in {Name} {Company}' 
        to find the correct LinkedIn URL.
        """
        query = f"site:linkedin.com/in {name} {company}"
        print(f"🔎 Apify Searching Google for: {query}...")

        run_input = {
            # FIX: 'queries' must be a single string for this actor
            "queries": query, 
            "maxPagesPerQuery": 1,
            "resultsPerPage": 1,
            "countryCode": "in" 
        }
        
        try:
            # Run Google Search Actor
            run = await asyncio.to_thread(
                self.client.actor(self.search_actor_id).call, 
                run_input=run_input
            )
            
            # Fetch results
            dataset_items = self.client.dataset(run["defaultDatasetId"]).list_items().items
            
            if dataset_items:
                for item in dataset_items:
                    organic_results = item.get("organicResults", [])
                    if organic_results:
                        first_url = organic_results[0].get("url")
                        if "linkedin.com/in" in first_url:
                            return first_url
            return None

        except Exception as e:
            print(f"❌ Apify Search Error: {e}")
            return None

    async def enrich_profile(self, row: Dict[str, Any], url_override: str = None) -> List[Dict[str, Any]]:
        """
        Scrapes a specific LinkedIn URL.
        """
        linkedin_url = url_override or row.get("linkedin_url") or row.get("Linkedin_URL") or row.get("url")

        if not linkedin_url:
            return [{"error": "No LinkedIn URL provided (Search failed)", "found": False}]

        run_input = {
            "startUrls": [
                { "url": linkedin_url }
            ]
        }

        try:
            print(f"🕷️ Apify Scraping URL: {linkedin_url}...")
            run = await asyncio.to_thread(
                self.client.actor(self.scraper_actor_id).call, 
                run_input=run_input
            )
            dataset_items = self.client.dataset(run["defaultDatasetId"]).list_items().items
            return dataset_items

        except Exception as e:
            return [{"error": str(e), "found": False}]