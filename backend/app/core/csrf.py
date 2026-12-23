from urllib.parse import urlsplit

from fastapi import Request, HTTPException

from app.config import settings


# ==========================================
# VERIFY TRUSTED REQUEST ORIGIN
# ==========================================

async def verify_request_origin(
    request: Request
):

    origin = request.headers.get("origin")

    # Fall back to Referer when Origin is absent.

    if origin is None:

        referer = request.headers.get("referer")

        if referer:

            parsed = urlsplit(referer)

            origin = (
                f"{parsed.scheme}://{parsed.netloc}"
            )

    if origin not in settings.AUTH_ALLOWED_ORIGINS:

        raise HTTPException(
            status_code=403,
            detail="Untrusted request origin"
        )


# ==========================================
# REQUIRE CUSTOM CSRF HEADER
# ==========================================

async def verify_csrf(
    request: Request
):

    await verify_request_origin(request)

    csrf_header = request.headers.get(
        "X-CSRF-Protection"
    )

    if csrf_header != "1":

        raise HTTPException(
            status_code=403,
            detail="CSRF protection header missing"
        )