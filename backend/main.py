import os
import time
import sys
import shutil
import uuid
from typing import Optional, List

# Fix import path to allow 'backend' imports when running directly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import Forensic Engines (Placeholders for now)
# from backend.forensic_engine.image import analyze_image
# from backend.forensic_engine.audio import analyze_audio
# from backend.forensic_engine.video import analyze_video
# from backend.utils.reporting import generate_report

app = FastAPI(
    title="Veridex forensic API",
    description="API for detecting AI-generated content in Image, Audio, and Video.",
    version="1.0.0"
)

# CORS (Allow Frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Models ---
class AnalysisResult(BaseModel):
    id: str
    score: int
    risk_band: str  # "red", "amber", "green"
    media_type: str
    explanation: str
    timestamp: float
    filename: str

# --- Storage ---
# In-memory storage for MVP, or disk-based json for persistence?
# MVP Requirements: "Store raw output... Store score..."
# We will just write results to a JSON file or keep in memory for the run.
RESULTS_DB = {}
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# --- Helpers ---
def get_risk_band(score: int) -> str:
    if score <= 3: return "red"
    if score <= 6: return "amber"
    return "green"

# --- Endpoints ---

@app.get("/health")
def health_check():
    return {"status": "online", "system": "Veridex MVP"}

@app.post("/analyze/image", response_model=AnalysisResult)
async def analyze_image_endpoint(file: UploadFile = File(...)):
    # 1. Save File
    file_id = str(uuid.uuid4())
    ext = file.filename.split('.')[-1]
    path = os.path.join(UPLOAD_DIR, f"{file_id}.{ext}")
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # 2. Run Engine (Dynamic Import to avoid circular deps early on)
    from backend.forensic_engine.image import analyze_image_file
    
    start_time = time.time()
    result = analyze_image_file(path) # Returns dict {score, explanation, features}
    
    # 3. Format Response
    score = result.get("score", 5)
    
    response = AnalysisResult(
        id=file_id,
        score=score,
        risk_band=get_risk_band(score),
        media_type="image",
        explanation=result.get("explanation", "No explanation."),
        timestamp=time.time(),
        filename=file.filename
    )
    
    RESULTS_DB[file_id] = response
    return response

@app.post("/analyze/audio", response_model=AnalysisResult)
async def analyze_audio_endpoint(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = file.filename.split('.')[-1]
    path = os.path.join(UPLOAD_DIR, f"{file_id}.{ext}")
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    from backend.forensic_engine.audio import analyze_audio_file
    result = analyze_audio_file(path)
    
    score = result.get("score", 5)
    response = AnalysisResult(
        id=file_id,
        score=score,
        risk_band=get_risk_band(score),
        media_type="audio",
        explanation=result.get("explanation", "No explanation."),
        timestamp=time.time(),
        filename=file.filename
    )
    RESULTS_DB[file_id] = response
    return response

@app.post("/analyze/video", response_model=AnalysisResult)
async def analyze_video_endpoint(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = file.filename.split('.')[-1]
    path = os.path.join(UPLOAD_DIR, f"{file_id}.{ext}")
    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    from backend.forensic_engine.video import analyze_video_file
    result = analyze_video_file(path)
    
    score = result.get("score", 5)
    response = AnalysisResult(
        id=file_id,
        score=score,
        risk_band=get_risk_band(score),
        media_type="video",
        explanation=result.get("explanation", "No explanation."),
        timestamp=time.time(),
        filename=file.filename
    )
    RESULTS_DB[file_id] = response
    return response

@app.get("/report/{id}")
def get_report(id: str):
    if id not in RESULTS_DB:
        raise HTTPException(status_code=404, detail="Report not found")
    return RESULTS_DB[id]

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

# ... (Endpoints above)

# Serve Frontend
# Mount main frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")
# Mount mobile frontend
app.mount("/mobile-static", StaticFiles(directory="frontend/ios"), name="mobile-static")

@app.get("/")
async def read_index():
    return FileResponse('frontend/index.html')

@app.get("/mobile")
async def read_mobile():
    return FileResponse('frontend/ios/index.html')

@app.get("/manifest.json")
async def get_manifest():
    return FileResponse('frontend/manifest.json')

@app.get("/sw.js")
async def get_sw():
    return FileResponse('frontend/ios/sw.js', media_type='application/javascript')

@app.get("/mobile-static/icon.svg")
async def get_icon():
    return FileResponse('frontend/ios/icon.svg')

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

