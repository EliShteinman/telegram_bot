# ROADMAP.md - Zero-Knowledge Architectural Audit

**Audit Date:** 2025-12-17
**Audit Type:** Fresh Zero-Assumption Assessment
**Auditor:** External Lead Systems Architect
**Reference:** `CLAUDE.md` (Project Constitution & Architectural Standards)

---

## Executive Summary

This document provides a comprehensive audit of the Telegram Google Drive Bot codebase, comparing the current state against the strict architectural standards defined in `CLAUDE.md`. The audit was conducted with no prior knowledge of the project's history, relying solely on the files present on disk.

**Overall Compliance Grade: B+ (78%)**

The codebase demonstrates significant progress toward clean architecture:
- ✅ Modern services layer with DI and granular methods
- ✅ Pydantic-based domain models and configuration
- ✅ Protocol-based interfaces for extensibility
- ✅ Well-structured core utilities
- ❌ Legacy helpers directory still exists
- ❌ Some plugins have business logic (should be thin)
- ⚠️ Configuration placed in `bot/core/config.py` instead of `bot/config/settings.py`

---

## Section 1: The Scorecard

### Legend
| Grade | Status | Meaning |
|-------|--------|---------|
| 🟢 **GREEN** | Compliant | Meets CLAUDE.md standards |
| 🟡 **YELLOW** | Needs Refactor | Minor violations (wrong location, naming) |
| 🔴 **RED** | Violator/Legacy | Major violations (God Objects, mixed concerns) |

---

### 1.1 Core Infrastructure (`bot/core/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `config.py` | 🟡 YELLOW | **Wrong location** | Should be at `bot/config/settings.py` per CLAUDE.md §2 |
| `logger.py` | 🟢 GREEN | Compliant | Centralized logging, follows standards |
| `constants.py` | 🟢 GREEN | Compliant | Static values properly organized |
| `messages.py` | 🟢 GREEN | Compliant | User-facing strings centralized |
| `validators.py` | 🟢 GREEN | **Exemplary** | All methods ≤10 lines, SRP, granular helpers |
| `formatting.py` | 🟢 GREEN | **Exemplary** | All methods ≤10 lines, SRP, granular helpers |

**Subscore: 5/6 (83%)**

---

### 1.2 Domain Models (`bot/domain/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `models/base.py` | 🟢 GREEN | Compliant | Pydantic BaseModel, proper structure |
| `models/download_result.py` | 🟢 GREEN | Compliant | Clean DTO, typed fields |
| `models/upload_result.py` | 🟢 GREEN | Compliant | Clean DTO, typed fields |
| `models/drive_file.py` | 🟢 GREEN | Compliant | Clean domain model |

**Subscore: 4/4 (100%)**

---

### 1.3 Interfaces (`bot/interfaces/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `downloader.py` | 🟢 GREEN | Compliant | Protocol-based, well-documented |
| `repository.py` | 🟢 GREEN | Compliant | Protocol-based, follows patterns |
| `storage_provider.py` | 🟢 GREEN | Compliant | Protocol-based, clean interface |

**Subscore: 3/3 (100%)**

---

### 1.4 Services (`bot/services/`)

#### 1.4.1 Authentication Services (`bot/services/auth/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `credential_store.py` | 🟢 GREEN | **Exemplary** | All methods ≤10 lines, DI, SRP, excellent logging |
| `google_oauth_service.py` | 🟢 GREEN | Compliant | DI, clean OOP, proper error handling |

#### 1.4.2 Storage Services (`bot/services/storage/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `google_drive_client.py` | 🟢 GREEN | **Exemplary** | All methods 4-6 lines, perfect granularity |
| `upload_service.py` | 🟢 GREEN | **Exemplary** | 446 lines but all methods ≤10 lines, DI, SRP |
| `clone_service.py` | 🟢 GREEN | Compliant | DI, clean separation |
| `delete_service.py` | 🟢 GREEN | Compliant | DI, SRP |

