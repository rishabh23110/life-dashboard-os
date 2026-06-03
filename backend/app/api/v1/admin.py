from fastapi import APIRouter, Query, HTTPException

from app.core.auth import AdminUser
from app.models.user import User
from app.models.scores import AuditLog

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users")
async def list_users(
    admin: AdminUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    search: str | None = Query(None),
):
    q = User.find()
    if search:
        import re
        pattern = re.compile(search, re.IGNORECASE)
        # Fetch and filter in Python for simplicity (for large scale, use MongoDB text index)
        all_users = await User.find_all().to_list()
        users = [u for u in all_users if pattern.search(u.email) or pattern.search(u.username)]
        total = len(users)
        users = users[skip: skip + limit]
    else:
        total = await User.count()
        users = await User.find().skip(skip).limit(limit).to_list()

    return {
        "total": total,
        "items": [
            {
                "id": str(u.id),
                "email": u.email,
                "username": u.username,
                "is_active": u.is_active,
                "is_verified": u.is_verified,
                "role": u.role.value,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
    }


@router.get("/stats")
async def platform_stats(admin: AdminUser):
    total = await User.count()
    active = await User.find(User.is_active == True).count()
    verified = await User.find(User.is_verified == True).count()
    return {"total_users": total, "active_users": active, "verified_users": verified}


@router.get("/audit-logs")
async def get_audit_logs(
    admin: AdminUser,
    skip: int = Query(0),
    limit: int = Query(100, le=500),
    action: str | None = Query(None),
):
    q = AuditLog.find()
    if action:
        q = q.find(AuditLog.action == action)
    logs = await q.sort(-AuditLog.created_at).skip(skip).limit(limit).to_list()
    return [
        {
            "id": str(l.id),
            "user_id": str(l.user_id) if l.user_id else None,
            "action": l.action,
            "ip_address": l.ip_address,
            "status": l.status,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.patch("/users/{user_id}/deactivate")
async def deactivate_user(user_id: str, admin: AdminUser):
    import uuid
    user = await User.find_one(User.id == uuid.UUID(user_id))
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_active = False
    await user.save()
    return {"message": "User deactivated."}
