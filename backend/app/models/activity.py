import uuid
import enum
from datetime import datetime, date, timezone
from typing import Optional

from beanie import Document
from pydantic import Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class CalendarEvent(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    external_id: Optional[str] = None
    title: str
    event_type: str = "other"   # meeting | deep_work | study | other
    start_time: datetime
    end_time: datetime
    duration_minutes: int
    is_all_day: bool = False
    calendar_date: date
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "calendar_events"
        indexes = [
            [("user_id", 1), ("calendar_date", 1)],
            [("external_id", 1)],
        ]


class GitHubActivity(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    github_username: str
    activity_date: date
    commits: int = 0
    pull_requests: int = 0
    issues_opened: int = 0
    issues_closed: int = 0
    repos_contributed: int = 0
    lines_added: int = 0
    lines_deleted: int = 0
    coding_hours_estimate: float = 0.0
    languages: Optional[dict] = None
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "github_activities"
        indexes = [
            [("user_id", 1), ("activity_date", 1)],
        ]


class LeetCodeActivity(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    leetcode_username: str
    activity_date: date
    problems_solved: int = 0
    easy_solved: int = 0
    medium_solved: int = 0
    hard_solved: int = 0
    total_solved_cumulative: int = 0
    acceptance_rate: Optional[float] = None
    contest_participated: bool = False
    contest_rank: Optional[int] = None
    streak_days: int = 0
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "leetcode_activities"
        indexes = [
            [("user_id", 1), ("activity_date", 1)],
        ]


class ExpenseCategory(str, enum.Enum):
    FOOD = "food"
    TRANSPORT = "transport"
    SHOPPING = "shopping"
    SUBSCRIPTIONS = "subscriptions"
    EDUCATION = "education"
    BILLS = "bills"
    HEALTH = "health"
    ENTERTAINMENT = "entertainment"
    SAVINGS = "savings"
    OTHER = "other"


class ExpenseRecord(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    amount: float
    currency: str = "USD"
    category: ExpenseCategory
    description: Optional[str] = None
    transaction_date: date
    is_recurring: bool = False
    source: str = "manual"     # manual | csv | bank
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "expense_records"
        indexes = [
            [("user_id", 1), ("transaction_date", 1)],
        ]


class FitnessRecord(Document):
    id: uuid.UUID = Field(default_factory=uuid.uuid4)
    user_id: uuid.UUID
    record_date: date
    steps: Optional[int] = None
    calories_burned: Optional[float] = None
    active_minutes: Optional[int] = None
    workout_duration_minutes: Optional[int] = None
    workout_type: Optional[str] = None
    sleep_hours: Optional[float] = None
    sleep_quality: Optional[int] = None       # 1-10
    resting_heart_rate: Optional[int] = None
    weight_kg: Optional[float] = None
    source: str = "manual"
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)

    class Settings:
        name = "fitness_records"
        indexes = [
            [("user_id", 1), ("record_date", 1)],
        ]
