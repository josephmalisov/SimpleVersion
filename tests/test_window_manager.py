"""
Tests for the window manager functionality.
"""

import os
import pytest
from unittest.mock import patch
from datetime import datetime, time

from migration_manager.window_manager import WindowManager


class TestWindowManager:
    """Test cases for WindowManager class."""
    
    def test_parse_window_valid(self):
        """Test parsing valid window strings."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': '09:00-17:00',
            'WINDOW_STAGING': '18:00-22:00',
            'WINDOW_PROD': '02:00-05:00'
        }):
            manager = WindowManager()
            
            assert manager.windows['test'] == (time(9, 0), time(17, 0))
            assert manager.windows['staging'] == (time(18, 0), time(22, 0))
            assert manager.windows['prod'] == (time(2, 0), time(5, 0))
    
    def test_parse_window_overnight(self):
        """Test parsing overnight window strings."""
        with patch.dict(os.environ, {
            'WINDOW_PROD': '23:00-02:00'
        }):
            manager = WindowManager()
            
            assert manager.windows['prod'] == (time(23, 0), time(2, 0))
    
    def test_parse_window_invalid_format(self):
        """Test parsing invalid window format."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': 'invalid-format'
        }):
            with pytest.raises(ValueError, match="Invalid window format"):
                WindowManager()
    
    def test_parse_window_invalid_time(self):
        """Test parsing invalid time values."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': '25:00-17:00'
        }):
            with pytest.raises(ValueError, match="Invalid time values"):
                WindowManager()
    
    def test_is_window_open_normal(self):
        """Test normal window (not overnight)."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': '09:00-17:00'
        }):
            manager = WindowManager()
            
            # Mock current time to be within window
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 12, 0)
                assert manager.is_window_open('test') is True
            
            # Mock current time to be outside window
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 20, 0)
                assert manager.is_window_open('test') is False
    
    def test_is_window_open_overnight(self):
        """Test overnight window."""
        with patch.dict(os.environ, {
            'WINDOW_PROD': '23:00-02:00'
        }):
            manager = WindowManager()
            
            # Mock current time to be within overnight window (before midnight)
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 23, 30)
                assert manager.is_window_open('prod') is True
            
            # Mock current time to be within overnight window (after midnight)
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 1, 30)
                assert manager.is_window_open('prod') is True
            
            # Mock current time to be outside overnight window
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 15, 0)
                assert manager.is_window_open('prod') is False
    
    def test_is_window_open_no_config(self):
        """Test environment with no window configured."""
        with patch.dict(os.environ, {}, clear=True):
            manager = WindowManager()
            assert manager.is_window_open('test') is True  # Always open if no config
    
    def test_get_window_info(self):
        """Test getting window information."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': '09:00-17:00'
        }):
            manager = WindowManager()
            
            with patch('migration_manager.window_manager.datetime') as mock_datetime:
                mock_datetime.now.return_value = datetime(2023, 1, 1, 12, 0)
                
                info = manager.get_window_info('test')
                assert info is not None
                assert info['environment'] == 'test'
                assert info['start_time'] == '09:00'
                assert info['end_time'] == '17:00'
                assert info['is_open'] is True
    
    def test_get_window_info_no_config(self):
        """Test getting window info for environment with no config."""
        with patch.dict(os.environ, {}, clear=True):
            manager = WindowManager()
            info = manager.get_window_info('test')
            assert info is None
    
    def test_get_all_windows(self):
        """Test getting all window information."""
        with patch.dict(os.environ, {
            'WINDOW_TEST': '09:00-17:00',
            'WINDOW_PROD': '02:00-05:00'
        }):
            manager = WindowManager()
            
            all_windows = manager.get_all_windows()
            assert 'test' in all_windows
            assert 'staging' in all_windows
            assert 'prod' in all_windows
            
            assert all_windows['test'] is not None
            assert all_windows['staging'] is None  # No config
            assert all_windows['prod'] is not None 