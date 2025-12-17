#!/bin/bash
# Test runner script for the Telegram Google Drive Bot

# IMPORTANT: Do not use set -e, so we can handle cleanup on failure
# set -e

echo "========================================="
echo "Running Tests for Telegram GDrive Bot"
echo "========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Setup Venv (Same as before)
if [ ! -d ".venv" ] && [ ! -d "venv" ]; then
    echo "⚠️  No virtual environment found. Creating one..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
else
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    else
        source venv/bin/activate
    fi
fi

# --- Cleanup Function ---
cleanup() {
    # This runs automatically when script exits (even on error)
    echo ""
    # Optional: Remove pycache to keep folder clean
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
    find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null
}

# Register the cleanup function to run on EXIT
trap cleanup EXIT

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
        ;;
    all|*)
        echo -e "${BLUE}Running all tests...${NC}"
        pytest
        ;;
esac

# Capture exit code from pytest
EXIT_CODE=$?

if [ $EXIT_CODE -eq 0 ]; then
    echo ""
    echo -e "${GREEN}✓ All tests passed!${NC}"
else
    echo ""
    echo "❌ Tests failed with exit code $EXIT_CODE"
fi

exit $EXIT_CODE