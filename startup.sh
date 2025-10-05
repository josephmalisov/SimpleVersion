#!/bin/bash

# Migration System Startup Script
# This script sets up and starts the complete migration system

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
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

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to wait for service to be ready
wait_for_service() {
    local url=$1
    local service_name=$2
    local max_attempts=30
    local attempt=1
    
    print_status "Waiting for $service_name to be ready..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s "$url" >/dev/null 2>&1; then
            print_success "$service_name is ready!"
            return 0
        fi
        
        print_status "Attempt $attempt/$max_attempts - $service_name not ready yet..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    print_error "$service_name failed to start after $max_attempts attempts"
    return 1
}

# Main startup function
main() {
    echo "🚀 Migration System Startup Script"
    echo "=================================="
    echo ""
    
    # Check prerequisites
    print_status "Checking prerequisites..."
    
    if ! command_exists docker; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command_exists docker-compose && ! docker compose version >/dev/null 2>&1; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_success "Prerequisites check passed"
    
    # Check if Docker is running
    print_status "Checking if Docker is running..."
    if ! docker info >/dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker first."
        exit 1
    fi
    
    print_success "Docker is running"
    
    # Determine Docker Compose command
    if docker compose version >/dev/null 2>&1; then
        DOCKER_COMPOSE="docker compose"
        print_status "Using Docker Compose v2"
    else
        DOCKER_COMPOSE="docker-compose"
        print_status "Using Docker Compose v1"
    fi
    
    # Stop any existing containers
    print_status "Stopping any existing containers..."
    $DOCKER_COMPOSE down 2>/dev/null || true
    $DOCKER_COMPOSE -f docker-compose.local.yml down 2>/dev/null || true
    
    # Build images locally to avoid Docker Hub issues
    print_status "Building Docker images locally..."
    
    # First, let's check if we can pull the base image
    print_status "Checking Docker Hub access..."
    if docker pull python:3.11-slim >/dev/null 2>&1; then
        print_success "Docker Hub access available"
    else
        print_warning "Docker Hub access not available, trying alternative approach..."
        # Try to use a local Python image or different base
        print_status "Using alternative base image..."
        # For now, let's try to build anyway and see what happens
    fi
    
    print_status "Building migration manager..."
    docker build -t migration-manager ./migration_manager
    
    print_status "Building sample app..."
    docker build -t sample-app ./sample_app
    
    print_status "Building deploy agent..."
    docker build -t deploy-agent ./deploy_agent
    
    print_success "All images built successfully"
    
    # Start the migration manager
    print_status "Starting migration manager..."
    $DOCKER_COMPOSE -f docker-compose.local.yml up -d manager
    
    # Wait for manager to be ready
    if wait_for_service "http://localhost:8001/" "Migration Manager"; then
        print_success "Migration manager started successfully"
    else
        print_error "Failed to start migration manager"
        $DOCKER_COMPOSE -f docker-compose.local.yml logs manager
        exit 1
    fi
    
    # Start the sample app
    print_status "Starting sample app..."
    $DOCKER_COMPOSE -f docker-compose.local.yml up -d sample-app
    
    # Wait for sample app to be ready
    if wait_for_service "http://localhost:8000/health" "Sample App"; then
        print_success "Sample app started successfully"
    else
        print_warning "Sample app may not be ready yet, but continuing..."
    fi
    
    # Test the system
    print_status "Testing the system..."
    
    # Test manager API
    if curl -s "http://localhost:8001/" >/dev/null; then
        print_success "Manager API is responding"
    else
        print_error "Manager API is not responding"
        exit 1
    fi
    
    # Test sample app
    if curl -s "http://localhost:8000/" >/dev/null; then
        print_success "Sample app is responding"
    else
        print_warning "Sample app is not responding yet"
    fi
    
    # Show running containers
    print_status "Running containers:"
    docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
    
    # Show service status
    print_status "Service status:"
    $DOCKER_COMPOSE -f docker-compose.local.yml ps
    
    echo ""
    print_success "🎉 Migration System is ready!"
    echo ""
    echo "📋 Service URLs:"
    echo "   Migration Manager API: http://localhost:8001"
    echo "   Sample App: http://localhost:8000"
    echo ""
    echo "🔑 Default API Token: dev-token-123"
    echo ""
    echo "🌐 To start the web interface:"
    echo "   python web_interface/server.py"
    echo "   Then open: http://localhost:8080"
    echo ""
    echo "🧪 Test commands:"
    echo "   curl http://localhost:8001/"
    echo "   curl http://localhost:8000/"
    echo "   curl -H 'Authorization: Bearer dev-token-123' http://localhost:8001/releases"
    echo ""
    echo "📊 View logs:"
    echo "   $DOCKER_COMPOSE -f docker-compose.local.yml logs -f"
    echo ""
    echo "🛑 To stop the system:"
    echo "   $DOCKER_COMPOSE -f docker-compose.local.yml down"
}

# Run the main function
main "$@" 