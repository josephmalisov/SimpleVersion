"""
Deploy Agent - Main application for executing deployments on target servers.

Polls the migration manager for work, executes deployments using Docker Compose,
and reports results back to the manager.
"""

import os
import time
import json
import logging
import subprocess
import socket
from datetime import datetime
from typing import Optional, Dict, Any
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DeployAgent:
    """Deploy agent that manages deployments on a target server."""
    
    def __init__(self):
        """Initialize the deploy agent with configuration from environment."""
        self.manager_url = os.getenv("MANAGER_URL")
        self.api_token = os.getenv("MANAGER_API_TOKEN")
        self.target_env = os.getenv("TARGET_ENV")
        self.compose_file = os.getenv("COMPOSE_FILE", "/opt/deploy/compose.yml")
        self.poll_interval = int(os.getenv("POLL_INTERVAL", "15"))
        self.hostname = socket.gethostname()
        
        # Validate required configuration
        if not all([self.manager_url, self.api_token, self.target_env]):
            raise ValueError(
                "Missing required environment variables: "
                "MANAGER_URL, MANAGER_API_TOKEN, TARGET_ENV"
            )
        
        # Configure HTTP session with retries
        self.session = self._create_session()
        
        logger.info(f"Deploy agent initialized for {self.target_env} on {self.hostname}")
    
    def _create_session(self) -> requests.Session:
        """Create HTTP session with retry configuration."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for API requests."""
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }
    
    def poll_for_work(self) -> Optional[Dict[str, Any]]:
        """
        Poll the migration manager for pending work.
        
        Returns:
            Work assignment or None if no work available
        """
        try:
            url = f"{self.manager_url}/work"
            params = {
                "env": self.target_env,
                "hostname": self.hostname
            }
            
            response = self.session.get(
                url,
                params=params,
                headers=self._get_headers(),
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("deployment_id"):
                    logger.info(f"Received work assignment: deployment {data['deployment_id']}")
                    return data
                else:
                    logger.debug("No work available")
                    return None
            else:
                logger.warning(f"Failed to poll for work: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error polling for work: {e}")
            return None
    
    def execute_deployment(self, deployment_id: int, version: str, image: str) -> tuple[bool, str]:
        """
        Execute a deployment using Docker Compose.
        
        Args:
            deployment_id: ID of the deployment
            version: Version to deploy
            image: Docker image to deploy
            
        Returns:
            Tuple of (success, log_output)
        """
        logger.info(f"Starting deployment {deployment_id}: {version} -> {image}")
        
        log_lines = []
        
        try:
            # Set environment variable for the deployment
            env = os.environ.copy()
            env["APP_VERSION"] = version
            
            # Pull the new image
            logger.info("Pulling Docker image...")
            pull_result = subprocess.run(
                ["docker", "compose", "-f", self.compose_file, "pull"],
                capture_output=True,
                text=True,
                env=env,
                timeout=300  # 5 minutes timeout
            )
            
            log_lines.append("=== Docker Compose Pull ===")
            log_lines.append(pull_result.stdout)
            if pull_result.stderr:
                log_lines.append("STDERR:")
                log_lines.append(pull_result.stderr)
            
            if pull_result.returncode != 0:
                logger.error(f"Failed to pull image: {pull_result.returncode}")
                return False, "\n".join(log_lines)
            
            # Deploy using docker compose up
            logger.info("Starting deployment with docker compose up...")
            up_result = subprocess.run(
                ["docker", "compose", "-f", self.compose_file, "up", "-d"],
                capture_output=True,
                text=True,
                env=env,
                timeout=300  # 5 minutes timeout
            )
            
            log_lines.append("\n=== Docker Compose Up ===")
            log_lines.append(up_result.stdout)
            if up_result.stderr:
                log_lines.append("STDERR:")
                log_lines.append(up_result.stderr)
            
            if up_result.returncode != 0:
                logger.error(f"Failed to deploy: {up_result.returncode}")
                return False, "\n".join(log_lines)
            
            # Verify deployment
            logger.info("Verifying deployment...")
            verify_result = subprocess.run(
                ["docker", "compose", "-f", self.compose_file, "ps"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            log_lines.append("\n=== Service Status ===")
            log_lines.append(verify_result.stdout)
            
            # Check if services are healthy
            health_result = subprocess.run(
                ["docker", "compose", "-f", self.compose_file, "ps", "--format", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if health_result.returncode == 0:
                try:
                    services = json.loads(health_result.stdout)
                    for service in services:
                        if service.get("State") != "running":
                            logger.warning(f"Service {service.get('Name', 'unknown')} not running")
                            return False, "\n".join(log_lines)
                except json.JSONDecodeError:
                    logger.warning("Could not parse service status")
            
            logger.info(f"Deployment {deployment_id} completed successfully")
            return True, "\n".join(log_lines)
            
        except subprocess.TimeoutExpired:
            error_msg = f"Deployment timed out after 5 minutes"
            logger.error(error_msg)
            log_lines.append(f"\nERROR: {error_msg}")
            return False, "\n".join(log_lines)
            
        except Exception as e:
            error_msg = f"Deployment failed with exception: {e}"
            logger.error(error_msg)
            log_lines.append(f"\nERROR: {error_msg}")
            return False, "\n".join(log_lines)
    
    def report_result(self, deployment_id: int, success: bool, log_output: str) -> bool:
        """
        Report deployment result to the migration manager.
        
        Args:
            deployment_id: ID of the deployment
            success: Whether deployment succeeded
            log_output: Deployment log output
            
        Returns:
            True if report was successful
        """
        try:
            url = f"{self.manager_url}/work/{deployment_id}/report"
            data = {
                "status": "succeeded" if success else "failed",
                "log": log_output
            }
            
            response = self.session.post(
                url,
                json=data,
                headers=self._get_headers(),
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully reported deployment {deployment_id} result")
                return True
            else:
                logger.error(f"Failed to report result: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error reporting result: {e}")
            return False
    
    def run(self) -> None:
        """Main run loop for the deploy agent."""
        logger.info("Starting deploy agent...")
        
        while True:
            try:
                # Poll for work
                work = self.poll_for_work()
                
                if work:
                    deployment_id = work["deployment_id"]
                    version = work["version"]
                    image = work["image"]
                    
                    # Execute deployment
                    success, log_output = self.execute_deployment(deployment_id, version, image)
                    
                    # Report result
                    self.report_result(deployment_id, success, log_output)
                
                # Wait before next poll
                time.sleep(self.poll_interval)
                
            except KeyboardInterrupt:
                logger.info("Received interrupt signal, shutting down...")
                break
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                time.sleep(self.poll_interval)


def main():
    """Main entry point for the deploy agent."""
    try:
        agent = DeployAgent()
        agent.run()
    except Exception as e:
        logger.error(f"Failed to start deploy agent: {e}")
        exit(1)


if __name__ == "__main__":
    main() 