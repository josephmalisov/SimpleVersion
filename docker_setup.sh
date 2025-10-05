#!/bin/bash

# Docker Setup Script for Migration System
# This script helps set up Docker and Docker Hub access

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo "🐳 Docker Setup for Migration System"
echo "==================================="
echo ""

# Check Docker installation
print_status "Checking Docker installation..."

if ! command -v docker >/dev/null 2>&1; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

print_success "Docker is installed: $(docker --version)"

# Check if Docker is running
print_status "Checking if Docker is running..."

if ! docker info >/dev/null 2>&1; then
    print_error "Docker is not running. Please start Docker first."
    exit 1
fi

print_success "Docker is running"

# Check Docker Hub access
print_status "Checking Docker Hub access..."

if docker pull hello-world >/dev/null 2>&1; then
    print_success "Docker Hub access is working"
    DOCKER_HUB_ACCESS=true
else
    print_warning "Docker Hub access not available"
    DOCKER_HUB_ACCESS=false
fi

# Check Docker login status
print_status "Checking Docker login status..."

if docker info | grep -q "Username"; then
    print_success "You are logged into Docker Hub"
    DOCKER_LOGGED_IN=true
else
    print_warning "You are not logged into Docker Hub"
    DOCKER_LOGGED_IN=false
fi

# Provide options based on current state
echo ""
echo "📋 Current Status:"
echo "   Docker installed: ✅"
echo "   Docker running: ✅"
echo "   Docker Hub access: $([ "$DOCKER_HUB_ACCESS" = true ] && echo "✅" || echo "❌")"
echo "   Docker logged in: $([ "$DOCKER_LOGGED_IN" = true ] && echo "✅" || echo "❌")"
echo ""

if [ "$DOCKER_HUB_ACCESS" = false ]; then
    echo "🔧 To fix Docker Hub access, you have several options:"
    echo ""
    echo "Option 1: Login to Docker Hub (Recommended)"
    echo "   docker login"
    echo "   (You'll need a Docker Hub account - create one at https://hub.docker.com)"
    echo ""
    echo "Option 2: Use local images only"
    echo "   (We can modify the system to work without Docker Hub)"
    echo ""
    echo "Option 3: Use a different registry"
    echo "   (We can configure to use a different container registry)"
    echo ""
    
    read -p "Would you like to try logging into Docker Hub? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "Running docker login..."
        docker login
        print_success "Login completed"
    else
        print_warning "Skipping Docker Hub login"
    fi
fi

# Test Docker Compose
print_status "Checking Docker Compose..."

if docker compose version >/dev/null 2>&1; then
    print_success "Docker Compose v2 available"
    DOCKER_COMPOSE="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
    print_success "Docker Compose v1 available"
    DOCKER_COMPOSE="docker-compose"
else
    print_error "Docker Compose not found. Please install Docker Compose."
    exit 1
fi

# Test building a simple image
print_status "Testing Docker build capability..."

if docker build -t test-image - <<< "FROM hello-world" >/dev/null 2>&1; then
    print_success "Docker build is working"
    docker rmi test-image >/dev/null 2>&1 || true
else
    print_error "Docker build is not working"
    exit 1
fi

echo ""
print_success "🎉 Docker setup is complete!"
echo ""
echo "🚀 You can now run the migration system with:"
echo "   ./startup.sh"
echo ""
echo "📋 Or manually:"
echo "   docker-compose up -d manager"
echo "   # or"
echo "   docker compose up -d manager" 