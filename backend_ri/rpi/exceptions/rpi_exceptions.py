"""
RPI Package Exceptions Module.
"""

class RPIException(Exception):
    """Base exception for all RPI engine errors."""
    pass

class UnsupportedFileException(RPIException):
    """Raised when an unsupported file type is provided."""
    pass

class ValidationException(RPIException):
    """Raised when file or schema validation fails."""
    pass

class ExtractionException(RPIException):
    """Raised when text or layout extraction fails."""
    pass

class ParsingException(RPIException):
    """Raised when entity or section parsing fails."""
    pass

class NormalizationException(RPIException):
    """Raised when normalization or schema transformation fails."""
    pass

class ConfigurationException(RPIException):
    """Raised when configuration loading or values are invalid."""
    pass
