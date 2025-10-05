"""
Migration Manager API - Main FastAPI application.

Manages releases, deployments, and enforces deployment time windows.
"""

import os
import logging
from datetime import datetime
from typing import List, Optional, Generator

from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.models import Release, Deployment
from app.schemas import (
    ReleaseCreate, ReleaseResponse, DeploymentCreate, DeploymentResponse,
    WorkRequest, WorkResponse, WorkReport, ErrorResponse
)
from app.database import create_database_engine, create_tables, get_session_factory
from app.window_manager import WindowManager
from app.code_manager import CodeManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Migration Manager",
    description="API for managing software releases and deployments",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8081"],  # Web interface origin
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Security
security = HTTPBearer()

# Database setup
engine = create_database_engine()
create_tables(engine)
SessionLocal = get_session_factory(engine)

# Window manager
window_manager = WindowManager(
    timezone=os.getenv("TIMEZONE", "America/Anchorage")
)

# Code manager
code_manager = CodeManager()

# API token
API_TOKEN = os.getenv("MANAGER_API_TOKEN", "dev-token-123")


def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Verify the API token.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        Token if valid
        
    Raises:
        HTTPException: If token is invalid
    """
    if credentials.credentials != API_TOKEN:
        logger.warning(f"Invalid API token attempt: {credentials.credentials[:10]}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API token"
        )
    return credentials.credentials


@app.get("/")
async def root():
    """Root endpoint with service information."""
    return {
        "service": "Migration Manager",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.post("/releases", response_model=ReleaseResponse)
async def create_release(
    release: ReleaseCreate,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    """
    Create a new release.
    
    Args:
        release: Release data
        db: Database session
        token: Validated API token
        
    Returns:
        Created release
    """
    logger.info(f"Creating release: {release.version} -> {release.image}")
    
    db_release = Release(
        version=release.version,
        image=release.image
    )
    
    db.add(db_release)
    db.commit()
    db.refresh(db_release)
    
    logger.info(f"Created release with ID: {db_release.id}")
    return db_release


@app.get("/releases", response_model=List[ReleaseResponse])
async def list_releases(
    db: Session = Depends(get_db),
    token: str = Depends(verify_token),
    limit: int = 50
):
    """
    List recent releases.
    
    Args:
        db: Database session
        token: Validated API token
        limit: Maximum number of releases to return
        
    Returns:
        List of releases
    """
    releases = db.query(Release).order_by(Release.created_at.desc()).limit(limit).all()
    return releases


@app.post("/deployments", response_model=DeploymentResponse)
async def create_deployment(
    deployment: DeploymentCreate,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    """
    Create a new deployment request.
    
    Args:
        deployment: Deployment data
        db: Database session
        token: Validated API token
        
    Returns:
        Created deployment
    """
    # Verify release exists
    release = db.query(Release).filter(Release.id == deployment.release_id).first()
    if not release:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Release {deployment.release_id} not found"
        )
    
    # Validate environment
    if deployment.env not in ["test", "staging", "prod"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Environment must be test, staging, or prod"
        )
    
    logger.info(f"Creating deployment: release {deployment.release_id} to {deployment.env}")
    
    db_deployment = Deployment(
        release_id=deployment.release_id,
        env=deployment.env,
        status="pending"
    )
    
    db.add(db_deployment)
    db.commit()
    db.refresh(db_deployment)
    
    logger.info(f"Created deployment with ID: {db_deployment.id}")
    return db_deployment


@app.get("/work", response_model=WorkResponse)
async def get_work(
    env: str,
    hostname: str,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    """
    Get pending work for a deploy agent.
    
    Args:
        env: Target environment
        hostname: Hostname of the agent
        db: Database session
        token: Validated API token
        
    Returns:
        Work assignment or empty response
    """
    logger.info(f"Work request from {hostname} for environment {env}")
    
    # Check if deployment window is open
    if not window_manager.is_window_open(env):
        logger.info(f"Deployment window closed for {env}")
        return WorkResponse()
    
    # Find pending deployment for this environment
    deployment = db.query(Deployment).filter(
        Deployment.env == env,
        Deployment.status == "pending"
    ).order_by(Deployment.requested_at.asc()).first()
    
    if not deployment:
        logger.info(f"No pending deployments for {env}")
        return WorkResponse()
    
    # Get the associated release
    release = db.query(Release).filter(Release.id == deployment.release_id).first()
    if not release:
        logger.error(f"Release {deployment.release_id} not found for deployment {deployment.id}")
        return WorkResponse()
    
    # Mark deployment as queued and assign to this host
    deployment.status = "queued"
    deployment.started_at = datetime.utcnow()
    deployment.host = hostname
    db.commit()
    
    logger.info(f"Assigned deployment {deployment.id} to {hostname}")
    
    return WorkResponse(
        deployment_id=deployment.id,
        version=release.version,
        image=release.image
    )


@app.post("/work/{deployment_id}/report")
async def report_work(
    deployment_id: int,
    report: WorkReport,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token)
):
    """
    Report deployment status from deploy agent.
    
    Args:
        deployment_id: ID of the deployment
        report: Deployment status report
        db: Database session
        token: Validated API token
        
    Returns:
        Success response
    """
    logger.info(f"Work report for deployment {deployment_id}: {report.status}")
    
    deployment = db.query(Deployment).filter(Deployment.id == deployment_id).first()
    if not deployment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Deployment {deployment_id} not found"
        )
    
    # Update deployment status
    deployment.status = report.status
    deployment.finished_at = datetime.utcnow()
    deployment.log = report.log
    
    db.commit()
    
    logger.info(f"Updated deployment {deployment_id} status to {report.status}")
    return {"status": "updated"}


@app.get("/deployments", response_model=List[DeploymentResponse])
async def list_deployments(
    env: Optional[str] = None,
    db: Session = Depends(get_db),
    token: str = Depends(verify_token),
    limit: int = 50
):
    """
    List deployments with optional environment filter.
    
    Args:
        env: Environment filter (optional)
        db: Database session
        token: Validated API token
        limit: Maximum number of deployments to return
        
    Returns:
        List of deployments
    """
    query = db.query(Deployment)
    
    if env:
        query = query.filter(Deployment.env == env)
    
    deployments = query.order_by(Deployment.requested_at.desc()).limit(limit).all()
    return deployments


@app.get("/windows")
async def get_windows(token: str = Depends(verify_token)):
    """
    Get information about all deployment windows.
    
    Args:
        token: Validated API token
        
    Returns:
        Window information for all environments
    """
    return window_manager.get_all_windows()


# Code Management Endpoints

@app.post("/code/checkout")
async def checkout_code(
    user_id: str,
    version: str = "latest",
    token: str = Depends(verify_token)
):
    """
    Check out code for editing.
    
    Args:
        user_id: ID of the user checking out code
        version: Version to check out (default: latest)
        token: Validated API token
        
    Returns:
        Checkout information
    """
    try:
        checkout_info = code_manager.checkout_code(user_id, version)
        logger.info(f"User {user_id} checked out code version {version}")
        return checkout_info
    except Exception as e:
        logger.error(f"Failed to checkout code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.post("/code/checkin")
async def checkin_code(
    user_id: str,
    checkout_id: str,
    description: str = "",
    token: str = Depends(verify_token)
):
    """
    Check in code changes.
    
    Args:
        user_id: ID of the user checking in code
        checkout_id: ID of the checkout
        description: Description of changes
        token: Validated API token
        
    Returns:
        Check-in information
    """
    try:
        version_info = code_manager.checkin_code(user_id, checkout_id, description)
        logger.info(f"User {user_id} checked in code as version {version_info['version']}")
        return version_info
    except Exception as e:
        logger.error(f"Failed to checkin code: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@app.get("/code/versions")
async def list_code_versions(token: str = Depends(verify_token)):
    """
    List all available code versions.
    
    Args:
        token: Validated API token
        
    Returns:
        List of code versions
    """
    return code_manager.list_versions()


@app.get("/code/versions/{version}")
async def get_code_version(
    version: str,
    token: str = Depends(verify_token)
):
    """
    Get information about a specific code version.
    
    Args:
        version: Version name
        token: Validated API token
        
    Returns:
        Version information
    """
    version_info = code_manager.get_version(version)
    if not version_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version} not found"
        )
    return version_info


@app.get("/code/checkouts")
async def list_active_checkouts(token: str = Depends(verify_token)):
    """
    List all active checkouts.
    
    Args:
        token: Validated API token
        
    Returns:
        List of active checkouts
    """
    return code_manager.list_active_checkouts()


@app.post("/code/build/{version}")
async def build_code_version(
    version: str,
    token: str = Depends(verify_token)
):
    """
    Build a code version into a Docker image.
    
    Args:
        version: Version to build
        token: Validated API token
        
    Returns:
        Build information
    """
    try:
        # This would integrate with the build system
        # For now, we'll create a release record
        version_info = code_manager.get_version(version)
        if not version_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Version {version} not found"
            )
        
        # Create a release record
        release_data = {
            "version": version,
            "image": f"ghcr.io/your-org/sample-app:{version}"
        }
        
        # This would normally trigger a build process
        logger.info(f"Build requested for version {version}")
        
        return {
            "version": version,
            "status": "build_requested",
            "image": release_data["image"]
        }
        
    except Exception as e:
        logger.error(f"Failed to build version {version}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("MANAGER_HOST", "0.0.0.0")
    port = int(os.getenv("MANAGER_PORT", "8001"))
    
    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=False,
        log_level="info"
    ) 