#!/bin/bash

# E-Nabız Health Analyzer - Startup Script

echo "🏥 E-Nabız Health Analyzer - Starting..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating from example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ Created .env file. Please edit it with your API keys."
        echo ""
        echo "Edit the .env file now? (y/n)"
        read -r response
        if [[ "$response" =~ ^[Yy]$ ]]; then
            ${EDITOR:-nano} .env
        fi
    else
        echo "❌ .env.example not found!"
        exit 1
    fi
fi

echo ""
echo "Checking prerequisites..."

# Check for Docker or Podman
if command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
    echo "✅ Docker Compose found"
elif command -v podman-compose &> /dev/null; then
    COMPOSE_CMD="podman-compose"
    echo "✅ Podman Compose found"
else
    echo "❌ Neither docker-compose nor podman-compose found!"
    echo "Please install Docker or Podman first."
    exit 1
fi

echo ""
echo "Starting services with $COMPOSE_CMD..."
echo ""

# Start services
$COMPOSE_CMD up -d

# Wait for services to be ready
echo ""
echo "Waiting for services to start..."
sleep 5

# Check if services are running
if $COMPOSE_CMD ps | grep -q "Up"; then
    echo ""
    echo "✅ Services started successfully!"
    echo ""
    echo "🌐 Access the application:"
    echo "   Frontend:  http://localhost:3000"
    echo "   Backend:   http://localhost:8000"
    echo "   API Docs:  http://localhost:8000/docs"
    echo ""
    echo "📝 Next steps:"
    echo "   1. Open http://localhost:3000/setup in your browser"
    echo "   2. Input your e-Nabız session data"
    echo "   3. Click 'Save Session & Sync Data'"
    echo "   4. Wait for sync to complete"
    echo "   5. Explore your health data!"
    echo ""
    echo "To view logs: $COMPOSE_CMD logs -f"
    echo "To stop:      $COMPOSE_CMD down"
else
    echo ""
    echo "❌ Services failed to start. Check logs:"
    echo "   $COMPOSE_CMD logs"
    exit 1
fi

