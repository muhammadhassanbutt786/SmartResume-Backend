from pydantic import BaseModel, EmailStr
from uuid import UUID
import datetime


class UserCreate(BaseModel):
    email: EmailStr
    location: str | None = None


class UserResponse(BaseModel):
    id: UUID
    email: str
    location: str | None
    created_at: datetime.datetime

    class Config:
        from_attributes = True
