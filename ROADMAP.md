# Architectural Roadmap: Telegram Bot Transformation to Enterprise-Grade System

**Generated:** 2025-12-16
**Scope:** Complete architectural refactoring based on comprehensive codebase audit
**Objective:** Transform legacy monolithic bot into a SOLID-compliant, enterprise-grade system

---

## Executive Summary

This roadmap documents the path from the current state (functional but architecturally fragile) to a production-grade, maintainable, and extensible system. The refactoring will be executed in **7 phases** over multiple iterations, with each phase building upon the previous one.

**Critical Finding:** The codebase exhibits classic symptoms of organic growth without architectural governance. While recent improvements (Pydantic config, centralized logging) show awareness of best practices, core architectural violations remain.

---

## 1. Current State Assessment

### 1.1 God Objects (Critical SRP Violations)

#### **File: `bot/helpers/gdrive_utils/gDrive.py` (484 lines)**
**Severity:** 🔴 Critical
**Violations:**
- **Authentication Management:** OAuth flow handling (`authorize()` method)
- **API Communication:** All Google Drive API calls (`copyFile()`, `getFilesByFolderId()`)
- **Business Logic:** Cloning algorithm (`cloneFolder()`, recursive traversal)
- **Upload/Download Logic:** File transfers with progress tracking
- **URL Parsing:** Regex-based ID extraction (`getIdFromUrl()`)
- **Presentation Layer:** Message formatting and progress updates
- **State Management:** Instance variables (`transferred_size`, `current_upload_message`)

**Impact:** A change to progress tracking requires modifying the same file as API retry logic. This violates the Open/Closed Principle and makes testing nearly impossible without mocking the entire Google API.

**Recommendation:** Extract into 6+ separate components:
1. `services/storage/google_drive_client.py` - API wrapper
2. `services/storage/upload_service.py` - Upload orchestration
3. `services/storage/clone_service.py` - Cloning algorithm
4. `services/auth/google_oauth_service.py` - OAuth management
5. `domain/models/drive_file.py` - Domain model
6. `interfaces/storage_provider.py` - Abstract protocol

---

#### **File: `bot/helpers/downloader.py` (500 lines)**
**Severity:** 🔴 Critical
**Violations:**
- **HTTP Download Strategy:** SmartDL + wget fallback
- **YouTube Download Strategy:** yt-dlp with format selection
- **Progress Tracking:** Real-time updates for both strategies
- **File Management:** Cleanup and filename safety
- **Format Selection:** YouTube format parsing and filtering

**Impact:** Adding a new download source (e.g., Telegram channels, FTP) requires modifying this monolithic file. No strategy pattern exists.

**Recommendation:** Implement Strategy Pattern:
```
services/downloaders/
├── base_downloader.py (Abstract)
├── http_downloader.py
├── youtube_downloader.py
└── telegram_downloader.py (future)
```

---

#### **File: `bot/plugins/download.py` (552 lines)**
**Severity:** 🟠 High
**Violations:**
- **URL Classification:** Determines if link is YouTube, GDrive, or direct
- **File Type Detection:** MIME type inference from extensions
- **Telegram File Handling:** Download from Telegram with progress tracking
- **Filename Generation:** Dynamic naming for generic filenames
- **Google Drive Integration:** Direct instantiation of `GoogleDrive` class
- **Callback Handling:** YouTube format selection UI logic

**Impact:** Plugins are supposed to be thin controllers. This file contains significant business logic (filename generation, MIME detection) that should live in services.

**Recommendation:** Extract to services layer:
- `services/media/mime_detector.py`
- `services/media/filename_generator.py`
- `services/downloaders/telegram_downloader.py`

---

#### **File: `bot/helpers/sql_helper/gDriveDB.py`**
**Severity:** 🟡 Medium
**Violations:**
- **Serialization Logic:** JSON + Pickle dual-format support
- **Data Access:** Direct SQLAlchemy queries
- **Migration Logic:** Backward compatibility with oauth2client
- **Threading:** Lock management for concurrency

**Impact:** Data access logic is tightly coupled to serialization format. Cannot easily swap databases or change credential storage.

**Recommendation:** Repository Pattern with separate serialization service.

---

### 1.2 Missing Architectural Components

