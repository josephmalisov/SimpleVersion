"""
Database connection and session management for the migration manager.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from .models import Base


def get_database_url() -> str:
    """
    Get the database URL from environment or use default SQLite.
    
    Returns:
        Database URL string
    """
    return os.getenv("DATABASE_URL", "sqlite:///./migration_manager.db")


def create_database_engine():
    """
    Create and configure the database engine.
    
    Returns:
        Configured SQLAlchemy engine
    """
    database_url = get_database_url()
    
    if database_url.startswith("sqlite"):
        # SQLite configuration for single-file database
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            echo=False  # Set to True for SQL debugging
        )
    else:
        # PostgreSQL or other database
        engine = create_engine(
            database_url,
            echo=False  # Set to True for SQL debugging
        )
    
    return engine


def create_tables(engine) -> None:
    """
    Create all database tables.
    
    Args:
        engine: SQLAlchemy engine
    """
    Base.metadata.create_all(bind=engine)


def get_session_factory(engine):
    """
    Create a session factory for database operations.
    
    Args:
        engine: SQLAlchemy engine
        
    Returns:
        Session factory
    """
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db_session(session_factory) -> Session:
    """
    Get a database session.
    
    Args:
        session_factory: SQLAlchemy session factory
        
    Returns:
        Database session
    """
    return session_factory() 