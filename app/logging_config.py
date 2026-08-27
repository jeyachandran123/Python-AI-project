"""
Centralized logging configuration using loguru.

Import `logger` from this module anywhere in the app:

    from app.logging_config import logger
    logger.info("something happened")

Logs go to stdout (for container/CI log capture) and to a rotating
file under logs/ for local debugging.
"""

import sys
from pathlib import Path

from loguru import logger

from app.config import settings

# Remove the default handler so we control format/level explicitly
logger.remove()

# Console logging
logger.add(
    sys.stdout,
    level=settings.log_level,
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    ),
    colorize=True,
)

# File logging (rotates at 10 MB, keeps 5 backups)
if settings.log_file:
    try:
        log_path = Path(settings.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            str(log_path),
            level=settings.log_level,
            rotation="10 MB",
            retention=5,
            enqueue=True,
            serialize=True,
        )
    except OSError:
        logger.warning("File logging is unavailable; continuing with console logging")

__all__ = ["logger"]
