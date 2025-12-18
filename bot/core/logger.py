"""
Centralized logging configuration for the application.

This module provides a single point of configuration for all logging across the application.
It ensures consistent formatting, proper log levels, and safe directory creation.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logging() -> None:
    """
    Configure application-wide logging with dual handlers.

    This function sets up:
    - Console handler: Human-readable logs at configured level (INFO by default)
    - File handler: Detailed logs at DEBUG level with rotation

    Safety guarantees:
    - Automatically creates log directory if it doesn't exist
    - Uses UTF-8 encoding for international characters
    - Rotates log files to prevent unbounded disk usage
    - Reduces noise from verbose third-party libraries

    This function is idempotent and safe to call multiple times.
    """
    # Import settings here to make function more testable
    from bot.core.config import settings

    # Get root logger - all application loggers inherit from this
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)  # Capture all levels, handlers filter

    # Clear any existing handlers to prevent duplicates on re-initialization
    root_logger.handlers.clear()

    # Define consistent log format
    log_format = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    # Console Handler: Human-readable output at configured level
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, settings.LOG_LEVEL))
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)

    # File Handler: Comprehensive DEBUG logs with rotation
    # CRITICAL: Ensure log directory exists before creating file handler
    log_file_path: Path = settings.LOG_FILE
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = RotatingFileHandler(
        filename=str(log_file_path),
        maxBytes=settings.LOG_FILE_MAX_BYTES,
        backupCount=settings.LOG_FILE_BACKUP_COUNT,
        encoding='utf-8',
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(log_format)
    root_logger.addHandler(file_handler)

    # Noise reduction: Suppress verbose third-party library logs
    # These libraries log excessively at DEBUG/INFO, cluttering console output
    for noisy_logger in ['httpx', 'googleapiclient', 'urllib3']:
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    # Log successful initialization
    logging.info('Logging system initialized successfully')
    logging.debug(f'Log file location: {log_file_path.absolute()}')


# Initialize logging on module import
setup_logging()

# Export LOGGER instance for use throughout the application
LOGGER = logging.getLogger('bot')

__all__ = ['setup_logging', 'LOGGER']
