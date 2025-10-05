"""
Pydantic schemas for API request and response models.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class ReleaseCreate(BaseModel):
    """Schema for creating a new release."""
    
    version: str = Field(..., description="Release version")
    image: str = Field(..., description="Docker image reference")


class ReleaseResponse(BaseModel):
    """Schema for release response."""
    
    id: int
    version: str
    image: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class DeploymentCreate(BaseModel):
    """Schema for creating a new deployment."""
    
    release_id: int = Field(..., description="ID of the release to deploy")
    env: str = Field(..., description="Target environment (test/staging/prod)")


class DeploymentResponse(BaseModel):
    """Schema for deployment response."""
    
    id: int
    release_id: int
    env: str
    status: str
    requested_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    host: Optional[str] = None
    log: Optional[str] = None
    release: Optional[ReleaseResponse] = None
    
    class Config:
        from_attributes = True


class WorkRequest(BaseModel):
    """Schema for work request from deploy agent."""
    
    env: str = Field(..., description="Target environment")
    hostname: str = Field(..., description="Hostname of the agent")


class WorkResponse(BaseModel):
    """Schema for work response to deploy agent."""
    
    deployment_id: Optional[int] = None
    version: Optional[str] = None
    image: Optional[str] = None


class WorkReport(BaseModel):
    """Schema for work report from deploy agent."""
    
    status: str = Field(..., description="Deployment status (succeeded/failed)")
    log: str = Field(..., description="Deployment log output")


class ErrorResponse(BaseModel):
    """Schema for error responses."""
    
    error: str
    detail: Optional[str] = None 