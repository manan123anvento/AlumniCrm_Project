# import os
# import json
# import httpx
# import re
# from typing import Dict, Any
# from app.interface import BaseEnricher
# from dotenv import load_dotenv

# load_dotenv()

# class GrokEnricher(BaseEnricher):
#     def __init__(self):
#         self.api_key = os.getenv("OPENROUTER_API_KEY")
#         self.model = "x-ai/grok-4.1-fast" 
#         self.base_url = "https://openrouter.ai/api/v1/chat/completions"

#     def _clean_json(self, text: str) -> str:
#         text = re.sub(r'```json\s*', '', text)
#         text = re.sub(r'```', '', text)
#         return text.strip()

#     async def enrich_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
#         first = row.get('First_Name', '')
#         last = row.get('Last_Name', '')
#         full_name = f"{first} {last}".strip()
        
#         if not full_name:
#             full_name = row.get('Name', '')

#         if not full_name:
#             return {"error": "No Name provided"}

#         # --- UPDATED PROMPT: Forces multiple results ---
#         prompt = f"""
#         SEARCH TASK: Find profiles for the name "{full_name}".
        
#         Context (Use as a guide, but do not limit results to this):
#         - Potential Education: {row.get('Degree', '')} / {row.get('Branch', '')} / {row.get('Grad_Year', '')}
#         - Potential Company: {row.get('Company', '')}
#         - Potential Location: {row.get('Location', '')}

#         INSTRUCTIONS:
#         1. Identify the person matching the specific context above (High Confidence).
#         2. ALSO find 2-4 OTHER people with the same name but different backgrounds (Medium/Low Confidence).
#         3. You MUST return at least 3 distinct records if possible.
        
#         RETURN JSON ONLY in this EXACT format:
#         {{
#             "records": [
#                 {{
#                     "role": "Current Title",
#                     "company": "Current Company",
#                     "stack": ["Skill1", "Skill2"],
#                     "summary": "Specific details...",
#                     "confidence": "High"
#                 }},
#                 {{
#                     "role": "Different Role",
#                     "company": "Different Company",
#                     "stack": [],
#                     "summary": "Different person details...",
#                     "confidence": "Low"
#                 }}
#             ]
#         }}
#         """

#         headers = {
#             "Authorization": f"Bearer {self.api_key}",
#             "Content-Type": "application/json"
#         }
        
#         payload = {
#             "model": self.model,
#             "messages": [{"role": "user", "content": prompt}],
#             "temperature": 0.7  # Increased to allow for broader/more diverse results
#         }

#         async with httpx.AsyncClient() as client:
#             try:
#                 resp = await client.post(self.base_url, json=payload, headers=headers, timeout=30.0)
#                 if resp.status_code != 200:
#                     return {"error": f"API {resp.status_code}"}
                
#                 content = resp.json()['choices'][0]['message']['content']
#                 return json.loads(self._clean_json(content))
#             except Exception as e:
#                 return {"error": str(e)}




import os
import json
import httpx
import re
from typing import Dict, Any
from app.interface import BaseEnricher
from dotenv import load_dotenv

load_dotenv()

class GrokEnricher(BaseEnricher):
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        self.model = "x-ai/grok-4.1-fast" 
        
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"

    def _clean_json(self, text: str) -> str:
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```', '', text)
        return text.strip()

    async def enrich_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        first = row.get('First_Name', '')
        last = row.get('Last_Name', '')
        full_name = f"{first} {last}".strip()
        
        if not full_name:
            full_name = row.get('Name', '')

        if not full_name:
            return {"error": "No Name provided"}

        # --- UPDATED PROMPT: Now explicitly asks for 'full_name' ---
        prompt = f"""
        SEARCH TASK: Find profiles for the name "{full_name}".
        
        Context (Use as a guide, but do not limit results to this):
        - Potential Education: {row.get('Degree', '')} / {row.get('Branch', '')} / {row.get('Grad_Year', '')}
        - Potential Company: {row.get('Company', '')}
        - Potential Location: {row.get('Location', '')}

        INSTRUCTIONS:
        1. Identify the person matching the specific context above (High Confidence).
        2. ALSO find 2-4 OTHER people with the same name but different backgrounds (Medium/Low Confidence).
        3. You MUST return at least 3 distinct records if possible.
        
        RETURN JSON ONLY in this EXACT format:
        {{
            "records": [
                {{
                    "full_name": "Name found on the profile",
                    "role": "Current Title",
                    "company": "Current Company",
                    "stack": ["Skill1", "Skill2"],
                    "summary": "Specific details...",
                    "confidence": "High"
                }},
                {{
                    "full_name": "Name of the other person",
                    "role": "Different Role",
                    "company": "Different Company",
                    "stack": [],
                    "summary": "Different person details...",
                    "confidence": "Low"
                }}
            ]
        }}
        """

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7  # Increased to allow for broader/more diverse results
        }

        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(self.base_url, json=payload, headers=headers, timeout=30.0)
                if resp.status_code != 200:
                    return {"error": f"API {resp.status_code}"}
                
                content = resp.json()['choices'][0]['message']['content']
                return json.loads(self._clean_json(content))
            except Exception as e:
                return {"error": str(e)}



#update 3 includes linkedin urls