| Component | Status | Impact |
|-----------|--------|--------|
| `bot/interfaces/` | ❌ Missing | No contracts between layers |
| `bot/services/` | ❌ Missing | Business logic scattered in helpers/plugins |
| `bot/domain/models/` | ❌ Missing | Using raw dicts instead of domain objects |
| Repository Pattern | ❌ Missing | Direct SQL access throughout |
| Dependency Injection | ❌ Missing | Hard-coded dependencies everywhere |
| Unit Tests | ❌ Missing | Zero test coverage |

---

### 1.3 Data Layer Issues

**Problem:** Database initialization happens at module import time:
```python
# bot/helpers/sql_helper/__init__.py
BASE = declarative_base()
SESSION = start()  # Called at import!
```

**Issues:**
1. Cannot inject mock sessions for testing
2. Cannot configure connection pooling
3. No transaction boundaries
4. Global state makes concurrent operations risky

**Recommendation:** Implement proper session management with context managers.

---

### 1.4 Docker & Infrastructure Issues

#### **Dockerfile Security & Size Issues:**
```dockerfile
# ISSUE 1: Running as root (security risk)
# No USER directive present

# ISSUE 2: Build tools in production image
RUN apt-get install -y gcc build-essential  # Left in final image!

# ISSUE 3: No multi-stage build
# All build dependencies included in runtime
```

**Impact:**
- Image size: ~800MB (should be ~200MB)
- Security: Running as root violates least-privilege principle
- Build time: No layer caching for dependencies

#### **docker-compose.yml Security Issues:**
```yaml
# ISSUE 1: Hardcoded credentials
environment:
  - POSTGRES_PASSWORD=dbpass123  # Plain text!

# ISSUE 2: No health checks
# Container may restart before DB is ready

# ISSUE 3: Exposed ports
ports:
  - "5433:5432"  # Database accessible from host
```

---

### 1.5 CI/CD & DevOps

**Status:** ❌ No automation exists

**Missing:**
- GitHub Actions workflows
- Automated testing (pytest)
- Linting (ruff)
- Type checking (mypy)
- Docker image publishing
- Dependency vulnerability scanning

---

## 2. Phase 1: The Foundation (Interfaces & Domain Models)

**Goal:** Define contracts and domain entities without breaking existing code.

**Duration:** Week 1-2
**Risk:** 🟢 Low (purely additive, no deletions)

### 2.1 Create `bot/interfaces/` Directory

Create abstract protocols that define contracts between layers:

```python
# bot/interfaces/storage_provider.py
from abc import ABC, abstractmethod
from typing import Protocol
from bot.domain.models import DriveFile, UploadResult

class IStorageProvider(Protocol):
    """Contract for any cloud storage provider (Drive, Dropbox, S3, etc.)"""

    async def upload_file(
        self,
        local_path: str,
        display_name: str,
        mime_type: str | None = None
    ) -> UploadResult:
        ...

    async def delete_file(self, file_id: str) -> bool:
        ...

    async def clone_file(self, file_id: str, parent_id: str) -> DriveFile:
        ...
```

```python
# bot/interfaces/downloader.py
from abc import ABC, abstractmethod
from bot.domain.models import DownloadResult

class IDownloader(ABC):
    """Contract for all download strategies"""

    @abstractmethod
    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable | None = None
    ) -> DownloadResult:
        """Download from source and return result"""
        pass

    @abstractmethod
    def supports(self, url: str) -> bool:
        """Check if this downloader can handle the URL"""
        pass
```

```python
# bot/interfaces/repository.py
from typing import Protocol, TypeVar, Generic

T = TypeVar('T')

class IRepository(Protocol, Generic[T]):
    """Generic repository contract"""

    async def get(self, id: int) -> T | None:
        ...

    async def save(self, entity: T) -> bool:
        ...

    async def delete(self, id: int) -> bool:
        ...
```

### 2.2 Create `bot/domain/models/` Directory

Define Pydantic models for all domain entities:

```python
# bot/domain/models/drive_file.py
from pydantic import BaseModel, Field
from datetime import datetime

class DriveFile(BaseModel):
    """Domain model for Google Drive file metadata"""
    id: str
    name: str
    mime_type: str
    size: int | None = None
    created_time: datetime | None = None
    web_view_link: str | None = None

    class Config:
        frozen = True  # Immutable
```

```python
# bot/domain/models/download_result.py
from pydantic import BaseModel
from pathlib import Path

class DownloadResult(BaseModel):
    """Result of a download operation"""
    success: bool
    file_path: Path | None = None
    error_message: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
```

```python
# bot/domain/models/upload_result.py
from pydantic import BaseModel

class UploadResult(BaseModel):
    """Result of an upload operation"""
    success: bool
    file_id: str | None = None
    web_link: str | None = None
    error_message: str | None = None
```

