#!/bin/bash
# Life Dashboard OS — Development Setup Script

set -e

echo "🚀 Setting up Life Dashboard OS..."

# Check prerequisites
command -v docker &>/dev/null || { echo "❌ Docker not found. Install it first."; exit 1; }
command -v node &>/dev/null || { echo "❌ Node.js not found. Install it first."; exit 1; }
command -v python3 &>/dev/null || { echo "❌ Python 3 not found. Install it first."; exit 1; }

# Copy env file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example — fill in your API keys!"
fi

# Generate keys
echo "🔑 Generating secret keys..."
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
JWT_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

sed -i "s|SECRET_KEY=.*|SECRET_KEY=${SECRET_KEY}|" .env
sed -i "s|JWT_SECRET_KEY=.*|JWT_SECRET_KEY=${JWT_KEY}|" .env
sed -i "s|ENCRYPTION_KEY=.*|ENCRYPTION_KEY=${ENCRYPTION_KEY}|" .env

# Backend setup
echo "🐍 Setting up Python environment..."
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..

# Frontend setup
echo "⚡ Installing frontend dependencies..."
cd frontend
npm install --legacy-peer-deps
cd ..

# Start databases
echo "🐘 Starting PostgreSQL and Redis..."
docker compose up postgres redis -d

# Wait for postgres
until docker compose exec postgres pg_isready -U postgres; do
    sleep 1
done

# Run migrations
echo "📦 Running database migrations..."
cd backend
source .venv/bin/activate
alembic upgrade head
cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "Start development servers:"
echo "  Backend:  cd backend && uvicorn app.main:app --reload"
echo "  Frontend: cd frontend && npm run dev"
echo "  Celery:   cd backend && celery -A app.tasks.celery_app worker --loglevel=info"
echo "  Full stack: docker compose up"
