#!/bin/bash

set -e

echo "Starting Autonomous Build-to-Fix Agent..."

if [ ! -f .env ]; then
    echo "Error: .env file not found. Please run setup.sh first"
    exit 1
fi

echo "Loading environment variables..."
source .env

echo "Starting database migrations..."
alembic upgrade head

echo "Starting the application..."
python3 src/main.py
