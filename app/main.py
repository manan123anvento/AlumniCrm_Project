









# import pandas as pd
# import io
# import asyncio
# from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from typing import List, Dict, Any
# from dotenv import load_dotenv
# from mangum import Mangum
# from sqlalchemy.orm import Session

# # Updated imports
# from app.database import engine, SessionLocal, Base, get_db
# from app.models import Alumni, EnrichmentCandidate 
# from app.factory import EnricherFactory

# load_dotenv() 

# # Create tables
# Base.metadata.create_all(bind=engine)

# app = FastAPI(title="Alumni Enrichment (Normalized DB)")

# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # --- Helper to extract clean dict ---
# def extract_fields(record: Dict) -> Dict:
#     skills = record.get('skills') or record.get('stack') or []
#     if isinstance(skills, list):
#         tech_string = ", ".join([str(s) for s in skills[:10]])
#     else:
#         tech_string = str(skills) if skills else ""

#     return {
#         "full_name": record.get('full_name') or record.get('fullName') or record.get('name') or "N/A",
#         "role": record.get('job_title') or record.get('role') or record.get('headline') or "N/A",
#         "company": record.get('job_company_name') or record.get('company') or "N/A",
#         "linkedin": record.get('linkedin_url') or record.get('profileUrl') or record.get('url') or "N/A",
#         "summary": record.get('summary') or record.get('about') or "N/A",
#         "tech_stack": tech_string
#     }

# def normalize_provider_data(data: Any) -> List[Dict[str, Any]]:
#     results = []
#     if isinstance(data, list):
#         for record in data:
#             if isinstance(record, dict):
#                 if "error" in record:
#                     # Skip or handle errors as needed
#                     pass
#                 else:
#                     results.append(extract_fields(record))
#     elif isinstance(data, dict):
#         if "error" not in data:
#             records = data.get("records") or data.get("data")
#             if records and isinstance(records, list):
#                 for record in records:
#                     results.append(extract_fields(record))
#             else:
#                 results.append(extract_fields(data))
    
#     return results


# # --- HELPER: Save a Single Candidate (Duplicate Proof) ---
# def save_candidate_to_db(db: Session, parent_id: int, source: str, data: Dict):
#     """Creates a new row in EnrichmentCandidate table ONLY if it doesn't already exist."""
    
#     # 1. CHECK: Does this exact role & company already exist for this person?
#     existing_entry = db.query(EnrichmentCandidate).filter(
#         EnrichmentCandidate.owner_id == parent_id,
#         EnrichmentCandidate.role == data.get("role"),
#         EnrichmentCandidate.company == data.get("company")
#     ).first()

#     # 2. IF FOUND: Stop! Do not add it again.
#     if existing_entry:
#         print(f"   [SKIP] Duplicate found: {data.get('role')} at {data.get('company')}")
#         return

#     # 3. IF NEW: Go ahead and save it.
#     new_candidate = EnrichmentCandidate(
#         owner_id=parent_id,
#         source=source,
#         full_name=data.get("full_name"),
#         role=data.get("role"),
#         company=data.get("company"),
#         linkedin_url=data.get("linkedin"),
#         summary=data.get("summary"),
#         tech_stack=data.get("tech_stack")
#     )
#     db.add(new_candidate)
#     db.commit()

# # --- MAIN ENDPOINT ---
# @app.post("/enrich")
# async def enrich_json(
#     file: UploadFile = File(...), 
#     db: Session = Depends(get_db)
# ) -> List[Dict[str, Any]]:
    
#     # 1. Setup Providers
#     try:
#         grok = EnricherFactory.get_enricher("grok")
#         apify = EnricherFactory.get_enricher("apify")
#     except ValueError as e:
#         raise HTTPException(status_code=400, detail=f"Config Error: {str(e)}")

#     # 2. Parse CSV
#     if not file.filename.endswith('.csv'):
#         raise HTTPException(status_code=400, detail="Invalid file. Please upload CSV.")
    
#     content = await file.read()
#     try:
#         df = pd.read_csv(io.BytesIO(content))
#     except Exception:
#         raise HTTPException(status_code=400, detail="Could not parse CSV file.")
    
#     rows = df.to_dict(orient="records")
#     final_response = []
    
#     for row in rows:
#         # Extract Identifiers
#         csv_alumni_id = str(row.get("Alumni_ID", "N/A"))
#         first_name = row.get('First_Name', '')
#         last_name = row.get('Last_Name', '')
#         full_name = f"{first_name} {last_name}".strip() or row.get('Name', 'Unknown Alumni')
#         grad_year = str(row.get("Grad_Year", "N/A"))
#         original_company = row.get('Company') or row.get('original_company') or "Thapar Institute"
            
#         # --- STEP A: PARENT (ALUMNI) ---
#         db_alumni = db.query(Alumni).filter(Alumni.alumni_id == csv_alumni_id).first()
        
