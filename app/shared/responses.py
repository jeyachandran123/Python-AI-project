"""
Standard response helpers — keeps all API responses consistent.
"""


def success(data: dict | list | str, message: str = "Success") -> dict:
    return {
        "status": "success",
        "message": message,
        "data": data,
    }


def error(message: str, detail: str | None = None) -> dict:
    return {
        "status": "error",
        "message": message,
        "detail": detail,
    }


def ai_response(suggestion: str, source: str = "local-ai") -> dict:
    return {
        "status": "success",
        "suggestion": suggestion,
        "source": source,
    }
