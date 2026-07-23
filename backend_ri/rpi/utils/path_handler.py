"""
Path Handling Utilities for RPI Engine.
"""

import os

class PathHandler:
    """Helper utilities for resolving relative/absolute paths."""
    
    @staticmethod
    def resolve_path(path_str: str) -> str:
        """Resolves path string to absolute path."""
        return os.path.abspath(os.path.expanduser(path_str))
        
    @staticmethod
    def file_exists(path_str: str) -> bool:
        """Checks if file exists."""
        return os.path.isfile(path_str)
