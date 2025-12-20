# CLAUDE.md - Project Constitution & Architectural Standards (Strict Edition)

## 1. Core Philosophy: "Pure OOP & Nano-Granularity"
- **Pure OOP:** The project must be strictly Object-Oriented.
    - ❌ **Forbidden:** Standalone scripts, global functions, procedural code.
    - ✅ **Required:** Everything is a Class.
- **Nano-Granularity:**
    - **Hard Limit:** Files must NOT exceed **100 lines**.
    - **Exception:** Requires written justification proving strict SRP compliance.
- **Zero Coupling:** A change in `Module A` must never require a change in `Module B`.

## 2. Project Structure (Strict Hierarchy)
Logic must live in named, semantic files. Not in system entry points.

- `bot/`
    - `main.py`: **BOOTSTRAP ONLY.** Initializes DI container and starts the loop. No logic allowed.
    - `__init__.py`: **EXPORTS ONLY.** No logic or variable initialization.
    - `config/`: Configuration Logic.
    - `resources/`: Static Data (JSON, i18n).
    - `core/`: Infrastructure (Logger, Context).
    - `services/`: Business Logic (Stateless Classes).
    - `data/`: Repositories (DB Access).
    - `domain/`: DTOs (Pydantic).
    - `plugins/`: Presentation Layer (Handlers).

## 3. Mandatory Testing (Zero Tolerance)
- **Coverage:** Every new class MUST have unit tests.
- **No Cheating:** Usage of `# type: ignore` or mock-suppressions in tests is **FORBIDDEN**. If a test requires suppressing errors, the code is broken.
- **Isolation:** Tests must mock all external services (Network, Disk, DB).

## 4. Observability & Logging
- **Centralized:** Use the logger from `bot/core/logger.py`.
- **Full Spectrum Levels (Mandatory):**
    - `DEBUG`: Flow tracing, variable states.
    - `INFO`: Start/End of major operations.
    - `WARNING`: Handled irregularities.
    - `ERROR`: Failures (Must include `exc_info=True`).
    - `CRITICAL`: System crashes / Data corruption.

## 5. Coding Standards & QA
- **Strict Compliance:** Code must pass `ruff check`, `ruff format`, and `mypy --strict`.
- **Zero Suppression:** Usage of `# type: ignore` or `# noqa` is **STRICTLY FORBIDDEN** in both Production and Test code. Fix the root cause (types/naming).
- **Data Modeling:** All data must be passed via Pydantic Models (DTOs), never raw dicts.

## 6. Git & Workflow
- **Atomic Commits:** Small changes that verify isolation.
- **The "Boy Scout" Rule:** Legacy code has no immunity. If you touch a file that violates these rules (e.g., has `type: ignore`), you **MUST** refactor it immediately.

## 7. "Uncle Bob" Clean Code (Readability)
- **Naming > Docstrings:** Do not write Docstrings explaining *what* code does. Rename the method until the Docstring is redundant.
    - ❌ Bad: `def process(x): """Uploads file"""`
    - ✅ Good: `def upload_file_to_drive(file: File):`
- **Method Size:** Ideally 4-5 lines. Absolute maximum 15 lines.
- **Flow:** No nested `if`s. Use Guard Clauses.

## 8. Strict OOP & State Management
- **Stateless Services:** Services are Singletons.
    - `self` = Configuration (DB Clients, API Keys).
    - `args` = Request Data (User ID, File Path).
- **Dependency Injection:** All dependencies must be injected via `__init__`.
- **No Global State:** No module-level variables (except Constants/Logger).

## 9. Code Review Checklist
Before committing, verify:
- [ ] No methods > 15 lines.
- [ ] No file > 100 lines.
- [ ] No `type: ignore` or `noqa` anywhere.
- [ ] No logic in `__init__` or `main`.
- [ ] All 5 logging levels used appropriately.

## 10. Resource Management & i18n
- **Zero Magic Strings:** All user-facing text must use the `i18n` system.
- **Strict Formatting:** The `LocalizationService` handles formatting. Do not use `.format()` outside the service.
- **Architecture:** `Resources` (JSON) -> `Service` (Logic) -> `Consumer` (Plugin).

## 11. Error Handling Strategy
- **Fail Fast:** Raise specific exceptions immediately.
- **No Silent Swallowing:** Never use bare `except:`.
- **Custom Hierarchy:** specific exceptions inheriting from `BotError`.

## 12. Async & Concurrency Hygiene
- **Non-Blocking:** strictly `async`/`await`.
    - ❌ BANNED: `requests`, `time.sleep`, blocking I/O.
    - ✅ REQUIRED: `httpx`, `aiofiles`.
- **Concurrency:** CPU-bound tasks must run in `run_in_executor`.