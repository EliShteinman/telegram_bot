# CLAUDE.md - Project Constitution & Architectural Standards

## 1. Core Philosophy: "Clean & Granular"
- **Zero Coupling:** Components must be decoupled. A change in one module must never break another.
- **Granularity:** Do not fear file count. We prefer 70 small, focused files over 5 "God Objects".
- **Future Proofing:** Design for extension (Open/Closed Principle). New features require new files, not rewriting existing ones.

## 2. Project Structure (Mandatory)
The codebase must be organized as follows. Any file outside this structure is considered "Legacy" and must be refactored.

- `bot/`
    - `main.py` / `__init__.py`: Entry points ONLY.
    - `config/`: Configuration Logic.
    - `resources/`: Static Data (No Logic).
        - `i18n/`: Localization files/classes (Messages).
        - `constants/`: Static values (Regex, Timeouts).
    - `core/`: Application Infrastructure.
        - `logger.py`: Centralized logging setup.
        - `exceptions.py`: Custom exception hierarchy.
        - `utils/`: Generic, stateless utility functions.
    - `services/`: Business Logic (The "Brain").
        - `auth/`, `storage/`, `download/`.
    - `interfaces/`: Abstract Contracts (Protocols).
    - `data/`: Data Access Layer (Repositories, Models).
    - `domain/`: Data Transfer Objects (Pydantic Models).
    - `plugins/`: Telegram Event Handlers (Presentation Layer - THIN).

## 3. Mandatory Testing (Zero Tolerance)
- **Coverage:** Every new class/function MUST have unit tests.
- **Isolation:** Tests must mock external services. No "live" API calls.
- **Granularity:** Small functions allow precise testing. Complex setup in tests indicates poor code structure.
- **Pre-Commit:** Tests must pass locally before any commit.

## 4. Observability & Logging
- **Centralized Logger:** Logging configuration is centralized in `bot/core/logger.py`.
- **Standards:**
    - `DEBUG`: Internal state, flow.
    - `INFO`: Business milestones.
    - `ERROR`: Full stack traces (`exc_info=True`).

## 5. Coding Standards
- **Typing:** Strict `mypy` compliance.
- **Linting:** Code MUST pass `ruff check` and `ruff format`.
    - No warnings allowed.
    - Ruff configured to replace flake8/isort behaviors.
- **Config:** ALL configuration via `pydantic-settings`. No hardcoded strings.
- **Data Modeling:**
    - ❌ NO raw dictionaries passed between layers.
    - ✅ ALL entities/DTOs must inherit from Pydantic `BaseModel`.
    - **Rich Models:** Models should encapsulate their own computed logic (e.g., `full_name` property). Do not create "Anemic Models" where Services handle logic that belongs to the data.

## 6. Git & Workflow
- **Atomic Commits:** Small, logical changes.
- **Review:** Verify architecture alignment before implementation.

## 7. "Uncle Bob" Clean Code Standards
These rules enforce maximum code clarity. Violations indicate a need for refactoring.

- **No Comments:** Code must be self-documenting. If you feel the need to write a comment, rename the method/variable instead.
- **Orchestration vs. Implementation:**
    - High-level methods should contain NO logic (no loops, no complex ifs). They only call other methods.
    - **Linear Flow:** Logic should look like a chain of function calls.
- **Cyclomatic Complexity:**
    - **No Nested Ifs:** Use "Guard Clauses" (Return Early) to handle edge cases at the start.
    - **No `else` keyword:** If you use an `if` that returns, you don't need an `else`.
- **Single Responsibility Principle (SRP):**
    - If a method does more than one thing (e.g., parses AND saves), split it.
    - If a Class has too many imports, it is doing too much.
- **Naming:**
    - Boolean variables/methods must start with `is_`, `has_`, `should_`.
    - Function names must be verbs describing exactly what they do.

## 8. Strict Object-Oriented Programming (OOP) & DI
- **Structure:**
    - ❌ NO standalone script functions (except `main`).
    - ❌ NO "Static Class" Anti-Pattern.
    - ✅ Everything encapsulated in Classes.

- **State Management (Critical):**
    - **Services are Stateless (Singleton-ready):**
        - `self` contains **Configuration ONLY** (DB Factories, API Keys).
        - `self` MUST NOT contain **Request Data** (User ID, File Path).
    - **Database Hygiene:** NEVER inject an open DB Session into a Singleton Service. Inject a `SessionFactory` or use a **Unit of Work** pattern to ensure sessions are short-lived and isolated per request.
    - **Data Flow:** Request-specific data must be passed as arguments to methods (DTOs).

- **Dependency Injection (DI):**
    - **Business Services:** Dependencies that perform logic or I/O (e.g., Database, API Clients) MUST be injected via `__init__`.
    - **Interfaces:** Use `typing.Protocol` (Duck Typing) for dependencies instead of `abc.ABC`. This ensures absolute decoupling.
    - **Infrastructure Exemption:** "Cross-Cutting Concerns" (Static Infrastructure) MAY be imported globally to keep code clean. This includes:
        - ✅ Logger (`bot.core.logger`)
        - ✅ Configuration (`bot.config.settings`)
        - ✅ Constants / Regex
        - ✅ Localization (`i18n`)

- **Encapsulation:**
    - Mark internal methods as private with `_`.
    - Public methods define the API; Private methods implement the steps.

## 9. Code Review Checklist
Before committing, verify:
- [ ] No comments explaining "what" or "how" (Code explains itself).
- [ ] No nested `if` statements (Guard Clauses used).
- [ ] Methods are tiny and do exactly one thing.
- [ ] Service classes do not hold request-state or open DB sessions in `self`.
- [ ] Dependencies use Protocols; Infrastructure is imported.
- [ ] Code passes `ruff` and `mypy` strictly.
- [ ] Tests exist for every new function.

## 10. Resource Management & i18n
- **Separation of Concerns:** No "Magic Strings" in logic.
- **Localization:** All user messages via `i18n` keys.
- **Configuration:** Strongly typed Pydantic models.

## 11. Error Handling Strategy
- **Fail Fast:** Raise specific Exceptions immediately. Do not return `False/None`.
- **Custom Hierarchy:** Domain-specific exceptions inheriting from `BotError`.
- **No Silent Swallowing:** Never use bare `except:`.
- **Catch at the Top:** Only the Presentation Layer (Plugins) catches errors to notify the user.

## 12. Async & Concurrency Hygiene
- **No Blocking I/O:** Use `httpx`, `aiofiles`, `asyncio`.
- **Heavy Operations:** Wrap blocking CPU tasks in `run_in_executor`.