@echo off
setlocal

:: VKarma Development Setup Script for Windows
:: This script sets up the development environment using Docker Compose

echo 🚀 Setting up VKarma development environment...

:: Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker is not running. Please start Docker and try again.
    exit /b 1
)

:: Check if Docker Compose is available
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker Compose is not installed. Please install Docker Compose and try again.
    exit /b 1
)

:: Create .env.local if it doesn't exist
if not exist .env.local (
    echo 📝 Creating .env.local from .env.example...
    copy .env.example .env.local >nul
    echo ✅ Please edit .env.local with your actual configuration values
)

:: Start services
echo 🐳 Starting Docker services...
docker-compose up -d

:: Wait for services to be healthy
echo ⏳ Waiting for services to be ready...

:: Wait for PostgreSQL
echo   - Waiting for PostgreSQL...
:wait_postgres
docker-compose exec -T postgres pg_isready -U vkarma -d vkarma >nul 2>&1
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto wait_postgres
)

:: Wait for Redis
echo   - Waiting for Redis...
:wait_redis
docker-compose exec -T redis redis-cli ping >nul 2>&1
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto wait_redis
)

:: Wait for MinIO
echo   - Waiting for MinIO...
:wait_minio
curl -f http://localhost:9000/minio/health/live >nul 2>&1
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto wait_minio
)

echo ✅ All services are ready!

:: Display service URLs
echo.
echo 🌐 Development services are running:
echo   - PostgreSQL: localhost:5432
echo   - Redis: localhost:6379
echo   - MinIO: http://localhost:9000 (admin: minioadmin/minioadmin123)
echo   - MinIO Console: http://localhost:9001
echo   - Mailpit: http://localhost:8025
echo   - Adminer: http://localhost:8080
echo   - Redis Commander: http://localhost:8081
echo.
echo 🔧 Next steps:
echo   1. Edit .env.local with your API keys
echo   2. Run database migrations: cd apps\api && alembic upgrade head
echo   3. Install dependencies: pnpm install
echo   4. Start the API: cd apps\api && uvicorn app.main:app --reload
echo   5. Start the frontend: cd apps\web && pnpm dev
echo.
echo 📚 Documentation: https://docs.vkarma.ai

pause