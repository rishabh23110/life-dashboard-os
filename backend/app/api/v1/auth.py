import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError

from app.config import settings
from app.core.auth import get_current_user
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token, create_refresh_token, decode_token,
    generate_verification_token, hash_password, hash_token, verify_password,
)
from app.models.scores import AuditLog
from app.models.user import User, UserSession
from app.schemas.auth import (
    LoginRequest, RefreshRequest, RegisterRequest,
    TokenResponse, VerifyEmailRequest,
)
from app.schemas.user import UserPublic

log = structlog.get_logger()
router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE = "refresh_token"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


async def _audit(user_id, action: str, request: Request, audit_status: str = "success", details=None):
    await AuditLog(
        user_id=user_id,
        action=action,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        status=audit_status,
        details=details,
    ).insert()


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/hour")
async def register(request: Request, body: RegisterRequest):
    if await User.find_one(User.email == body.email):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")
    if await User.find_one(User.username == body.username):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken.")

    user = User(
        email=body.email,
        username=body.username,
        full_name=body.full_name,
        hashed_password=hash_password(body.password),
        verification_token=generate_verification_token(),
    )
    await user.insert()
    await _audit(user.id, "user.register", request)
    log.info("user_registered", user_id=str(user.id), email=user.email)
    return user


@router.post("/login")
@limiter.limit("20/minute")
async def login(request: Request, response: Response, body: LoginRequest):
    user = await User.find_one(User.email == body.email)

    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        await _audit(user.id if user else None, "auth.login_failed", request, "failure", {"email": body.email})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    await UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        last_used_at=datetime.now(timezone.utc).isoformat(),
    ).insert()
    await _audit(user.id, "auth.login", request)

    _set_refresh_cookie(response, refresh_token)
    return TokenResponse(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh")
@limiter.limit("30/minute")
async def refresh_token(
    request: Request,
    response: Response,
    body: RefreshRequest | None = None,
):
    token = (body.refresh_token if body and body.refresh_token else None) or request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token provided.")

    try:
        payload = decode_token(token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.")

    token_hash = hash_token(token)
    session = await UserSession.find_one(UserSession.refresh_token_hash == token_hash, UserSession.is_active == True)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or revoked.")

    # Token rotation — invalidate old, issue new
    session.is_active = False
    await session.save()

    new_refresh = create_refresh_token(user_id)
    new_access = create_access_token(user_id)

    await UserSession(
        user_id=uuid.UUID(user_id),
        refresh_token_hash=hash_token(new_refresh),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        last_used_at=datetime.now(timezone.utc).isoformat(),
    ).insert()

    _set_refresh_cookie(response, new_refresh)
    return TokenResponse(access_token=new_access, expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)


@router.post("/logout")
async def logout(request: Request, response: Response, current_user: User = Depends(get_current_user)):
    token = request.cookies.get(REFRESH_COOKIE)
    if token:
        session = await UserSession.find_one(UserSession.refresh_token_hash == hash_token(token))
        if session:
            session.is_active = False
            await session.save()

    await _audit(current_user.id, "auth.logout", request)
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")
    return {"message": "Logged out successfully."}


@router.post("/verify-email")
async def verify_email(body: VerifyEmailRequest):
    user = await User.find_one(User.verification_token == body.token)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired verification token.")
    user.is_verified = True
    user.verification_token = None
    await user.save()
    return {"message": "Email verified successfully."}


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
