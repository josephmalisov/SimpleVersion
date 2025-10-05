#!/bin/bash

# Stop Migration System Services

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo "🛑 Stopping Migration System Services"
echo "===================================="
echo ""

# Stop background processes
if [ -f "manager.pid" ]; then
    PID=$(cat manager.pid)
    print_status "Stopping Migration Manager (PID: $PID)..."
    kill $PID 2>/dev/null && print_success "Migration Manager stopped" || print_error "Failed to stop Migration Manager"
    rm -f manager.pid
else
    print_status "No Migration Manager PID file found"
fi

if [ -f "sample_app.pid" ]; then
    PID=$(cat sample_app.pid)
    print_status "Stopping Sample App (PID: $PID)..."
    kill $PID 2>/dev/null && print_success "Sample App stopped" || print_error "Failed to stop Sample App"
    rm -f sample_app.pid
else
    print_status "No Sample App PID file found"
fi

if [ -f "web_interface.pid" ]; then
    PID=$(cat web_interface.pid)
    print_status "Stopping Web Interface (PID: $PID)..."
    kill $PID 2>/dev/null && print_success "Web Interface stopped" || print_error "Failed to stop Web Interface"
    rm -f web_interface.pid
else
    print_status "No Web Interface PID file found"
fi

# Stop Docker containers if running
if command -v docker-compose >/dev/null 2>&1; then
    print_status "Stopping Docker containers..."
    docker-compose down 2>/dev/null && print_success "Docker containers stopped" || print_status "No Docker containers running"
fi

if docker compose version >/dev/null 2>&1; then
    print_status "Stopping Docker Compose v2 containers..."
    docker compose down 2>/dev/null && print_success "Docker Compose v2 containers stopped" || print_status "No Docker Compose v2 containers running"
fi

# Kill any remaining Python processes on our ports
print_status "Checking for processes on our ports..."

# Kill processes on port 8001 (manager)
PID=$(lsof -ti:8001 2>/dev/null)
if [ ! -z "$PID" ]; then
    print_status "Killing process on port 8001 (PID: $PID)..."
    kill -9 $PID 2>/dev/null && print_success "Process on port 8001 killed" || print_error "Failed to kill process on port 8001"
fi

# Kill processes on port 8000 (sample app)
PID=$(lsof -ti:8000 2>/dev/null)
if [ ! -z "$PID" ]; then
    print_status "Killing process on port 8000 (PID: $PID)..."
    kill -9 $PID 2>/dev/null && print_success "Process on port 8000 killed" || print_error "Failed to kill process on port 8000"
fi

# Kill processes on port 8080 (web interface)
PID=$(lsof -ti:8080 2>/dev/null)
if [ ! -z "$PID" ]; then
    print_status "Killing process on port 8080 (PID: $PID)..."
    kill -9 $PID 2>/dev/null && print_success "Process on port 8080 killed" || print_error "Failed to kill process on port 8080"
fi

echo ""
print_success "🎉 All services stopped!"
echo ""
echo "To start the system again, run:"
echo "   ./startup_python.sh" 