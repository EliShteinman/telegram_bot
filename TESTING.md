# Testing Guide

This document explains how to run and write tests for the Telegram Google Drive Bot.

## Quick Start

```bash
# Run all tests
./run_tests.sh

# Or use pytest directly
pytest
```

## Test Structure

```
tests/
├── __init__.py
├── conftest.py              # Shared fixtures and configuration
├── helpers/
│   ├── __init__.py
│   ├── test_utils.py        # Tests for utility functions
│   ├── test_idsDB.py        # Tests for parent ID database
│   └── test_gDriveDB.py     # Tests for credentials database
└── plugins/
    └── __init__.py          # Tests for bot plugins (future)
```

## Running Tests

### Using the Test Runner Script

The `run_tests.sh` script provides several modes:

```bash
# Run all tests
./run_tests.sh all

# Run only unit tests
./run_tests.sh unit

# Run only integration tests
./run_tests.sh integration

# Run tests with coverage report
./run_tests.sh coverage

# Run fast tests (skip slow ones)
./run_tests.sh fast
```

### Using pytest Directly

```bash
# Run all tests
pytest

# Run tests in a specific file
pytest tests/helpers/test_utils.py

# Run a specific test
pytest tests/helpers/test_utils.py::TestHumanbytes::test_megabytes

# Run tests matching a pattern
pytest -k "test_humanbytes"

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=bot --cov-report=html
```

## Test Markers

Tests are organized using pytest markers:

```python
@pytest.mark.unit          # Fast, isolated unit tests
@pytest.mark.integration   # Tests requiring external services
@pytest.mark.slow          # Long-running tests
@pytest.mark.requires_auth # Tests requiring Google Drive auth
```

### Running Specific Markers

```bash
# Run only unit tests
pytest -m unit

# Run everything except slow tests
pytest -m "not slow"

# Run tests requiring authentication
pytest -m requires_auth
```

## Coverage Reports

### Generate HTML Coverage Report

```bash
pytest --cov=bot --cov-report=html
open htmlcov/index.html  # View in browser
```

### View Coverage in Terminal

```bash
pytest --cov=bot --cov-report=term-missing
```

### Coverage Configuration

Coverage settings are in `pyproject.toml`:

```toml
[tool.coverage.run]
source = ["bot"]
omit = ["*/tests/*", "*/__pycache__/*"]
branch = true
```

## Writing Tests

### Test File Naming

- Test files: `test_*.py`
- Test classes: `Test*`
- Test functions: `test_*`

### Example Test

```python
import pytest
from bot.helpers.utils import humanbytes

class TestHumanbytes:
    """Tests for humanbytes function"""

    def test_megabytes(self):
        """Test converting megabytes"""
        assert humanbytes(1024 * 1024) == '1.00 MB'

    def test_invalid_input(self):
        """Test handling invalid input"""
        assert humanbytes(None) == '0 B'
        assert humanbytes('invalid') == '0 B'
```

### Using Fixtures

Fixtures are defined in `tests/conftest.py`:

```python
def test_with_temp_dir(temp_download_dir):
    """Test using temporary directory fixture"""
    file_path = Path(temp_download_dir) / 'test.txt'
    file_path.write_text('test')
    assert file_path.exists()

def test_with_mock_message(mock_message):
    """Test using mock Pyrogram message"""
    assert mock_message.chat.id == 12345
    mock_message.reply('Test')
    mock_message.reply.assert_called_once_with('Test')
```

### Mocking Dependencies

```python
from unittest.mock import patch, MagicMock

@patch('bot.helpers.sql_helper.idsDB.SESSION')
def test_with_mock_db(mock_session):
    """Test with mocked database session"""
    mock_session.query.return_value.get.return_value = None
    # Your test code here
```

## Available Fixtures

See `tests/conftest.py` for all available fixtures:

- `temp_download_dir` - Temporary directory for file operations
- `mock_pyrogram_client` - Mock Telegram bot client
- `mock_message` - Mock Telegram message
- `mock_callback_query` - Mock callback query
- `mock_db_session` - Mock database session
- `mock_gdrive_service` - Mock Google Drive service
- `sample_file` - Sample file for testing
- `mock_youtube_info` - Mock YouTube video info
- `authorized_user_id` - ID of authorized user
- `unauthorized_user_id` - ID of unauthorized user

## Continuous Integration

Tests should be run automatically in CI/CD pipeline before:
- Merging pull requests
- Deploying to production
- Creating releases

### Example GitHub Actions Workflow

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.12'
      - run: pip install -r requirements-dev.txt
      - run: pytest --cov=bot --cov-report=xml
      - uses: codecov/codecov-action@v2
```

## Best Practices

1. **Test one thing at a time** - Each test should verify a single behavior
2. **Use descriptive names** - Test names should explain what they test
3. **Arrange-Act-Assert** - Structure tests clearly:
   ```python
   def test_something():
       # Arrange - Set up test data
       data = {'key': 'value'}

       # Act - Call the function
       result = process_data(data)

       # Assert - Verify the result
       assert result == expected_value
   ```
4. **Mock external dependencies** - Don't make real API calls or database queries
5. **Test edge cases** - Test with empty inputs, None, invalid data, etc.
6. **Keep tests fast** - Unit tests should run in milliseconds
7. **Make tests independent** - Tests should not depend on each other

## Debugging Tests

### Run tests with debugger

```bash
# Using pytest with pdb
pytest --pdb

# Stop at first failure
pytest -x --pdb

# Using pytest with ipdb (install: pip install ipdb)
pytest --pdbcls=IPython.terminal.debugger:TerminalPdb
```

### Show print statements

```bash
pytest -s
```

### Show local variables on failure

```bash
pytest -l
```

## Code Quality Checks

### Run linter

```bash
ruff check .
ruff check . --fix  # Auto-fix issues
```

### Run formatter

```bash
ruff format .
```

### Run type checker

```bash
mypy bot/
```

### Run all quality checks

```bash
# Lint, format, type check, and test
ruff check . --fix && ruff format . && mypy bot/ && pytest
```

## Troubleshooting

### Import Errors

If you get import errors, ensure the project root is in Python path:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

### Database Errors

Tests use in-memory SQLite database. If you get database errors:
1. Check that `DATABASE_URL` is mocked in `conftest.py`
2. Verify that database sessions are properly mocked

### Module Not Found

Ensure all dependencies are installed:
```bash
pip install -r requirements-dev.txt
```

## Getting Help

- Check pytest documentation: https://docs.pytest.org
- Review existing tests in `tests/` directory
- Ask questions in pull requests or issues
