# VKarma Testing Guide

This document outlines the comprehensive testing strategy and setup for the VKarma AI Presentation SaaS platform.

## Overview

Our testing strategy covers multiple layers:

- **Unit Tests**: Test individual components and functions in isolation
- **Integration Tests**: Test API endpoints and service integrations
- **End-to-End Tests**: Test complete user workflows
- **Performance Tests**: Ensure the system meets performance requirements

## Backend Testing (Python/Pytest)

### Setup

```bash
cd apps/api
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Test Structure

```
apps/api/tests/
├── unit/
│   ├── core/           # Core functionality tests
│   ├── services/       # Business logic tests
│   └── api/           # Route handler tests
├── integration/        # API endpoint tests
└── e2e/               # End-to-end workflow tests
```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/ -m unit
pytest tests/integration/ -m integration
pytest tests/e2e/ -m e2e

# Run with coverage
pytest --cov=app --cov-report=html --cov-report=term-missing

# Run specific test file
pytest tests/unit/core/test_auth.py -v

# Run tests matching pattern
pytest -k "test_auth" -v
```

### Test Configuration

- **pytest.ini**: Main pytest configuration
- **conftest.py**: Shared fixtures and test setup
- **Test containers**: Isolated PostgreSQL and Redis instances for testing

### Key Test Fixtures

- `test_user`: Authenticated test user
- `test_organization`: Test organization
- `auth_headers`: Authentication headers for API requests
- `mock_openai`: Mocked AI service calls
- `mock_stripe`: Mocked billing service calls

### Test Categories

- `@pytest.mark.unit`: Unit tests
- `@pytest.mark.integration`: Integration tests  
- `@pytest.mark.e2e`: End-to-end tests
- `@pytest.mark.slow`: Slow-running tests
- `@pytest.mark.auth`: Authentication tests
- `@pytest.mark.billing`: Billing-related tests

## Frontend Testing (Jest/Playwright)

### Setup

```bash
cd apps/web
npm install
npx playwright install
```

### Test Structure

```
apps/web/
├── src/components/__tests__/    # Component unit tests
├── tests/
│   ├── unit/                   # Unit tests
│   └── e2e/                    # Playwright E2E tests
├── jest.config.js              # Jest configuration
├── jest.setup.js              # Test setup and mocks
└── playwright.config.ts       # Playwright configuration
```

### Running Tests

```bash
# Run Jest unit tests
npm run test

# Run Jest with coverage
npm run test:coverage

# Run Jest in watch mode
npm run test:watch

# Run Playwright E2E tests
npm run test:e2e

# Run Playwright with UI
npm run test:e2e:ui
```

### Test Libraries

- **Jest**: JavaScript testing framework
- **React Testing Library**: Component testing utilities
- **Playwright**: E2E testing framework
- **MSW**: Mock Service Worker for API mocking

### Component Testing

```typescript
import { render, screen, fireEvent } from '@testing-library/react'
import { MyComponent } from './MyComponent'

test('renders correctly', () => {
  render(<MyComponent />)
  expect(screen.getByText('Hello World')).toBeInTheDocument()
})
```

### E2E Testing

```typescript
import { test, expect } from '@playwright/test'

test('user can login', async ({ page }) => {
  await page.goto('/auth/login')
  await page.fill('[name="email"]', 'test@example.com')
  await page.fill('[name="password"]', 'password')
  await page.click('button[type="submit"]')
  await expect(page).toHaveURL('/dashboard')
})
```

## Test Data Management

### Database Seeding

For integration and E2E tests, we use:

- **Factory functions**: Generate test data consistently
- **Database transactions**: Isolate tests from each other
- **Cleanup hooks**: Ensure clean state between tests

### Mock Data

- **API responses**: Consistent mock responses for external services
- **User scenarios**: Different user types and permission levels
- **Edge cases**: Error conditions and boundary values

## Continuous Integration

### GitHub Actions Workflow

```yaml
name: Test Suite
on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
      redis:
        image: redis:7-alpine
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
      - run: |
          cd apps/api
          pip install -r requirements.txt
          pytest --cov=app --cov-report=xml

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
      - run: |
          cd apps/web
          npm ci
          npm run test:coverage
          npx playwright test
```

## Coverage Requirements

- **Backend**: Minimum 80% code coverage
- **Frontend**: Minimum 70% code coverage
- **Critical paths**: 95+ % coverage for authentication, billing, data persistence

## Testing Best Practices

### General Principles

1. **Test Pyramid**: More unit tests, fewer integration tests, minimal E2E tests
2. **Fast Feedback**: Unit tests should run quickly
3. **Isolation**: Tests should not depend on each other
4. **Deterministic**: Tests should produce consistent results
5. **Readable**: Test names should clearly describe what is being tested

### Backend Testing

1. **Mock External Services**: Use mocks for AI APIs, payment processors, email services
2. **Test Edge Cases**: Invalid inputs, network failures, rate limits
3. **Database Testing**: Use transactions to isolate tests
4. **Security Testing**: Verify authentication and authorization

### Frontend Testing

1. **User-Centric**: Test from the user's perspective
2. **Accessibility**: Verify ARIA labels and keyboard navigation
3. **Responsive Design**: Test across different screen sizes
4. **Error Handling**: Test error states and loading conditions

## Performance Testing

### Load Testing

- **Artillery**: API load testing
- **Lighthouse**: Frontend performance auditing
- **Database queries**: Monitor and optimize slow queries

### Benchmarks

- **API Response Time**: < 200ms for most endpoints
- **Page Load Time**: < 2 seconds for initial load
- **Database Queries**: < 100ms for most queries

## Debugging Tests

### Backend

```bash
# Run with verbose output
pytest -v -s

# Run single test with debugging
pytest tests/unit/test_auth.py::test_login -v -s --pdb

# Show test coverage gaps
pytest --cov=app --cov-report=term-missing
```

### Frontend

```bash
# Debug Jest tests
npm run test -- --verbose

# Debug Playwright tests
npx playwright test --debug

# Generate test report
npx playwright show-report
```

## Test Environments

### Local Development

- **Isolated services**: Use Docker containers for dependencies
- **Hot reloading**: Tests run automatically on file changes
- **Debug support**: Easy debugging with breakpoints

### CI/CD Pipeline

- **Parallel execution**: Tests run in parallel for faster feedback
- **Service isolation**: Each test run gets fresh service instances
- **Artifact collection**: Test reports and coverage data stored

### Staging Environment

- **Real integrations**: Test against staging versions of external services
- **Data consistency**: Use realistic but anonymized data
- **Performance validation**: Monitor performance under realistic load

## Common Issues and Solutions

### Database Connection Issues

```python
# Ensure proper cleanup in conftest.py
@pytest.fixture(scope="function")
async def db_session():
    async with async_session() as session:
        yield session
        await session.rollback()
```

### Flaky Tests

- **Timeouts**: Add proper waits for async operations
- **Race conditions**: Use proper synchronization
- **External dependencies**: Mock or stub external services

### Slow Tests

- **Database queries**: Use database indexes and optimize queries
- **Network calls**: Mock external API calls
- **File operations**: Use in-memory storage for tests

## Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [Playwright Documentation](https://playwright.dev/)
- [Testing Best Practices](https://kentcdodds.com/blog/common-mistakes-with-react-testing-library)