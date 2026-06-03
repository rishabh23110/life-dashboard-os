import uuid
import enum
from datetime import datetime, date, timezone
from typing import Any, Optional

from beanie import Document
from pydantic import Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ScorePeriod(str, enum.Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class BurnoutRisk(str, enum.Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class UserScore(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    period: ScorePeriod
    period_start: date
    period_end: date
    productivity_score: float = 0.0
    focus_score: float = 0.0
    learning_score: float = 0.0
    health_score: float = 0.0
    financial_health_score: float = 0.0
    burnout_risk_score: float = 0.0
    overall_life_score: float = 0.0
    burnout_risk_level: BurnoutRisk = BurnoutRisk.LOW
    metrics: Optional[dict[str, Any]] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "user_scores"
        indexes = [
            [("user_id", 1), ("period", 1), ("period_start", 1)],
        ]


class Insight(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    period: ScorePeriod
    period_start: date
    title: str
    summary: str
    recommendations: Optional[list[str]] = None
    highlights: Optional[list[str]] = None
    warnings: Optional[list[str]] = None
    raw_ai_response: Optional[str] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "insights"
        indexes = [
            [("user_id", 1), ("created_at", -1)],
        ]


class Report(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    report_type: str         # weekly | monthly
    period_start: date
    period_end: date
    file_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    status: str = "pending"  # pending | generating | ready | failed
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "reports"
        indexes = [
            [("user_id", 1), ("created_at", -1)],
        ]


class AuditLog(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: Optional[uuid.UUID] = None
    action: str
    resource: Optional[str] = None
    resource_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    status: str = "success"
    details: Optional[dict] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "audit_logs"
        indexes = [
            [("user_id", 1), ("action", 1)],
            [("created_at", -1)],
        ]


class Notification(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    type: str
    title: str
    message: str
    is_read: bool = False
    sent_email: bool = False
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "notifications"
        indexes = [
            [("user_id", 1), ("is_read", 1)],
        ]
