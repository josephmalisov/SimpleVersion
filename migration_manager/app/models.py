"""
Database models for the migration manager.

Defines the Release and Deployment tables with SQLAlchemy ORM.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Release(Base):
    """Release model representing a software release."""
    
    __tablename__ = "releases"
    
    id = Column(Integer, primary_key=True, index=True)
    version = Column(String(100), nullable=False, index=True)
    image = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationship to deployments
    deployments = relationship("Deployment", back_populates="release")
    
    def __repr__(self) -> str:
        return f"<Release(id={self.id}, version='{self.version}', image='{self.image}')>"


class Deployment(Base):
    """Deployment model representing a deployment request."""
    
    __tablename__ = "deployments"
    
    id = Column(Integer, primary_key=True, index=True)
    release_id = Column(Integer, ForeignKey("releases.id"), nullable=False)
    env = Column(String(50), nullable=False, index=True)
    status = Column(String(50), nullable=False, default="pending", index=True)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    host = Column(String(255), nullable=True)
    log = Column(Text, nullable=True)
    
    # Relationship to release
    release = relationship("Release", back_populates="deployments")
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_deployment_env_status', 'env', 'status'),
        Index('idx_deployment_requested_at', 'requested_at'),
    )
    
    def __repr__(self) -> str:
        return f"<Deployment(id={self.id}, release_id={self.release_id}, env='{self.env}', status='{self.status}')>" 