#         if not db_alumni:
#             db_alumni = Alumni(
#                 alumni_id=csv_alumni_id,
#                 full_name=full_name,
#                 grad_year=grad_year,
#                 original_company=original_company
#             )
#             db.add(db_alumni)
#             db.commit()
#             db.refresh(db_alumni)

#         # --- STEP B: ENRICHMENT ---
        
#         # 1. Grok Search
#         grok_raw = await grok.enrich_profile(row)
#         grok_normalized = normalize_provider_data(grok_raw)
        
#         # 2. Logic: Find URL for Apify
#         found_url = row.get("linkedin_url")
#         if not found_url and grok_normalized:
#             for match in grok_normalized:
#                 url = match.get("linkedin")
#                 if url and "linkedin.com/in" in str(url):
#                     found_url = url
#                     break
        
#         # 3. Fallback Search if no URL
#         if not found_url:
#             print(f"⚠️ URL missing for {full_name}. Searching Apify...")
#             found_url = await apify.find_profile_url(full_name, original_company)
        
#         # 4. Apify Search
#         apify_normalized = []
#         if found_url:
#             print(f"✅ Verifying URL for {full_name}: {found_url}")
#             apify_raw = await apify.enrich_profile(row, url_override=found_url)
#             apify_normalized = normalize_provider_data(apify_raw)
        
#         # --- STEP C: SAVE ALL CANDIDATES TO DB ---
        
#         # Save every Grok Result
#         for candidate in grok_normalized:
#             save_candidate_to_db(db, db_alumni.id, "Grok", candidate)
            
#         # Save every Apify Result
#         for candidate in apify_normalized:
#             save_candidate_to_db(db, db_alumni.id, "Apify", candidate)
            
#         try:
#             db.commit()
#         except Exception as e:
#             print(f"Error saving candidates for {full_name}: {e}")
#             db.rollback()

#         # --- STEP D: RESPONSE ---
#         # We return the list of what we found so the frontend can display it immediately
#         alumni_card = {
#             "meta": {
#                 "id": csv_alumni_id,
#                 "db_parent_id": db_alumni.id,
#                 "name": full_name
#             },
#             "enrichment": {
#                 "Grok": grok_normalized,
#                 "Apify": apify_normalized
#             }
#         }
        
#         final_response.append(alumni_card)

#     return JSONResponse(content=final_response, headers={"Access-Control-Allow-Origin": "*"})

# handler = Mangum(app)

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="0.0.0.0", port=8000)







import pandas as pd
import io
import asyncio
import csv  # <--- NEW: Added csv library
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict, Any
from dotenv import load_dotenv
from mangum import Mangum
from sqlalchemy.orm import Session

# Updated imports
from app.database import engine, SessionLocal, Base, get_db
from app.models import Alumni, EnrichmentCandidate 
from app.factory import EnricherFactory

load_dotenv() 

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Alumni Enrichment (Normalized DB)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Helper to extract clean dict ---
def extract_fields(record: Dict) -> Dict:
    skills = record.get('skills') or record.get('stack') or []
    if isinstance(skills, list):
        tech_string = ", ".join([str(s) for s in skills[:10]])
    else:
        tech_string = str(skills) if skills else ""

    return {
        "full_name": record.get('full_name') or record.get('fullName') or record.get('name') or "N/A",
        "role": record.get('job_title') or record.get('role') or record.get('headline') or "N/A",
        "company": record.get('job_company_name') or record.get('company') or "N/A",
        "linkedin": record.get('linkedin_url') or record.get('profileUrl') or record.get('url') or "N/A",
        "summary": record.get('summary') or record.get('about') or "N/A",
        "tech_stack": tech_string,
        "confidence": record.get('confidence', "N/A") # Added confidence field
    }

def normalize_provider_data(data: Any) -> List[Dict[str, Any]]:
    results = []
    if isinstance(data, list):
        for record in data:
            if isinstance(record, dict):
                if "error" in record:
                    pass
                else:
                    results.append(extract_fields(record))
    elif isinstance(data, dict):
        if "error" not in data:
            records = data.get("records") or data.get("data")
            if records and isinstance(records, list):
                for record in records:
                    results.append(extract_fields(record))
            else:
                results.append(extract_fields(data))
    
    return results


# --- HELPER: Save a Single Candidate (Duplicate Proof) ---
def save_candidate_to_db(db: Session, parent_id: int, source: str, data: Dict):
    """Creates a new row in EnrichmentCandidate table ONLY if it doesn't already exist."""
    
    # 1. CHECK: Does this exact role & company already exist for this person?
    existing_entry = db.query(EnrichmentCandidate).filter(
        EnrichmentCandidate.owner_id == parent_id,
        EnrichmentCandidate.role == data.get("role"),
        EnrichmentCandidate.company == data.get("company")
    ).first()

    # 2. IF FOUND: Stop! Do not add it again.
    if existing_entry:
        print(f"   [SKIP] Duplicate found: {data.get('role')} at {data.get('company')}")
        return

    # 3. IF NEW: Go ahead and save it.
    new_candidate = EnrichmentCandidate(
        owner_id=parent_id,
        source=source,
        full_name=data.get("full_name"),
        role=data.get("role"),
        company=data.get("company"),
        linkedin_url=data.get("linkedin"),
        summary=data.get("summary"),
        tech_stack=data.get("tech_stack")
    )
    db.add(new_candidate)
    db.commit()

