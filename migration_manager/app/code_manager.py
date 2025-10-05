"""
Code Manager for handling check-out/check-in workflow.

This allows developers to work on code without Git complexity.
"""

import os
import shutil
import tempfile
import zipfile
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class CodeManager:
    """Manages code check-out/check-in workflow."""
    
    def __init__(self, code_storage_path: str = "./code_storage"):
        """
        Initialize the code manager.
        
        Args:
            code_storage_path: Path to store code versions
        """
        self.code_storage_path = Path(code_storage_path)
        self.code_storage_path.mkdir(exist_ok=True)
        self.active_edits_path = self.code_storage_path / "active_edits"
        self.active_edits_path.mkdir(exist_ok=True)
        
    def checkout_code(self, user_id: str, version: str = "latest") -> Dict[str, Any]:
        """
        Check out code for editing.
        
        Args:
            user_id: ID of the user checking out code
            version: Version to check out (default: latest)
            
        Returns:
            Checkout information
        """
        try:
            # Create user's working directory
            user_work_dir = self.active_edits_path / user_id
            user_work_dir.mkdir(exist_ok=True)
            
            # Get the source code (either from version or create new)
            if version == "latest":
                # Create fresh code from template
                source_dir = self._create_fresh_code()
            else:
                # Extract from stored version
                source_dir = self._extract_version(version)
            
            # Copy to user's working directory
            work_dir = user_work_dir / f"edit_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copytree(source_dir, work_dir)
            
            checkout_info = {
                "checkout_id": work_dir.name,
                "user_id": user_id,
                "work_directory": str(work_dir),
                "base_version": version,
                "checkout_time": datetime.utcnow().isoformat(),
                "status": "checked_out"
            }
            
            # Save checkout info
            checkout_file = work_dir / ".checkout_info"
            with open(checkout_file, 'w') as f:
                json.dump(checkout_info, f, indent=2)
            
            logger.info(f"User {user_id} checked out code to {work_dir}")
            return checkout_info
            
        except Exception as e:
            logger.error(f"Failed to checkout code for user {user_id}: {e}")
            raise
    
    def checkin_code(self, user_id: str, checkout_id: str, 
                    description: str = "") -> Dict[str, Any]:
        """
        Check in code changes.
        
        Args:
            user_id: ID of the user checking in code
            checkout_id: ID of the checkout
            description: Description of changes
            
        Returns:
            Check-in information
        """
        try:
            # Find the checkout directory
            checkout_dir = self.active_edits_path / user_id / checkout_id
            if not checkout_dir.exists():
                raise ValueError(f"Checkout {checkout_id} not found for user {user_id}")
            
            # Read checkout info
            checkout_file = checkout_dir / ".checkout_info"
            with open(checkout_file, 'r') as f:
                checkout_info = json.load(f)
            
            # Create new version
            new_version = f"edit_{user_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            version_dir = self.code_storage_path / new_version
            version_dir.mkdir(exist_ok=True)
            
            # Copy code to version storage
            shutil.copytree(checkout_dir, version_dir, dirs_exist_ok=True)
            
            # Remove checkout info from version
            checkout_info_file = version_dir / ".checkout_info"
            if checkout_info_file.exists():
                checkout_info_file.unlink()
            
            # Create version info
            version_info = {
                "version": new_version,
                "user_id": user_id,
                "checkout_id": checkout_id,
                "base_version": checkout_info.get("base_version", "latest"),
                "description": description,
                "checkin_time": datetime.utcnow().isoformat(),
                "files_changed": self._get_changed_files(checkout_info["base_version"], new_version)
            }
            
            # Save version info
            version_info_file = version_dir / ".version_info"
            with open(version_info_file, 'w') as f:
                json.dump(version_info, f, indent=2)
            
            # Clean up checkout directory
            shutil.rmtree(checkout_dir)
            
            logger.info(f"User {user_id} checked in code as version {new_version}")
            return version_info
            
        except Exception as e:
            logger.error(f"Failed to checkin code for user {user_id}: {e}")
            raise
    
    def list_versions(self) -> List[Dict[str, Any]]:
        """List all available code versions."""
        versions = []
        
        for version_dir in self.code_storage_path.iterdir():
            if version_dir.is_dir() and not version_dir.name.startswith('.'):
                version_info_file = version_dir / ".version_info"
                if version_info_file.exists():
                    with open(version_info_file, 'r') as f:
                        version_info = json.load(f)
                    versions.append(version_info)
                else:
                    # This is a version without metadata
                    versions.append({
                        "version": version_dir.name,
                        "checkin_time": datetime.fromtimestamp(
                            version_dir.stat().st_mtime
                        ).isoformat()
                    })
        
        return sorted(versions, key=lambda x: x["checkin_time"], reverse=True)
    
    def get_version(self, version: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific version."""
        version_dir = self.code_storage_path / version
        if not version_dir.exists():
            return None
        
        version_info_file = version_dir / ".version_info"
        if version_info_file.exists():
            with open(version_info_file, 'r') as f:
                return json.load(f)
        
        return {
            "version": version,
            "checkin_time": datetime.fromtimestamp(
                version_dir.stat().st_mtime
            ).isoformat()
        }
    
    def list_active_checkouts(self) -> List[Dict[str, Any]]:
        """List all active checkouts."""
        checkouts = []
        
        for user_dir in self.active_edits_path.iterdir():
            if user_dir.is_dir():
                for checkout_dir in user_dir.iterdir():
                    if checkout_dir.is_dir():
                        checkout_file = checkout_dir / ".checkout_info"
                        if checkout_file.exists():
                            with open(checkout_file, 'r') as f:
                                checkout_info = json.load(f)
                            checkouts.append(checkout_info)
        
        return checkouts
    
    def _create_fresh_code(self) -> Path:
        """Create fresh code from template."""
        # Create a temporary directory with sample app code
        temp_dir = Path(tempfile.mkdtemp())
        
        # Create basic sample app structure
        sample_app_dir = temp_dir / "sample_app"
        sample_app_dir.mkdir()
        
        # Create main.py
        main_py = sample_app_dir / "main.py"
        main_py.write_text('''
"""
Sample FastAPI application.
"""

import os
from datetime import datetime
from typing import Dict, Any
from fastapi import FastAPI
import uvicorn

app = FastAPI(title="Sample App", version="1.0.0")

APP_VERSION = os.getenv("APP_VERSION", "dev")
SERVICE_NAME = os.getenv("SERVICE_NAME", "sample-app")

@app.get("/")
async def root() -> Dict[str, Any]:
    return {
        "service": SERVICE_NAME,
        "version": APP_VERSION,
        "timestamp": datetime.utcnow().isoformat(),
        "environment": os.getenv("ENVIRONMENT", "unknown")
    }

@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
''')
        
        # Create requirements.txt
        requirements_txt = sample_app_dir / "requirements.txt"
        requirements_txt.write_text("fastapi==0.104.1\nuvicorn[standard]==0.24.0\npydantic==2.5.0")
        
        # Create Dockerfile
        dockerfile = sample_app_dir / "Dockerfile"
        dockerfile.write_text('''
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

RUN useradd --create-home --shell /bin/bash app && chown -R app:app /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["python", "main.py"]
''')
        
        return temp_dir
    
    def _extract_version(self, version: str) -> Path:
        """Extract a specific version."""
        version_dir = self.code_storage_path / version
        if not version_dir.exists():
            raise ValueError(f"Version {version} not found")
        
        # Create temporary copy
        temp_dir = Path(tempfile.mkdtemp())
        shutil.copytree(version_dir, temp_dir, dirs_exist_ok=True)
        
        return temp_dir
    
    def _get_changed_files(self, base_version: str, new_version: str) -> List[str]:
        """Get list of changed files between versions."""
        # This is a simplified implementation
        # In a real system, you'd do a proper diff
        return ["main.py"]  # Placeholder 