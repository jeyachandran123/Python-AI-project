from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

PUBLIC_PATH_PREFIXES = (
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/health",
    "/api/v1/health",
    "/metrics",
)


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Optional API-key protection.

    Set API_KEY in production/staging to require clients to send X-API-Key.
    Local development remains easy when API_KEY is unset.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        if _is_public_path(request.url.path) or settings.api_key is None:
            return await call_next(request)

        expected = settings.api_key.get_secret_value()
        provided = request.headers.get("X-API-Key")
        if provided != expected:
            return Response("Unauthorized", status_code=401)

        return await call_next(request)


def _is_public_path(path: str) -> bool:
    return any(path == prefix or path.startswith(f"{prefix}/") for prefix in PUBLIC_PATH_PREFIXES)
