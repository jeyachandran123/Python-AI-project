"""
Custom exceptions — raise these inside feature routes.
FastAPI will automatically return the right HTTP status code.
"""

from fastapi import HTTPException


class RecordNotFoundException(HTTPException):
    def __init__(self, entity: str, id: int):
        super().__init__(status_code=404, detail=f"{entity} with ID {id} not found")


class OllamaUnavailableException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=503,
            detail="AI engine (Ollama) is not running. Please start Ollama and try again.",  # noqa: E501
        )


class DatabaseException(HTTPException):
    def __init__(self, detail: str = "Database query failed"):
        super().__init__(status_code=500, detail=detail)


class InvalidRequestException(HTTPException):
    def __init__(self, detail: str):
        super().__init__(status_code=400, detail=detail)
