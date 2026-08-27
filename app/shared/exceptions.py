"""Safe application exceptions used by services and API handlers."""

from __future__ import annotations


class ApplicationException(Exception):
    """Base exception whose public message is safe to return to clients."""

    status_code = 500
    code = "APPLICATION_ERROR"
    message = "The request could not be completed."

    def __init__(self, message: str | None = None) -> None:
        self.public_message = message or self.message
        super().__init__(self.public_message)


class InvalidRequestException(ApplicationException):
    status_code = 400
    code = "INVALID_REQUEST"
    message = "The request is invalid."


class AuthenticationException(ApplicationException):
    status_code = 401
    code = "AUTHENTICATION_FAILED"
    message = "Authentication is required."


class AuthorizationException(ApplicationException):
    status_code = 403
    code = "AUTHORIZATION_FAILED"
    message = "You are not authorized to perform this action."


class RecordNotFoundException(ApplicationException):
    status_code = 404
    code = "RESOURCE_NOT_FOUND"

    def __init__(self, entity: str, id: int) -> None:
        super().__init__(f"{entity} with ID {id} not found")


class DatabaseException(ApplicationException):
    status_code = 500
    code = "DATABASE_ERROR"
    message = "A database operation failed."

    def __init__(self, _internal_detail: str | None = None) -> None:
        # Legacy route code may still pass an internal exception string. Never
        # expose it; the chained exception remains available to server logs.
        super().__init__(self.message)


class ExternalServiceException(ApplicationException):
    status_code = 503
    code = "EXTERNAL_SERVICE_UNAVAILABLE"
    message = "A required external service is unavailable."


class OllamaUnavailableException(ExternalServiceException):
    code = "AI_SERVICE_UNAVAILABLE"
    message = "The AI service is temporarily unavailable."


class AIServiceException(ExternalServiceException):
    code = "AI_SERVICE_ERROR"
    message = "The AI request could not be completed."
