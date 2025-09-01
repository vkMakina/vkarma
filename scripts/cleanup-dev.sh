#!/bin/bash

# VKarma Development Cleanup Script
# This script stops and removes all Docker services and volumes

set -e

echo "🧹 Cleaning up VKarma development environment..."

# Stop and remove containers
echo "🛑 Stopping Docker services..."
docker-compose down

# Remove volumes (optional - comment out if you want to keep data)
echo "🗑️  Removing Docker volumes..."
read -p "This will delete all data in PostgreSQL, Redis, and MinIO. Are you sure? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker-compose down -v
    echo "✅ Volumes removed"
else
    echo "📦 Volumes preserved"
fi

# Remove images (optional)
read -p "Remove Docker images as well? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    docker-compose down --rmi all
    echo "✅ Images removed"
fi

# Clean up unused Docker resources
echo "🧽 Cleaning up unused Docker resources..."
docker system prune -f

echo "✅ Cleanup complete!"