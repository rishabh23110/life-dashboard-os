import csv
import io
import uuid
from datetime import date

import httpx
import structlog
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, status

from app.config import settings
from app.core.auth import CurrentUser
from app.core.security import encrypt_secret
from app.models.activity import ExpenseRecord, ExpenseCategory
from app.models.oauth import OAuthAccount, OAuthProvider, IntegrationStatus
from app.tasks.data_collection import sync_github_task, sync_leetcode_task, sync_calendar_task

log = structlog.get_logger()
router = APIRouter(prefix="/integrations", tags=["Integrations"])

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"


@router.get("/status")
async def get_integration_status(current_user: CurrentUser):
    accounts = await OAuthAccount.find(OAuthAccount.user_id == current_user.id).to_list()
    return {
        acc.provider.value: {
            "connected": True,
            "status": acc.status.value,
            "updated_at": acc.updated_at.isoformat(),
        }
        for acc in accounts
    }


@router.get("/google/connect")
async def google_connect(current_user: CurrentUser):
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile https://www.googleapis.com/auth/calendar.readonly",
        "access_type": "offline",
        "prompt": "consent",
        "state": str(current_user.id),
    }
    url = GOOGLE_AUTH_URL + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    return {"authorization_url": url}


@router.get("/google/callback")
async def google_callback(code: str, state: str):
    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                "grant_type": "authorization_code",
            },
        )
    if token_resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to exchange Google OAuth code.")

    tokens = token_resp.json()
    user_id = uuid.UUID(state)

    account = await OAuthAccount.find_one(
        OAuthAccount.user_id == user_id,
        OAuthAccount.provider == OAuthProvider.GOOGLE,
    )
    if account:
        account.access_token_encrypted = encrypt_secret(tokens["access_token"])
        if "refresh_token" in tokens:
            account.refresh_token_encrypted = encrypt_secret(tokens["refresh_token"])
        account.status = IntegrationStatus.ACTIVE
        await account.save()
    else:
        await OAuthAccount(
            user_id=user_id,
            provider=OAuthProvider.GOOGLE,
            provider_user_id=state,
            access_token_encrypted=encrypt_secret(tokens["access_token"]),
            refresh_token_encrypted=encrypt_secret(tokens.get("refresh_token", "")),
            scope=tokens.get("scope", ""),
        ).insert()

    sync_calendar_task.delay(str(user_id))
    return {"message": "Google Calendar connected. Syncing data..."}


@router.get("/github/connect")
async def github_connect(current_user: CurrentUser):
    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_REDIRECT_URI,
        "scope": "read:user user:email repo",
        "state": str(current_user.id),
    }
    url = GITHUB_AUTH_URL + "?" + "&".join(f"{k}={v}" for k, v in params.items())
    return {"authorization_url": url}


@router.get("/github/callback")
async def github_callback(code: str, state: str):
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_REDIRECT_URI,
            },
        )
    tokens = resp.json()
    access_token = tokens.get("access_token")
    if not access_token:
        raise HTTPException(status_code=400, detail="No access token from GitHub.")

    async with httpx.AsyncClient() as client:
        user_resp = await client.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    github_user = user_resp.json()

    user_id = uuid.UUID(state)
    account = await OAuthAccount.find_one(
        OAuthAccount.user_id == user_id,
        OAuthAccount.provider == OAuthProvider.GITHUB,
    )
    if account:
        account.access_token_encrypted = encrypt_secret(access_token)
        account.status = IntegrationStatus.ACTIVE
        await account.save()
    else:
        await OAuthAccount(
            user_id=user_id,
            provider=OAuthProvider.GITHUB,
            provider_user_id=str(github_user.get("id", "")),
            access_token_encrypted=encrypt_secret(access_token),
            extra_data={"login": github_user.get("login")},
        ).insert()

    sync_github_task.delay(str(user_id), github_user.get("login", ""))
    return {"message": "GitHub connected. Syncing activity..."}


@router.post("/leetcode/connect")
async def connect_leetcode(username: str, current_user: CurrentUser):
    sync_leetcode_task.delay(str(current_user.id), username)
    return {"message": f"LeetCode username '{username}' connected. Syncing..."}


@router.post("/expenses/csv-upload")
async def upload_expense_csv(file: UploadFile, current_user: CurrentUser):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File too large. Maximum 5MB.")

    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    created = 0
    errors = []

    for row_num, row in enumerate(reader, 1):
        try:
            amount = float(row.get("amount") or row.get("Amount") or row.get("AMOUNT", 0))
            category_str = (row.get("category") or row.get("Category") or "other").lower()
            desc = row.get("description") or row.get("Description") or row.get("memo") or ""
            date_str = row.get("date") or row.get("Date") or row.get("DATE") or ""

            try:
                txn_date = date.fromisoformat(date_str.replace("/", "-"))
            except ValueError:
                from dateutil.parser import parse as dateparse
                txn_date = dateparse(date_str).date()

            try:
                category = ExpenseCategory(category_str)
            except ValueError:
                category = ExpenseCategory.OTHER

            await ExpenseRecord(
                user_id=current_user.id,
                amount=abs(amount),
                currency="USD",
                category=category,
                description=desc[:500],
                transaction_date=txn_date,
                source="csv",
            ).insert()
            created += 1
        except Exception as e:
            errors.append(f"Row {row_num}: {str(e)}")

    return {"imported": created, "errors": errors[:10]}


@router.delete("/{provider}/disconnect")
async def disconnect_integration(provider: str, current_user: CurrentUser):
    try:
        p = OAuthProvider(provider)
    except ValueError:
        raise HTTPException(status_code=400, detail="Unknown provider.")

    account = await OAuthAccount.find_one(
        OAuthAccount.user_id == current_user.id,
        OAuthAccount.provider == p,
    )
    if not account:
        raise HTTPException(status_code=404, detail="Integration not found.")

    account.status = IntegrationStatus.REVOKED
    account.access_token_encrypted = None
    account.refresh_token_encrypted = None
    await account.save()
    return {"message": f"{provider} disconnected."}
