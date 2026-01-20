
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
        # Using APIFY_API_KEY to match the naming convention of your other enrichers
        self.api_key = os.getenv("APIFY_API_KEY") 
        self.actor_id = "anchor/linkedin-profile-enrichment"
        
        if not self.api_key:
            print("Warning: APIFY_API_KEY is missing in .env file.")
        
        self.client = ApifyClient(self.api_key)

    async def enrich_profile(self, row: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generic enricher: Extracts LinkedIn URL from input row, 
        queries Apify, prints the full JSON, and returns the list of results.
        """
        # Capture the LinkedIn URL from common naming variations
        linkedin_url = row.get("linkedin_url") or row.get("Linkedin_URL") or row.get("url")

        if not linkedin_url:
            return [{"error": "No LinkedIn URL provided", "found": False}]

        run_input = {
            "startUrls": [
                { "url": linkedin_url }
            ]
        }

        try:
            # Running the blocking SDK call in a separate thread to keep the loop responsive
            run = await asyncio.to_thread(
                self.client.actor(self.actor_id).call, 
                run_input=run_input
            )

            # Fetch the items from the resulting dataset
            dataset_items = self.client.dataset(run["defaultDatasetId"]).list_items().items
            
            # Print to console for debugging/logging
            print(f"\n--- APIFY RAW DATA RECEIVED FOR: {linkedin_url} ---")
            print(json.dumps(dataset_items, indent=4))
            print("--- END OF RAW DATA ---\n")

            return dataset_items

        except Exception as e:
            return [{"error": str(e), "found": False}]