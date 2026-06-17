"""
Simple API key authentication.

All /pos and /erp endpoints require an "X-API-Key" header matching
settings.api_key. /health and / (root) remain public so load balancers
and uptime checks work without credentials.

This is intentionally lightweight (no Azure AD / AWS Cognito / OAuth
provider required) — suitable for an internal middleware service that
sits behind your ASP.NET app and is not exposed directly to the public
internet. Set AUTH_ENABLED=False in .env to disable during local dev.

Usage in a router:

    from fastapi import Depends
    from app.auth import require_api_key

    router = APIRouter(prefix="/inventory", dependencies=[Depends(require_api_key)])
"""

import secrets as secrets_module

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings
from app.logging_config import logger

_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(x_api_key: str | None = Security(_api_key_header)) -> None:
    """FastAPI dependency that enforces the X-API-Key header.

    Using APIKeyHeader (rather than a plain Header parameter) registers
    an API key security scheme in the OpenAPI schema, so Swagger UI
    shows an "Authorize" button for entering the key once and reusing
    it across all protected endpoints.
    """
    if not settings.auth_enabled:
        return

    expected = settings.api_key.get_secret_value()
    if not x_api_key or not secrets_module.compare_digest(x_api_key, expected):
        logger.warning("Rejected request with missing/invalid API key")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key. Send it via the 'X-API-Key' header.",
        )
