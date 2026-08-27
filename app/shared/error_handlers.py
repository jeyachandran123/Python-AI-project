"""Global FastAPI exception handlers with a stable, safe error contract."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_config import logger
from app.shared.exceptions import ApplicationException


def _request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    return str(request_id or uuid.uuid4())


def _error_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    message: str,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    request_id = _request_id(request)
    body: dict[str, Any] = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "request_id": request_id,
        },
        # Kept during Phase 1 for compatibility with clients that previously
        # read FastAPI's top-level ``detail`` field.
        "detail": message,
    }
    response_headers = {"X-Request-ID": request_id, **(headers or {})}
    return JSONResponse(body, status_code=status_code, headers=response_headers)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApplicationException)
    async def application_exception_handler(
        request: Request, exc: ApplicationException
    ) -> JSONResponse:
        logger.bind(
            event="application_error",
            request_id=_request_id(request),
            error_code=exc.code,
        ).warning("Request failed with a handled application error")
        return _error_response(
            request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.public_message,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            request,
            status_code=422,
            code="REQUEST_VALIDATION_FAILED",
            message="Request validation failed.",
        )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_exception_handler(
        request: Request, _exc: RateLimitExceeded
    ) -> JSONResponse:
        return _error_response(
            request,
            status_code=429,
            code="RATE_LIMIT_EXCEEDED",
            message="Too many requests. Please retry later.",
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "The request failed."
        return _error_response(
            request,
            status_code=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            message=message,
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, _exc: Exception
    ) -> JSONResponse:
        logger.bind(
            event="unhandled_error",
            request_id=_request_id(request),
            error_code="INTERNAL_SERVER_ERROR",
        ).opt(exception=_exc).error("Unhandled request exception")
        return _error_response(
            request,
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred.",
        )
