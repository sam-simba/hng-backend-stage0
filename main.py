from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
from datetime import datetime, timezone

app = FastAPI()

# Requirement: CORS header Access-Control-Allow-Origin: *
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/api/classify")
async def classify_name(name: str = Query(None)):
    # Error 400: Missing or empty name
    if not name or name.strip() == "":
        raise HTTPException(status_code=400, detail={"status": "error", "message": "Missing or empty name parameter"})
    
    # Error 422: name is not a string (FastAPI handles basic types, but we double-check)
    if not isinstance(name, str):
        raise HTTPException(status_code=422, detail={"status": "error", "message": "name is not a string"})

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"https://api.genderize.io/?name={name}")
            data = response.json()

        # Edge Cases: gender is null or count is 0
        if data.get("gender") is None or data.get("count") == 0:
            return {"status": "error", "message": "No prediction available for the provided name"}

        # Extraction and Renaming
        gender = data["gender"]
        probability = data["probability"]
        sample_size = data["count"] # Renamed count to sample_size

        # Confidence Logic: probability >= 0.7 AND sample_size >= 100
        is_confident = (probability >= 0.7) and (sample_size >= 100)

        return {
            "status": "success",
            "data": {
                "name": name,
                "gender": gender,
                "probability": probability,
                "sample_size": sample_size,
                "is_confident": is_confident,
                "processed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            }
        }

    except Exception:
        raise HTTPException(status_code=500, detail={"status": "error", "message": "Upstream server failure"})