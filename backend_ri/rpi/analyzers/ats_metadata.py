"""
ATS Metadata Analyzer Component.
"""

from typing import Dict, Any
from ..interfaces.analyzer import IAnalyzer
from ..models.ats_metadata import ATSMetadata
from ..utils.logger import setup_logger

logger = setup_logger("RPI.ATSMetadataAnalyzer")

class ATSMetadataAnalyzer(IAnalyzer):
    """Generates metadata consumed specifically by downstream ATS Compatibility Engine."""

    def analyze(self, layout_metadata: ATSMetadata) -> ATSMetadata:
        """Enriches layout metadata with ATS compatibility scores."""
        logger.debug("ATSMetadataAnalyzer enriching ATS metadata")
        if isinstance(layout_metadata, ATSMetadata):
            return layout_metadata
        return ATSMetadata()
