#!/bin/bash
set -e

echo "🔍 AgentForensics Installer"
echo "================================="

if ! command -v docker &> /dev/null
then
    echo "❌ Docker could not be found. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null
then
    echo "❌ Docker Compose could not be found. Please install Docker Compose first."
    exit 1
fi

echo "📦 Pulling required infrastructure images..."
# We use docker compose plugin or fallback to docker-compose
if docker compose version &> /dev/null; then
    COMPOSE="docker compose"
else
    COMPOSE="docker-compose"
fi

$COMPOSE pull clickhouse redis
$COMPOSE build
$COMPOSE up -d

echo "✅ AgentForensics successfully started!"
echo "🚀 Dashboard available at: http://localhost:3000"
echo "🛠️ Ingestion API running at: http://localhost:8080"
