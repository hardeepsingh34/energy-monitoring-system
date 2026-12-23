from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    Header
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings

from app.database import get_db

from app.services.auth_service import AuthService

from app.core.auth_dependencies import (
    get_access_token
)

from app.core.csrf import verify_csrf

from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    CurrentUserResponse,
    MessageResponse
)
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# ==========================================
# GET CLIENT INFORMATION
# ==========================================

def get_client_information(
    request: Request
):

    ip_address = (
        request.client.host
        if request.client else None
    )

    user_agent = request.headers.get(
        "user-agent"
    )

    return ip_address, user_agent


# ==========================================
# DISABLE AUTHENTICATION RESPONSE CACHING
# ==========================================

def disable_cache(
    response: Response
):

    response.headers["Cache-Control"] = "no-store"

    response.headers["Pragma"] = "no-cache"


# ==========================================
# SET REFRESH TOKEN COOKIE
# ==========================================

def set_refresh_cookie(
    response: Response,
    refresh_token: str,
    expires_at: datetime,
):
    # Ensure the expiration timestamp is timezone-aware
    if expires_at.tzinfo is None or expires_at.utcoffset() is None:
        raise ValueError(
            "Refresh token expiration must be timezone-aware"
        )

    # Convert PostgreSQL datetime to standard UTC
    expires_at = expires_at.astimezone(timezone.utc)

    # Calculate remaining session lifetime
    now = datetime.now(timezone.utc)

    max_age = max(
        0,
        int((expires_at - now).total_seconds())
    )

    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        expires=expires_at,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/api/auth",
    )
# ==========================================
# DELETE REFRESH TOKEN COOKIE
# ==========================================

def clear_refresh_cookie(
    response: Response
):

    response.delete_cookie(

        key=settings.REFRESH_COOKIE_NAME,

        path="/api/auth",

        httponly=True,

        secure=settings.COOKIE_SECURE,

        samesite=settings.COOKIE_SAMESITE

    )


# ==========================================
# CSRF DEPENDENCY
# ==========================================

async def csrf_protection(
    request: Request,
    csrf_header: str = Header(
        default="",
        alias="X-CSRF-Protection"
    )
):

    await verify_csrf(request)


# ==========================================
# LOGIN
# ==========================================

@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(csrf_protection)]
)

async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):

    ip_address, user_agent = (
        get_client_information(request)
    )

    result = await AuthService.login(

        db=db,

        username=payload.username,

        password=payload.password,

        ip_address=ip_address,

        user_agent=user_agent

    )

    set_refresh_cookie(

        response=response,

        refresh_token=result["refresh_token"],

        expires_at=result["refresh_expires_at"]

    )

    disable_cache(response)

    # Never return refresh token in JSON.

    return TokenResponse(

        access_token=result["access_token"],

        token_type="bearer",

        expires_in=result["expires_in"]

    )


# ==========================================
# REFRESH ACCESS TOKEN
# ==========================================

@router.post(
    "/refresh",
    response_model=TokenResponse,
    dependencies=[Depends(csrf_protection)]
)

async def refresh(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):

    refresh_token = request.cookies.get(
        settings.REFRESH_COOKIE_NAME
    )

    if not refresh_token:

        raise HTTPException(
            status_code=401,
            detail="Refresh token missing"
        )

    ip_address, user_agent = (
        get_client_information(request)
    )

    try:
        result = await AuthService.refresh(
            db=db,
            refresh_token=refresh_token,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Refresh token operation failed")
        raise

    set_refresh_cookie(

        response=response,

        refresh_token=result["refresh_token"],

        expires_at=result["refresh_expires_at"]

    )

    disable_cache(response)

    return TokenResponse(

        access_token=result["access_token"],

        token_type="bearer",

        expires_in=result["expires_in"]

    )


# ==========================================
# GET CURRENT USER
# ==========================================

@router.get(
    "/me",
    response_model=CurrentUserResponse
)

async def get_me(
    response: Response,
    access_token: str = Depends(get_access_token),
    db: AsyncSession = Depends(get_db)
):

    result = await AuthService.get_current_user(

        db=db,

        access_token=access_token

    )

    disable_cache(response)

    return result


# ==========================================
# LOGOUT CURRENT SESSION
# ==========================================

@router.post(
    "/logout",
    response_model=MessageResponse,
    dependencies=[Depends(csrf_protection)]
)

async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):

    refresh_token = request.cookies.get(
        settings.REFRESH_COOKIE_NAME
    )

    await AuthService.logout(

        db=db,

        refresh_token=refresh_token

    )

    clear_refresh_cookie(response)

    disable_cache(response)

    return MessageResponse(
        message="Logged out successfully"
    )


# ==========================================
# LOGOUT ALL DEVICES
# ==========================================

@router.post(
    "/logout-all",
    response_model=MessageResponse,
    dependencies=[Depends(csrf_protection)]
)

async def logout_all(
    response: Response,
    access_token: str = Depends(get_access_token),
    db: AsyncSession = Depends(get_db)
):

    await AuthService.logout_all(

        db=db,

        access_token=access_token

    )

    clear_refresh_cookie(response)

    disable_cache(response)

    return MessageResponse(
        message="Logged out from all devices"
    )