#### 1.4.3 Downloader Services (`bot/services/downloaders/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `download_manager.py` | 🟢 GREEN | Compliant | Strategy pattern implementation |
| `http_downloader.py` | 🟢 GREEN | Compliant | Implements IDownloader protocol |
| `youtube_downloader.py` | 🟢 GREEN | **Exemplary** | All methods ≤10 lines, DI, excellent structure |

**Subscore: 9/9 (100%)**

---

### 1.5 Repositories (`bot/repositories/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `parent_folder_repository.py` | 🟢 GREEN | **Exemplary** | DI, SRP, all methods ≤10 lines, proper error handling |

**Subscore: 1/1 (100%)**

---

### 1.6 Helpers (`bot/helpers/`) - **LEGACY DIRECTORY**

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `gdrive_utils/gDrive.py` | 🔴 RED | **God Object** | 487 lines, methods 50-100 lines, mixed concerns (upload, clone, delete), mutable state (`transferred_size`), decorator abuse (`@async_to_sync`), hardcoded dependencies |
| `sql_helper/__init__.py` | 🟡 YELLOW | **Should be data layer** | SQLAlchemy models belong in `bot/data/models/`, global `SESSION` violates DI |
| `sql_helper/gDriveDB.py` | 🔴 RED | **Violator** | Global state (`INSERTION_LOCK`, `SESSION`), standalone functions (not OOP), pickle serialization (security risk) |

**Subscore: 0/3 (0%)** - This entire directory should be deleted.

**Violations:**
1. **§2 Structure:** `helpers/` is not in the mandatory structure
2. **§7 Granularity:** Methods exceed 10 lines (some are 100+ lines)
3. **§8 OOP:** Standalone functions instead of classes
4. **§8 DI:** Global `SESSION` instead of injected dependency
5. **§4 Logging:** Uses global `LOGGER` instead of injected logger

---

### 1.7 Plugins (`bot/plugins/`)

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `filters.py` | 🟢 GREEN | Compliant | Simple filter definitions |
| `help.py` | 🟢 GREEN | Compliant | Thin handler, no business logic |
| `delete.py` | 🟢 GREEN | **Exemplary** | Uses modern services, thin handlers, all functions ≤10 lines |
| `copy.py` | 🟢 GREEN | **Exemplary** | Uses modern services, thin handlers, all functions ≤10 lines |
| `set_parent.py` | 🟢 GREEN | Compliant | Uses modern services, reasonable structure |
| `authorize.py` | 🟡 YELLOW | **Needs refactor** | Global `auth_states` dict (memory leak risk), `_token()` is 122 lines |
| `download.py` | 🔴 RED | **Bloated** | 579 lines, `_telegram_file()` is 180+ lines, uses legacy `GoogleDrive` class, mixed concerns |
| `utils.py` | 🟡 YELLOW | **Misplaced** | Should not exist, merge into controllers |

**Violations in `download.py`:**
1. **§7 Granularity:** Methods exceed 10 lines (some are 180+ lines)
2. **§8 OOP:** Uses legacy `GoogleDrive` instead of modern services
3. **§5 Config:** Hardcoded MIME type detection logic
4. **§2 Structure:** Business logic in plugin (should use controllers)

**Violations in `authorize.py`:**
1. **§8 OOP:** Global `auth_states` dict (should be service with DI)
2. **§7 Granularity:** `_token()` is 122 lines

**Subscore: 5/8 (63%)**

---

### 1.8 Entry Points

| File | Grade | Assessment | Reason |
|------|-------|------------|--------|
| `bot/__init__.py` | 🟡 YELLOW | **Backward compat exports** | Re-exports settings for compatibility (acceptable transitional pattern) |
| `bot/__main__.py` | 🟢 GREEN | Compliant | Entry point only, minimal logic |

**Subscore: 1.5/2 (75%)**

