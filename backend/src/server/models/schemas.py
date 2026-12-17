from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class UploadResponse(BaseModel):
    job_id: str
    status: str
    user_id: str
    created_at: datetime

class ReportProcessingResponse(BaseModel):
    status: str

class InterviewTurnDetail(BaseModel):
    question: str
    answer: str
    category: str
    dimension_scores: dict[str, int]
    overall_score: float
    feedback: dict[str, str] = {}

class ComparisonData(BaseModel):
    improved: list[str] = []
    weak: list[str] = []
    practice_focus: str = ""

class ReportResponse(BaseModel):
    job_id: str
    user_id: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    interview: Optional[list[InterviewTurnDetail]] = None
    overall_score: Optional[float] = None
    dimension_scores: Optional[dict[str, float]] = None
    category_scores: Optional[dict[str, float]] = None
    weakest_dimension: Optional[str] = None
    weakest_category: Optional[str] = None
    comparison_to_prior: Optional[ComparisonData] = None

class HistoryItem(BaseModel):
    job_id: str
    created_at: datetime
    status: str
    overall_score: Optional[float] = None

class HistoryResponse(BaseModel):
    user_id: str
    interviews: list[HistoryItem]