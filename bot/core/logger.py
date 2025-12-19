"""
Centralized logging configuration for the application.

This module provides a single point of configuration for all logging across the application.
It ensures consistent formatting, proper log levels, and safe directory creation.

Architecture:
- Console Handler: Human-readable logs at configured level (INFO by default, toggleable to DEBUG)
- App Log Handler: Comprehensive logs (INFO or DEBUG) with rotation -> logs/app.log
- Error Log Handler: ERROR and CRITICAL only with rotation -> logs/errors.log

The dual-file approach allows administrators to:
1. Review all activity in app.log
2. Focus exclusively on failures in errors.log without searching through info messages
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# Module-level references to handlers for dynamic level changes
_console_handler: logging.Handler | None = None
_app_log_handler: logging.Handler | None = None
_error_log_handler: logging.Handler | None = None


def setup_logging() -> None:
    """
    Configure application-wide logging with three handlers.

    This function sets up:
    - Console handler: Human-readable logs at configured level (INFO by default)
    - App log handler: Detailed logs at configured level with rotation (logs/app.log)
    - Error log handler: ERROR and CRITICAL only with rotation (logs/errors.log)

    Safety guarantees:
    - Automatically creates log directory if it doesn't exist
    - Uses UTF-8 encoding for international characters
    - Rotates log files to prevent unbounded disk usage
    - Reduces noise from verbose third-party libraries
    - Persists logs across restarts (append mode)

    This function is idempotent and safe to call multiple times.
    """
    global _console_handler, _app_log_handler, _error_log_handler

    from bot.core.config import settings

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    root_logger.handlers.clear()

    log_format = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, settings.LOG_LEVEL))
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)
    _console_handler = console_handler

    logs_dir = Path('logs')
    logs_dir.mkdir(parents=True, exist_ok=True)

    app_log_path = logs_dir / 'app.log'
    app_log_handler = RotatingFileHandler(
        filename=str(app_log_path),
        maxBytes=settings.LOG_FILE_MAX_BYTES,
        backupCount=settings.LOG_FILE_BACKUP_COUNT,
        encoding='utf-8',
        mode='a',
    )
    app_log_handler.setLevel(getattr(logging, settings.LOG_LEVEL))
    app_log_handler.setFormatter(log_format)
    root_logger.addHandler(app_log_handler)
    _app_log_handler = app_log_handler

    error_log_path = logs_dir / 'errors.log'
    error_log_handler = RotatingFileHandler(
        filename=str(error_log_path),
        maxBytes=settings.LOG_FILE_MAX_BYTES,
        backupCount=settings.LOG_FILE_BACKUP_COUNT,
        encoding='utf-8',
        mode='a',
    )
    error_log_handler.setLevel(logging.ERROR)
    error_log_handler.setFormatter(log_format)
    root_logger.addHandler(error_log_handler)
    _error_log_handler = error_log_handler

    for noisy_logger in ['httpx', 'googleapiclient', 'urllib3']:
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    logging.info('Logging system initialized successfully')
    logging.debug(f'App log location: {app_log_path.absolute()}')
    logging.debug(f'Error log location: {error_log_path.absolute()}')


def set_logging_level(debug: bool) -> None:
    """
    Dynamically change logging level at runtime.

    This allows administrators to toggle between INFO and DEBUG levels without restarting
    the application. Useful for investigating issues in production.

    Args:
        debug: If True, set console and app log handlers to DEBUG.
               If False, set to INFO.

    Note:
        - The error log handler always remains at ERROR level
        - Changes take effect immediately without requiring restart
        - Must call setup_logging() first before using this function
        - Only affects the 'bot' logger, not third-party libraries

    Raises:
        RuntimeError: If setup_logging() has not been called yet
    """
    if _console_handler is None or _app_log_handler is None:
        raise RuntimeError('Logging system not initialized. Call setup_logging() first.')

    target_level = logging.DEBUG if debug else logging.INFO

    # Set level only for bot logger, not root
    bot_logger = logging.getLogger('bot')
    bot_logger.setLevel(target_level)
    
    _console_handler.setLevel(target_level)
    _app_log_handler.setLevel(target_level)

    # Keep third-party libraries quiet even in debug mode
    for noisy_logger in ['pyrogram', 'googleapiclient', 'httpcore', 'httpx', 'urllib3']:
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    level_name = 'DEBUG' if debug else 'INFO'
    logging.info(f'Logging level changed to {level_name}')


def is_debug_enabled() -> bool:
    """
    Check if debug mode is currently enabled.

    Returns:
        True if console handler is at DEBUG level, False otherwise.

    Raises:
        RuntimeError: If setup_logging() has not been called yet
    """
    if _console_handler is None:
        raise RuntimeError('Logging system not initialized. Call setup_logging() first.')
    
    return _console_handler.level == logging.DEBUG


setup_logging()

LOGGER = logging.getLogger('bot')

__all__ = ['setup_logging', 'set_logging_level', 'is_debug_enabled', 'LOGGER']