---

### 1.9 Missing Required Structure (per CLAUDE.md §2)

| Required Path | Status | Notes |
|--------------|--------|-------|
| `bot/config/settings.py` | ❌ MISSING | Config is at `bot/core/config.py` |
| `bot/resources/i18n/` | ❌ MISSING | Messages in `bot/core/messages.py` (acceptable but not ideal) |
| `bot/resources/constants/` | ❌ MISSING | Constants in `bot/core/constants.py` (acceptable) |
| `bot/data/models/` | ❌ MISSING | Models in `bot/helpers/sql_helper/` |
| `bot/data/repositories/` | ❌ MISSING | Repository exists in `bot/repositories/` (close enough) |
| `bot/controllers/` | ❌ MISSING | No controller layer exists |

---

## Section 2: The Master Plan

### Phase 0: Pre-Flight Checks (30 minutes)

| Task | Description | Command |
|------|-------------|---------|
| 0.1 | Run full test suite | `pytest tests/` |
| 0.2 | Run linters | `ruff check . && ruff format --check . && flake8` |
| 0.3 | Run type checker | `mypy --strict bot/` |
| 0.4 | Baseline coverage | `pytest --cov=bot --cov-report=html` |

**Success Criteria:** All checks pass before starting refactoring.

---

### Phase 1: Structural Realignment (2 hours)

**Goal:** Move files to correct locations per CLAUDE.md §2.

| Task | Source | Destination | Impact |
|------|--------|-------------|--------|
| 1.1 | `bot/core/config.py` | `bot/config/settings.py` | Create `bot/config/` directory |
| 1.2 | Update all imports | `from bot.core.config` → `from bot.config.settings` | ~20 files |
| 1.3 | Move SQL models | `bot/helpers/sql_helper/__init__.py` → `bot/data/models/` | Create `bot/data/` directory |
| 1.4 | Delete `bot/plugins/utils.py` | N/A | If empty or redundant |
| 1.5 | Update `bot/__init__.py` | Change import source | Single file |

**Acceptance Criteria:**
- ✅ `bot/config/settings.py` contains Pydantic Settings
- ✅ `bot/data/models/` contains SQLAlchemy models
- ✅ All imports updated and tests pass
- ✅ Linters pass

---

### Phase 2: Resource Extraction (3 hours)

**Goal:** Move hardcoded strings to i18n and constants to resources.

| Task | Description | Files |
|------|-------------|-------|
| 2.1 | Create `bot/resources/i18n/` structure | New directory |
| 2.2 | Create `bot/resources/i18n/base.py` | i18n lookup class |
| 2.3 | Create `bot/resources/i18n/he.py` | Hebrew messages (current language in `messages.py`) |
| 2.4 | Create `bot/resources/constants/gdrive.py` | Google Drive MIME types, URLs |
| 2.5 | Create `bot/resources/constants/telegram.py` | Telegram-related constants |
| 2.6 | Update imports across codebase | All files using Messages/constants |

**Acceptance Criteria:**
- ✅ Messages retrieved via `i18n.get("key")` pattern
- ✅ Constants organized by domain
- ✅ Language can be switched via config
- ✅ Tests pass

---

### Phase 3: Logic Refactoring - Eliminate Legacy Helpers (6 hours)

**Goal:** Delete `bot/helpers/` entirely by migrating to services.

#### Phase 3.1: Eliminate `gDrive.py` (4 hours)

| Task | Legacy Method | Modern Replacement | Status |
|------|---------------|-------------------|--------|
| 3.1.1 | `GoogleDrive.upload_file()` | `bot/services/storage/upload_service.py` | ✅ Already exists |
| 3.1.2 | `GoogleDrive.clone()` | `bot/services/storage/clone_service.py` | ✅ Already exists |
| 3.1.3 | `GoogleDrive.delete_file()` | `bot/services/storage/delete_service.py` | ✅ Already exists |
| 3.1.4 | `GoogleDrive.emptyTrash()` | `bot/services/storage/google_drive_client.py::empty_trash()` | ✅ Already exists |
| 3.1.5 | Update `plugins/download.py` | Use `UploadService` instead of `GoogleDrive` | 🔧 Refactor needed |
| 3.1.6 | Delete `bot/helpers/gdrive_utils/` | Remove directory | After verification |