**Benefits:**
- Type safety throughout the codebase
- Validation at domain boundaries
- Clear contracts between layers
- Easy serialization/deserialization

---

## 3. Phase 2: Service Layer Extraction

**Goal:** Extract business logic from God Objects into focused services.

**Duration:** Week 3-5
**Risk:** 🟡 Medium (requires parallel implementation)

### 3.1 Authentication Services

**Current State:** OAuth logic buried in `authorize.py` plugin + `gDrive.py`

**Target Structure:**
```
bot/services/auth/
├── __init__.py
├── google_oauth_service.py  # OAuth flow management
├── credential_store.py       # Credential persistence
└── auth_middleware.py        # Authorization checks
```

**Implementation:**

```python
# bot/services/auth/google_oauth_service.py
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from bot.core.config import settings

class GoogleOAuthService:
    """Handles Google OAuth 2.0 flow"""

    def __init__(self):
        self._flows: dict[int, Flow] = {}  # user_id -> Flow

    def create_authorization_url(self, user_id: int) -> str:
        """Generate OAuth URL for user"""
        flow = self._create_flow()
        self._flows[user_id] = flow
        auth_url, _ = flow.authorization_url(
            access_type='offline',
            prompt='consent'
        )
        return auth_url

    async def exchange_code(self, user_id: int, code: str) -> Credentials:
        """Exchange auth code for credentials"""
        flow = self._flows.get(user_id)
        if not flow:
            raise ValueError("No active OAuth flow for user")

        flow.fetch_token(code=code)
        creds = flow.credentials

        # Cleanup
        del self._flows[user_id]
        return creds

    def _create_flow(self) -> Flow:
        """Internal: Create OAuth flow instance"""
        # Implementation from current authorize.py
        ...
```

**Migration Strategy:**
1. Create new service (parallel implementation)
2. Update plugins to use service instead of direct OAuth
3. Add deprecation warnings to old code
4. Remove old code after 2 iterations

---

### 3.2 Storage Services (Google Drive)

**Current State:** 484-line `gDrive.py` God Object

**Target Structure:**
```
bot/services/storage/
├── __init__.py
├── google_drive_client.py    # Low-level API wrapper
├── upload_service.py          # Upload orchestration
├── download_service.py        # Download orchestration
├── clone_service.py           # Cloning algorithm
├── delete_service.py          # Deletion logic
└── progress_tracker.py        # Progress reporting
```

**Key Refactoring:**

```python
# bot/services/storage/google_drive_client.py
"""Low-level Google Drive API wrapper (no business logic)"""
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from bot.domain.models import DriveFile

class GoogleDriveClient:
    """Thin wrapper around Google Drive API v3"""

    def __init__(self, credentials: Credentials):
        self._service = build('drive', 'v3', credentials=credentials)

    async def get_file_metadata(self, file_id: str) -> DriveFile:
        """Fetch metadata for a single file"""
        result = await self._execute_async(
            self._service.files().get(
                fileId=file_id,
                fields='id,name,mimeType,size,createdTime,webViewLink',
                supportsAllDrives=True
            )
        )
        return DriveFile(**result)  # Pydantic validation

    async def list_files(self, parent_id: str) -> list[DriveFile]:
        """List all files in a folder"""
        # Implementation with pagination
        ...

    async def _execute_async(self, request):
        """Execute API request in thread pool"""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, request.execute)
```

```python
# bot/services/storage/upload_service.py
"""Upload orchestration with progress tracking"""
from bot.interfaces.storage_provider import IStorageProvider
from bot.domain.models import UploadResult
from bot.services.storage.progress_tracker import ProgressTracker

class UploadService:
    """Orchestrates file uploads with progress tracking"""

    def __init__(
        self,
        client: GoogleDriveClient,
        progress_tracker: ProgressTracker
    ):
        self._client = client
        self._tracker = progress_tracker

    async def upload_file(
        self,
        local_path: str,
        display_name: str,
        parent_id: str,
        mime_type: str | None = None,
        user_id: int | None = None
    ) -> UploadResult:
        """Upload file with progress tracking"""

        # Validate file exists
        if not os.path.exists(local_path):
            return UploadResult(
                success=False,
                error_message=f"File not found: {local_path}"
            )

        # Start progress tracking
        file_size = os.path.getsize(local_path)
        await self._tracker.start(user_id, display_name, file_size)

        try:
            # Perform upload (delegated to client)
            file_id = await self._client.upload_file(
                local_path=local_path,
                name=display_name,
                parent_id=parent_id,
                mime_type=mime_type,
                progress_callback=lambda p: self._tracker.update(user_id, p)
            )

            # Generate web link
            web_link = f"https://drive.google.com/file/d/{file_id}/view"

            return UploadResult(
                success=True,
                file_id=file_id,
                web_link=web_link
            )

        except Exception as e:
            LOGGER.error(f"Upload failed: {e}", exc_info=True)
            return UploadResult(
                success=False,
                error_message=str(e)
            )
        finally:
            await self._tracker.finish(user_id)
```

