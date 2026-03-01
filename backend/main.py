import os
import sys
import time
import uuid
import shutil
from typing import List

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Veridex", description="AI image forensics API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# In-memory store; capped at 200 entries to prevent unbounded growth
_RESULTS: dict = {}
_MAX_RESULTS = 200


class InsightDetail(BaseModel):
    channel: str
    score: float
    detail: str


class AnalysisResult(BaseModel):
    id: str
    score: int
    verdict: str          # "Likely AI-Generated" | "Inconclusive" | "Likely Authentic"
    confidence: str       # "High" | "Medium" | "Low — conflicting signals"
    risk_band: str        # "red" | "amber" | "green"
    explanation: str
    insights: List[InsightDetail]
    filename: str
    timestamp: float


def _risk_band(score: int) -> str:
    if score <= 3:
        return "red"
    if score <= 6:
        return "amber"
    return "green"


@app.get("/health")
def health():
    return {"status": "online", "version": "2.0.0"}


@app.post("/analyze/image", response_model=AnalysisResult)
async def analyze_image(file: UploadFile = File(...)):
    file_id = str(uuid.uuid4())
    ext = (file.filename or "upload").rsplit(".", 1)[-1].lower()
    if ext not in {"jpg", "jpeg", "png", "webp", "bmp", "tiff", "tif"}:
        raise HTTPException(status_code=400, detail="Unsupported image format")

    path = os.path.join(UPLOAD_DIR, f"{file_id}.{ext}")
    with open(path, "wb") as buf:
        shutil.copyfileobj(file.file, buf)

    from backend.forensic_engine.image import analyze_image_file
    raw = analyze_image_file(path)

    result = AnalysisResult(
        id=file_id,
        score=raw.get("score", 5),
        verdict=raw.get("verdict", "Inconclusive"),
        confidence=raw.get("confidence", "Low"),
        risk_band=_risk_band(raw.get("score", 5)),
        explanation=raw.get("explanation", ""),
        insights=[InsightDetail(**i) for i in raw.get("insights", [])],
        filename=file.filename or "unknown",
        timestamp=time.time(),
    )

    # Evict oldest entry if over cap
    if len(_RESULTS) >= _MAX_RESULTS:
        oldest = next(iter(_RESULTS))
        _RESULTS.pop(oldest)
    _RESULTS[file_id] = result
    return result


@app.get("/report/{report_id}", response_model=AnalysisResult)
def get_report(report_id: str):
    if report_id not in _RESULTS:
        raise HTTPException(status_code=404, detail="Report not found")
    return _RESULTS[report_id]


# Serve frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/")
async def index():
    return FileResponse("frontend/index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
