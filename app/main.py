import pandas as pd
import io
import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
from dotenv import load_dotenv
from mangum import Mangum

from app.factory import EnricherFactory

load_dotenv() 

app = FastAPI(title="Alumni Enrichment Factory API")

# --- HELPER: Normalize Data for JSON Output ---
def normalize_provider_data(data: Any) -> Dict[str, Any]:
    """
    Transforms raw API response into a standard format that includes 
    ALL records found by the enricher.
    """
    if not data:
        return {"status": "error", "message": "No data returned", "count": 0, "records": []}

    # 1. Handle List Input (PDL typically returns this)
    if isinstance(data, list):
        if len(data) > 0 and isinstance(data[0], dict) and "error" in data[0]:
            return {"status": "error", "message": data[0]['error'], "count": 0, "records": []}
        
        # TRANSFORM EVERY RECORD FOUND
        records = [extract_fields(item) for item in data if isinstance(item, dict)]
        return {
            "status": "success",
            "count": len(records),
            "records": records
        }

    # 2. Handle Dictionary Input (Grok/Apollo)
    elif isinstance(data, dict):
        if "error" in data:
            return {"status": "error", "message": data['error'], "count": 0, "records": []}
        
        # Pull from 'data' or 'records' keys if they exist, otherwise wrap the dict in a list
        raw_list = data.get("data") or data.get("records") or [data]
        records = [extract_fields(item) for item in raw_list if isinstance(item, dict)]
        
        return {
            "status": "success",
            "count": len(records),
            "records": records
        }
    
    return {"status": "error", "message": "Unknown data format", "count": 0, "records": []}

def extract_fields(record: Dict) -> Dict:
    """
    Standardizes fields across all providers.
    Updated to match PDL's actual JSON keys.
    """
    # PDL uses 'skills' for tech stack. We'll take the top 10.
    skills = record.get('skills') or record.get('stack') or []
    if isinstance(skills, list):
        tech_string = ", ".join([str(s) for s in skills[:10]])
    else:
        tech_string = str(skills)
        
    return {
        "full_name": record.get('full_name') or "N/A",
        # PDL uses 'job_title'
        "role": record.get('job_title') or record.get('role') or "N/A",
        # PDL uses 'job_company_name'
        "company": record.get('job_company_name') or record.get('company') or "N/A",
        # PDL uses 'location_name'
        "location": record.get('location_name') or record.get('location') or "N/A",
        "linkedin": record.get('linkedin_url') or "N/A",
        "summary": record.get('summary') or "N/A",
        "tech_stack": tech_string
    }

def normalize_provider_data(data: Any) -> List[Dict[str, Any]]:
    """
    Converts raw API response into a LIST of standard formats 
    for the frontend. Returns all available matches.
    """
    results = []

    if isinstance(data, list):
        for record in data:
            if isinstance(record, dict):
                if "error" in record:
                    results.append({"status": "error", "message": record['error']})
                else:
                    results.append(extract_fields(record))

    elif isinstance(data, dict):
        if "error" in data:
            results.append({"status": "error", "message": data['error']})
        else:
            records = data.get("records", [])
            if not records:
                results.append(extract_fields(data))
            else:
                for record in records:
                    results.append(extract_fields(record))
    
    if not results:
        return [{"status": "error", "message": "No records found"}]
        
    return results

@app.post("/enrich")
async def enrich_json(file: UploadFile = File(...)) -> List[Dict[str, Any]]:
    try:
        grok = EnricherFactory.get_enricher("grok")
        pdl = EnricherFactory.get_enricher("pdl") 
        apollo = EnricherFactory.get_enricher("apollo")      
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Config Error: {str(e)}")

    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file. Please upload CSV.")
    
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    rows = df.to_dict(orient="records")
    
    final_response = []
    
    for row in rows:
        full_name = f"{row.get('First_Name', '')} {row.get('Last_Name', '')}".strip()
        if not full_name:
            full_name = row.get('Name', 'Unknown Alumni')
        grok_res, pdl_res, apollo_res = await asyncio.gather(
            grok.enrich_profile(row),
            pdl.enrich_profile(row),
            apollo.enrich_profile(row),
            return_exceptions=True # Prevents one error from stopping everything
        )
        
        alumni_card = {
            "meta": {
                "id": row.get("Alumni_ID", "N/A"),
                "name": full_name,
                "grad_year": row.get("Grad_Year", "N/A"),
                "original_company": row.get("Company", "N/A")
            },
            "enrichment": {
                "Grok": normalize_provider_data(grok_res),
                "PeopleDataLabs": normalize_provider_data(pdl_res),
                "Apollo": normalize_provider_data(apollo_res)
            }
        }
        
        final_response.append(alumni_card)

    return JSONResponse(content=final_response, headers={"Access-Control-Allow-Origin": "*"})

handler = Mangum(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


#updated code

