# CLAUDE.md - Project Constitution & Architectural Standards

## 1. Core Philosophy: "Clean & Granular"
- **Zero Coupling:** Components must be decoupled. A change in the "Downloader" must never break the "Uploader".
- **Granularity:** Do not fear file count. We prefer 70 small, focused files over 5 "God Objects".
    - Rule of Thumb: If a class/file does two things, split it.
- **Future Proofing:** Design for extension (Open/Closed Principle). Adding a new feature (e.g., new download source) should require creating new files, not rewriting existing ones.

## 2. Project Structure (Mandatory)
The codebase must be organized as follows. Any file outside this structure is considered "Legacy" and must be refactored.

- `bot/`
    - `main.py` / `__init__.py`: Entry points ONLY.
    - `config/`: Configuration Logic.
        - `settings.py`: Pydantic Settings (Environment variables).
    - `resources/`: Static Data (No Logic).
        - `i18n/`: Localization files/classes (Messages), organized by domain (e.g., `auth/`, `download/`, `storage/`).
        - `constants/`: Static values (Regex, Timeouts, API endpoints), organized by domain in separate modules.
    - `core/`: Application Infrastructure.
        - `logger.py`: Centralized logging setup.
        - `exceptions.py`: Custom exception hierarchy.
        - `utils/`: Generic, stateless utility functions (Validators, Formatters).
    - `services/`: Business Logic (The "Brain").
        - `auth/`: Authentication Logic.
        - `storage/`: Google Drive Logic.
        - `download/`: Download Strategies.
    - `interfaces/`: Abstract Contracts (Protocols).
    - `data/`: Data Access Layer.
        - `repositories/`: Database interactions.
        - `models/`: SQLAlchemy tables.
    - `domain/`: Data Transfer Objects (Pydantic Models).
    - `controllers/` (Optional): Mediation between Plugins and Services.
    - `plugins/`: Telegram Event Handlers (Presentation Layer - THIN).

## 3. Mandatory Testing (Zero Tolerance)
- **Coverage:** Every new class/function MUST have unit tests.
- **Isolation:** Tests must mock external services (Network, Disk, DB). No "live" API calls in tests.
- **Pre-Commit:** Tests must pass locally before any commit.

## 4. Observability & Logging
- **Centralized Logger:** Do not use `logging.basicConfig` in `__init__`. Use the logger from `bot/core/logger.py`.
- **Standards:**
    - `DEBUG`: Internal state, flow, raw data.
    - `INFO`: Business milestones.
    - `ERROR`: Full stack traces (`exc_info=True`).

## 5. Coding Standards
- **Typing:** Strict `mypy` compliance.
- **Linting:** Code MUST pass `ruff check`, `ruff format`, AND `flake8` before commit.
    - All tools configured to enforce consistent style (line-length=100, imports, complexity).
    - No warnings or errors allowed in production code.
- **Config:** ALL configuration via `pydantic-settings`. No hardcoded strings.
- **Modern Stack:** SQLAlchemy 2.0+, Google-Auth, Pathlib.
- **File Handling:** Strict separation of Local Storage (UUID) vs. Remote Display Name.
- **Data Modeling:**
    - ❌ NO raw dictionaries or unstructured tuples passed between layers.
    - ✅ ALL domain entities, DTOs, and config objects MUST inherit from Pydantic `BaseModel`.
    - ✅ Let Pydantic handle validation, parsing, and serialization.

## 6. Git & Workflow
- **Atomic Commits:** Small, logical changes.
- **Review:** Verify architecture alignment before implementation.

## 7. "Uncle Bob" Clean Code Standards (Granularity)
These rules enforce maximum code clarity, testability, and maintainability:

- **Functions/Methods:**
    - **Size:** Ideally 4-5 lines. Maximum 10 lines for complex logic.
    - **Decomposition:** Logic MUST be decomposed into granular private helper methods (`_helper_method`).
    - **Do One Thing:** Violations of Single Responsibility Principle (SRP) are forbidden.
        - If a method handles business logic + error handling + logging, split it.
        - If a method does validation + transformation + persistence, split it.
    - **Abstraction Levels:** One level of abstraction per method.
        - High-level flow methods should NOT contain low-level implementation details.
        - Example: `process_file()` should call `_validate()`, `_transform()`, `_save()` - not contain raw string parsing or JSON dumps.

