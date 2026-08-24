#!/bin/bash
# EnterpriseIQ — One-command deploy script
# Run on any Linux server (AWS EC2, Azure VM, on-prem)
# Usage: bash deploy.sh

set -e

echo "=== EnterpriseIQ Deploy ==="

# 1. Check Docker
if ! command -v docker &> /dev/null; then
  echo "Installing Docker..."
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker $USER
fi

# 2. Pull AI models if not already pulled
echo "Pulling AI models (first run only — ~5GB)..."
docker compose -f docker-compose.prod.yml run --rm ollama ollama pull llama3
docker compose -f docker-compose.prod.yml run --rm ollama ollama pull nomic-embed-text

# 3. Build frontend
echo "Building frontend..."
cd frontend && npm ci && npm run build && cd ..

# 4. Start all services
echo "Starting services..."
docker compose -f docker-compose.prod.yml up -d --build

# 5. Wait for backend
echo "Waiting for backend..."
until curl -sf http://localhost:8000/health > /dev/null; do
  sleep 3
done

echo ""
echo "=== EnterpriseIQ is running ==="
echo "   Local:    http://localhost"
echo "   API docs: http://localhost:8000/docs"
echo ""
echo "Default admin login: admin@demo.com / demo123"
echo "Change password via: Settings > Users"
