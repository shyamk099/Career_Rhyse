"""
Global Configuration for RPI Pipeline and Production Output Policy.
"""

import os
from dataclasses import dataclass, field
from typing import List

@dataclass
class RPIConfig:
    """Configuration settings for Resume Parsing & Intelligence Engine."""
    input_folder: str = field(default_factory=lambda: os.getenv("RPI_INPUT_FOLDER", "../test data"))
    output_folder: str = field(default_factory=lambda: os.getenv("RPI_OUTPUT_FOLDER", "./output/rpi"))
    log_level: str = field(default_factory=lambda: os.getenv("RPI_LOG_LEVEL", "INFO"))
    debug: bool = field(default_factory=lambda: os.getenv("RPI_DEBUG", "False").lower() in ("true", "1", "yes"))
    debug_output: bool = field(default_factory=lambda: os.getenv("RPI_DEBUG_OUTPUT", "False").lower() in ("true", "1", "yes"))
    supported_extensions: List[str] = field(
        default_factory=lambda: [".pdf", ".docx", ".txt"]
    )
    max_file_size_mb: float = 15.0

config = RPIConfig()
