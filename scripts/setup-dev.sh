#!/bin/bash

# VKarma Development Setup Script
# This script sets up the development environment using Docker Compose

set -e

echo "🚀 Setting up VKarma development environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose and try again."
    exit 1
fi

# Create .env.local if it doesn't exist
if [ ! -f .env.local ]; then
    echo "📝 Creating .env.local from .env.example..."
    cp .env.example .env.local
    echo "✅ Please edit .env.local with your actual configuration values"
fi

# Start services
echo "🐳 Starting Docker services..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."

# Wait for PostgreSQL
echo "  - Waiting for PostgreSQL..."
until docker-compose exec -T postgres pg_isready -U vkarma -d vkarma > /dev/null 2>&1; do
    sleep 2
done

# Wait for Redis
echo "  - Waiting for Redis..."
until docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    sleep 2
done

# Wait for MinIO
echo "  - Waiting for MinIO..."
until curl -f http://localhost:9000/minio/health/live > /dev/null 2>&1; do
    sleep 2
done

echo "✅ All services are ready!"

# Display service URLs
echo ""
echo "🌐 Development services are running:"
echo "  - PostgreSQL: localhost:5432"
echo "  - Redis: localhost:6379"
echo "  - MinIO: http://localhost:9000 (admin: minioadmin/minioadmin123)"
echo "  - MinIO Console: http://localhost:9001"
echo "  - Mailpit: http://localhost:8025"
echo "  - Adminer: http://localhost:8080"
echo "  - Redis Commander: http://localhost:8081"
echo ""
echo "🔧 Next steps:"
echo "  1. Edit .env.local with your API keys"
echo "  2. Run database migrations: cd apps/api && alembic upgrade head"
echo "  3. Install dependencies: pnpm install"
echo "  4. Start the API: cd apps/api && uvicorn app.main:app --reload"
echo "  5. Start the frontend: cd apps/web && pnpm dev"
echo ""
echo "📚 Documentation: https://docs.vkarma.ai"