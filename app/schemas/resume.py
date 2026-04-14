from pydantic import BaseModel
from uuid import UUID
from typing import Any
import datetime


class ResumeCreate(BaseModel):
    user_id: UUID
    raw_text: str | None = None


class ResumeResponse(BaseModel):
    id: UUID
    user_id: UUID
    file_url: str | None
    parsed_data: dict[str, Any] | None
    created_at: datetime.datetime

    class Config:
        from_attributes = True
