#!/bin/bash

# VKarma Test Runner Script
# This script runs all tests for both backend and frontend

set -e

echo "🚀 VKarma Test Suite Runner"
echo "=========================="

# Change to project root
cd "$(dirname "$0")"

# Backend Tests
echo ""
echo "📋 Running Backend Tests (Python/Pytest)..."
echo "--------------------------------------------"
cd apps/api

# Install dependencies if needed
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate

# Install dependencies
pip install -r requirements.txt

# Run tests
echo "Running unit tests..."
pytest tests/unit/ -v --tb=short

echo "Running integration tests..."
pytest tests/integration/ -v --tb=short

echo "Running E2E tests..."
pytest tests/e2e/ -v --tb=short

echo "Running all tests with coverage..."
pytest --cov=app --cov-report=html --cov-report=term-missing

cd ../..

# Frontend Tests
echo ""
echo "🌐 Running Frontend Tests (Jest/Playwright)..."
echo "----------------------------------------------"
cd apps/web

# Install dependencies
npm install

# Run Jest tests
echo "Running unit tests with Jest..."
npm run test -- --coverage --watchAll=false

# Run Playwright tests (requires running dev server)
echo "Running E2E tests with Playwright..."
npm run test:e2e

cd ../..

echo ""
echo "✅ All tests completed successfully!"
echo "📊 Check coverage reports:"
echo "  - Backend: apps/api/htmlcov/index.html"
echo "  - Frontend: apps/web/coverage/lcov-report/index.html"