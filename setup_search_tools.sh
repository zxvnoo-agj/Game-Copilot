#!/bin/bash
# Setup script for 003-search-tools feature

echo "=== Setting up 003-search-tools feature ==="
echo

# Navigate to backend directory
cd "$(dirname "$0")/backend" || exit 1

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Install Playwright browsers
echo "Installing Playwright browsers..."
playwright install chromium

echo
echo "=== Setup complete! ==="
echo
echo "Next steps:"
echo "1. Configure environment variables in .env file"
echo "2. Run tests: pytest tests/mcp/ -v"
echo "3. Start interactive test: python tests/manual_test_unified.py"
