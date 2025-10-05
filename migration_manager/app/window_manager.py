"""
Deployment window manager for enforcing time-based deployment restrictions.
"""

import os
import re
from datetime import datetime, time
from typing import Optional, Tuple
import pytz


class WindowManager:
    """Manages deployment time windows for different environments."""
    
    def __init__(self, timezone: str = "America/Anchorage"):
        """
        Initialize the window manager.
        
        Args:
            timezone: Timezone for window calculations
        """
        self.timezone = pytz.timezone(timezone)
        self._load_windows()
    
    def _load_windows(self) -> None:
        """Load deployment windows from environment variables."""
        self.windows = {}
        
        for env in ["test", "staging", "prod"]:
            window_var = f"WINDOW_{env.upper()}"
            window_str = os.getenv(window_var, "")
            
            if window_str:
                start_time, end_time = self._parse_window(window_str)
                self.windows[env] = (start_time, end_time)
    
    def _parse_window(self, window_str: str) -> Tuple[time, time]:
        """
        Parse a window string in format "HH:MM-HH:MM".
        
        Args:
            window_str: Window string like "09:00-17:00"
            
        Returns:
            Tuple of (start_time, end_time)
            
        Raises:
            ValueError: If window string is invalid
        """
        pattern = r"^(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})$"
        match = re.match(pattern, window_str)
        
        if not match:
            raise ValueError(f"Invalid window format: {window_str}. Expected HH:MM-HH:MM")
        
        start_hour, start_minute, end_hour, end_minute = map(int, match.groups())
        
        # Validate time values
        if not (0 <= start_hour <= 23 and 0 <= start_minute <= 59 and 
                0 <= end_hour <= 23 and 0 <= end_minute <= 59):
            raise ValueError(f"Invalid time values in window: {window_str}")
        
        start_time = time(start_hour, start_minute)
        end_time = time(end_hour, end_minute)
        
        return start_time, end_time
    
    def is_window_open(self, env: str) -> bool:
        """
        Check if the deployment window is currently open for an environment.
        
        Args:
            env: Environment name (test/staging/prod)
            
        Returns:
            True if window is open, False otherwise
        """
        if env not in self.windows:
            # No window configured means always open
            return True
        
        start_time, end_time = self.windows[env]
        now = datetime.now(self.timezone).time()
        
        # Handle overnight windows (e.g., 23:00-02:00)
        if start_time > end_time:
            # Overnight window: open if current time is >= start OR <= end
            return now >= start_time or now <= end_time
        else:
            # Normal window: open if current time is between start and end
            return start_time <= now <= end_time
    
    def get_window_info(self, env: str) -> Optional[dict]:
        """
        Get information about the deployment window for an environment.
        
        Args:
            env: Environment name
            
        Returns:
            Window information dict or None if no window configured
        """
        if env not in self.windows:
            return None
        
        start_time, end_time = self.windows[env]
        is_open = self.is_window_open(env)
        
        return {
            "environment": env,
            "start_time": start_time.strftime("%H:%M"),
            "end_time": end_time.strftime("%H:%M"),
            "timezone": str(self.timezone),
            "is_open": is_open,
            "current_time": datetime.now(self.timezone).strftime("%H:%M:%S")
        }
    
    def get_all_windows(self) -> dict:
        """
        Get information about all configured deployment windows.
        
        Returns:
            Dict of window information for all environments
        """
        return {
            env: self.get_window_info(env)
            for env in ["test", "staging", "prod"]
        } 