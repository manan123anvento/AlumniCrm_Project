import pandas as pd
import io
import asyncio
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
from dotenv import load_dotenv
from mangum import Mangum
from sqlalchemy.orm import Session

from app.database import engine, SessionLocal, Base, get_db
from app.models import Alumni
from app.factory import EnricherFactory

load_dotenv() 

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Alumni Enrichment (Grok -> Apify)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def extract_fields(record: Dict) -> Dict:
    skills = record.get('skills') or record.get('stack') or []
    if isinstance(skills, list):
        tech_string = ", ".join([str(s) for s in skills[:10]])
    else:
        tech_string = str(skills) if skills else ""

    loc = record.get('location_name') or record.get('location') or record.get('geo')
    if isinstance(loc, dict):
        loc = loc.get('name') or loc.get('country') or "N/A"

    return {
        "full_name": record.get('full_name') or record.get('fullName') or record.get('name') or "N/A",
        "role": record.get('job_title') or record.get('role') or record.get('headline') or "N/A",
        "company": record.get('job_company_name') or record.get('company') or "N/A",
        "location": str(loc) if loc else "N/A",
        "linkedin": record.get('linkedin_url') or record.get('profileUrl') or record.get('url') or "N/A",
        "summary": record.get('summary') or record.get('about') or "N/A",
        "tech_stack": tech_string
    }

def normalize_provider_data(data: Any) -> List[Dict[str, Any]]:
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
            records = data.get("records") or data.get("data")
            if records and isinstance(records, list):
                for record in records:
                    results.append(extract_fields(record))
            else:
                results.append(extract_fields(data))
    
    if not results:
        return [{"status": "neutral", "message": "No matching records found"}]
    return results

# --- MAIN ENDPOINT ---
@app.post("/enrich")
async def enrich_json(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    try:
        grok = EnricherFactory.get_enricher("grok")
        apify = EnricherFactory.get_enricher("apify")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Config Error: {str(e)}")

    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file. Please upload CSV.")
    
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not parse CSV file.")
    
    rows = df.to_dict(orient="records")
    final_response = []
    
    for row in rows:
        full_name = f"{row.get('First_Name', '')} {row.get('Last_Name', '')}".strip()
        if not full_name:
            full_name = row.get('Name', 'Unknown Alumni')
            
        # 1. Grok (Orchestrator)
        grok_raw = await grok.enrich_profile(row)
        grok_normalized = normalize_provider_data(grok_raw)
        
        # 2. Logic: Find URL
        found_url = row.get("linkedin_url")
        if not found_url and grok_normalized and grok_normalized[0].get("status") != "error":
            for match in grok_normalized:
                url = match.get("linkedin")
                if url and "linkedin.com/in" in str(url):
                    found_url = url
                    break
        
        # 3. Fallback Search
        if not found_url:
            company = row.get('Company') or row.get('original_company') or "Thapar Institute"
            print(f"⚠️ URL missing for {full_name}. Searching Apify...")
            found_url = await apify.find_profile_url(full_name, company)
        
        # 4. Apify (Verifier)
        apify_raw = None
        if found_url:
            print(f"✅ Found URL for {full_name}: {found_url}. Verifying...")
            apify_raw = await apify.enrich_profile(row, url_override=found_url)
        else:
            print(f"❌ Failed to find URL for {full_name} even after search.")
            apify_raw = {"error": "Skipped: Could not find LinkedIn URL via Grok or Apify Search."}

        apify_normalized = normalize_provider_data(apify_raw)

        # 5. Database Save
        best_match = {}
        if apify_normalized and apify_normalized[0].get("status") != "error":
            best_match = apify_normalized[0]
        elif grok_normalized and grok_normalized[0].get("status") != "error":
            best_match = grok_normalized[0]
        
        db_alumni = Alumni(
            alumni_id=str(row.get("Alumni_ID", "N/A")),
            full_name=full_name,
            grad_year=str(row.get("Grad_Year", "N/A")),
            original_company=str(row.get("Company", "N/A")),
            
            current_role=best_match.get("role"),
            current_company=best_match.get("company"),
            current_location=best_match.get("location"),
            linkedin_url=found_url or best_match.get("linkedin"),
            
            raw_enrichment_data={
                "Grok": grok_normalized,
                "Apify": apify_normalized
            }
        )
        
        db.add(db_alumni)
        db.commit()
        db.refresh(db_alumni)

        # 6. Response
        alumni_card = {
            "meta": {
                "id": row.get("Alumni_ID", "N/A"),
                "db_id": db_alumni.id,
                "name": full_name,
                "grad_year": row.get("Grad_Year", "N/A"),
                "original_company": row.get("Company", "N/A")
            },
            "enrichment": {
                "Grok": grok_normalized,
                "Apify": apify_normalized
            }
        }
        
        final_response.append(alumni_card)

    return JSONResponse(content=final_response, headers={"Access-Control-Allow-Origin": "*"})

handler = Mangum(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)