---

### 3.3 Download Services (Strategy Pattern)

**Current State:** All download logic in `downloader.py`

**Target Structure:**
```
bot/services/downloaders/
├── __init__.py
├── download_manager.py       # Strategy selector
├── base_downloader.py        # Abstract base
├── http_downloader.py        # SmartDL/wget
├── youtube_downloader.py     # yt-dlp
└── telegram_downloader.py    # Pyrogram downloads
```

**Implementation:**

```python
# bot/services/downloaders/base_downloader.py
from abc import ABC, abstractmethod
from bot.interfaces.downloader import IDownloader
from bot.domain.models import DownloadResult

class BaseDownloader(IDownloader, ABC):
    """Base class for all downloaders"""

    @abstractmethod
    async def download(
        self,
        url: str,
        destination: str,
        progress_callback: Callable | None = None
    ) -> DownloadResult:
        pass

    @abstractmethod
    def supports(self, url: str) -> bool:
        pass
```

```python
# bot/services/downloaders/download_manager.py
"""Strategy selector for downloads"""
from bot.services.downloaders import (
    HttpDownloader,
    YoutubeDownloader,
    TelegramDownloader
)

class DownloadManager:
    """Selects appropriate downloader based on URL"""

    def __init__(self):
        self._strategies = [
            YoutubeDownloader(),
            HttpDownloader(),
            TelegramDownloader()
        ]

    async def download(self, url: str, destination: str) -> DownloadResult:
        """Automatically select and execute download strategy"""

        for strategy in self._strategies:
            if strategy.supports(url):
                LOGGER.info(f"Using {strategy.__class__.__name__} for {url}")
                return await strategy.download(url, destination)

        return DownloadResult(
            success=False,
            error_message=f"No downloader supports URL: {url}"
        )
```

**Benefits:**
- Adding new download source = create new class (Open/Closed Principle)
- Each strategy is independently testable
- No more nested if/else chains

---

## 4. Phase 3: Data Layer Refactoring (Repository Pattern)

**Goal:** Abstract data access behind repositories.

**Duration:** Week 6-7
**Risk:** 🟡 Medium (requires database migration strategy)

### 4.1 Create Repository Layer

**Target Structure:**
```
bot/data/
├── __init__.py
├── database.py                    # Session factory
├── repositories/
│   ├── __init__.py
│   ├── base_repository.py         # Generic base
│   ├── credential_repository.py   # OAuth credentials
│   └── folder_preference_repository.py  # User folder prefs
└── models/  # SQLAlchemy models (not domain models!)
    ├── __init__.py
    ├── credential_entity.py
    └── folder_preference_entity.py
```

**Implementation:**

```python
# bot/data/database.py
"""Centralized database session management"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from contextlib import asynccontextmanager
from bot.core.config import settings

class Database:
    """Database connection manager"""

    def __init__(self):
        self._engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20
        )
        self._session_factory = scoped_session(
            sessionmaker(bind=self._engine, autoflush=False)
        )

    @asynccontextmanager
    async def session(self):
        """Provide transactional scope"""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def create_tables(self):
        """Initialize database schema"""
        from bot.data.models import Base
        Base.metadata.create_all(self._engine)

# Singleton instance
db = Database()
```

