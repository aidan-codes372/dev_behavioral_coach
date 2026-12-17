from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import uuid
import asyncio
from pathlib import Path

from server.databases.database import init_db
from server.databases.repositories import UserRepository, InterviewRepository
from server.models.schemas import UploadResponse, ReportResponse, HistoryResponse, HistoryItem
from server.processing import process_interview

app = FastAPI(title="Behavioral Interview Coach API")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/upload", response_model=UploadResponse)
async def upload_interview(file: UploadFile = File(...), user_id: str = None):
    """Upload audio file and start interview processing."""
    # Validate file is audio (accept by MIME type or file extension)
    is_audio = (file.content_type and file.content_type.startswith("audio/")) or file.filename.endswith((".mp3", ".wav", ".webm", ".m4a", ".ogg", ".flac"))
    if not is_audio:
        raise HTTPException(status_code=400, detail="File must be audio format (mp3, wav, m4a, webm, etc)")

    # Generate IDs
    if not user_id:
        user_id = str(uuid.uuid4())
    job_id = str(uuid.uuid4())

    # Get or create user
    UserRepository.get_or_create(user_id)

    # Create interview job in DB with status "processing"
    interview = InterviewRepository.create(job_id, user_id)

    # Save uploaded file to disk
    uploads_dir = Path(__file__).parent / "uploads"
    uploads_dir.mkdir(exist_ok=True)
    audio_path = uploads_dir / f"{job_id}{Path(file.filename).suffix}"

    contents = await file.read()
    with open(audio_path, "wb") as f:
        f.write(contents)

    # Start background processing task
    asyncio.create_task(process_interview(job_id, str(audio_path)))

    return UploadResponse(
        job_id=interview["job_id"],
        status=interview["status"],
        user_id=interview["user_id"],
        created_at=interview["created_at"]
    )

@app.get("/report/{job_id}", response_model=ReportResponse)
async def get_report(job_id: str):
    """Get report for an interview job."""
    interview = InterviewRepository.get(job_id)

    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    # Build response based on current status
    response = {
        "job_id": interview["job_id"],
        "user_id": interview["user_id"],
        "status": interview["status"],
        "created_at": interview["created_at"],
        "completed_at": interview["completed_at"],
    }

    # If complete, include full report
    if interview["status"] == "complete" and interview["report"]:
        report = interview["report"]
        response.update({
            "interview": report.get("turns"),
            "overall_score": report.get("overall_score"),
            "dimension_scores": report.get("dimension_scores"),
            "category_scores": report.get("category_scores"),
            "weakest_dimension": report.get("weakest_dimension"),
            "weakest_category": report.get("weakest_category"),
            "comparison_to_prior": report.get("comparison_to_prior")
        })

    return ReportResponse(**response)

@app.get("/history/{user_id}", response_model=HistoryResponse)
async def get_history(user_id: str):
    """Get interview history for a user."""
    interviews = InterviewRepository.get_history(user_id)

    history_items = [
        HistoryItem(
            job_id=i["job_id"],
            created_at=i["created_at"],
            status=i["status"],
            overall_score=i["overall_score"]
        )
        for i in interviews
    ]

    return HistoryResponse(user_id=user_id, interviews=history_items)