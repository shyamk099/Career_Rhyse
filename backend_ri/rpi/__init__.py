"""
Resume Parsing & Intelligence Engine (RPI Engine) Package.

Exposes only the official public API: ResumeParser.
"""

from .parser import ResumeParser
from .main import parse_and_save, process_upload
from .exceptions import (
    RPIException,
    UnsupportedFileException,
    ValidationException,
    ExtractionException,
    ParsingException,
    NormalizationException,
    ConfigurationException,
)

__version__ = "1.0.0"

__all__ = [
    "ResumeParser",
    "parse_and_save",
    "process_upload",
    "RPIException",
    "UnsupportedFileException",
    "ValidationException",
    "ExtractionException",
    "ParsingException",
    "NormalizationException",
    "ConfigurationException",
]
