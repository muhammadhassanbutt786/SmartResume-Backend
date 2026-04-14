from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.resume import Resume
from app.models.job_description import JobDescription
from app.schemas.resume import ResumeResponse
from app.services.parser import extract_text, parse_resume
import uuid

router = APIRouter(prefix="/resume", tags=["resume"])

_ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.post("/upload", response_model=ResumeResponse)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in _ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")

    contents = await file.read()
    file_url = f"uploads/{uuid.uuid4()}_{file.filename}"
    raw_text = extract_text(contents, file.content_type or "")
    parsed_data = parse_resume(raw_text)

    resume = Resume(
        user_id=current_user.id,
        file_url=file_url,
        raw_text=raw_text,
        parsed_data=parsed_data,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("/parse/{resume_id}")
def get_parsed_resume(
    resume_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    return resume.parsed_data or {}


@router.post("/jd")
def submit_jd(
    text: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    jd = JobDescription(user_id=current_user.id, text=text)
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return {"id": str(jd.id), "message": "Job description saved"}
