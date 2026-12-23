import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import InvalidTokenError

from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.config import settings


# ==========================================
# PASSWORD HASHER CONFIGURATION
# ==========================================

password_hasher = PasswordHash(
    (Argon2Hasher(),)
)


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password: str) -> str:

    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    return password_hasher.verify(
        plain_password,
        hashed_password
    )


# ==========================================
# JWT ACCESS TOKEN
# ==========================================

def create_access_token(
    user_id: int,
    session_id: str
) -> str:

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "nbf": now,
        "exp": expires_at,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )


# ==========================================
# JWT VALIDATION
# ==========================================

def decode_access_token(token: str) -> dict:

    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        issuer=settings.JWT_ISSUER,
        audience=settings.JWT_AUDIENCE,
        options={
            "require": [
                "sub",
                "sid",
                "type",
                "jti",
                "iat",
                "nbf",
                "exp",
                "iss",
                "aud"
            ]
        }
    )

    if payload.get("type") != "access":

        raise InvalidTokenError(
            "Invalid token type"
        )

    try:

        user_id = int(payload["sub"])

        if user_id <= 0:
            raise ValueError("Invalid user ID")

        uuid.UUID(payload["sid"])

    except (ValueError, TypeError, AttributeError):

        raise InvalidTokenError(
            "Invalid token claims"
        )

    return payload


# ==========================================
# REFRESH TOKEN GENERATION
# ==========================================

def generate_refresh_token() -> str:

    return secrets.token_urlsafe(48)


# ==========================================
# REFRESH TOKEN HASHING
# ==========================================

def hash_refresh_token(token: str) -> str:

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# ==========================================
# REFRESH TOKEN EXPIRATION
# ==========================================

def get_refresh_token_expiry() -> datetime:

    return datetime.now(timezone.utc) + timedelta(
        hours=settings.REFRESH_TOKEN_EXPIRE_HOURS
    )