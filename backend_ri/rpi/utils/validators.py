"""
File and Data Validators for RPI Engine.
"""

import os
from ..config import config
from ..exceptions import ValidationException, UnsupportedFileException

class FileValidator:
    """Validates file properties before extraction."""
    
    @staticmethod
    def validate_file(file_path: str) -> bool:
        """Validates that file exists, format is supported, and file size is valid."""
        if not os.path.exists(file_path):
            raise ValidationException(f"File not found: {file_path}")
            
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in config.supported_extensions:
            raise UnsupportedFileException(f"Unsupported file format: {ext}")
            
        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if size_mb > config.max_file_size_mb:
            raise ValidationException(f"File size {size_mb:.2f}MB exceeds max limit of {config.max_file_size_mb}MB")
            
        return True