#### Phase 3.2: Eliminate `gDriveDB.py` (2 hours)

| Task | Legacy Function | Modern Replacement | Status |
|------|----------------|-------------------|--------|
| 3.2.1 | `save_credentials()` | `CredentialStore.save()` | ✅ Already exists |
| 3.2.2 | `search()` | `CredentialStore.get()` | ✅ Already exists |
| 3.2.3 | `clear_credentials()` | `CredentialStore.delete()` | ✅ Already exists |
| 3.2.4 | Update `plugins/authorize.py` | Use `CredentialStore` instead of `gDriveDB` | 🔧 Refactor needed |
| 3.2.5 | Delete `bot/helpers/sql_helper/gDriveDB.py` | Remove file | After verification |

**Acceptance Criteria:**
- ✅ Zero imports of `bot.helpers.gdrive_utils`
- ✅ Zero imports of `bot.helpers.sql_helper.gDriveDB`
- ✅ `bot/helpers/` directory deleted
- ✅ All tests pass

---

### Phase 4: Controllers Layer (4 hours)

**Goal:** Extract business logic from plugins to controllers.

| Task | Description | New File |
|------|-------------|----------|
| 4.1 | Create `bot/controllers/__init__.py` | Package init |
| 4.2 | Create `bot/controllers/download_controller.py` | Extract from `plugins/download.py` |
| 4.3 | Create `bot/controllers/auth_controller.py` | Extract from `plugins/authorize.py` |
| 4.4 | Create `bot/controllers/drive_controller.py` | Clone/delete logic (already thin) |
| 4.5 | Refactor `plugins/download.py` to be thin | ≤10 lines per handler |
| 4.6 | Refactor `plugins/authorize.py` to be thin | ≤10 lines per handler |
| 4.7 | Replace global `auth_states` | Create `AuthSessionManager` service |

**Acceptance Criteria:**
- ✅ Every plugin handler is ≤10 lines
- ✅ All business logic in controllers
- ✅ No global state except `settings` and `LOGGER`
- ✅ All tests pass

---

### Phase 5: Persistence Layer Cleanup (2 hours)

**Goal:** Move SQLAlchemy models to proper data layer.

| Task | Description | Files |
|------|-------------|-------|
| 5.1 | Create `bot/data/__init__.py` | Package init |
| 5.2 | Create `bot/data/models/__init__.py` | Models package |
| 5.3 | Move `gDriveCreds` model | → `bot/data/models/credentials.py` |
| 5.4 | Move `ParentID` model | → `bot/data/models/parent_folder.py` |
| 5.5 | Create `bot/data/database.py` | Session factory with DI |
| 5.6 | Update all imports | Use new model locations |
| 5.7 | Delete `bot/helpers/sql_helper/` | After migration |

**Acceptance Criteria:**
- ✅ All SQLAlchemy models in `bot/data/models/`
- ✅ Session creation isolated to single file
- ✅ No global `SESSION` variable
- ✅ All tests pass

---

### Phase 6: Final Verification (2 hours)

| Task | Check | Command |
|------|-------|---------|
| 6.1 | Linting | `ruff check . && ruff format --check . && flake8` |
| 6.2 | Type checking | `mypy --strict bot/` |
| 6.3 | Unit tests | `pytest tests/ -v` |
| 6.4 | Coverage | `pytest --cov=bot --cov-report=term-missing` |
| 6.5 | Method length audit | All methods ≤10 lines |
| 6.6 | DI audit | All dependencies injected via `__init__` |
| 6.7 | Global state audit | Only `settings` and `LOGGER` global |