- **Naming:**
    - Methods reveal intent: `_build_request_body()` not `_prepare_data()`
    - Avoid generic names: `_process()`, `_handle()`, `_do_work()`
    - Prefer explicit names: `_validate_file_path()`, `_format_error_message()`

- **Example Refactoring:**
    ```python
    # ❌ BAD: Procedural, violates SRP, mixed abstraction levels
    async def upload_file(self, path: str, name: str) -> UploadResult:
        if not os.path.exists(path):
            LOGGER.error(f'File not found: {path}')
            return UploadResult(success=False, error_message='File not found')

        size = os.path.getsize(path)
        mime = guess_type(path)[0] or 'application/octet-stream'

        media = MediaFileUpload(path, mimetype=mime, resumable=True)
        body = {'name': name, 'mimeType': mime, 'parents': [self._parent_id]}

        try:
            request = self._client._service.files().create(body=body, media_body=media)
            response = None
            while response is None:
                status, response = request.next_chunk()
            return UploadResult(success=True, file_id=response.get('id'))
        except Exception as e:
            LOGGER.error(f'Upload failed: {e}')
            return UploadResult(success=False, error_message=str(e))

    # ✅ GOOD: OOP, SRP, clear abstraction levels
    async def upload_file(self, path: str, name: str) -> UploadResult:
        if not self._validate_file_path(path):
            return self._create_error_result('File not found')

        file_metadata = self._prepare_file_metadata(path, name)
        media = self._create_media_upload(path, file_metadata.mime_type)

        return await self._execute_upload(media, file_metadata)

    def _validate_file_path(self, path: str) -> bool:
        if not os.path.exists(path):
            LOGGER.error(f'File not found: {path}')
            return False
        return True

    def _prepare_file_metadata(self, path: str, name: str) -> FileMetadata:
        return FileMetadata(
            name=name,
            mime_type=self._detect_mime_type(path),
            size=os.path.getsize(path),
        )

    def _detect_mime_type(self, path: str) -> str:
        detected = guess_type(path)[0]
        return detected or 'application/octet-stream'

    def _create_media_upload(self, path: str, mime_type: str) -> MediaFileUpload:
        return MediaFileUpload(path, mimetype=mime_type, resumable=True)

    async def _execute_upload(self, media: MediaFileUpload, metadata: FileMetadata) -> UploadResult:
        try:
            file_id = await self._perform_chunked_upload(media, metadata)
            return UploadResult(success=True, file_id=file_id)
        except Exception as e:
            return self._handle_upload_error(e)
    ```

## 8. Strict Object-Oriented Programming (OOP)
These rules enforce proper OOP design and eliminate procedural anti-patterns:

- **Structure:**
    - ❌ NO standalone script functions (except `main` entry points).
    - ❌ NO "Static Class" Anti-Pattern (classes full of `@staticmethod` with no instance state).
        - If all methods are static, you're writing procedural code in a class wrapper.
        - Services MUST be instantiated objects with lifecycle and state.
    - ✅ Everything must be encapsulated in Classes with clear responsibilities.

- **State Management:**
    - **Use `self` to maintain instance state.**
        - Do not pass the same arguments endlessly between private methods.
        - If a value is used across multiple methods, store it in `__init__` or as instance variable.
    - **Example:**
        ```python
        # ❌ BAD: Passing same arguments repeatedly
        class UploadService:
            async def upload(self, path: str, name: str, parent_id: str):
                metadata = self._prepare_metadata(path, name, parent_id)
                media = self._create_media(path, metadata, parent_id)
                return self._execute(media, metadata, parent_id)

        # ✅ GOOD: Store context in instance
        class UploadService:
            def __init__(self, parent_id: str):
                self._parent_id = parent_id

            async def upload(self, path: str, name: str):
                metadata = self._prepare_metadata(path, name)
                media = self._create_media(path, metadata)
                return self._execute(media, metadata)
        ```

