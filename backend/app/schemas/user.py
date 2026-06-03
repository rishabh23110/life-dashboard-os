import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr
from app.models.user import UserRole


class UserPublic(BaseModel):
    id: uuid.UUID
    email: EmailStr
    username: str
    full_name: str
    role: UserRole
    is_verified: bool
    avatar_url: str | None
    timezone: str
    onboarding_completed: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: str | None = None
    timezone: str | None = None
    avatar_url: str | None = None


class UserProfileResponse(UserPublic):
    pass