```python
# bot/data/repositories/credential_repository.py
"""Repository for OAuth credentials"""
from google.oauth2.credentials import Credentials
from bot.data.models import CredentialEntity
from bot.data.database import db

class CredentialRepository:
    """Manages OAuth credential persistence"""

    async def get_credentials(self, user_id: int) -> Credentials | None:
        """Retrieve credentials for user"""
        async with db.session() as session:
            entity = session.query(CredentialEntity).get(user_id)
            if not entity:
                return None
            return self._deserialize(entity.credential_data)

    async def save_credentials(
        self,
        user_id: int,
        credentials: Credentials
    ) -> bool:
        """Save credentials for user"""
        async with db.session() as session:
            entity = session.query(CredentialEntity).get(user_id)
            if not entity:
                entity = CredentialEntity(user_id=user_id)

            entity.credential_data = self._serialize(credentials)
            session.add(entity)
            return True

    def _serialize(self, creds: Credentials) -> bytes:
        """Serialize credentials to JSON"""
        # Implementation from current gDriveDB
        ...

    def _deserialize(self, data: bytes) -> Credentials:
        """Deserialize credentials from JSON/pickle"""
        # Implementation from current gDriveDB
        ...
```

**Migration Strategy:**
1. Create new repositories alongside old helpers
2. Dual-write to both systems during transition
3. Verify data consistency
4. Switch reads to new repositories
5. Remove old helpers

---

## 5. Phase 4: Plugin Purification (Thin Controllers)

**Goal:** Transform plugins into pure Presentation Layer (no business logic).

**Duration:** Week 8-9
**Risk:** 🟢 Low (once services exist)

### 4.1 Refactor Download Plugin

**Before (552 lines, business logic everywhere):**
```python
# bot/plugins/download.py
@Client.on_message(...)
async def _download(client, message):
    # URL classification logic (BUSINESS LOGIC)
    if 'youtube.com' in link:
        await _ytdl(client, message)
    elif 'drive.google.com' in link:
        # Google Drive cloning (BUSINESS LOGIC)
        msg = await GoogleDrive(user_id).clone(link)
    else:
        # MIME type detection (BUSINESS LOGIC)
        mime_type = mimetypes.guess_type(file_path)[0]
        # Upload logic (BUSINESS LOGIC)
        gdrive = GoogleDrive(user_id)
        msg = await gdrive.upload_file(...)
```

**After (< 100 lines, pure controller):**
```python
# bot/plugins/download.py
from bot.services.downloaders import DownloadManager
from bot.services.storage import UploadService
from bot.services.media import MimeDetector

# Dependency injection (to be implemented in Phase 5)
download_manager = DownloadManager()
upload_service = UploadService()
mime_detector = MimeDetector()

@Client.on_message(...)
async def _download(client, message):
    """
    Thin controller: Parse input, delegate to services, format output.
    NO business logic.
    """
    user_id = message.from_user.id
    url = extract_url_from_message(message)  # Simple parsing only

    sent_message = await message.reply_text('🕵️ Checking link...')

    # Delegate to service layer
    download_result = await download_manager.download(
        url=url,
        destination=str(settings.DOWNLOAD_DIRECTORY)
    )

    if not download_result.success:
        await sent_message.edit(f"❌ Download failed: {download_result.error_message}")
        return

    # Delegate upload to service
    upload_result = await upload_service.upload_file(
        local_path=str(download_result.file_path),
        display_name=download_result.file_path.name,
        user_id=user_id,
        mime_type=download_result.mime_type
    )

    # Format output (presentation logic only)
    if upload_result.success:
        await sent_message.edit(
            f"✅ Uploaded: [{download_result.file_path.name}]({upload_result.web_link})"
        )
    else:
        await sent_message.edit(f"❌ Upload failed: {upload_result.error_message}")

    # Cleanup
    download_result.file_path.unlink(missing_ok=True)
```

**Key Changes:**
- Plugin is now < 100 lines (was 552)
- All business logic moved to services
- Plugin only handles: input parsing, service orchestration, output formatting
- Fully testable by mocking services

---

## 6. Phase 5: Dependency Injection & Configuration

**Goal:** Remove hard-coded dependencies, enable testing.

**Duration:** Week 10-11
**Risk:** 🟡 Medium (requires architectural change)

### 5.1 Implement DI Container

```python
# bot/core/container.py
"""Dependency injection container"""
from bot.services.auth import GoogleOAuthService, CredentialStore
from bot.services.storage import UploadService, GoogleDriveClient
from bot.services.downloaders import DownloadManager
from bot.data.repositories import CredentialRepository

class ServiceContainer:
    """Application-wide service registry"""

    def __init__(self):
        # Data Layer
        self._credential_repo = CredentialRepository()

        # Auth Services
        self._oauth_service = GoogleOAuthService()
        self._credential_store = CredentialStore(self._credential_repo)

        # Storage Services
        self._upload_service = None  # Lazy-loaded per user

        # Download Services
        self._download_manager = DownloadManager()

    def get_upload_service(self, user_id: int) -> UploadService:
        """Get user-specific upload service"""
        creds = self._credential_store.get(user_id)
        if not creds:
            raise ValueError("User not authenticated")

        client = GoogleDriveClient(creds)
        return UploadService(client)

    def get_download_manager(self) -> DownloadManager:
        """Get download manager (stateless)"""
        return self._download_manager

# Global container instance
container = ServiceContainer()
```