- **Dependency Injection (DI):**
    - **All dependencies MUST be injected via `__init__`.**
        - Loggers, Config objects, Database clients, API clients - inject them all.
        - Do not import global variables inside methods.
        - Do not instantiate dependencies inside methods (breaks testability).
    - **Depend on Abstractions (Interfaces), not Concretions.**
        - Use Protocol types for dependencies when possible.
        - Example: `def __init__(self, client: IStorageProvider)` not `client: GoogleDriveClient`

    - **Example:**
        ```python
        # ❌ BAD: Hidden dependencies, untestable
        class UploadService:
            def upload(self, path: str):
                from bot.config.settings import settings  # Hidden dependency
                client = GoogleDriveClient()  # Hard to mock
                LOGGER.info('Uploading...')  # Global logger

        # ✅ GOOD: Explicit dependencies, testable
        class UploadService:
            def __init__(
                self,
                client: GoogleDriveClient,
                parent_folder_id: str,
                logger: logging.Logger = LOGGER,
            ):
                self._client = client
                self._parent_folder_id = parent_folder_id
                self._logger = logger

            def upload(self, path: str):
                self._logger.info('Uploading...')
                # Use self._client, self._parent_folder_id
        ```

- **Encapsulation:**
    - Mark internal methods as private with `_` prefix.
    - Public methods define the interface; private methods implement details.
    - Do not expose internal state directly (use properties with validation if needed).

## 9. Code Review Checklist
Before committing, verify:
- [ ] Every method is ≤10 lines (ideally 4-5)
- [ ] No method violates SRP (does more than one thing)
- [ ] All dependencies are injected via `__init__`
- [ ] No standalone functions outside classes (except `main`)
- [ ] No `@staticmethod` anti-pattern (if all methods are static, refactor)
- [ ] All logging uses injected logger (not global)
- [ ] All config uses injected config (not imports inside methods)
- [ ] Code passes all linters: `ruff check`, `ruff format --check`, `flake8`
- [ ] Code passes type checking: `mypy --strict`
- [ ] Tests mock all dependencies successfully

## 10. Resource Management & Internationalization (i18n)
- **Separation of Concerns:**
    - Code logic must NEVER contain hardcoded user-facing strings ("Magic Strings").
    - Configuration, Constants, and Messages must be managed in separate files/modules, organized by **Domain** (e.g., `auth`, `download`, `storage`), not dumped into global files.
- **Localization (i18n):**
    - The system must be designed for **Multi-Language Support** from day one.
    - User messages must be retrieved via a dynamic lookup key (e.g., `i18n.get("auth.success")`), controlled by a `LANGUAGE` setting in the configuration.
    - Default language: Hebrew (he), with structure allowing easy addition of English/Russian.
- **Configuration Architecture:**
    - Configuration must be strongly typed (Pydantic).
    - If configuration grows complex, split it into sub-models (e.g., `AuthConfig`, `DatabaseConfig`) aggregated by a main `Settings` object.

## 11. Error Handling Strategy
- **Fail Fast, Fail Loud:** Do NOT return `False` or `None` to indicate failure in business logic. Raise a specific Exception.
- **Custom Hierarchy:** Create domain-specific exceptions in `bot/core/exceptions.py` (e.g., `DriveUploadError`, `UserNotAuthorizedError`) inheriting from a base `BotError`.
- **No Silent Swallowing:** Never use bare `except:` or `except Exception: pass`.
    - ❌ BAD: `except Exception: LOGGER.error("Fail")` (Swallows context)
    - ✅ GOOD: `except SpecificError as e: raise DomainError from e` (Preserves chain)
- **Catch at the Top:** Only the **Controller/Plugin** layer should catch exceptions to format a user-friendly message. Services should let them bubble up.

## 12. Async & Concurrency Hygiene
- **No Blocking I/O:** Since this is an async bot (Pyrogram), you MUST NOT use blocking libraries inside async functions.
    - ❌ BANNED: `requests`, `urllib` (unless wrapped), `time.sleep`, `shutil` (for large files).
    - ✅ REQUIRED: `httpx`, `aiofiles`, `asyncio.sleep`.
- **Heavy Operations:** If a blocking operation is unavoidable (e.g., heavy CPU task or legacy blocking I/O), it MUST be wrapped in `asyncio.get_running_loop().run_in_executor`.
