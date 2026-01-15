import os
import httpx
from typing import Dict, Any
from app.interface import BaseEnricher
from dotenv import load_dotenv

load_dotenv()

class PDLPersonEnricher(BaseEnricher):
    def __init__(self):
        self.api_key = os.getenv("PDL_API_KEY")
        self.base_url = "https://api.peopledatalabs.com/v5/person/search"

        if not self.api_key:
            raise ValueError("PDL_API_KEY not found")

    async def enrich_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        first_name = row.get("First_Name")
        last_name = row.get("Last_Name")

        if not first_name or not last_name:
            return {"error": "First_Name and Last_Name are required"}

        # --- UPDATED QUERY: Broad search with Limit 10 ---
        sql_query = f"""
        SELECT *
        FROM person
        WHERE first_name = '{first_name}'
        AND last_name = '{last_name}'
        LIMIT 10
        """

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key
        }

        params = {"sql": sql_query}

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.get(
                    self.base_url,
                    headers=headers,
                    params=params
                )
                
                data = resp.json()

                if resp.status_code != 200:
                    return {"error": "PDL API error", "details": data}

                # Return the full list of records found
                return {
                    "total": data.get("total", 0),
                    "records": data.get("data", []) 
                }

            except Exception as e:
                return {"error": str(e)}