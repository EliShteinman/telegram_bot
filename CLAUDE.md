# CLAUDE.md - Project Constitution & Architectural Standards

## 1. Core Philosophy: "Clean & Granular"
- **Zero Coupling:** Components must be decoupled. A change in the "Downloader" must never break the "Uploader".
- **Granularity:** Do not fear file count. We prefer 70 small, focused files over 5 "God Objects".
    - Rule of Thumb: If a class/file does two things, split it.
- **Future Proofing:** Design for extension (Open/Closed Principle). Adding a new feature (e.g., new download source) should require creating new files, not rewriting existing ones.

## 2. Project Structure (Mandatory)
The codebase must evolve into this structure:
- `bot/core/`: Infrastructure only.
    - `config.py`: Pydantic settings (Singleton).
    - `logger.py`: Centralized logging configuration.
    - `exceptions.py`: Custom exception hierarchy.
- `bot/services/`: Isolated business logic.
    - `auth/`: Authentication logic (Google, etc.).
    - `downloaders/`: Strategy pattern for downloads (YouTube, Direct, Telegram).
    - `uploaders/`: Strategy pattern for uploads (Drive, etc.).
- `bot/interfaces/`: Abstract Base Classes (Protocols) defining contracts between layers.

## 3. Mandatory Testing (Zero Tolerance)
- **Coverage:** Every new class/function MUST have unit tests.
- **Isolation:** Tests must mock external services (Network, Disk, DB). No "live" API calls in tests.
- **Pre-Commit:** Tests must pass locally before any commit.

## 4. Observability & Logging
- **Centralized Logger:** Do not use `logging.basicConfig` in `__init__`. Use `bot.core.logger`.
- **Standards:**
    - `DEBUG`: Internal state, flow, raw data.
    - `INFO`: Business milestones.
    - `ERROR`: Full stack traces (`exc_info=True`).

## 5. Coding Standards
- **Typing:** Strict `mypy` compliance.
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
