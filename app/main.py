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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_fields(record: Dict) -> Dict:
    """Extracts only the fields we care about for the frontend card."""
    stack = record.get('stack', [])
    if isinstance(stack, list):
        stack = ", ".join([str(s) for s in stack])
        
    return {
        "status": "success",
        "role": record.get('role') or record.get('job_title') or "N/A",
        "company": record.get('company') or record.get('job_company_name') or "N/A",
        "location": record.get('location') or record.get('job_location_name') or "N/A",
        "linkedin": record.get('linkedin_url') or "N/A",
        "summary": record.get('summary', "N/A"),
        "tech_stack": str(stack)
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
            apollo.enrich_profile(row)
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
    