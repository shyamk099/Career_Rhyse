"""
File Detector Utility for RPI Engine.
"""

import os
from typing import List, Optional
from ..config import config
from ..exceptions import UnsupportedFileException

class FileDetector:
    """Utility class to locate and inspect resume files."""
    
    @staticmethod
    def find_first_supported_file(folder_path: str) -> Optional[str]:
        """Locates the first file in folder matching supported extensions."""
        if not os.path.exists(folder_path):
            return None
            
        for file in os.listdir(folder_path):
            ext = os.path.splitext(file)[1].lower()
            if ext in config.supported_extensions:
                return os.path.join(folder_path, file)
        return None

    @staticmethod
    def get_extension(file_path: str) -> str:
        """Returns normalized lower-case extension of a file."""
        return os.path.splitext(file_path)[1].lower()
