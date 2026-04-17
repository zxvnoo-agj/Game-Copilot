#!/bin/bash
# User Story 1 - Test Runner

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo ""
echo "===================================="
echo "User Story 1 - Test Runner"
echo "===================================="
echo ""

show_menu() {
    echo "Choose test type:"
    echo "1. Quick Validation (all checks)"
    echo "2. Unit Tests only"
    echo "3. Integration Tests only"
    echo "4. Manual Test Checklist"
    echo "5. Backend Server + Test"
    echo "6. Exit"
    echo ""
}

run_quick_validation() {
    echo ""
    echo "Running Quick Validation..."
    cd "${PROJECT_ROOT}"
    python3 scripts/validate_us1.py
}

run_unit_tests() {
    echo ""
    echo "Running Unit Tests..."
    cd "${PROJECT_ROOT}/backend"
    python3 -m pytest tests/unit/ -v
}

run_integration_tests() {
    echo ""
    echo "Running Integration Tests..."
    cd "${PROJECT_ROOT}/backend"
    python3 -m pytest tests/integration/ -v
}

show_manual_checklist() {
    echo ""
    echo "Opening Manual Test Checklist..."
    if command -v code &> /dev/null; then
        code "${PROJECT_ROOT}/backend/tests/MANUAL_TEST_CHECKLIST.md"
    elif command -v nano &> /dev/null; then
        nano "${PROJECT_ROOT}/backend/tests/MANUAL_TEST_CHECKLIST.md"
    else
        cat "${PROJECT_ROOT}/backend/tests/MANUAL_TEST_CHECKLIST.md"
    fi
}

run_with_server() {
    echo ""
    echo "Starting Backend Server..."
    cd "${PROJECT_ROOT}/backend"
    python3 -m src.main &
    SERVER_PID=$!
    
    echo "Waiting for server to start..."
    sleep 3
    
    echo "Running Quick Validation..."
    cd "${PROJECT_ROOT}"
    python3 scripts/validate_us1.py || true
    
    echo ""
    echo "Stopping server..."
    kill $SERVER_PID 2>/dev/null || true
}

# Main loop
while true; do
    show_menu
    read -p "Enter choice (1-6): " choice
    
    case $choice in
        1)
            run_quick_validation
            ;;
        2)
            run_unit_tests
            ;;
        3)
            run_integration_tests
            ;;
        4)
            show_manual_checklist
            ;;
        5)
            run_with_server
            ;;
        6)
            echo ""
            echo "Goodbye!"
            exit 0
            ;;
        *)
            echo "Invalid choice. Please try again."
            ;;
    esac
    
    echo ""
    read -p "Press Enter to continue..."
done
