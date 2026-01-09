import pandas as pd
import io
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Query
from fastapi.responses import StreamingResponse
from dotenv import load_dotenv

from app.factory import EnricherFactory

load_dotenv() 

app = FastAPI(title="Alumni Enrichment Factory API")

@app.post("/enrich")
async def enrich_csv(
    file: UploadFile = File(...),
    provider: str = Query("grok", description="Provider to use: 'grok', 'mock', etc.")
):
    try:
        enricher = EnricherFactory.get_enricher(provider)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a CSV.")
    
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))
    
    enriched_results = []
    
    rows_to_process = df.to_dict(orient="records")
    
    for row in rows_to_process:
        data = await enricher.enrich_profile(row)
        
        clean_row = row.copy()
        if "error" not in data:
            clean_row['New_Role'] = data.get('role', 'N/A')
            clean_row['New_Company'] = data.get('company', 'N/A')
            clean_row['Tech_Stack'] = ", ".join(data.get('stack', []))
            clean_row['Summary'] = data.get('summary', 'N/A')
        else:
            clean_row['Enrichment_Error'] = data['error']
            
        enriched_results.append(clean_row)

    output_df = pd.DataFrame(enriched_results)
    stream = io.StringIO()
    output_df.to_csv(stream, index=False)
    
    response = StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv"
    )
    response.headers["Content-Disposition"] = "attachment; filename=enriched_alumni.csv"
    
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)