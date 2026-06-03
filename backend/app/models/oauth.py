import uuid
import enum
from datetime import datetime, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class OAuthProvider(str, enum.Enum):
    GOOGLE = "google"
    GITHUB = "github"


class IntegrationStatus(str, enum.Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    ERROR = "error"


class OAuthAccount(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    provider: OAuthProvider
    provider_user_id: str
    access_token_encrypted: Optional[str] = None
    refresh_token_encrypted: Optional[str] = None
    token_expires_at: Optional[str] = None
    scope: Optional[str] = None
    status: IntegrationStatus = IntegrationStatus.ACTIVE
    extra_data: Optional[dict] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "oauth_accounts"
        indexes = [
            [("user_id", 1), ("provider", 1)],
        ]
