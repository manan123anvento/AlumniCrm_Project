import os
import httpx
import json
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
                results_list = data.get("data", [])

                # PRINT EACH PERSON SEPARATELY
                print(f"\n--- FOUND {len(results_list)} PERSON(S) ---")
                for i, person in enumerate(results_list):
                    name = person.get("full_name", "Unknown Name")
                    company = person.get("job_company_name", "N/A")
                    print(f"\n>>> RECORD {i+1}: {name.upper()} ({company}) <<<")
                    # indent=4 makes it readable/separate in the terminal
                    print(json.dumps(person, indent=4)) 
                print("-------------------------------\n")

                if resp.status_code != 200:
                    return {"error": "PDL API error", "details": data}

                return results_list
                # print(type(data))

                # if resp.status_code != 200:
                #     return {
                #         "error": "PDL API error",
                #         "status_code": resp.status_code,
                #         "details": data
                #     }

                # return {
                #     "total": data.get("total", 0),
                #     "records": data.get("data", [])
                # }

            except Exception as e:
                return {"error": str(e)}


# #updated

# import os
# import httpx
# import json
# from typing import Dict, Any, List
# from app.interface import BaseEnricher
# from dotenv import load_dotenv

# load_dotenv()

# class PDLPersonEnricher(BaseEnricher):
#     def __init__(self):
#         self.api_key = os.getenv("PDL_API_KEY")
#         # The base URL for the PDL Search API
#         self.base_url = "https://api.peopledatalabs.com/v5/person/search"

#         if not self.api_key:
#             raise ValueError("PDL_API_KEY not found in environment variables")

#     async def enrich_profile(self, row: Dict[str, Any]) -> List[Dict[str, Any]]:
#         # Extract keys from CSV row
#         first_name = row.get("First_Name")
#         last_name = row.get("Last_Name")

#         if not first_name or not last_name:
#             return [{"error": "First_Name and Last_Name are required"}]

#         # Constructing the SQL query for PDL
#         sql_query = f"""
#         SELECT *
#         FROM person
#         WHERE first_name = '{first_name}'
#         AND last_name = '{last_name}'
#         """

#         headers = {
#             "Content-Type": "application/json",
#             "x-api-key": self.api_key
#         }

#         params = {"sql": sql_query,"size":100}

#         async with httpx.AsyncClient(timeout=30.0) as client:
#             try:
#                 resp = await client.get(
#                     self.base_url,
#                     headers=headers,
#                     params=params
#                 )

#                 # Convert the raw response into a Python dictionary
#                 data = resp.json()
                
#                 if resp.status_code != 200:
#                     return [{"error": "PDL API error", "details": data}]

#                 # This is the list of person objects
#                 results_list = data.get("data", [])

#                 # This print helps you see the JSON in the terminal
#                 print(f"\n--- RETURNING {len(results_list)} RECORDS IN JSON FORMAT ---")
                
#                 # We return the list directly. FastAPI will send this as JSON.
#                 print(results_list)
#                 return results_list

#             except Exception as e:
#                 return [{"error": str(e)}]