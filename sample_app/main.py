"""
Sample FastAPI application for the migration system demo.

This is a minimal web service that returns its version and service information.
It's designed to be containerized and deployed across different environments.
"""

import os
from datetime import datetime
from typing import Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import uvicorn

# Create FastAPI app
app = FastAPI(
    title="Sample App",
    description="Sample application for migration system demo",
    version="1.0.0"
)

# Get version from environment variable or use default
APP_VERSION = os.getenv("APP_VERSION", "dev")
SERVICE_NAME = os.getenv("SERVICE_NAME", "sample-app")


@app.get("/")
async def root() -> Dict[str, Any]:
    """
    Root endpoint that returns service information and version.
    
    Returns:
        Dict containing service name, version, and timestamp
    """
    return {
        "service": SERVICE_NAME,
        "version": APP_VERSION,
        "timestamp": datetime.utcnow().isoformat(),
        "environment": os.getenv("ENVIRONMENT", "unknown")
    }


@app.get("/health")
async def health() -> Dict[str, str]:
    """
    Health check endpoint for container orchestration.
    
    Returns:
        Dict with status "healthy"
    """
    return {"status": "healthy"}


@app.get("/version")
async def version() -> Dict[str, str]:
    """
    Version endpoint that returns just the version information.
    
    Returns:
        Dict containing version
    """
    return {"version": APP_VERSION}


if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    # Start the server
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=False,  # Disable reload in production
        log_level="info"
    ) 