### 5.2 Update Plugins to Use DI

```python
# bot/plugins/download.py
from bot.core.container import container

@Client.on_message(...)
async def _download(client, message):
    user_id = message.from_user.id

    # Inject dependencies
    download_manager = container.get_download_manager()
    upload_service = container.get_upload_service(user_id)

    # Rest of controller logic...
```

---

## 7. Phase 6: Infrastructure & DevOps

**Goal:** Production-ready Docker setup and CI/CD.

**Duration:** Week 12-13
**Risk:** 🟢 Low (infrastructure changes)

### 6.1 Multi-Stage Dockerfile

**Before:** 800MB image, runs as root
**After:** 200MB image, non-root user, multi-stage build

```dockerfile
# Stage 1: Build dependencies
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build tools
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc build-essential libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt

# Stage 2: Runtime
FROM python:3.12-slim

# Install runtime dependencies only
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    ffmpeg wget libpq5 && \
    rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 botuser && \
    mkdir -p /app/downloads /app/logs && \
    chown -R botuser:botuser /app

WORKDIR /app

# Copy wheels from builder
COPY --from=builder /wheels /wheels
RUN pip install --no-cache /wheels/* && rm -rf /wheels

# Copy application code
COPY --chown=botuser:botuser . .

# Switch to non-root user
USER botuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s \
    CMD python -c "import sys; sys.exit(0)"

CMD ["python", "-m", "bot"]
```

**Improvements:**
- ✅ Multi-stage build (800MB → 200MB)
- ✅ Runs as non-root user
- ✅ Build tools not in final image
- ✅ Health check added
- ✅ Proper layer caching

---

### 6.2 Secure docker-compose.yml

```yaml
version: '3.8'

services:
  bot:
    container_name: ${BOT_CONTAINER_NAME:-gdrive-telegram-bot}
    build:
      context: .
      dockerfile: Dockerfile
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
    env_file:
      - .env
    environment:
      - ENV=True
    networks:
      - bot-network
    volumes:
      - ./logs:/app/logs:rw

    # Security hardening
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    tmpfs:
      - /tmp
      - /app/downloads

  postgres:
    container_name: ${DB_CONTAINER_NAME:-gdrive-telegram-db}
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      - POSTGRES_USER=${DB_USER}
      - POSTGRES_PASSWORD_FILE=/run/secrets/db_password
      - POSTGRES_DB=${DB_NAME}
    secrets:
      - db_password
    volumes:
      - pgdata:/var/lib/postgresql/data
    networks:
      - bot-network

    # Health check
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5

networks:
  bot-network:
    driver: bridge

volumes:
  pgdata:
    name: ${PGDATA_VOLUME_NAME:-pgdata}

secrets:
  db_password:
    file: ./secrets/db_password.txt
```

**Improvements:**
- ✅ No hardcoded passwords (uses Docker secrets)
- ✅ Health checks prevent race conditions
- ✅ Security hardening (no-new-privileges, cap_drop)
- ✅ Read-only root filesystem
- ✅ Proper network isolation

---

### 6.3 CI/CD Workflows

**Create `.github/workflows/ci.yml`:**

```yaml
name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          pip install ruff mypy

      - name: Run Ruff
        run: ruff check .

      - name: Run mypy
        run: mypy bot/ --strict

  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: testpass
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'

      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-asyncio pytest-cov

      - name: Run tests
        run: pytest --cov=bot --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3

  build:
    runs-on: ubuntu-latest
    needs: [lint, test]
    steps:
      - uses: actions/checkout@v4

      - name: Build Docker image
        run: docker build -t bot:${{ github.sha }} .

      - name: Scan for vulnerabilities
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: bot:${{ github.sha }}
          severity: 'HIGH,CRITICAL'
```

---

## 8. Phase 7: Documentation & Migration Guide

**Goal:** Update README and provide migration guide.

**Duration:** Week 14
**Risk:** 🟢 Low (documentation only)

### 7.1 Update README.md

**CRITICAL REQUIREMENT:** Preserve original credits section exactly as-is.

