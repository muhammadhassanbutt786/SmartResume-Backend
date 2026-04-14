from pydantic import BaseModel, Field
from uuid import UUID
from typing import Any
import datetime


class AnalysisRequest(BaseModel):
    resume_id: UUID
    jd_id: UUID


class ATSResult(BaseModel):
    ats_score: int = Field(..., ge=0, le=100)
    keyword_match_percentage: int
    matched_skills: list[str]
    missing_keywords: list[str]
    experience_match: str
    formatting_issues: list[str]
    improvement_suggestions: list[str]


class AnalysisResponse(BaseModel):
    id: UUID
    resume_id: UUID
    jd_id: UUID
    ats_score: int
    result_json: dict[str, Any]
    created_at: datetime.datetime

    class Config:
        from_attributes = True
