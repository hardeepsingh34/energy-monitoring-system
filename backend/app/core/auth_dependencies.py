from fastapi import Depends, HTTPException

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db

from app.models.user import User

from app.services.auth_service import AuthService


bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="JWT Authentication"
)


# ==========================================
# EXTRACT ACCESS TOKEN
# ==========================================

async def get_access_token(
    credentials: HTTPAuthorizationCredentials | None
    = Depends(bearer_scheme)
) -> str:

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    if credentials.scheme.lower() != "bearer":

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication scheme",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    return credentials.credentials


# ==========================================
# GET AUTHENTICATED USER
# ==========================================

async def get_current_user(
    access_token: str = Depends(get_access_token),
    db: AsyncSession = Depends(get_db)
) -> User:

    return await AuthService.validate_session(
        db,
        access_token
    )