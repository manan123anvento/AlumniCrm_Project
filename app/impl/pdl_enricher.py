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
            raise ValueError("PDL_API_KEY not found in environment variables")

    async def enrich_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Expected row example:
        {
            "First_Name": "manan",
            "Last_Name": "singla",
            "Country": "india"
        }
        """
        # print("ROW RECEIVED BY ENRICHER:", row)

        first_name = row.get("First_Name")
        # print(first_name)
        
        last_name = row.get("Last_Name")
        # print(last_name)
        # country = row.get("Country", "india")

        if not first_name or not last_name:
            return {"error": "First_Name and Last_Name are required"}

        sql_query = f"""
        SELECT *
        FROM person
        WHERE first_name = '{first_name}'
        AND last_name = '{last_name}'
        """

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key
        }

        params = {
            "sql": sql_query
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.get(
                    self.base_url,
                    headers=headers,
                    params=params
                )

                data = resp.json()
                # print(data)

                if resp.status_code != 200:
                    return {
                        "error": "PDL API error",
                        "status_code": resp.status_code,
                        "details": data
                    }

                return {
                    "total": data.get("total", 0),
                    "records": data.get("data", [])
                }

            except Exception as e:
                return {"error": str(e)}