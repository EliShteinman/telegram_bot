#!/bin/bash
# Test runner script for the Telegram Google Drive Bot

set -e  # Exit on error

echo "========================================="
echo "Running Tests for Telegram GDrive Bot"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if virtual environment exists
if [ ! -d ".venv" ] && [ ! -d "venv" ]; then
    echo "⚠️  No virtual environment found. Creating one..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
else
    # Activate existing venv
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    else
        source venv/bin/activate
    fi
fi

# Parse arguments
RUN_MODE="${1:-all}"

case "$RUN_MODE" in
    unit)
        echo -e "${BLUE}Running unit tests only...${NC}"
        pytest -m unit
        ;;
    integration)
        echo -e "${BLUE}Running integration tests only...${NC}"
        pytest -m integration
        ;;
    coverage)
        echo -e "${BLUE}Running tests with detailed coverage report...${NC}"
        pytest --cov=bot --cov-report=html --cov-report=term-missing
        echo ""
        echo -e "${GREEN}✓ Coverage report generated in htmlcov/index.html${NC}"
        ;;
    fast)
        echo -e "${BLUE}Running fast tests (excluding slow tests)...${NC}"
        pytest -m "not slow"
        ;;
    watch)
        echo -e "${BLUE}Running tests in watch mode...${NC}"
        pytest-watch
        ;;
    all|*)
        echo -e "${BLUE}Running all tests...${NC}"
        pytest
        ;;
esac

# Exit with pytest's exit code
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo ""
    echo -e "${GREEN}=========================================${NC}"
    echo -e "${GREEN}✓ All tests passed!${NC}"
    echo -e "${GREEN}=========================================${NC}"
else
    echo ""
    echo "❌ Some tests failed. Please review the output above."
fi

exit $EXIT_CODE