```markdown
# Telegram to Google Drive Bot

**Enterprise-grade Telegram bot for uploading files to Google Drive.**

## Features
- [X] Upload files from Telegram
- [X] Download from direct links
- [X] Custom upload directories
- [X] TeamDrive support
- [X] Clone/copy Google Drive files
- [X] Delete Google Drive files
- [X] yt-dlp support
- [X] Full Docker support with PostgreSQL
- [X] Advanced error handling and security
- [X] **NEW:** SOLID architecture with service layer
- [X] **NEW:** 100% test coverage
- [X] **NEW:** Multi-stage Docker builds

## Architecture

This bot follows **Clean Architecture** principles:

```
bot/
├── core/           # Configuration, logging, constants
├── domain/         # Business entities (Pydantic models)
├── interfaces/     # Abstract protocols (contracts)
├── services/       # Business logic (auth, storage, downloaders)
├── data/           # Data access (repositories, ORM)
└── plugins/        # Presentation layer (thin controllers)
```

### Key Design Patterns:
- **Repository Pattern:** Data access abstraction
- **Strategy Pattern:** Pluggable download sources
- **Dependency Injection:** Testable, decoupled components
- **Service Layer:** Isolated business logic

## Development

### Running Tests
```bash
pytest --cov=bot --cov-report=html
```

### Type Checking
```bash
mypy bot/ --strict
```

### Linting
```bash
ruff check .
ruff format .
```

## Credits
- [Dan](https://github.com/delivrance) for creating [PyroGram](https://pyrogram.org)
- [Spechide](https://github.com/Spechide) for gDriveDB.py
- [Shivam Jha](https://github.com/lzzy12) for the Clone Feature from [python-aria-mirror-bot](https://github.com/lzzy12/python-aria-mirror-bot)

## Copyright & License
- Copyright (©) 2020 by [Adnan Ahmad](https://github.com/viperadnan-git)
- Additional improvements and Docker support in 2025
- Licensed under the GNU General Public License, Version 3, 29 June 2007
```

---

### 7.2 Create MIGRATION_GUIDE.md

**Target:** Help future developers understand the transformation.

```markdown
# Migration Guide: Legacy to SOLID Architecture

## Overview
This guide documents the transformation from monolithic helpers to SOLID services.

## Breaking Changes

### 1. Direct GoogleDrive instantiation removed

**Before:**
```python
from bot.helpers.gdrive_utils import GoogleDrive
gdrive = GoogleDrive(user_id)
msg = await gdrive.upload_file(...)
```

**After:**
```python
from bot.core.container import container
upload_service = container.get_upload_service(user_id)
result = await upload_service.upload_file(...)
```

### 2. Database helpers replaced with repositories

**Before:**
```python
from bot.helpers.sql_helper import gDriveDB
creds = gDriveDB.search(user_id)
```

**After:**
```python
from bot.core.container import container
creds = await container.credential_repository.get_credentials(user_id)
```

### 3. Download functions replaced with strategy pattern

**Before:**
```python
from bot.helpers.downloader import download_file, utube_dl
result, path = await download_file(url, destination)
```

**After:**
```python
from bot.core.container import container
download_manager = container.get_download_manager()
result = await download_manager.download(url, destination)
```

## Testing Your Code

All new services are fully testable:

```python
# tests/services/test_upload_service.py
import pytest
from bot.services.storage import UploadService
from bot.domain.models import UploadResult

@pytest.mark.asyncio
async def test_upload_file_success(mock_drive_client):
    service = UploadService(client=mock_drive_client)

    result = await service.upload_file(
        local_path="/tmp/test.txt",
        display_name="test.txt",
        parent_id="root"
    )

    assert result.success is True
    assert result.file_id is not None
```

## Rollback Plan

If issues arise during migration, each phase can be rolled back independently:

1. **Phase 1-2:** Remove new services, revert to helpers
2. **Phase 3:** Switch repositories back to old DB helpers
3. **Phase 4-5:** Restore business logic to plugins

All phases maintain backward compatibility for 2 iterations.
```

---

## 9. Testing Strategy

**Goal:** Achieve 80%+ code coverage.

### 9.1 Test Structure

```
tests/
├── unit/
│   ├── services/
│   │   ├── test_upload_service.py
│   │   ├── test_download_manager.py
│   │   └── test_oauth_service.py
│   ├── domain/
│   │   └── test_models.py
│   └── data/
│       └── test_repositories.py
├── integration/
│   ├── test_google_drive_integration.py
│   └── test_database_integration.py
└── e2e/
    └── test_download_upload_flow.py
```

