# import os
# import json
# import asyncio
# from typing import Dict, Any, List
# from apify_client import ApifyClient
# from app.interface import BaseEnricher
# from dotenv import load_dotenv

# load_dotenv()

# class ApifyEnricher(BaseEnricher):
#     def __init__(self):
#         self.api_key = os.getenv("APIFY_API_KEY") # Ensure this is your Apify Token
#         # Use the specialized LinkedIn enrichment actor
#         self.actor_id = "anchor/linkedin-profile-enrichment"
        
#         if not self.api_key:
#             print("Warning: APIFY_API_TOKEN is missing.")
        
#         self.client = ApifyClient(self.api_key)

#     async def enrich_profile(self, row: Dict[str, Any]) -> List[Dict[str, Any]]:
#         """
#         Takes a row containing a 'linkedin_url', runs the Apify Actor,
#         and returns the full JSON data.
#         """
#         # 1. Capture the LinkedIn URL from the input variable
#         linkedin_url = row.get("linkedin_url") or row.get("Linkedin_URL")

#         if not linkedin_url:
#             return [{"error": "No LinkedIn URL provided", "found": False}]

#         # 2. Prepare the Actor input (Apify actors usually expect an array of URLs)
#         run_input = {
#             "startUrls": [
#                 { "url": linkedin_url }
#             ]
#         }

#         try:
#             # 3. Call the Actor and wait for it to finish (offloading to a thread for async safety)
#             # call() is a synchronous blocking call in the SDK, so we run it in a thread
#             run = await asyncio.to_thread(
#                 self.client.actor(self.actor_id).call, 
#                 run_input=run_input
#             )

#             # 4. Fetch the results from the dataset
#             dataset_items = self.client.dataset(run["defaultDatasetId"]).list_items().items
            
#             # Print to console as requested
#             print(f"\n--- APIFY DATA RECEIVED FOR: {linkedin_url} ---")
#             print(json.dumps(dataset_items, indent=4))
#             print("-------------------------------------------\n")

#             return dataset_items

#         except Exception as e:
#             return [{"error": str(e), "found": False}]

# # --- QUICK TEST BLOCK ---
# if __name__ == "__main__":
#     # Example usage with a single ID/URL variable
#     test_id_url = "https://www.linkedin.com/in/williamhgates"
    
#     enricher = ApifyEnricher()
#     # Mocking the row input
#     asyncio.run(enricher.enrich_profile({"linkedin_url": test_id_url}))

#updated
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