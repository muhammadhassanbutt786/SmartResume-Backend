from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.resume import Resume
from app.models.job_description import JobDescription
from app.services import grok_service

router = APIRouter(tags=["recommendations"])


class RecommendRequest(BaseModel):
    resume_id: str
    jd_id: str


@router.post("/recommend-resume-writer")
def recommend_resume_writer(
    payload: RecommendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    jd = db.query(JobDescription).filter(JobDescription.id == payload.jd_id, JobDescription.user_id == current_user.id).first()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")

    # Auto-extract context
    location = current_user.location or "Global"
    parsed = resume.parsed_data or {}
    experience = parsed.get("experience", [])
    job_role = experience[0].get("role", "Professional") if experience else "Professional"

    try:
        result = grok_service.get_location_recommendations(location, job_role, jd.text[:500])
    except grok_service.GrokServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return result
