from fastapi import APIRouter, HTTPException, status

from app.core.auth import CurrentUser
from app.schemas.user import UserPublic, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserPublic)
async def get_profile(current_user: CurrentUser):
    return current_user


@router.patch("/me", response_model=UserPublic)
async def update_profile(body: UserUpdate, current_user: CurrentUser):
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(current_user, field, value)
    await current_user.save()
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(current_user: CurrentUser):
    """GDPR-compliant account deletion."""
    current_user.is_active = False
    current_user.email = f"deleted_{current_user.id}@deleted.local"
    current_user.hashed_password = None
    current_user.full_name = "Deleted User"
    await current_user.save()


@router.get("/me/export")
async def export_data(current_user: CurrentUser):
    """GDPR data export — returns all user data as JSON."""
    from app.models.activity import CalendarEvent, GitHubActivity, LeetCodeActivity, ExpenseRecord, FitnessRecord
    from app.models.scores import UserScore, Insight

    async def fetch_all(model, uid):
        docs = await model.find(model.user_id == uid).to_list()
        return [d.model_dump(mode="json") for d in docs]

    return {
        "user": {
            "id": str(current_user.id),
            "email": current_user.email,
            "username": current_user.username,
        },
        "calendar_events": await fetch_all(CalendarEvent, current_user.id),
        "github_activities": await fetch_all(GitHubActivity, current_user.id),
        "leetcode_activities": await fetch_all(LeetCodeActivity, current_user.id),
        "expenses": await fetch_all(ExpenseRecord, current_user.id),
        "fitness": await fetch_all(FitnessRecord, current_user.id),
        "scores": await fetch_all(UserScore, current_user.id),
    }
