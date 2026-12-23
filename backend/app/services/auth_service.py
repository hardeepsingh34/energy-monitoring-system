import uuid
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from starlette.concurrency import run_in_threadpool

from jwt.exceptions import InvalidTokenError

from app.config import settings

from app.models.user import User
from app.models.role import Role
from app.models.refresh_token import RefreshToken

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token,
    get_refresh_token_expiry
)


# Reduce timing differences for nonexistent usernames.

DUMMY_PASSWORD_HASH = hash_password(
    secrets.token_urlsafe(32)
)


class AuthService:

    # ==========================================
    # INVALID LOGIN RESPONSE
    # ==========================================

    @staticmethod
    def invalid_credentials():

        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )


    # ==========================================
    # LOGIN
    # ==========================================

    @staticmethod
    async def login(
        db: AsyncSession,
        username: str,
        password: str,
        ip_address: str | None = None,
        user_agent: str | None = None
    ):

        # Find user and lock the database row.

        result = await db.execute(
            select(User)
            .where(User.username == username.strip())
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        user = result.scalar_one_or_none()

        # User does not exist.

        if user is None:

            await db.rollback()

            await run_in_threadpool(
                verify_password,
                password,
                DUMMY_PASSWORD_HASH
            )

            raise AuthService.invalid_credentials()

        # Verify password without blocking the event loop.

        password_valid = await run_in_threadpool(
            verify_password,
            password,
            user.password_hash
        )

        now = datetime.now(timezone.utc)

        # Check account status.

        if not user.is_active or user.is_locked:

            await db.rollback()

            raise AuthService.invalid_credentials()

        # Check temporary account lock.

        if user.locked_until is not None:

            if user.locked_until > now:

                await db.rollback()

                raise AuthService.invalid_credentials()

            # Reset expired temporary lock.

            user.locked_until = None
            user.failed_login_attempts = 0

        # Handle incorrect password.

        if not password_valid:

            user.failed_login_attempts += 1

            if (
                user.failed_login_attempts
                >= settings.MAX_LOGIN_ATTEMPTS
            ):

                user.locked_until = now + timedelta(
                    minutes=settings.LOGIN_LOCK_MINUTES
                )

            await db.commit()

            raise AuthService.invalid_credentials()

        # Successful login.

        user.failed_login_attempts = 0
        user.locked_until = None

        # Existing last_login column is timezone-naive.
        # Store UTC without timezone information.

        user.last_login = now.replace(tzinfo=None)

        # Generate session and refresh token.

        session_id = uuid.uuid4()

        refresh_token = generate_refresh_token()

        refresh_expiry = get_refresh_token_expiry()

        # Store only the refresh token hash.

        session = RefreshToken(
            session_id=session_id,
            user_id=user.id,
            token_hash=hash_refresh_token(
                refresh_token
            ),
            is_revoked=False,
            expires_at=refresh_expiry,
            ip_address=(
                ip_address[:45]
                if ip_address else None
            ),
            user_agent=(
                user_agent[:512]
                if user_agent else None
            )
        )

        db.add(session)

        # Generate JWT access token.

        access_token = create_access_token(
            user_id=user.id,
            session_id=str(session_id)
        )

        await db.commit()

        # Return authentication result.

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": (
                settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            ),
            "refresh_expires_at": refresh_expiry
        }


    # ==========================================
    # REVOKE SESSION
    # ==========================================

    @staticmethod
    async def revoke_session(
        db: AsyncSession,
        session_id: uuid.UUID
    ):

        now = datetime.now(timezone.utc)

        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.session_id == session_id,
                RefreshToken.is_revoked.is_(False)
            )
            .values(
                is_revoked=True,
                revoked_at=now
            )
        )

        # Transaction is committed by the calling method.


    # ==========================================
    # REFRESH TOKEN ROTATION
    # ==========================================

    @staticmethod
    async def refresh(
        db: AsyncSession,
        refresh_token: str,
        ip_address: str | None = None,
        user_agent: str | None = None
    ):

        # Validate refresh token input.

        if not refresh_token or len(refresh_token) > 256:

            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            )

        token_hash = hash_refresh_token(
            refresh_token
        )

        # Identify token owner.

        result = await db.execute(
            select(RefreshToken.user_id)
            .where(
                RefreshToken.token_hash == token_hash
            )
        )

        user_id = result.scalar_one_or_none()

        if user_id is None:

            await db.rollback()

            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            )

        # Lock user first to serialize session changes.

        result = await db.execute(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        user = result.scalar_one_or_none()

        if user is None:

            await db.rollback()

            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            )

        # Read and lock the refresh token.

        result = await db.execute(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        old_token = result.scalar_one_or_none()

        now = datetime.now(timezone.utc)

        if old_token is None:

            await db.rollback()

            raise HTTPException(
                status_code=401,
                detail="Invalid session"
            )

        # Detect reuse of a revoked refresh token.

        if old_token.is_revoked:

            await AuthService.revoke_session(
                db,
                old_token.session_id
            )

            await db.commit()

            raise HTTPException(
                status_code=401,
                detail=(
                    "Session revoked. "
                    "Please log in again."
                )
            )

        # Check session expiration.

        if old_token.expires_at <= now:

            await AuthService.revoke_session(
                db,
                old_token.session_id
            )

            await db.commit()

            raise HTTPException(
                status_code=401,
                detail="Session expired"
            )

        # Check account status.

        if not user.is_active or user.is_locked:

            await AuthService.revoke_session(
                db,
                old_token.session_id
            )

            await db.commit()

            raise HTTPException(
                status_code=401,
                detail="Session unavailable"
            )

        # Check temporary account lock.

        if (
            user.locked_until is not None
            and user.locked_until > now
        ):

            await db.rollback()

            raise HTTPException(
                status_code=401,
                detail="Session unavailable"
            )

        # Preserve original session ID and expiration.

        session_id = old_token.session_id

        session_expiry = old_token.expires_at

        # Revoke previous refresh token.

        old_token.is_revoked = True
        old_token.revoked_at = now

        # Generate replacement refresh token.

        new_refresh_token = generate_refresh_token()

        new_token = RefreshToken(
            session_id=session_id,
            user_id=user.id,
            token_hash=hash_refresh_token(
                new_refresh_token
            ),
            is_revoked=False,
            expires_at=session_expiry,
            ip_address=(
                ip_address[:45]
                if ip_address else None
            ),
            user_agent=(
                user_agent[:512]
                if user_agent else None
            )
        )

        db.add(new_token)

        # Generate replacement access token.

        access_token = create_access_token(
            user_id=user.id,
            session_id=str(session_id)
        )

        await db.commit()

        # Return NEW refresh token and ORIGINAL expiry.

        return {
            "access_token": access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": (
                settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
            ),
            "refresh_expires_at": session_expiry
        }


    # ==========================================
    # VALIDATE ACCESS TOKEN AND SESSION
    # ==========================================

    @staticmethod
    async def validate_session(
        db: AsyncSession,
        access_token: str
    ) -> User:

        # Validate JWT signature and claims.

        try:

            payload = decode_access_token(
                access_token
            )

            user_id = int(payload["sub"])

            session_id = uuid.UUID(
                payload["sid"]
            )

        except (
            InvalidTokenError,
            ValueError,
            TypeError,
            KeyError
        ):

            raise HTTPException(
                status_code=401,
                detail="Invalid or expired access token",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        # Load user, role and permissions.

        result = await db.execute(
            select(User)
            .options(
                selectinload(User.role)
                .selectinload(Role.permissions)
            )
            .where(User.id == user_id)
            .execution_options(populate_existing=True)
        )

        user = result.scalar_one_or_none()

        now = datetime.now(timezone.utc)

        # Check account availability.

        if (
            user is None
            or not user.is_active
            or user.is_locked
        ):

            raise HTTPException(
                status_code=401,
                detail="Account unavailable",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        # Check temporary account lock.

        if (
            user.locked_until is not None
            and user.locked_until > now
        ):

            raise HTTPException(
                status_code=401,
                detail="Account unavailable",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        # Verify active database session.

        result = await db.execute(
            select(RefreshToken.id)
            .where(
                RefreshToken.session_id == session_id,
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
                RefreshToken.expires_at > now
            )
            .limit(1)
        )

        active_session = result.scalar_one_or_none()

        if active_session is None:

            raise HTTPException(
                status_code=401,
                detail="Session expired or revoked",
                headers={
                    "WWW-Authenticate": "Bearer"
                }
            )

        return user


    # ==========================================
    # GET CURRENT USER INFORMATION
    # ==========================================

    @staticmethod
    async def get_current_user(
        db: AsyncSession,
        access_token: str
    ):

        user = await AuthService.validate_session(
            db,
            access_token
        )

        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role.name,
            "permissions": sorted({
                permission.name
                for permission in user.role.permissions
            }),
            "is_active": user.is_active
        }


    # ==========================================
    # LOGOUT CURRENT SESSION
    # ==========================================

    @staticmethod
    async def logout(
        db: AsyncSession,
        refresh_token: str | None
    ):

        if not refresh_token or len(refresh_token) > 256:

            return

        token_hash = hash_refresh_token(
            refresh_token
        )

        # Identify the session.

        result = await db.execute(
            select(
                RefreshToken.user_id,
                RefreshToken.session_id
            )
            .where(
                RefreshToken.token_hash == token_hash
            )
        )

        token_data = result.one_or_none()

        if token_data is None:

            await db.rollback()

            return

        # Lock user to serialize session changes.

        result = await db.execute(
            select(User.id)
            .where(
                User.id == token_data.user_id
            )
            .with_for_update()
        )

        if result.scalar_one_or_none() is None:

            await db.rollback()

            return

        # Revoke current session.

        await AuthService.revoke_session(
            db,
            token_data.session_id
        )

        await db.commit()


    # ==========================================
    # LOGOUT ALL SESSIONS
    # ==========================================

    @staticmethod
    async def logout_all(
        db: AsyncSession,
        access_token: str
    ):

        # Validate current session.

        user = await AuthService.validate_session(
            db,
            access_token
        )

        user_id = user.id

        # Lock user before revoking sessions.

        result = await db.execute(
            select(User.id)
            .where(User.id == user_id)
            .with_for_update()
        )

        if result.scalar_one_or_none() is None:

            await db.rollback()

            raise HTTPException(
                status_code=401,
                detail="Account unavailable"
            )

        # Revalidate after acquiring the lock.

        await AuthService.validate_session(
            db,
            access_token
        )

        now = datetime.now(timezone.utc)

        # Revoke every active session for this user.

        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False)
            )
            .values(
                is_revoked=True,
                revoked_at=now
            )
        )

        await db.commit()