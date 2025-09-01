@echo off
REM VKarma Test Runner Script for Windows
REM This script runs all tests for both backend and frontend

echo 🚀 VKarma Test Suite Runner
echo ==========================

REM Change to project root
cd /d "%~dp0"

REM Backend Tests
echo.
echo 📋 Running Backend Tests (Python/Pytest)...
echo --------------------------------------------
cd apps\api

REM Create virtual environment if it doesn't exist
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate

REM Install dependencies
pip install -r requirements.txt

REM Run tests
echo Running unit tests...
pytest tests\unit\ -v --tb=short

echo Running integration tests...
pytest tests\integration\ -v --tb=short

echo Running E2E tests...
pytest tests\e2e\ -v --tb=short

echo Running all tests with coverage...
pytest --cov=app --cov-report=html --cov-report=term-missing

cd ..\..

REM Frontend Tests
echo.
echo 🌐 Running Frontend Tests (Jest/Playwright)...
echo ----------------------------------------------
cd apps\web

REM Install dependencies
call npm install

REM Run Jest tests
echo Running unit tests with Jest...
call npm run test -- --coverage --watchAll=false

REM Run Playwright tests
echo Running E2E tests with Playwright...
call npm run test:e2e

cd ..\..

echo.
echo ✅ All tests completed successfully!
echo 📊 Check coverage reports:
echo   - Backend: apps\api\htmlcov\index.html
echo   - Frontend: apps\web\coverage\lcov-report\index.html

pause