#!/bin/bash

set -e

echo "Setting up Docker environment for Autonomous Build-to-Fix Agent..."

if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp env.example .env
    echo "Please edit .env file with your API keys and configuration"
fi

echo "Creating necessary directories..."
mkdir -p unity-projects
mkdir -p unity-license
mkdir -p logs

echo "Building Docker images..."
docker-compose -f docker-compose.unity.yml build

echo "Starting services..."
docker-compose -f docker-compose.unity.yml up -d db redis

echo "Waiting for database to be ready..."
sleep 10

echo "Running database migrations..."
docker-compose -f docker-compose.unity.yml run --rm app alembic upgrade head

echo "Docker setup complete!"
echo ""
echo "Next steps:"
echo "1. Place your Unity license file (Unity_lic.ulf) in the unity-license/ directory"
echo "2. Edit .env file with your API keys"
echo "3. Start the application: docker-compose -f docker-compose.unity.yml up"
echo "4. Access the dashboard at http://localhost:8000/docs"
echo ""
echo "To stop the services: docker-compose -f docker-compose.unity.yml down"
