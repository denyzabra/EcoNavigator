"""
Structured logging for EcoNavigator.

Provides observability into agent decisions, tool calls, and system events.
Uses structured logging for easy parsing and analysis.

Example:
    >>> from src.utils.logger import get_logger
    >>> logger = get_logger(__name__)
    >>> logger.info("Agent processed request", agent_id="CommuteAgent", task="plan_route")
"""

import logging
import sys
from pathlib import Path
from typing import Any, Dict
from datetime import datetime
from config.settings import LOG_LEVEL, LOG_FORMAT, LOG_FILE


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that adds structured fields to log records.

    Outputs logs in a format suitable for parsing and analysis.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with structured fields."""
        # Add timestamp
        record.timestamp = datetime.utcnow().isoformat()

        # Add any extra fields from logger.info(..., extra={...})
        if hasattr(record, "agent_id"):
            record.msg = f"[{record.agent_id}] {record.msg}"

        return super().format(record)


def setup_logger(name: str, level: str = LOG_LEVEL) -> logging.Logger:
    """
    Setup a logger with structured formatting.

    Args:
        name: Logger name (usually __name__)
        level: Log level (DEBUG, INFO, WARNING, ERROR)

    Returns:
        Configured logger instance

    Example:
        >>> logger = setup_logger(__name__)
        >>> logger.info("System started")
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level.upper()))

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = StructuredFormatter(
        "%(levelname)s | %(name)s | %(message)s"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler (if log file path is configured)
    if LOG_FILE:
        # Create logs directory if it doesn't exist
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.FileHandler(LOG_FILE)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = StructuredFormatter(LOG_FORMAT)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get or create a logger.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Logger instance

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.info("Task completed", extra={"agent_id": "CommuteAgent"})
    """
    return setup_logger(name)


# Module-level logger for this file
logger = get_logger(__name__)
