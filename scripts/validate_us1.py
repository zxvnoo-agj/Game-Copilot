#!/usr/bin/env python3
"""
Quick Validation Script for User Story 1
Runs automated tests and provides test summary
"""

import subprocess
import sys
import os
from pathlib import Path


# Colors for terminal output
class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RESET = "\033[0m"
    BOLD = "\033[1m"


def print_header(text):
    print(f"\n{Colors.BLUE}{'=' * 70}{Colors.RESET}")
    print(f"{Colors.BOLD}{text}{Colors.RESET}")
    print(f"{Colors.BLUE}{'=' * 70}{Colors.RESET}\n")


def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")


def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")


def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")


def run_command(cmd, description, cwd=None):
    """Run a command and return success status"""
    print(f"Running: {description}")
    print(f"Command: {cmd}\n")

    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, cwd=cwd, timeout=60
        )

        if result.returncode == 0:
            print_success(f"{description} - PASSED")
            if result.stdout:
                print(result.stdout)
            return True
        else:
            print_error(f"{description} - FAILED")
            if result.stderr:
                print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print_error(f"{description} - TIMEOUT")
        return False
    except Exception as e:
        print_error(f"{description} - ERROR: {e}")
        return False


def check_dependencies():
    """Check if required dependencies are installed"""
    print_header("Step 1: Checking Dependencies")

    checks = [
        ("python -c 'import vosk'", "Vosk ASR"),
        ("python -c 'import pyaudio'", "PyAudio"),
        ("python -c 'from langchain.chat_models import init_chat_model'", "LangChain"),
        ("python -c 'from fastapi import FastAPI'", "FastAPI"),
    ]

    all_passed = True
    for cmd, name in checks:
        if run_command(cmd, f"Checking {name}", cwd="backend"):
            pass
        else:
            all_passed = False
            print_error(f"{name} is not installed")

    return all_passed


def check_services():
    """Check if services are properly initialized"""
    print_header("Step 2: Checking Service Initialization")

    # Check ASR service
    asr_check = """
import sys
sys.path.insert(0, 'src')
from services.asr_service import get_asr_service
try:
    service = get_asr_service()
    if service.is_model_loaded():
        print("ASR Service: OK - Model loaded")
    else:
        print("ASR Service: WARNING - Model not loaded")
except Exception as e:
    print(f"ASR Service: ERROR - {e}")
"""

    asr_ok = run_command(f'python -c "{asr_check}"', "ASR Service Check", cwd="backend")

    # Check LLM wrapper
    llm_check = """
import sys
sys.path.insert(0, 'src')
from agent.llm_provider import get_llm_wrapper
wrapper = get_llm_wrapper()
if wrapper.is_configured():
    print("LLM Service: OK - Configured")
else:
    print("LLM Service: WARNING - Not configured (need API key)")
"""

    llm_ok = run_command(f'python -c "{llm_check}"', "LLM Service Check", cwd="backend")

    return asr_ok and llm_ok


def run_unit_tests():
    """Run unit tests"""
    print_header("Step 3: Running Unit Tests")

    test_files = [
        "tests/unit/test_voice_session_service.py",
        "tests/unit/test_asr_service.py",
        "tests/unit/test_llm_provider.py",
    ]

    all_passed = True
    for test_file in test_files:
        if Path(f"backend/{test_file}").exists():
            if not run_command(
                f"python -m pytest {test_file} -v", f"Running {test_file}", cwd="backend"
            ):
                all_passed = False
        else:
            print_warning(f"Test file not found: {test_file}")

    return all_passed


def run_integration_tests():
    """Run integration tests"""
    print_header("Step 4: Running Integration Tests")

    if Path("backend/tests/integration/test_websocket_integration.py").exists():
        return run_command(
            "python -m pytest tests/integration/test_websocket_integration.py -v",
            "WebSocket Integration Tests",
            cwd="backend",
        )
    else:
        print_warning("Integration tests not found")
        return True


def check_file_structure():
    """Check if required files exist"""
    print_header("Step 5: Checking File Structure")

    required_files = [
        "backend/src/services/voice_session_service.py",
        "backend/src/services/asr_service.py",
        "backend/src/agent/llm_provider.py",
        "backend/src/services/websocket_handler.py",
        "frontend/src/services/hotkey_service.ts",
        "frontend/src/services/pet_state_service.ts",
        "frontend/src/services/audio_service.ts",
        "frontend/src/services/websocket.ts",
    ]

    all_exist = True
    for file in required_files:
        if Path(file).exists():
            print_success(f"Found: {file}")
        else:
            print_error(f"Missing: {file}")
            all_exist = False

    return all_exist


def print_summary(results):
    """Print test summary"""
    print_header("Test Summary")

    total = len(results)
    passed = sum(results.values())

    print(f"\n{Colors.BOLD}Results:{Colors.RESET}")
    for step, passed_step in results.items():
        if passed_step:
            print(f"  {Colors.GREEN}✓{Colors.RESET} {step}")
        else:
            print(f"  {Colors.RED}✗{Colors.RESET} {step}")

    print(f"\n{Colors.BOLD}Total: {passed}/{total} steps passed{Colors.RESET}")

    if passed == total:
        print(f"\n{Colors.GREEN}{'=' * 70}{Colors.RESET}")
        print(f"{Colors.GREEN}🎉 All checks passed! User Story 1 is ready.{Colors.RESET}")
        print(f"{Colors.GREEN}{'=' * 70}{Colors.RESET}\n")
        return 0
    else:
        print(f"\n{Colors.RED}{'=' * 70}{Colors.RESET}")
        print(f"{Colors.RED}⚠ Some checks failed. Please review the errors above.{Colors.RESET}")
        print(f"{Colors.RED}{'=' * 70}{Colors.RESET}\n")
        return 1


def main():
    """Main test runner"""
    print_header("User Story 1 - Quick Validation Script")
    print("This script will validate the implementation of User Story 1")
    print("(Voice Interaction with Pixel Pet)\n")

    # Change to project root
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)

    results = {}

    # Step 1: Check dependencies
    results["Dependencies"] = check_dependencies()

    # Step 2: Check services
    results["Service Initialization"] = check_services()

    # Step 3: Run unit tests
    results["Unit Tests"] = run_unit_tests()

    # Step 4: Run integration tests
    results["Integration Tests"] = run_integration_tests()

    # Step 5: Check file structure
    results["File Structure"] = check_file_structure()

    # Print summary
    return print_summary(results)


if __name__ == "__main__":
    sys.exit(main())
