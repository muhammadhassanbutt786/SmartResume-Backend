from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.resume import Resume
from app.models.job_description import JobDescription
from app.models.analysis_result import AnalysisResult
from app.schemas.analysis import AnalysisRequest, AnalysisResponse, ATSResult
from app.services import grok_service, ats_engine

router = APIRouter(tags=["analysis"])


@router.post("/analyze-resume", response_model=AnalysisResponse)
def analyze_resume(
    payload: AnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    jd = db.query(JobDescription).filter(JobDescription.id == payload.jd_id, JobDescription.user_id == current_user.id).first()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")

    try:
        result = grok_service.analyze_resume(resume.raw_text or "", jd.text)
        ATSResult(**result)
    except Exception:
        result = ats_engine.compute_local_ats_score(resume.raw_text or "", jd.text)

    record = AnalysisResult(
        resume_id=payload.resume_id,
        jd_id=payload.jd_id,
        ats_score=result["ats_score"],
        result_json=result,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post("/improve-resume")
def improve_resume(
    payload: AnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    jd = db.query(JobDescription).filter(JobDescription.id == payload.jd_id, JobDescription.user_id == current_user.id).first()

    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found")

    try:
        result = grok_service.improve_resume(resume.raw_text or "", jd.text)
    except grok_service.GrokServiceError as e:
        raise HTTPException(status_code=502, detail=str(e))

    return result
