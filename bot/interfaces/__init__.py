"""
Interface layer - Abstract protocols defining contracts between layers.

This module contains Protocol definitions (PEP 544) that define the contracts
between different layers of the application. These interfaces enable:

- Dependency inversion (depend on abstractions, not concrete implementations)
- Testability (easy to create mocks)
- Flexibility (swap implementations without changing clients)
- Type safety (mypy can verify implementations match protocols)

All interfaces use typing.Protocol to enable structural subtyping.
"""

from bot.interfaces.downloader import IDownloader
from bot.interfaces.repository import IRepository
from bot.interfaces.storage_provider import IStorageProvider

__all__ = [
    'IDownloader',
    'IRepository',
    'IStorageProvider',
]