# --- MAIN ENDPOINT ---
@app.post("/enrich")
async def enrich_json(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    
    # 1. Setup Providers
    try:
        grok = EnricherFactory.get_enricher("grok")
        apify = EnricherFactory.get_enricher("apify")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Config Error: {str(e)}")

    # 2. Parse CSV
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file. Please upload CSV.")
    
    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not parse CSV file.")
    
    rows = df.to_dict(orient="records")
    final_response = []
    
    # --- NEW: List to collect data for CSV export ---
    csv_export_data = [] 

    for row in rows:
        # Extract Identifiers
        csv_alumni_id = str(row.get("Alumni_ID", "N/A"))
        first_name = row.get('First_Name', '')
        last_name = row.get('Last_Name', '')
        full_name = f"{first_name} {last_name}".strip() or row.get('Name', 'Unknown Alumni')
        grad_year = str(row.get("Grad_Year", "N/A"))
        original_company = row.get('Company') or row.get('original_company') or "Thapar Institute"
            
        # --- STEP A: PARENT (ALUMNI) ---
        db_alumni = db.query(Alumni).filter(Alumni.alumni_id == csv_alumni_id).first()
        
        if not db_alumni:
            db_alumni = Alumni(
                alumni_id=csv_alumni_id,
                full_name=full_name,
                grad_year=grad_year,
                original_company=original_company
            )
            db.add(db_alumni)
            db.commit()
            db.refresh(db_alumni)

        # --- STEP B: ENRICHMENT ---
        
        # 1. Grok Search
        grok_raw = await grok.enrich_profile(row)
        grok_normalized = normalize_provider_data(grok_raw)
        
        # 2. Logic: Find URL for Apify
        found_url = row.get("linkedin_url")
        if not found_url and grok_normalized:
            for match in grok_normalized:
                url = match.get("linkedin")
                if url and "linkedin.com/in" in str(url):
                    found_url = url
                    break
        
        # 3. Fallback Search if no URL
        if not found_url:
            print(f"⚠️ URL missing for {full_name}. Searching Apify...")
            found_url = await apify.find_profile_url(full_name, original_company)
        
        # 4. Apify Search
        apify_normalized = []
        if found_url:
            print(f"✅ Verifying URL for {full_name}: {found_url}")
            apify_raw = await apify.enrich_profile(row, url_override=found_url)
            apify_normalized = normalize_provider_data(apify_raw)
        
        # --- STEP C: SAVE ALL CANDIDATES TO DB & CSV LIST ---
        
        # Save Grok Results
        for candidate in grok_normalized:
            save_candidate_to_db(db, db_alumni.id, "Grok", candidate)
            # Add to CSV list
            csv_export_data.append({
                "Alumni_ID": csv_alumni_id,
                "Original_Name": full_name,
                "Found_Name": candidate.get("full_name"),
                "Role": candidate.get("role"),
                "Company": candidate.get("company"),
                "Source": "Grok",
                "Linkedin": candidate.get("linkedin"),
                "Summary": candidate.get("summary"),
                "Confidence": candidate.get("confidence", "N/A")
            })
            
        # Save Apify Results
        for candidate in apify_normalized:
            save_candidate_to_db(db, db_alumni.id, "Apify", candidate)
            # Add to CSV list
            csv_export_data.append({
                "Alumni_ID": csv_alumni_id,
                "Original_Name": full_name,
                "Found_Name": candidate.get("full_name"),
                "Role": candidate.get("role"),
                "Company": candidate.get("company"),
                "Source": "Apify",
                "Linkedin": candidate.get("linkedin"),
                "Summary": candidate.get("summary"),
                "Confidence": "High (Direct URL)"
            })
            
        try:
            db.commit()
        except Exception as e:
            print(f"Error saving candidates for {full_name}: {e}")
            db.rollback()

        # --- STEP D: RESPONSE ---
        alumni_card = {
            "meta": {
                "id": csv_alumni_id,
                "db_parent_id": db_alumni.id,
                "name": full_name
            },
            "enrichment": {
                "Grok": grok_normalized,
                "Apify": apify_normalized
            }
        }
        
        final_response.append(alumni_card)

    # --- NEW: Write to CSV File ---
    if csv_export_data:
        output_filename = "enrichment_results.csv"
        keys = csv_export_data[0].keys()
        try:
            with open(output_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(csv_export_data)
            print(f"✅ Successfully saved {len(csv_export_data)} rows to {output_filename}")
        except Exception as e:
            print(f"⚠️ Could not write CSV: {e}")

    return JSONResponse(content=final_response, headers={"Access-Control-Allow-Origin": "*"})

handler = Mangum(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)