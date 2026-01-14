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
        # --- FIX: Combine First and Last Name ---
        first = row.get('First_Name', '')
        last = row.get('Last_Name', '')
        full_name = f"{first} {last}".strip()
        
        # Fallback: If 'First_Name' is empty, check for a 'Name' column
        if not full_name:
            full_name = row.get('Name', '')

        # If we still have no name, THEN return the error
        if not full_name:
            return {"error": "No Name provided"}

        # Construct the prompt with the valid full_name
        prompt = f"""
        Analyze: {full_name}, {row.get('Branch', '')} grad from Thapar Institute ({row.get('Grad_Year', '')}).
        Previous Company: {row.get('Company', '')}.
        
        Identify Current Role, Company, and Tech Stack.
        Return JSON ONLY:
        {{
            "verified": true,
            "role": "String",
            "company": "String",
            "stack": ["Skill1", "Skill2"],
            "summary": "String"
        }}
        """

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1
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
        name = row.get('Name', '')
        if not name:
            return {"error": "No Name provided"}

        prompt = f"""
        Analyze: {name}, {row.get('Branch', '')} grad from Thapar Institute ({row.get('Grad_Year', '')}), prev at {row.get('Company', '')}.
        Identify Current Role, Company, and Tech Stack.
        Return JSON ONLY:
        {{
            "verified": true/false,
            "role": "String",
            "company": "String",
            "stack": ["Skill1", "Skill2"],
            "summary": "String"
        }}
        """

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1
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