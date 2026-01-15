import os
import httpx
from typing import Dict, Any, List
from app.interface import BaseEnricher
from dotenv import load_dotenv
# Load env variables (ensures APOLLO_API_KEY is available)
load_dotenv()
class ApolloEnricher(BaseEnricher):
    def __init__(self):
        self.api_key = os.getenv("APOLLO_API_KEY")
        # Ensure this is the correct endpoint for your Apollo plan
        self.base_url = "https://api.apollo.io/api/v1/mixed_people/api_search"
        if not self.api_key:
            print("Warning: APOLLO_API_KEY is missing.")
    def _repair_last_name(self, first_name: str, last_name: str, linkedin_url: str) -> str:
        """
        Helper: Fixes obfuscated last names (e.g., 'Ni...an') using the LinkedIn URL slug.
        """
        if not linkedin_url or "..." not in str(last_name):
            return last_name
        try:
            # Extract slug: https://www.linkedin.com/in/mahender-nirwan-123/ -> mahender-nirwan-123
            slug = linkedin_url.split("/in/")[-1].split("/")[0].lower()
            first_name_lower = first_name.lower()
            if slug.startswith(first_name_lower):
                # Remove first name from slug to find last name candidate
                # e.g. "mahender-nirwan-123" -> "nirwan-123"
                remaining = slug[len(first_name_lower):].strip("-")
                parts = remaining.split("-")
                if parts:
                    candidate = parts[0]
                    # Validate candidate against the obfuscated hint (first and last char match)
                    if (candidate and last_name and
                        candidate[0] == last_name[0].lower() and
                        candidate[-1] == last_name[-1].lower()):
                        return candidate.capitalize()
        except Exception:
            # If any parsing error occurs, strictly fall back to the original last name
            pass
        return last_name
    async def enrich_profile(self, row: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Queries Apollo for a name and returns a LIST of all matching profiles.
        """
        # 1. Get the name safely from various common CSV headers
        name = row.get('Name') or row.get('name') or row.get('First_Name')
        # If no name is found, return an immediate error in a list
        if not name:
            return [{"error": "No Name provided in input CSV", "found": False}]
        headers = {
            'X-Api-Key': self.api_key,
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Cache-Control': 'no-cache'
        }
        # 2. Update Payload: Fetch multiple records to maximize enrichment chances
        # Note: 'q_keywords' searches generally. For stricter name matching,
        # consider using specific name filters if your API plan supports it.
        payload = {
            "q_keywords": name,
            "include_similar_titles": False,
            "per_page": 10  # Corrected from 1 to 10 to fetch multiple matches
        }
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(self.base_url, json=payload, headers=headers, timeout=20.0)
                if resp.status_code != 200:
                    return [{"error": f"Apollo API {resp.status_code}", "details": resp.text}]
                data = resp.json()
                people = data.get("people", [])
                if not people:
                    return [{"found": False, "error": "No records found in Apollo"}]
                # 3. Iterate through ALL people found and format them for main.py
                results = []
                for person in people:
                    linkedin = person.get("linkedin_url", "")
                    raw_first = person.get("first_name", "N/A")
                    # Handle missing 'last_name' by checking 'last_name_obfuscated'
                    raw_last = person.get("last_name") or person.get("last_name_obfuscated", "N/A")
                    title = person.get("title", "N/A")
                    # Extract Company Name safely
                    org_data = person.get("organization") or {}
                    company = org_data.get("name", "N/A")
                    # Repair last name if it is obfuscated
                    final_last = self._repair_last_name(raw_first, raw_last, linkedin)
                    # Extract stack/keywords if available
                    # Apollo sometimes returns this as a list, sometimes None. We ensure it's a list.
                    stack = person.get("keywords") or []
                    # Construct Summary
                    headline = person.get("headline")
                    summary_text = person.get("summary")
                    # Prefer headline, fallback to summary, fallback to N/A
                    final_summary = headline if headline else (summary_text if summary_text else "N/A")
                    results.append({
                        "found": True,
                        "first_name": raw_first,
                        "last_name": final_last,
                        "role": title,       # Mapped to 'New_Role' in main.py
                        "company": company,  # Mapped to 'New_Company' in main.py
                        "stack": stack,      # Mapped to 'Tech_Stack' in main.py
                        "summary": final_summary,
                        "linkedin_url": linkedin
                    })
                return results
            except Exception as e:
                # Return exception as a list item so the CSV row is marked with the error
                return [{"error": str(e), "found": False}]