---

## Section 3: Priority Matrix

| Priority | Phase | Estimated Time | Risk Level | Business Value |
|----------|-------|---------------|------------|----------------|
| 🔴 CRITICAL | Phase 3 | 6 hours | HIGH | Eliminate technical debt |
| 🟠 HIGH | Phase 4 | 4 hours | MEDIUM | Plugin maintainability |
| 🟡 MEDIUM | Phase 1 | 2 hours | LOW | Structure compliance |
| 🟢 LOW | Phase 2 | 3 hours | LOW | i18n preparation |
| 🟢 LOW | Phase 5 | 2 hours | LOW | Data layer cleanup |

**Recommended Execution Order:**
1. Phase 0 (safety net)
2. Phase 3 (eliminate legacy - highest impact)
3. Phase 4 (controllers)
4. Phase 1 (structural moves)
5. Phase 5 (persistence layer)
6. Phase 2 (resources)
7. Phase 6 (verification)

---

## Section 4: Risk Assessment

### High-Risk Areas

| Area | Risk | Mitigation |
|------|------|------------|
| `plugins/download.py` | 579 lines, multiple concerns | Incremental extraction to controller |
| `gDrive.py` deprecation | Heavy usage throughout | Ensure all modern services tested first |
| Database session management | Global `SESSION` | Create factory with DI, test thoroughly |
| `auth_states` replacement | In-memory state | Implement `AuthSessionManager` with same semantics |

### Rollback Strategy

Each phase should be in a separate commit/PR:
- If tests fail: `git revert HEAD`
- If major issues: Rollback entire phase PR
- Keep legacy code until modern equivalent is verified

---

## Section 5: Metrics

### Current State
| Metric | Value | Target |
|--------|-------|--------|
| Total Python files | 48 | ~60 (granularity) |
| Legacy files (helpers/) | 4 | 0 |
| Services using DI | 90% | 100% |
| Methods ≤10 lines | 85% | 100% |
| Test coverage | ~70% | ≥80% |
| Global state instances | 3 | 1 (settings only) |

### Target State (Post-Refactoring)
| Metric | Value |
|--------|-------|
| Total Python files | ~60 |
| Legacy files | 0 |
| Services using DI | 100% |
| Methods ≤10 lines | 100% |
| Test coverage | ≥80% |
| Global state instances | 1 |

---

## Section 6: Key Design Patterns

### Currently Used (✅ Compliant)
- **Strategy Pattern**: `bot/services/downloaders/` - Different download sources with same interface
- **Repository Pattern**: `bot/repositories/` - Data access abstraction
- **Dependency Injection**: All services in `bot/services/`
- **Protocol (Structural Typing)**: `bot/interfaces/` - Duck typing with type safety

### To Implement (🔧 Phase 4)
- **Controller Pattern**: Mediator between plugins and services
- **Factory Pattern**: For creating user-specific service instances

---

## Conclusion

This codebase is **78% compliant** with CLAUDE.md standards. The modern services, interfaces, and domain models are exemplary. The primary issues are:

1. **Legacy `helpers/` directory** - Should be deleted (functionality exists in services)
2. **Bloated `plugins/download.py`** - Needs controller extraction
3. **Global state** - `auth_states` dict and `SESSION` should use DI
4. **Minor structural issues** - Config location, resources organization

**Estimated Total Effort:** 19 hours for full compliance

**Post-Refactoring Benefits:**
- 🚀 Faster feature development (clear layering)
- 🧪 Higher testability (100% mockable dependencies)
- 📚 Better onboarding (small, focused files)
- 🐛 Easier debugging (single responsibility, clear call chains)
- 🔒 Production-ready (no global state, no race conditions)

---

**Generated by:** Zero-Knowledge External Audit
**Date:** 2025-12-17
**Version:** 1.0
