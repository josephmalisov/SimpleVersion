#!/bin/bash
"""
Deployment script for the deploy agent.

This script handles the actual deployment process using Docker Compose.
"""

set -e

# Configuration
COMPOSE_FILE="${COMPOSE_FILE:-/opt/deploy/compose.yml}"
APP_VERSION="${APP_VERSION:-latest}"
LOG_FILE="/tmp/deployment.log"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Error handling
error_exit() {
    log "ERROR: $1"
    exit 1
}

# Check if compose file exists
if [[ ! -f "$COMPOSE_FILE" ]]; then
    error_exit "Compose file not found: $COMPOSE_FILE"
fi

log "Starting deployment with version: $APP_VERSION"

# Pull latest images
log "Pulling Docker images..."
if ! docker compose -f "$COMPOSE_FILE" pull; then
    error_exit "Failed to pull Docker images"
fi

# Stop existing services gracefully
log "Stopping existing services..."
if ! docker compose -f "$COMPOSE_FILE" down --timeout 30; then
    log "Warning: Failed to stop services gracefully, forcing..."
    docker compose -f "$COMPOSE_FILE" down --timeout 0
fi

# Start services
log "Starting services..."
if ! docker compose -f "$COMPOSE_FILE" up -d; then
    error_exit "Failed to start services"
fi

# Wait for services to be healthy
log "Waiting for services to be healthy..."
timeout=120
elapsed=0
while [[ $elapsed -lt $timeout ]]; do
    if docker compose -f "$COMPOSE_FILE" ps | grep -q "unhealthy\|starting"; then
        sleep 5
        elapsed=$((elapsed + 5))
    else
        log "All services are healthy"
        break
    fi
done

if [[ $elapsed -ge $timeout ]]; then
    error_exit "Services failed to become healthy within $timeout seconds"
fi

# Verify deployment
log "Verifying deployment..."
if ! docker compose -f "$COMPOSE_FILE" ps; then
    error_exit "Failed to verify deployment"
fi

log "Deployment completed successfully" 