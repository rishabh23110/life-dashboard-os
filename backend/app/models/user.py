import uuid
from datetime import datetime, timezone
from typing import Annotated, Optional
import enum

from beanie import Document, Indexed
from pydantic import Field, EmailStr


class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    email: Annotated[str, Indexed(unique=True)]
    username: Annotated[str, Indexed(unique=True)]
    full_name: str
    hashed_password: Optional[str] = None
    role: UserRole = UserRole.USER
    is_active: bool = True
    is_verified: bool = False
    verification_token: Optional[str] = None
    avatar_url: Optional[str] = None
    timezone: str = "UTC"
    onboarding_completed: bool = False
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "users"
        use_state_management = True

    async def save_updated(self) -> "User":
        self.updated_at = _now()
        return await self.save()


class UserSession(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    refresh_token_hash: Annotated[str, Indexed(unique=True)]
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    is_active: bool = True
    last_used_at: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "sessions"
        indexes = [
            [("user_id", 1)],
            [("refresh_token_hash", 1)],
        ]
