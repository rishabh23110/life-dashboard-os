from fastapi import APIRouter
from app.api.v1 import auth, users, dashboard, integrations, chat, reports, admin

router = APIRouter()
router.include_router(auth.router)
router.include_router(users.router)
router.include_router(dashboard.router)
router.include_router(integrations.router)
router.include_router(chat.router)
router.include_router(reports.router)
router.include_router(admin.router)
