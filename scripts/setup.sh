#!/bin/bash

set -e

echo "Setting up Autonomous Build-to-Fix Agent..."

if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp env.example .env
    echo "Please edit .env file with your API keys and configuration"
fi

echo "Installing Python dependencies..."
python3 -m pip install -r requirements.txt

echo "Setting up database..."
if command -v psql &> /dev/null; then
    echo "Creating database..."
    createdb buildfix_db || echo "Database may already exist"
else
    echo "PostgreSQL not found. Please install PostgreSQL and create 'buildfix_db' database"
fi

echo "Running database migrations..."
alembic upgrade head

echo "Setting up Docker (optional)..."
if command -v docker &> /dev/null; then
    echo "Docker found. You can use docker-compose to run the full stack"
else
    echo "Docker not found. Install Docker to use containerized Unity builds"
fi

echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys"
echo "2. Start the application: python3 src/main.py"
echo "3. Configure webhooks in your CI/CD system"
echo "4. Access the dashboard at http://localhost:8000/docs"