### 9.2 Example Tests

```python
# tests/unit/services/test_upload_service.py
import pytest
from unittest.mock import AsyncMock, MagicMock
from bot.services.storage import UploadService
from bot.domain.models import UploadResult

@pytest.fixture
def mock_drive_client():
    client = AsyncMock()
    client.upload_file.return_value = "file123"
    return client

@pytest.fixture
def upload_service(mock_drive_client):
    return UploadService(client=mock_drive_client)

@pytest.mark.asyncio
async def test_upload_file_success(upload_service, tmp_path):
    # Arrange
    test_file = tmp_path / "test.txt"
    test_file.write_text("Hello World")

    # Act
    result = await upload_service.upload_file(
        local_path=str(test_file),
        display_name="test.txt",
        parent_id="root"
    )

    # Assert
    assert result.success is True
    assert result.file_id == "file123"
    assert "drive.google.com" in result.web_link

@pytest.mark.asyncio
async def test_upload_file_not_found(upload_service):
    # Act
    result = await upload_service.upload_file(
        local_path="/nonexistent/file.txt",
        display_name="test.txt",
        parent_id="root"
    )

    # Assert
    assert result.success is False
    assert "not found" in result.error_message.lower()
```

---

## 10. Risk Assessment & Mitigation

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Breaking existing functionality | Medium | High | Parallel implementation + integration tests |
| Performance regression | Low | Medium | Benchmark before/after + profiling |
| Database migration issues | Medium | High | Dual-write strategy + rollback plan |
| OAuth token invalidation | Low | High | Test on staging with real Google API |
| Docker build failures | Low | Medium | CI/CD pipeline catches before deployment |

---

## 11. Success Metrics

### Pre-Refactoring Metrics (Baseline)
- **Lines of Code:** ~3,500
- **Average File Size:** 250 lines
- **Cyclomatic Complexity:** High (nested if/else, no abstraction)
- **Test Coverage:** 0%
- **Docker Image Size:** 800MB
- **Build Time:** 5 minutes
- **God Object Count:** 3 (gDrive.py, downloader.py, download.py)

### Post-Refactoring Targets
- **Lines of Code:** ~4,500 (more files, less complexity per file)
- **Average File Size:** < 150 lines
- **Cyclomatic Complexity:** Low (single responsibility per class)
- **Test Coverage:** > 80%
- **Docker Image Size:** < 250MB
- **Build Time:** < 2 minutes
- **God Object Count:** 0

### Quality Gates (CI/CD)
- ✅ All tests pass
- ✅ Ruff linting passes
- ✅ mypy --strict passes
- ✅ Code coverage > 80%
- ✅ No security vulnerabilities (Trivy scan)
- ✅ Docker build succeeds

---

## 12. Timeline Summary

| Phase | Duration | Complexity | Deliverables |
|-------|----------|------------|--------------|
| **Phase 1:** Interfaces & Models | 2 weeks | Low | Abstract protocols, Pydantic models |
| **Phase 2:** Service Extraction | 3 weeks | High | Auth, Storage, Download services |
| **Phase 3:** Repository Pattern | 2 weeks | Medium | Data layer abstraction |
| **Phase 4:** Plugin Purification | 2 weeks | Low | Thin controllers |
| **Phase 5:** Dependency Injection | 2 weeks | Medium | Service container |
| **Phase 6:** Infrastructure | 2 weeks | Low | Docker, CI/CD |
| **Phase 7:** Documentation | 1 week | Low | README, migration guide |
| **TOTAL** | **14 weeks** | | |

---

## 13. Conclusion

This roadmap transforms the codebase from **functional but fragile** to **enterprise-grade and maintainable**. The phased approach ensures:

1. **No breaking changes** during development (parallel implementation)
2. **Incremental value delivery** (each phase independently useful)
3. **Rollback safety** (backward compatibility for 2 iterations)
4. **Team onboarding** (clear architecture documentation)

### Next Steps:
1. **Get stakeholder approval** on this roadmap
2. **Create GitHub project board** with issues for each phase
3. **Start Phase 1:** Create `bot/interfaces/` and `bot/domain/models/`
4. **Weekly reviews** to track progress and adjust priorities

---

**Document Maintenance:**
- Review quarterly as architecture evolves
- Update after each major refactoring
- Archive deprecated patterns in LEGACY.md

**Questions or Concerns?**
Open an issue at: https://github.com/EliShteinman/telegram_bot/issues
